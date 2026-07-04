"""Build a data snapshot for the under-100B shape-transition experiment."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from analogdex.data.alpaca_bars import iter_bars
from analogdex.data.q0_gate import load_env_file
from analogdex.data.sessions import to_session_frame
from analogdex.data.snapshot import build_snapshot_manifest, chunked, write_json

DEFAULT_CONFIG = "configs/shape_transition.yaml"
DEFAULT_OUT_DIR = "data/shape_transition/snapshots"
DEFAULT_GCS_PREFIX = "gs://project-c779f701-1a49-4a58-b54-analogdex/shape_transition/snapshots"


def _load_local_env() -> None:
    for key, value in load_env_file(Path(".env")).items():
        os.environ.setdefault(key, value)


def _run_id(prefix: str = "shapeq") -> str:
    return f"{prefix}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict) or "experiment" not in cfg:
        raise ValueError(f"invalid shape-transition config: {path}")
    return cfg


def fetch_bars(symbols: list[str], start: str, end: str, timeframe: str, feed: str, batch_size: int) -> pd.DataFrame:
    rows = []
    total_batches = (len(symbols) + batch_size - 1) // batch_size
    for i, batch in enumerate(chunked(symbols, batch_size), start=1):
        print(f"{timeframe} batch {i}/{total_batches}: {len(batch)} symbols", flush=True)
        rows.extend(iter_bars(batch, start=start, end=end, timeframe=timeframe, feed=feed))
    return pd.DataFrame(rows)


def upload_snapshot(run_dir: Path, gcs_prefix: str) -> str:
    dest = gcs_prefix.rstrip("/") + f"/{run_dir.name}/"
    for path in sorted(run_dir.iterdir()):
        if path.is_file():
            cmd = subprocess.list2cmdline(["gcloud", "storage", "cp", str(path), dest])
            subprocess.run(cmd, check=True, shell=True)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build shape-transition Alpaca snapshot")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--out-dir", default=DEFAULT_OUT_DIR)
    parser.add_argument("--run-id", default="")
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--max-symbols", type=int, default=0, help="Limit tradable symbols for a bounded exploratory run")
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--gcs-prefix", default=DEFAULT_GCS_PREFIX)
    parser.add_argument("--reuse-existing", action="store_true")
    args = parser.parse_args(argv)

    _load_local_env()
    cfg_path = Path(args.config)
    cfg = load_config(cfg_path)
    exp = cfg["experiment"]
    if exp.get("timeframe") != "5Min":
        raise ValueError("current symbolizer is registered for 5Min bars; use timeframe: 5Min")

    run_id = args.run_id or _run_id()
    run_dir = Path(args.out_dir) / run_id
    if run_dir.exists() and not args.reuse_existing:
        raise RuntimeError(f"snapshot run directory already exists: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=True)

    tradables = list(exp["tradable_symbols"])
    if args.max_symbols:
        tradables = tradables[: args.max_symbols]
    context = list(exp.get("context_only", []))
    symbols = tradables + [s for s in context if s not in tradables]
    start_date = str(exp["start"])
    end_date = str(exp["end"])
    feed = str(exp.get("feed", "sip"))
    timeframe = str(exp["timeframe"])

    raw_5m_path = run_dir / "bars_5min_raw.parquet"
    daily_path = run_dir / "daily_ohlc.parquet"
    session_path = run_dir / "session_frame.parquet"
    if args.reuse_existing:
        missing = [p for p in (raw_5m_path, daily_path, session_path) if not p.exists()]
        if missing:
            raise RuntimeError(f"cannot reuse existing snapshot; missing {missing}")
        bars_5m = pd.read_parquet(raw_5m_path)
        daily = pd.read_parquet(daily_path)
        session_frame = pd.read_parquet(session_path)
    else:
        start_5m = f"{start_date}T14:30:00Z"
        end_5m = f"{end_date}T21:00:00Z"
        start_1d = f"{start_date}T00:00:00Z"
        end_1d = f"{end_date}T23:59:00Z"
        bars_5m = fetch_bars(symbols, start_5m, end_5m, timeframe, feed, args.batch_size)
        if bars_5m.empty:
            raise RuntimeError("5-minute pull returned no rows")
        daily = fetch_bars(symbols, start_1d, end_1d, "1Day", feed, args.batch_size)
        if daily.empty:
            raise RuntimeError("daily pull returned no rows")
        session_frame = to_session_frame(bars_5m)
        if session_frame.empty:
            raise RuntimeError("session frame is empty after RTH filtering")
        bars_5m.to_parquet(raw_5m_path, index=False)
        daily.to_parquet(daily_path, index=False)
        session_frame.to_parquet(session_path, index=False)

    universe = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "config": str(cfg_path),
        "symbols": symbols,
        "traded_symbols": tradables,
        "context_only": context,
        "max_market_cap_usd": exp.get("max_market_cap_usd"),
        "date_range": {"start": start_date, "end": end_date},
        "backtest": {"start": exp["backtest_start"], "end": end_date},
        "timeframe": timeframe,
        "feed": feed,
    }
    write_json(run_dir / "universe.json", universe)
    shutil.copyfile(cfg_path, run_dir / "config_resolved.yaml")

    row_counts = {
        "bars_5min_raw": int(len(bars_5m)),
        "daily_ohlc": int(len(daily)),
        "session_frame": int(len(session_frame)),
        "sessions": int(session_frame.groupby(["ticker", "session_date"]).ngroups),
    }
    manifest = build_snapshot_manifest(
        run_id,
        [raw_5m_path, daily_path, session_path, run_dir / "universe.json", run_dir / "config_resolved.yaml"],
        local_root=Path(".").resolve(),
        gcs_uri=args.gcs_prefix.rstrip("/") + f"/{run_id}/",
    )
    manifest.update({"row_counts": row_counts, "symbols": symbols, "traded_symbols": tradables})
    write_json(run_dir / "SNAPSHOT_MANIFEST.json", manifest)
    if args.upload:
        dest = upload_snapshot(run_dir, args.gcs_prefix)
        print(f"Uploaded snapshot to {dest}", flush=True)
    print(json.dumps({"run_id": run_id, "run_dir": str(run_dir), "row_counts": row_counts}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
