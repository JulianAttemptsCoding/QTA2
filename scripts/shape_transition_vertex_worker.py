"""Vertex worker for the under-100B non-deep shape-transition backtest."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from analogdex.infra.gcs import download_blob, gcs_join, upload_file
from analogdex.shape_transition import (
    add_day_ord,
    active_tradables,
    buy_hold_score,
    equal_initial_weight_buy_hold_daily,
    fit_loss_edges_from_history,
    iter_param_grid,
    prepare_sequence_frame,
    sequence_forecasts,
    transition_outcome_summary,
)
from analogdex.study_eval import (
    baseline_forecasts,
    build_close_lookup,
    build_cost_table,
    date_mask,
    score_forecasts,
)
from analogdex.symbols import symbolize_panel


def _symbolize_ticker(task: tuple[str, pd.DataFrame]) -> pd.DataFrame:
    ticker, frame = task
    out = symbolize_panel(frame)
    if out.empty:
        print(f"symbolized {ticker}: 0 rows", flush=True)
    else:
        print(f"symbolized {ticker}: {len(out)} rows", flush=True)
    return out


def symbolize_parallel(session_frame: pd.DataFrame, workers: int) -> pd.DataFrame:
    tasks = [(str(ticker), group.copy()) for ticker, group in session_frame.groupby("ticker", sort=True)]
    if workers <= 1 or len(tasks) <= 1:
        parts = [_symbolize_ticker(task) for task in tasks]
    else:
        parts = []
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
            futures = [pool.submit(_symbolize_ticker, task) for task in tasks]
            for future in as_completed(futures):
                parts.append(future.result())
    parts = [p for p in parts if not p.empty]
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True).sort_values(["ticker", "session_date", "anchor"]).reset_index(drop=True)


def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise TypeError(type(value).__name__)


def md_table(rows: list[dict], columns: list[str]) -> list[str]:
    out = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in rows:
        vals = []
        for col in columns:
            v = row.get(col, "")
            vals.append(f"{v:.4f}" if isinstance(v, float) else str(v))
        out.append("| " + " | ".join(vals) + " |")
    return out


def _date_series(df: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(df["session_date"]).dt.date


def run_backtest(snapshot_dir: Path, out_dir: Path, max_tradables: int = 0, fit_workers: int = 1) -> dict:
    cfg = yaml.safe_load((snapshot_dir / "config_resolved.yaml").read_text(encoding="utf-8"))
    exp = cfg["experiment"]
    scoring = cfg["scoring"]
    universe = json.loads((snapshot_dir / "universe.json").read_text(encoding="utf-8"))
    session_frame = pd.read_parquet(snapshot_dir / "session_frame.parquet")
    daily = pd.read_parquet(snapshot_dir / "daily_ohlc.parquet")
    tradables = list(universe["traded_symbols"])
    if max_tradables:
        tradables = tradables[:max_tradables]
    context = list(universe.get("context_only", []))
    fit_symbols = tradables + [s for s in context if s not in tradables]
    session_frame = session_frame[session_frame["ticker"].isin(fit_symbols)].copy()
    daily = daily[daily["symbol"].isin(fit_symbols)].copy()
    backtest_start = pd.Timestamp(exp["backtest_start"]).date()
    backtest_end = pd.Timestamp(exp["end"]).date()

    print(f"symbolizing panel on Vertex symbols={len(fit_symbols)} workers={fit_workers}", flush=True)
    sym = add_day_ord(symbolize_parallel(session_frame, fit_workers))
    if sym.empty:
        raise RuntimeError("symbolized panel is empty")
    sym_dates = _date_series(sym)
    active = active_tradables(
        session_frame,
        tradables,
        backtest_start,
        backtest_end,
        int(scoring["min_backtest_sessions_per_ticker"]),
    )
    if not active:
        raise RuntimeError("no active tradables after coverage filter")
    costs = build_cost_table(daily)
    all_dates = sorted(sym.loc[(sym_dates >= backtest_start) & (sym_dates <= backtest_end) & sym["ticker"].isin(active), "session_date"].unique())
    scores = []
    daily_frames = []
    best_score = None
    best_forecasts = None
    best_params = None
    edges_by_bins: dict[int, np.ndarray] = {}

    for params in iter_param_grid(cfg["model_grid"]):
        print(f"trial {params.trial_name}", flush=True)
        if params.loss_bins not in edges_by_bins:
            edges_by_bins[params.loss_bins] = fit_loss_edges_from_history(sym, backtest_start, params.loss_bins)
        fc = sequence_forecasts(
            sym,
            params,
            backtest_start,
            backtest_end,
            active,
            edges=edges_by_bins[params.loss_bins],
        )
        score, daily_net = score_forecasts(fc, costs, active, all_dates, h=params.horizon, trial=params.trial_name)
        scores.append(score)
        daily_frames.append(daily_net.rename(params.trial_name))
        if best_score is None or (score["net_sharpe"], score["net_total_return"]) > (
            best_score["net_sharpe"],
            best_score["net_total_return"],
        ):
            best_score = score
            best_forecasts = fc
            best_params = params

    close_lookup = build_close_lookup(session_frame)
    base_scores = []
    sym_dates = _date_series(sym)
    expanding_mask = (sym_dates <= backtest_end).to_numpy()
    query_mask_base = ((sym_dates >= backtest_start) & (sym_dates <= backtest_end) & sym["ticker"].isin(active)).to_numpy()
    for horizon in sorted({int(v) for v in cfg["model_grid"]["horizons_bars"]}):
        for kind in ("momentum", "ar1", "hks"):
            fc = baseline_forecasts(sym, expanding_mask, query_mask_base, h=horizon, kind=kind, close_lookup=close_lookup)
            score, daily_net = score_forecasts(fc, costs, active, all_dates, h=horizon, trial=f"{kind}_h{horizon}")
            base_scores.append(score)
            daily_frames.append(daily_net.rename(f"{kind}_h{horizon}"))

    buy_hold_daily = equal_initial_weight_buy_hold_daily(daily, active, backtest_start, backtest_end)
    buy_hold = buy_hold_score(buy_hold_daily)
    daily_frames.append(buy_hold_daily.reindex(all_dates, fill_value=0.0).rename("equal_weight_buy_hold"))
    score_df = pd.DataFrame(scores + base_scores + [buy_hold]).sort_values(
        ["net_sharpe", "net_total_return"], ascending=[False, False]
    )
    daily_df = pd.concat(daily_frames, axis=1).reset_index(names="session_date")

    out_dir.mkdir(parents=True, exist_ok=True)
    sym.to_parquet(out_dir / "symbolized.parquet", index=False)
    score_df.to_csv(out_dir / "scores.csv", index=False)
    daily_df.to_csv(out_dir / "daily_returns.csv", index=False)
    if best_forecasts is not None:
        best_forecasts.to_parquet(out_dir / "best_forecasts.parquet", index=False)
    if best_params is not None:
        frame = prepare_sequence_frame(sym, best_params.memory, edges_by_bins[best_params.loss_bins])
        transition_outcome_summary(frame, best_params.horizon).head(500).to_csv(out_dir / "transition_summary.csv", index=False)

    summary = {
        "experiment": exp["name"],
        "snapshot_run_id": universe["run_id"],
        "date_range": {"start": str(exp["start"]), "backtest_start": str(backtest_start), "end": str(backtest_end)},
        "timeframe": exp["timeframe"],
        "n_config_symbols": len(tradables),
        "n_active_tradables": len(active),
        "active_tradables": active,
        "symbolized_rows": int(len(sym)),
        "n_trials": int(len(scores)),
        "best_trial": best_score,
        "best_params": best_params.__dict__ if best_params is not None else None,
        "buy_hold_score": buy_hold,
        "baseline_scores": base_scores,
        "top_scores": score_df.head(10).to_dict(orient="records"),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True, default=_json_default), encoding="utf-8")

    best_rows = score_df.head(12).to_dict(orient="records")
    lines = [
        "# Shape-Transition Backtest",
        "",
        f"Experiment: `{exp['name']}`",
        f"Backtest: {backtest_start} to {backtest_end}",
        f"Timeframe: {exp['timeframe']}",
        f"Active tradables: {len(active)} / configured {len(tradables)}",
        "",
        "## Top Scores",
        "",
    ]
    lines.extend(md_table(best_rows, ["trial", "h", "net_sharpe", "net_total_return", "gross_total_return", "trades", "abstain_rate", "ic", "hit"]))
    lines.extend(
        [
            "",
            "## Benchmark",
            "",
            f"Equal-initial-weight buy-and-hold net return: {buy_hold['net_total_return']:.4f}",
            f"Equal-initial-weight buy-and-hold Sharpe: {buy_hold['net_sharpe']:.4f}",
            "",
            "This is an exploratory branch result, not investment advice.",
        ]
    )
    (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run shape-transition backtest on Vertex")
    parser.add_argument("--snapshot-gcs-uri", required=True)
    parser.add_argument("--out-gcs-prefix", required=True)
    parser.add_argument("--max-tradables", type=int, default=0)
    parser.add_argument("--fit-workers", type=int, default=1)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        snap = tmp / "snapshot"
        out = tmp / "out"
        snap.mkdir(parents=True)
        for name in ("session_frame.parquet", "daily_ohlc.parquet", "universe.json", "config_resolved.yaml"):
            download_blob(gcs_join(args.snapshot_gcs_uri, name), snap / name)
        summary = run_backtest(snap, out, max_tradables=args.max_tradables, fit_workers=args.fit_workers)
        for path in sorted(out.iterdir()):
            if path.is_file():
                upload_file(path, gcs_join(args.out_gcs_prefix, path.name))
        print(json.dumps(summary, indent=2, sort_keys=True, default=_json_default), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
