"""Q1 snapshot helpers.

Network and filesystem orchestration stays in scripts/q1_snapshot.py; these
helpers keep the registered universe logic testable.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

import pandas as pd

from analogdex.data.universe import CONTEXT, N_STOCKS

ALLOWED_EXCHANGES = {"NYSE", "NASDAQ", "ARCA", "AMEX"}
LEVERAGED_INVERSE_TERMS = {
    "2X",
    "3X",
    "ULTRA",
    "ULTRAPRO",
    "LEVERAGED",
    "INVERSE",
    "BEAR",
    "BULL 2X",
    "BULL 3X",
}
NON_COMMON_TERMS = {
    "ETF",
    "ETN",
    "FUND",
    "TRUST",
    "PREFERRED",
    "PREFERENCE",
    "WARRANT",
    "RIGHT",
    "UNIT",
    "SPAC",
    "ACQUISITION",
    "DEPOSITARY",
    "ADR",
    "NOTE",
    "BOND",
    "DEBENTURE",
}
COMMON_TERMS = {"COMMON STOCK", "COMMON SHARES", "ORDINARY SHARES"}


def is_common_stock_candidate(asset: dict) -> bool:
    symbol = str(asset.get("symbol") or "").upper()
    name = str(asset.get("name") or "").upper()
    if not symbol or "." in symbol or "/" in symbol or "^" in symbol:
        return False
    if asset.get("status") != "active":
        return False
    if asset.get("tradable") is not True:
        return False
    if asset.get("class") != "us_equity":
        return False
    if asset.get("exchange") not in ALLOWED_EXCHANGES:
        return False
    if any(term in name for term in LEVERAGED_INVERSE_TERMS):
        return False
    if any(term in name for term in NON_COMMON_TERMS):
        return False
    if COMMON_TERMS and not any(term in name for term in COMMON_TERMS):
        return False
    return True


def rank_by_median_dollar_volume(daily_bars: pd.DataFrame) -> pd.DataFrame:
    """Rank symbols by median close * volume, descending; ties alphabetically."""
    if daily_bars.empty:
        return pd.DataFrame(columns=["symbol", "median_dollar_volume", "n_days"])
    df = daily_bars.rename(columns={"c": "close", "v": "volume"}).copy()
    df["dollar_volume"] = pd.to_numeric(df["close"], errors="coerce") * pd.to_numeric(
        df["volume"], errors="coerce"
    )
    out = (
        df.dropna(subset=["dollar_volume"])
        .groupby("symbol")
        .agg(median_dollar_volume=("dollar_volume", "median"), n_days=("dollar_volume", "count"))
        .reset_index()
    )
    return out.sort_values(
        ["median_dollar_volume", "symbol"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)


def select_universe(ranked: pd.DataFrame, n_stocks: int = N_STOCKS) -> list[str]:
    context = set(CONTEXT)
    picks = [s for s in ranked["symbol"].astype(str).tolist() if s not in context]
    return picks[:n_stocks] + list(CONTEXT)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def chunked(items: Iterable[str], size: int) -> Iterable[list[str]]:
    batch: list[str] = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def build_snapshot_manifest(run_id: str, files: list[Path], local_root: Path, gcs_uri: str) -> dict:
    root = local_root.resolve()
    entries = []
    for path in sorted(files, key=lambda p: str(p)):
        resolved = path.resolve()
        entries.append(
            {
                "path": str(resolved),
                "relative_path": str(resolved.relative_to(root)),
                "bytes": resolved.stat().st_size,
                "sha256": sha256_file(resolved),
            }
        )
    return {
        "run_id": run_id,
        "gcs_uri": gcs_uri.rstrip("/") + "/",
        "files": entries,
    }
