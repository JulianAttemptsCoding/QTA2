"""Q1 snapshot orchestration.

B-101 freezes the registered universe using Alpaca /v2/assets and presample
daily dollar volume. It deliberately does not pull full-sample 5-minute bars;
that happens only after the universe.json freeze commit.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import requests

from analogdex.data.alpaca_bars import _headers, iter_bars
from analogdex.data.q0_gate import load_env_file
from analogdex.data.snapshot import (
    chunked,
    build_snapshot_manifest,
    is_common_stock_candidate,
    rank_by_median_dollar_volume,
    select_universe,
    sha256_file,
    write_json,
)
from analogdex.data.universe import CONTEXT, N_STOCKS, PRESAMPLE
from analogdex.data.sessions import to_session_frame

ASSET_ENDPOINT = "https://paper-api.alpaca.markets/v2/assets"
FULL_START = "2023-01-03"
FULL_END = "2026-06-30"
DEFAULT_BUCKET = "gs://project-c779f701-1a49-4a58-b54-analogdex"


def _load_local_env() -> None:
    for key, value in load_env_file(Path(".env")).items():
        os.environ.setdefault(key, value)


def fetch_assets() -> list[dict]:
    resp = requests.get(
        ASSET_ENDPOINT,
        params={"status": "active", "asset_class": "us_equity"},
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_presample_daily(symbols: list[str], feed: str, batch_size: int) -> pd.DataFrame:
    rows = []
    start = f"{PRESAMPLE[0]}T00:00:00Z"
    end = f"{PRESAMPLE[1]}T23:59:00Z"
    total_batches = (len(symbols) + batch_size - 1) // batch_size
    for i, batch in enumerate(chunked(symbols, batch_size), start=1):
        print(f"daily presample batch {i}/{total_batches}: {len(batch)} symbols", flush=True)
        rows.extend(iter_bars(batch, start=start, end=end, timeframe="1Day", feed=feed))
    return pd.DataFrame(rows)


def freeze_universe(args: argparse.Namespace) -> int:
    _load_local_env()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    assets = fetch_assets()
    candidates = [a for a in assets if is_common_stock_candidate(a)]
    symbols = sorted({a["symbol"] for a in candidates})
    if len(symbols) < N_STOCKS:
        raise RuntimeError(f"too few common-stock candidates after filtering: {len(symbols)}")

    daily = fetch_presample_daily(symbols, feed=args.feed, batch_size=args.batch_size)
    ranked = rank_by_median_dollar_volume(daily)
    selected = select_universe(ranked, n_stocks=N_STOCKS)
    if len(selected) != N_STOCKS + len(CONTEXT):
        raise RuntimeError(f"universe size mismatch: {len(selected)}")

    ranked_path = out_dir / "universe_presample_rank.csv"
    ranked.to_csv(ranked_path, index=False)

    ranked_top = ranked.head(50).to_dict(orient="records")
    payload = {
        "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "task": "B-101",
        "feed": args.feed,
        "asset_endpoint": ASSET_ENDPOINT,
        "presample": {"start": PRESAMPLE[0], "end": PRESAMPLE[1]},
        "candidate_count": len(candidates),
        "ranked_symbol_count": int(len(ranked)),
        "n_stocks": N_STOCKS,
        "context_only": list(CONTEXT),
        "symbols": selected,
        "traded_symbols": selected[:N_STOCKS],
        "top_50_by_median_dollar_volume": ranked_top,
        "artifacts": {
            "rank_csv": str(ranked_path),
            "rank_csv_sha256": sha256_file(ranked_path),
        },
    }
    universe_path = out_dir / "universe.json"
    write_json(universe_path, payload)
    universe_sha = sha256_file(universe_path)

    print(f"Wrote {universe_path}")
    print(f"Universe SHA-256: {universe_sha}")
    print(f"Universe symbols: {', '.join(selected)}")
    print(f"Candidate count: {len(candidates)}; ranked symbols: {len(ranked)}")
    return 0


def _run_id(prefix: str) -> str:
    return f"{prefix}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"


def _load_universe(path: Path) -> list[str]:
    import json

    payload = json.loads(path.read_text(encoding="utf-8"))
    symbols = payload.get("symbols") or []
    if not symbols:
        raise RuntimeError(f"no symbols found in {path}")
    return list(symbols)


def fetch_bars(symbols: list[str], start: str, end: str, timeframe: str, feed: str,
               batch_size: int) -> pd.DataFrame:
    rows = []
    total_batches = (len(symbols) + batch_size - 1) // batch_size
    for i, batch in enumerate(chunked(symbols, batch_size), start=1):
        print(f"{timeframe} batch {i}/{total_batches}: {len(batch)} symbols", flush=True)
        rows.extend(iter_bars(batch, start=start, end=end, timeframe=timeframe, feed=feed))
    return pd.DataFrame(rows)


def upload_snapshot_dir(run_dir: Path, universe_path: Path, manifest_path: Path, dest: str) -> None:
    def run_gcloud(parts: list[str]) -> None:
        cmd = subprocess.list2cmdline(parts)
        subprocess.run(cmd, check=True, shell=True)

    run_dest = dest.rstrip("/") + f"/{run_dir.name}/"
    for path in sorted(p for p in run_dir.iterdir() if p.is_file()):
        run_gcloud(["gcloud", "storage", "cp", str(path), run_dest])
    run_gcloud(["gcloud", "storage", "cp", str(universe_path), run_dest])
    run_gcloud(["gcloud", "storage", "cp", str(manifest_path), run_dest])


def pull_snapshots(args: argparse.Namespace) -> int:
    _load_local_env()
    out_root = Path(args.out_dir)
    run_id = args.run_id or _run_id("q1")
    run_dir = out_root / run_id
    if run_dir.exists() and not args.reuse_existing:
        raise RuntimeError(f"snapshot run directory already exists: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=args.reuse_existing)

    universe_path = out_root / "universe.json"
    symbols = _load_universe(universe_path)
    start_5m = f"{FULL_START}T14:30:00Z"
    end_5m = f"{FULL_END}T21:00:00Z"
    start_1d = f"{FULL_START}T00:00:00Z"
    end_1d = f"{FULL_END}T23:59:00Z"

    raw_5m_path = run_dir / "bars_5min_raw.parquet"
    daily_path = run_dir / "daily_ohlc.parquet"
    session_path = run_dir / "session_frame.parquet"
    if args.reuse_existing:
        missing = [p for p in [raw_5m_path, daily_path, session_path] if not p.exists()]
        if missing:
            raise RuntimeError(f"cannot reuse existing snapshot; missing files: {missing}")
        session_keys = pd.read_parquet(session_path, columns=["ticker", "session_date"])
        row_counts = {
            "bars_5min_raw": int(pq.ParquetFile(raw_5m_path).metadata.num_rows),
            "daily_ohlc": int(pq.ParquetFile(daily_path).metadata.num_rows),
            "session_frame": int(pq.ParquetFile(session_path).metadata.num_rows),
            "sessions": int(session_keys.groupby(["ticker", "session_date"]).ngroups),
        }
    else:
        bars_5m = fetch_bars(
            symbols,
            start=start_5m,
            end=end_5m,
            timeframe="5Min",
            feed=args.feed,
            batch_size=args.batch_size,
        )
        if bars_5m.empty:
            raise RuntimeError("5-minute pull returned no rows")
        daily = fetch_bars(
            symbols,
            start=start_1d,
            end=end_1d,
            timeframe="1Day",
            feed=args.feed,
            batch_size=args.batch_size,
        )
        if daily.empty:
            raise RuntimeError("daily pull returned no rows")

        session_frame = to_session_frame(bars_5m)
        if session_frame.empty:
            raise RuntimeError("session frame is empty after RTH filtering")

        bars_5m.to_parquet(raw_5m_path, index=False)
        daily.to_parquet(daily_path, index=False)
        session_frame.to_parquet(session_path, index=False)
        row_counts = {
            "bars_5min_raw": int(len(bars_5m)),
            "daily_ohlc": int(len(daily)),
            "session_frame": int(len(session_frame)),
            "sessions": int(session_frame.groupby(["ticker", "session_date"]).ngroups),
        }

    gcs_uri = args.gcs_prefix.rstrip("/") + f"/{run_id}/"
    manifest = build_snapshot_manifest(
        run_id,
        [universe_path, raw_5m_path, daily_path, session_path],
        local_root=Path(".").resolve(),
        gcs_uri=gcs_uri,
    )
    manifest.update(
        {
            "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "task": "B-102",
            "feed": args.feed,
            "symbols": symbols,
            "date_range": {"start": FULL_START, "end": FULL_END},
            "row_counts": row_counts,
        }
    )
    manifest_path = out_root / "SNAPSHOT_MANIFEST.json"
    write_json(manifest_path, manifest)

    if args.upload:
        upload_snapshot_dir(run_dir, universe_path, manifest_path, args.gcs_prefix.rstrip("/"))
    print(f"Wrote {manifest_path}")
    print(f"Snapshot run_id: {run_id}")
    print(
        "Rows: 5min={bars_5min_raw} daily={daily_ohlc} session_frame={session_frame}".format(
            **row_counts
        )
    )
    print(f"GCS prefix: {gcs_uri}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AnalogDex Q1 snapshot tasks")
    sub = parser.add_subparsers(dest="task", required=True)
    uni = sub.add_parser("freeze-universe", help="Run B-101 universe freeze")
    uni.add_argument("--feed", default="sip")
    uni.add_argument("--batch-size", type=int, default=100)
    uni.add_argument("--out-dir", default="data/snapshots")
    uni.set_defaults(func=freeze_universe)
    pull = sub.add_parser("pull-snapshots", help="Run B-102 full snapshot pull")
    pull.add_argument("--feed", default="sip")
    pull.add_argument("--batch-size", type=int, default=5)
    pull.add_argument("--out-dir", default="data/snapshots")
    pull.add_argument("--run-id", default="")
    pull.add_argument("--gcs-prefix", default=f"{DEFAULT_BUCKET}/analogdex/snapshots")
    pull.add_argument("--upload", action="store_true")
    pull.add_argument("--reuse-existing", action="store_true")
    pull.set_defaults(func=pull_snapshots)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
