"""B-302 Vertex worker: raw-shape kNN window matrix shards by ticker."""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import pandas as pd

from analogdex.infra.gcs import blob_exists, download_blob, gcs_join, upload_file
from analogdex.q3 import knn_windows_for_ticker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Q3 raw-shape kNN window shards")
    parser.add_argument("--snapshot-gcs-uri", required=True)
    parser.add_argument("--out-gcs-prefix", required=True)
    parser.add_argument("--tickers", default="")
    parser.add_argument("--max-shards", type=int, default=0)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        session_path = download_blob(gcs_join(args.snapshot_gcs_uri, "session_frame.parquet"), tmp / "session_frame.parquet")
        session_frame = pd.read_parquet(session_path)
        tickers = sorted(set(session_frame["ticker"].astype(str)))
        requested = {t for t in args.tickers.split(",") if t}
        if requested:
            tickers = [t for t in tickers if t in requested]
        if args.max_shards:
            tickers = tickers[: args.max_shards]
        print(f"Q3 kNN ticker shards to consider: {len(tickers)}", flush=True)
        done = skipped = 0
        for ticker in tickers:
            name = f"knn_{ticker}.parquet"
            dest = gcs_join(args.out_gcs_prefix, name)
            if blob_exists(dest):
                print(f"skip existing {dest}", flush=True)
                skipped += 1
                continue
            out = knn_windows_for_ticker(session_frame, ticker)
            local = tmp / name
            out.to_parquet(local, index=False)
            upload_file(local, dest)
            print(f"wrote {dest} rows={len(out)}", flush=True)
            done += 1
        print(f"Q3 KNN WINDOWS DONE wrote={done} skipped={skipped}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
