"""Q3 gate reconciliation for fit and kNN shard artifacts."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
from analogdex.q3 import available_fit_shards, expected_anchor_counts


def download_prefix(gcs_prefix: str, local_dir: Path, pattern_prefix: str) -> list[Path]:
    wildcard = gcs_prefix.rstrip("/") + f"/{pattern_prefix}*.parquet"
    ls_cmd = subprocess.list2cmdline(["gcloud", "storage", "ls", wildcard])
    got = subprocess.check_output(ls_cmd, shell=True, text=True).splitlines()
    local_dir.mkdir(parents=True, exist_ok=True)
    expected = [local_dir / Path(uri).name for uri in got]
    if not all(path.exists() for path in expected):
        cp_cmd = subprocess.list2cmdline(["gcloud", "storage", "cp", wildcard, str(local_dir)])
        subprocess.run(cp_cmd, shell=True, check=True)
    return sorted(expected)


def session_path_from_manifest(manifest_path: Path) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = next(f for f in manifest["files"] if f["relative_path"].endswith("session_frame.parquet"))
    return Path(entry["path"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reconcile Q3 shard artifacts")
    parser.add_argument("--snapshot-manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--shard-gcs-prefix", required=True)
    parser.add_argument("--local-dir", default="data/shards/q3_20260703T101954Z")
    parser.add_argument("--report", default="docs/Q3_REPORT.md")
    args = parser.parse_args(argv)

    session_frame = pd.read_parquet(session_path_from_manifest(Path(args.snapshot_manifest)))
    expected_shards = available_fit_shards(session_frame)
    expected = expected_anchor_counts(session_frame)
    expected_by_shard = expected.groupby(["ticker", "quarter"])["n_anchors"].sum()
    expected_by_ticker = expected.groupby("ticker")["n_anchors"].sum()

    local_dir = Path(args.local_dir)
    fit_files = download_prefix(args.shard_gcs_prefix, local_dir, "fit_")
    knn_files = download_prefix(args.shard_gcs_prefix, local_dir, "knn_")

    actual_fit_rows = {}
    for path in fit_files:
        stem = path.stem
        _, ticker, quarter = stem.split("_", 2)
        actual_fit_rows[(ticker, quarter)] = len(pd.read_parquet(path))
    actual_knn_rows = {}
    for path in knn_files:
        ticker = path.stem.replace("knn_", "", 1)
        actual_knn_rows[ticker] = len(pd.read_parquet(path))

    fit_missing = sorted(set(expected_shards) - set(actual_fit_rows))
    fit_bad = [
        (ticker, quarter, int(expected_by_shard[(ticker, quarter)]), int(actual_fit_rows.get((ticker, quarter), -1)))
        for ticker, quarter in expected_shards
        if int(expected_by_shard[(ticker, quarter)]) != int(actual_fit_rows.get((ticker, quarter), -1))
    ]
    knn_missing = sorted(set(expected_by_ticker.index) - set(actual_knn_rows))
    knn_bad = [
        (ticker, int(expected_by_ticker[ticker]), int(actual_knn_rows.get(ticker, -1)))
        for ticker in expected_by_ticker.index
        if int(expected_by_ticker[ticker]) != int(actual_knn_rows.get(ticker, -1))
    ]
    passed = not fit_missing and not fit_bad and not knn_missing and not knn_bad

    lines = [
        "# Q3 Reconciliation Report",
        "",
        f"Overall: **{'PASS' if passed else 'FAIL'}**",
        "",
        f"- Expected fit shards: {len(expected_shards)}",
        f"- Actual fit shards: {len(fit_files)}",
        f"- Expected kNN ticker shards: {len(expected_by_ticker)}",
        f"- Actual kNN ticker shards: {len(knn_files)}",
        f"- Expected total anchor rows: {int(expected['n_anchors'].sum())}",
        f"- Actual fit rows: {sum(actual_fit_rows.values())}",
        f"- Actual kNN rows: {sum(actual_knn_rows.values())}",
        f"- Fit missing: {len(fit_missing)}",
        f"- Fit row mismatches: {len(fit_bad)}",
        f"- kNN missing: {len(knn_missing)}",
        f"- kNN row mismatches: {len(knn_bad)}",
        "",
    ]
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
