"""Q1 snapshot orchestration.

B-101 freezes the registered universe using Alpaca /v2/assets and presample
daily dollar volume. It deliberately does not pull full-sample 5-minute bars;
that happens only after the universe.json freeze commit.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

from analogdex.data.alpaca_bars import _headers, iter_bars
from analogdex.data.q0_gate import load_env_file
from analogdex.data.snapshot import (
    chunked,
    is_common_stock_candidate,
    rank_by_median_dollar_volume,
    select_universe,
    sha256_file,
    write_json,
)
from analogdex.data.universe import CONTEXT, N_STOCKS, PRESAMPLE

ASSET_ENDPOINT = "https://paper-api.alpaca.markets/v2/assets"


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AnalogDex Q1 snapshot tasks")
    sub = parser.add_subparsers(dest="task", required=True)
    uni = sub.add_parser("freeze-universe", help="Run B-101 universe freeze")
    uni.add_argument("--feed", default="sip")
    uni.add_argument("--batch-size", type=int, default=100)
    uni.add_argument("--out-dir", default="data/snapshots")
    uni.set_defaults(func=freeze_universe)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
