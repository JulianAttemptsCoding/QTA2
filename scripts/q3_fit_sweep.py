"""B-301 Vertex worker: fit dictionary symbols by ticker-quarter shard."""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import pandas as pd

from analogdex.infra.gcs import blob_exists, download_blob, gcs_join, upload_file
from analogdex.q3 import available_fit_shards, fit_shard


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Q3 fit sweep shards")
    parser.add_argument("--snapshot-gcs-uri", required=True)
    parser.add_argument("--out-gcs-prefix", required=True)
    parser.add_argument("--tickers", default="")
    parser.add_argument("--quarters", default="")
    parser.add_argument("--max-shards", type=int, default=0)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        session_path = download_blob(gcs_join(args.snapshot_gcs_uri, "session_frame.parquet"), tmp / "session_frame.parquet")
        session_frame = pd.read_parquet(session_path)
        tickers = {t for t in args.tickers.split(",") if t}
        quarters = {q for q in args.quarters.split(",") if q}
        shards = [
            (ticker, quarter)
            for ticker, quarter in available_fit_shards(session_frame)
            if (not tickers or ticker in tickers) and (not quarters or quarter in quarters)
        ]
        if args.max_shards:
            shards = shards[: args.max_shards]
        print(f"Q3 fit shards to consider: {len(shards)}", flush=True)
        done = skipped = 0
        for ticker, quarter in shards:
            name = f"fit_{ticker}_{quarter}.parquet"
            dest = gcs_join(args.out_gcs_prefix, name)
            if blob_exists(dest):
                print(f"skip existing {dest}", flush=True)
                skipped += 1
                continue
            out = fit_shard(session_frame, ticker, quarter)
            local = tmp / name
            out.to_parquet(local, index=False)
            upload_file(local, dest)
            print(f"wrote {dest} rows={len(out)}", flush=True)
            done += 1
        print(f"Q3 FIT SWEEP DONE wrote={done} skipped={skipped}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
