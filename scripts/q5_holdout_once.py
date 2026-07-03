"""Q5 one-shot holdout evaluation for the registered AnalogDex study."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from analogdex.evals import block_bootstrap_ci, deflated_sharpe, diebold_mariano, information_coefficient
from analogdex.study_eval import (
    HOLDOUT_END,
    HOLDOUT_START,
    IN_SAMPLE_END,
    IN_SAMPLE_START,
    baseline_forecasts,
    build_close_lookup,
    build_cost_table,
    daily_ohlc_for_costs,
    date_mask,
    load_fit_artifacts,
    load_knn_artifacts,
    raw_knn_forecasts,
    score_forecasts,
    skew_kurtosis,
    snapshot_path,
    state_forecasts,
    states_for_k,
    total_return,
    tradable_tickers,
)


def md_table(rows: list[dict], columns: list[str]) -> list[str]:
    out = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for row in rows:
        vals = []
        for col in columns:
            v = row.get(col, "")
            vals.append(f"{v:.4f}" if isinstance(v, float) else str(v))
        out.append("| " + " | ".join(vals) + " |")
    return out


def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    raise TypeError(type(value).__name__)


def dm_result(winner_fc: pd.DataFrame, baseline_fc: pd.DataFrame, h: int) -> dict:
    w = winner_fc[["ticker", "session_date", "anchor", "signal", "realized", "abstain"]].rename(
        columns={"signal": "winner_signal", "abstain": "winner_abstain"}
    )
    b = baseline_fc[["ticker", "session_date", "anchor", "signal"]].rename(columns={"signal": "baseline_signal"})
    m = w.merge(b, on=["ticker", "session_date", "anchor"], how="inner")
    mask = (
        np.isfinite(m["winner_signal"].to_numpy(float))
        & np.isfinite(m["baseline_signal"].to_numpy(float))
        & np.isfinite(m["realized"].to_numpy(float))
        & ~m["winner_abstain"].to_numpy(bool)
    )
    if mask.sum() < 5:
        return {"dm": 0.0, "p": 1.0, "n": int(mask.sum())}
    realized = m.loc[mask, "realized"].to_numpy(float)
    loss_w = np.square(realized - m.loc[mask, "winner_signal"].to_numpy(float))
    loss_b = np.square(realized - m.loc[mask, "baseline_signal"].to_numpy(float))
    dm, p = diebold_mariano(loss_w, loss_b, h=h)
    return {"dm": float(dm), "p": float(p), "n": int(mask.sum())}


def spy_buy_hold(daily: pd.DataFrame) -> float:
    d = daily_ohlc_for_costs(daily)
    spy = d[(d["ticker"] == "SPY") & (d["date"] >= HOLDOUT_START) & (d["date"] <= HOLDOUT_END)].sort_values("date")
    if len(spy) < 2:
        return 0.0
    return float(spy["close"].iloc[-1] / spy["close"].iloc[0] - 1.0)


def ticker_robustness(fc: pd.DataFrame, tradables: list[str]) -> list[dict]:
    rows = []
    for ticker, g in fc[fc["ticker"].isin(tradables)].groupby("ticker", sort=True):
        mask = np.isfinite(g["signal"].to_numpy(float)) & np.isfinite(g["realized"].to_numpy(float)) & ~g["abstain"].to_numpy(bool)
        rows.append({
            "ticker": ticker,
            "signals": int(mask.sum()),
            "ic": information_coefficient(g.loc[mask, "signal"].to_numpy(float), g.loc[mask, "realized"].to_numpy(float)),
            "long_short_bias": float(np.mean(g.loc[mask, "side"].to_numpy(float))) if mask.sum() else 0.0,
        })
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Q5 one-shot holdout")
    parser.add_argument("--snapshot-manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--shard-dir", default="data/shards/q3_20260703T132735Z")
    parser.add_argument("--q4-summary", default="docs/Q4_CV_SUMMARY.json")
    parser.add_argument("--report", default="docs/RESULTS.md")
    parser.add_argument("--summary-json", default="docs/RESULTS_SUMMARY.json")
    args = parser.parse_args(argv)

    q4 = json.loads(Path(args.q4_summary).read_text(encoding="utf-8"))
    winner = q4["winner"]
    k = int(winner["k"])
    h = int(winner["h"])
    sr_var = float(q4["sr_var_across_trials"])

    manifest = Path(args.snapshot_manifest)
    with manifest.open(encoding="utf-8") as f:
        snapshot = json.load(f)
    symbols = list(snapshot["symbols"])
    tradables = tradable_tickers(symbols)
    shard_dir = Path(args.shard_dir)
    sym = load_fit_artifacts(shard_dir)
    knn = load_knn_artifacts(shard_dir)
    daily = pd.read_parquet(snapshot_path(manifest, "daily_ohlc.parquet"))
    session_frame = pd.read_parquet(snapshot_path(manifest, "session_frame.parquet"))
    costs = build_cost_table(daily)
    close_lookup = build_close_lookup(session_frame)

    train_mask = date_mask(sym, IN_SAMPLE_START, IN_SAMPLE_END).to_numpy()
    holdout_mask = date_mask(sym, HOLDOUT_START, HOLDOUT_END).to_numpy() & sym["ticker"].isin(tradables).to_numpy()
    train_knn = date_mask(knn, IN_SAMPLE_START, HOLDOUT_END).to_numpy()
    holdout_knn = date_mask(knn, HOLDOUT_START, HOLDOUT_END).to_numpy() & knn["ticker"].isin(tradables).to_numpy()
    all_dates = sorted(sym.loc[holdout_mask, "session_date"].unique())

    states = states_for_k(sym, k=k, train_mask=train_mask, placebo=False)
    placebo_states = states_for_k(sym, k=k, train_mask=train_mask, placebo=True, seed=1701)
    expanding_mask = date_mask(sym, IN_SAMPLE_START, HOLDOUT_END).to_numpy()
    winner_fc = state_forecasts(states, expanding_mask, holdout_mask, h=h, trial=winner["trial"])
    placebo_fc = state_forecasts(placebo_states, expanding_mask, holdout_mask, h=h, trial=f"placebo_k{k}_h{h}")
    winner_score, winner_daily = score_forecasts(winner_fc, costs, tradables, all_dates, h=h, trial=winner["trial"])
    placebo_score, _ = score_forecasts(placebo_fc, costs, tradables, all_dates, h=h, trial=f"placebo_k{k}_h{h}")

    baseline_scores = {}
    baseline_frames = {}
    for kind in ("momentum", "ar1", "hks"):
        fc = baseline_forecasts(sym, expanding_mask, holdout_mask, h=h, kind=kind, close_lookup=close_lookup)
        score, _ = score_forecasts(fc, costs, tradables, all_dates, h=h, trial=f"{kind}_h{h}")
        baseline_scores[kind] = score
        baseline_frames[kind] = fc
    raw_fc = raw_knn_forecasts(knn, train_knn, holdout_knn, h=12, k=50, trial="raw_knn_h12")
    raw_score, _ = score_forecasts(raw_fc, costs, tradables, all_dates, h=12, trial="raw_knn_h12")

    sig = winner_fc[
        winner_fc["ticker"].isin(tradables)
        & np.isfinite(winner_fc["signal"].to_numpy(float))
        & np.isfinite(winner_fc["realized"].to_numpy(float))
        & ~winner_fc["abstain"].to_numpy(bool)
    ]
    ic = information_coefficient(sig["signal"].to_numpy(float), sig["realized"].to_numpy(float))
    values = np.column_stack([sig["signal"].to_numpy(float), sig["realized"].to_numpy(float)])
    ic_ci = block_bootstrap_ci(
        values,
        sig["day_ord"].to_numpy(int),
        stat=lambda v: information_coefficient(v[:, 0], v[:, 1]),
        block_days=10,
        reps=2000,
        seed=11,
    )
    dm_momentum = dm_result(winner_fc, baseline_frames["momentum"], h=h)
    dm_ar1 = dm_result(winner_fc, baseline_frames["ar1"], h=h)
    skew, kurt = skew_kurtosis(winner_daily.to_numpy(float))
    dsr = deflated_sharpe(
        winner_score["net_sharpe"],
        len(winner_daily),
        skew,
        kurt,
        n_trials=13,
        sr_var_across_trials=sr_var,
    )
    spy_total = spy_buy_hold(daily)
    criteria = {
        "ic_ci_excludes_zero": bool(ic > 0 and ic_ci[0] > 0),
        "dm_beats_momentum": bool(dm_momentum["dm"] < 0 and dm_momentum["p"] < 0.05),
        "dm_beats_ar1": bool(dm_ar1["dm"] < 0 and dm_ar1["p"] < 0.05),
        "dsr_ge_0_95": bool(dsr >= 0.95),
        "net_return_ge_spy": bool(winner_score["net_total_return"] >= spy_total),
    }
    verdict = "PROTOCOL-PASS" if all(criteria.values()) else "PARKED-CONFIRMED"

    table_rows = [
        {"model": "winner", **winner_score},
        {"model": "placebo", **placebo_score},
        {"model": "raw_knn_h12", **raw_score},
    ]
    for kind in ("momentum", "ar1", "hks"):
        table_rows.append({"model": kind, **baseline_scores[kind]})
    robust = ticker_robustness(winner_fc, tradables)
    summary = {
        "phase": "Q5",
        "verdict": verdict,
        "winner": winner,
        "holdout": {"start": str(HOLDOUT_START), "end": str(HOLDOUT_END)},
        "winner_score": winner_score,
        "placebo_score": placebo_score,
        "raw_knn_score": raw_score,
        "baseline_scores": baseline_scores,
        "ic": float(ic),
        "ic_ci": [float(ic_ci[0]), float(ic_ci[1])],
        "dm_momentum": dm_momentum,
        "dm_ar1": dm_ar1,
        "dsr": float(dsr),
        "spy_buy_hold_total_return": spy_total,
        "criteria": criteria,
        "ticker_robustness": robust,
        "sr_var_across_trials": sr_var,
    }
    Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary_json).write_text(json.dumps(summary, indent=2, sort_keys=True, default=_json_default), encoding="utf-8")

    criteria_rows = [
        {"criterion": "IC > 0, 95% CI excludes 0", "value": f"{ic:.4f} [{ic_ci[0]:.4f}, {ic_ci[1]:.4f}]", "pass": criteria["ic_ci_excludes_zero"]},
        {"criterion": "DM beats momentum", "value": f"dm={dm_momentum['dm']:.4f}, p={dm_momentum['p']:.4f}, n={dm_momentum['n']}", "pass": criteria["dm_beats_momentum"]},
        {"criterion": "DM beats AR(1)", "value": f"dm={dm_ar1['dm']:.4f}, p={dm_ar1['p']:.4f}, n={dm_ar1['n']}", "pass": criteria["dm_beats_ar1"]},
        {"criterion": "DSR >= 0.95", "value": f"{dsr:.4f}", "pass": criteria["dsr_ge_0_95"]},
        {"criterion": "Net total return >= SPY B&H", "value": f"{winner_score['net_total_return']:.4f} vs {spy_total:.4f}", "pass": criteria["net_return_ge_spy"]},
    ]
    lines = [
        "# AnalogDex Results",
        "",
        f"Verdict: **{verdict}**",
        "",
        f"- Winner from Q4: trial {winner['trial_id']} `{winner['trial']}` (k={k}, h={h})",
        f"- Holdout: {HOLDOUT_START} to {HOLDOUT_END}",
        f"- Q3 artifacts: {shard_dir.name}",
        f"- DSR uses n_trials=13 and CV Sharpe variance {sr_var:.6f}",
        "",
        "## Pass Criteria",
        "",
    ]
    lines.extend(md_table(criteria_rows, ["criterion", "value", "pass"]))
    lines.extend(["", "## Cost Attribution And Controls", ""])
    lines.extend(md_table(table_rows, ["model", "gross_sharpe", "net_sharpe", "gross_total_return", "net_total_return", "trades", "abstain_rate", "ic"]))
    lines.extend(["", "## Per-Ticker Robustness", ""])
    lines.extend(md_table(robust, ["ticker", "signals", "ic", "long_short_bias"]))
    lines.extend(["", "Nothing here is investment advice."])
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"VERDICT {verdict}")
    print(f"winner {winner['trial']} IC={ic:.4f} DSR={dsr:.4f} net_total={winner_score['net_total_return']:.4f} SPY={spy_total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
