"""B-103 leakage checks over the frozen Q1 session snapshot."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from analogdex.data.leakage import leakage_check_passed, sample_forward_geometry_checks


def write_report(path: Path, checks: list[dict]) -> None:
    passed = leakage_check_passed(checks)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Q1 Leakage Report",
        "",
        f"Overall: **{'PASS' if passed else 'FAIL'}**",
        "",
        "Finite forward returns must correspond exactly to horizons that fit inside the same RTH session.",
        "",
        "| Ticker | Session | Anchor | h | Finite fwd | Inside session | Status |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for c in checks:
        lines.append(
            "| {ticker} | {session_date} | {anchor} | {h} | {finite} | {inside_session} | {status} |".format(
                status="PASS" if c["passed"] else "FAIL",
                **c,
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run B-103 leakage checks")
    parser.add_argument("--manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--seed", type=int, default=103)
    parser.add_argument("--report", default="docs/Q1_LEAKAGE_REPORT.md")
    args = parser.parse_args(argv)

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    session_entry = next(
        f for f in manifest["files"] if f["relative_path"].endswith("session_frame.parquet")
    )
    session_frame = pd.read_parquet(session_entry["path"])
    checks = sample_forward_geometry_checks(session_frame, n=args.n, seed=args.seed)
    write_report(Path(args.report), checks)
    passed = leakage_check_passed(checks)
    print(f"Q1 leakage sampled checks: {len(checks)}")
    print(f"GATE Q1 LEAKAGE: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
