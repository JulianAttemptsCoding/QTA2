"""Q4 CPCV in-sample evaluation for the registered AnalogDex study."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from analogdex.cv import make_splits
from analogdex.study_eval import (
    HORIZONS,
    IN_SAMPLE_END,
    IN_SAMPLE_START,
    baseline_forecasts,
    build_close_lookup,
    build_cost_table,
    date_mask,
    load_fit_artifacts,
    load_knn_artifacts,
    raw_knn_forecasts,
    score_forecasts,
    snapshot_path,
    state_forecasts,
    states_for_k,
    tradable_tickers,
    trial_count,
)


DICT_TRIALS = {(1, 6): 1, (1, 12): 2, (1, 24): 3,
               (2, 6): 4, (2, 12): 5, (2, 24): 6,
               (3, 6): 7, (3, 12): 8, (3, 24): 9}
BASELINE_IDS = {"momentum": 11, "ar1": 12, "hks": 13}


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Q4 CPCV evaluation")
    parser.add_argument("--snapshot-manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--shard-dir", default="data/shards/q3_20260703T132735Z")
    parser.add_argument("--report", default="docs/Q4_CV_REPORT.md")
    parser.add_argument("--summary-json", default="docs/Q4_CV_SUMMARY.json")
    parser.add_argument("--trials", default="docs/TRIALS.md")
    args = parser.parse_args(argv)

    n_trials = trial_count(Path(args.trials))
    if n_trials != 13:
        raise RuntimeError(f"registered trial count is {n_trials}, expected 13")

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

    in_mask = date_mask(sym, IN_SAMPLE_START, IN_SAMPLE_END).to_numpy()
    in_days = np.array(sorted(sym.loc[in_mask, "day_ord"].unique()), dtype=int)
    splits = make_splits(in_days)
    day_dates = sym[["day_ord", "session_date"]].drop_duplicates().set_index("day_ord")["session_date"].to_dict()
    scores: list[dict] = []

    print(f"Q4: {len(splits)} CPCV splits; {len(sym)} fit rows; {len(knn)} kNN rows")
    for split in splits:
        print(f"split {split.split_id}: test groups {split.test_groups}", flush=True)
        train_mask = np.isin(sym["day_ord"].to_numpy(int), split.train_day_ords)
        test_mask = np.isin(sym["day_ord"].to_numpy(int), split.test_day_ords) & sym["ticker"].isin(tradables).to_numpy()
        train_knn = np.isin(knn["day_ord"].to_numpy(int), split.train_day_ords)
        test_knn = np.isin(knn["day_ord"].to_numpy(int), split.test_day_ords) & knn["ticker"].isin(tradables).to_numpy()
        all_dates = [day_dates[int(d)] for d in sorted(split.test_day_ords)]

        for k in (1, 2, 3):
            states = states_for_k(sym, k=k, train_mask=train_mask, placebo=False)
            placebo_states = states_for_k(sym, k=k, train_mask=train_mask, placebo=True, seed=700 + split.split_id)
            for h in HORIZONS:
                trial_id = DICT_TRIALS[(k, h)]
                trial = f"dictionary_k{k}_h{h}"
                fc = state_forecasts(states, train_mask, test_mask, h=h, trial=trial)
                score, _ = score_forecasts(fc, costs, tradables, all_dates, h=h, trial=trial)
                score.update({"split_id": split.split_id, "test_groups": list(split.test_groups),
                              "trial_id": trial_id, "trial_type": "dictionary", "k": k})
                scores.append(score)

                ptrial = f"placebo_k{k}_h{h}"
                pfc = state_forecasts(placebo_states, train_mask, test_mask, h=h, trial=ptrial)
                pscore, _ = score_forecasts(pfc, costs, tradables, all_dates, h=h, trial=ptrial)
                pscore.update({"split_id": split.split_id, "test_groups": list(split.test_groups),
                               "trial_id": 0, "trial_type": "placebo", "k": k})
                scores.append(pscore)

        rfc = raw_knn_forecasts(knn, train_knn, test_knn, h=12, k=50, trial="raw_knn_h12")
        rscore, _ = score_forecasts(rfc, costs, tradables, all_dates, h=12, trial="raw_knn_h12")
        rscore.update({"split_id": split.split_id, "test_groups": list(split.test_groups),
                       "trial_id": 10, "trial_type": "raw_knn", "k": None})
        scores.append(rscore)

        for h in HORIZONS:
            for kind in ("momentum", "ar1", "hks"):
                bfc = baseline_forecasts(sym, train_mask, test_mask, h=h, kind=kind, close_lookup=close_lookup)
                bscore, _ = score_forecasts(bfc, costs, tradables, all_dates, h=h, trial=f"{kind}_h{h}")
                bscore.update({"split_id": split.split_id, "test_groups": list(split.test_groups),
                               "trial_id": BASELINE_IDS[kind], "trial_type": kind, "k": None})
                scores.append(bscore)

    scores_df = pd.DataFrame(scores)
    dict_rows = scores_df[scores_df["trial_type"] == "dictionary"]
    med = dict_rows.groupby(["trial_id", "trial", "k", "h"], as_index=False)["net_sharpe"].median()
    winner_row = med.sort_values(["net_sharpe", "trial_id"], ascending=[False, True]).iloc[0]
    winner = {
        "trial_id": int(winner_row["trial_id"]),
        "trial": str(winner_row["trial"]),
        "k": int(winner_row["k"]),
        "h": int(winner_row["h"]),
        "cv_median_net_sharpe": float(winner_row["net_sharpe"]),
    }

    trial_medians = []
    for (k, h), trial_id in DICT_TRIALS.items():
        row = scores_df[(scores_df.trial_id == trial_id) & (scores_df.trial_type == "dictionary")]
        trial_medians.append({"trial_id": trial_id, "trial": f"dictionary_k{k}_h{h}", "k": k, "h": h,
                              "median_net_sharpe": float(row["net_sharpe"].median()),
                              "median_abstain_rate": float(row["abstain_rate"].median()),
                              "median_trades": float(row["trades"].median())})
    raw = scores_df[scores_df.trial_type == "raw_knn"]
    trial_medians.append({"trial_id": 10, "trial": "raw_knn_h12", "k": None, "h": 12,
                          "median_net_sharpe": float(raw["net_sharpe"].median()),
                          "median_abstain_rate": float(raw["abstain_rate"].median()),
                          "median_trades": float(raw["trades"].median())})
    for kind, trial_id in BASELINE_IDS.items():
        row = scores_df[(scores_df.trial_type == kind) & (scores_df.h == winner["h"])]
        trial_medians.append({"trial_id": trial_id, "trial": f"{kind}_h{winner['h']}", "k": None, "h": winner["h"],
                              "median_net_sharpe": float(row["net_sharpe"].median()),
                              "median_abstain_rate": float(row["abstain_rate"].median()),
                              "median_trades": float(row["trades"].median())})
    sr_values = np.array([r["median_net_sharpe"] for r in sorted(trial_medians, key=lambda x: x["trial_id"])], dtype=float)
    sr_var = float(np.var(sr_values, ddof=1))

    placebo = scores_df[scores_df["trial_type"] == "placebo"]
    placebo_summary = {
        "median_net_sharpe": float(placebo["net_sharpe"].median()),
        "max_median_by_config": float(placebo.groupby(["trial", "h"])["net_sharpe"].median().max()),
    }

    summary = {
        "phase": "Q4",
        "snapshot_run_id": snapshot["run_id"],
        "q3_run_id": shard_dir.name,
        "registered_trial_count": n_trials,
        "winner": winner,
        "sr_var_across_trials": sr_var,
        "trial_medians": sorted(trial_medians, key=lambda x: x["trial_id"]),
        "placebo": placebo_summary,
        "split_scores": scores,
    }
    Path(args.summary_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.summary_json).write_text(json.dumps(summary, indent=2, sort_keys=True, default=_json_default), encoding="utf-8")

    lines = [
        "# Q4 CPCV Report",
        "",
        "Overall: **DONE**",
        "",
        f"- Registered trial rows confirmed before stats: {n_trials}",
        f"- Snapshot run id: {snapshot['run_id']}",
        f"- Q3 artifact run id: {shard_dir.name}",
        f"- CPCV splits: {len(splits)}",
        f"- Tradable tickers: {len(tradables)}; context-only tickers excluded from P&L: SPY, QQQ",
        f"- Winner (Protocol selectable dictionary config): trial {winner['trial_id']} `{winner['trial']}`, median net Sharpe {winner['cv_median_net_sharpe']:.4f}",
        f"- DSR trial Sharpe variance for Q5: {sr_var:.6f}",
        f"- Placebo median net Sharpe: {placebo_summary['median_net_sharpe']:.4f}; max config median {placebo_summary['max_median_by_config']:.4f}",
        "",
        "## Registered Trial Medians",
        "",
    ]
    lines.extend(md_table(sorted(trial_medians, key=lambda x: x["trial_id"]),
                          ["trial_id", "trial", "k", "h", "median_net_sharpe", "median_abstain_rate", "median_trades"]))
    lines.extend(["", "## Dictionary Split Net Sharpe", ""])
    dict_split = scores_df[scores_df.trial_type == "dictionary"][
        ["split_id", "trial_id", "trial", "net_sharpe", "abstain_rate", "trades"]
    ].sort_values(["trial_id", "split_id"]).to_dict("records")
    lines.extend(md_table(dict_split, ["split_id", "trial_id", "trial", "net_sharpe", "abstain_rate", "trades"]))
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
