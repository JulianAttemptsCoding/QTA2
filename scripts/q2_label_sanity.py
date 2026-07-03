"""B-201 real-label sanity on one in-sample month."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from analogdex.label_sanity import entropy_by_ticker_slot, summarize_labels
from analogdex.symbols import symbolize_panel


def _session_path_from_manifest(manifest_path: Path) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = next(f for f in manifest["files"] if f["relative_path"].endswith("session_frame.parquet"))
    return Path(entry["path"])


def write_report(path: Path, month: str, summary: dict, counts: pd.Series, ent: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    status = "KILL" if summary["kill_none"] else ("WARN" if summary["warn_single_label"] else "PASS")
    lines = [
        "# Q2 Real-Label Sanity Report",
        "",
        f"Month: `{month}`",
        "",
        f"Overall: **{status}**",
        "",
        f"- Rows: {summary['n_rows']}",
        f"- None rate: {summary['none_rate']:.2%}",
        f"- Top label: {summary['top_label']} ({summary['top_label_frac']:.2%})",
        "",
        "## Symbol Distribution",
        "",
        "| Symbol | Count | Fraction |",
        "|---|---:|---:|",
    ]
    total = int(counts.sum()) if len(counts) else 0
    for symbol, count in counts.items():
        frac = count / total if total else 0.0
        lines.append(f"| {symbol} | {int(count)} | {frac:.2%} |")
    lines.extend([
        "",
        "## Ticker-Slot Entropy",
        "",
        "| Ticker | Anchor | n | Entropy bits | Top label | Top fraction |",
        "|---|---:|---:|---:|---|---:|",
    ])
    for _, row in ent.sort_values(["ticker", "anchor"]).iterrows():
        lines.append(
            f"| {row['ticker']} | {int(row['anchor'])} | {int(row['n'])} | "
            f"{row['entropy_bits']:.3f} | {row['top_label']} | {row['top_frac']:.2%} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run B-201 label sanity")
    parser.add_argument("--manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--month", default="2023-07")
    parser.add_argument("--report", default="docs/Q2_LABEL_SANITY.md")
    parser.add_argument("--artifact", default="data/snapshots/q2_label_sanity.parquet")
    args = parser.parse_args(argv)

    session_path = _session_path_from_manifest(Path(args.manifest))
    sf = pd.read_parquet(session_path)
    session_month = pd.to_datetime(sf["session_date"]).dt.strftime("%Y-%m")
    month_frame = sf.loc[session_month == args.month].copy()
    if month_frame.empty:
        raise RuntimeError(f"no session rows found for month {args.month}")
    sym = symbolize_panel(month_frame)
    if sym.empty:
        raise RuntimeError(f"symbolization produced no rows for month {args.month}")
    Path(args.artifact).parent.mkdir(parents=True, exist_ok=True)
    sym.to_parquet(args.artifact, index=False)

    summary = summarize_labels(sym)
    counts = sym["symbol"].value_counts()
    ent = entropy_by_ticker_slot(sym)
    write_report(Path(args.report), args.month, summary, counts, ent)
    print(f"Q2 label rows: {summary['n_rows']}")
    print(f"none_rate: {summary['none_rate']:.4f}")
    print(f"top_label: {summary['top_label']} {summary['top_label_frac']:.4f}")
    if summary["kill_none"]:
        print("GATE Q2 LABEL SANITY: KILL")
        return 2
    if summary["warn_single_label"]:
        print("GATE Q2 LABEL SANITY: WARN")
        return 0
    print("GATE Q2 LABEL SANITY: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
