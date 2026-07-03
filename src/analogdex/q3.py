"""Q3 Vertex worker logic for fit shards and raw-shape kNN windows."""
from __future__ import annotations

import numpy as np
import pandas as pd

from analogdex.baselines import znorm
from analogdex.symbols import ANCHORS, HORIZONS, W, symbolize_panel


def add_day_ord(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["session_date"] = pd.to_datetime(out["session_date"]).dt.date
    out["day_ord"] = pd.factorize(out["session_date"].astype(str).to_numpy(), sort=True)[0]
    return out


def quarter_label(date_value) -> str:
    return str(pd.Period(pd.Timestamp(date_value), freq="Q"))


def fit_shard(session_frame: pd.DataFrame, ticker: str, quarter: str) -> pd.DataFrame:
    df = add_day_ord(session_frame)
    dates = pd.to_datetime(df["session_date"])
    qmask = dates.dt.to_period("Q").astype(str) == quarter
    shard = df[(df["ticker"] == ticker) & qmask].copy()
    sym = symbolize_panel(shard)
    if sym.empty:
        return sym
    day_map = df[["session_date", "day_ord"]].drop_duplicates()
    out = sym.merge(day_map, on="session_date", how="left")
    out["quarter"] = quarter
    return out.sort_values(["ticker", "session_date", "anchor"]).reset_index(drop=True)


def available_fit_shards(session_frame: pd.DataFrame) -> list[tuple[str, str]]:
    df = session_frame.copy()
    df["session_date"] = pd.to_datetime(df["session_date"])
    df["quarter"] = df["session_date"].dt.to_period("Q").astype(str)
    pairs = df[["ticker", "quarter"]].drop_duplicates().sort_values(["ticker", "quarter"])
    return [(str(r.ticker), str(r.quarter)) for r in pairs.itertuples(index=False)]


def knn_windows_for_ticker(session_frame: pd.DataFrame, ticker: str) -> pd.DataFrame:
    df = add_day_ord(session_frame)
    rows = []
    for (tk, day), g in df[df["ticker"] == ticker].sort_values(["session_date", "bar_idx"]).groupby(
        ["ticker", "session_date"], sort=True
    ):
        c = g["close"].to_numpy(float)
        if len(c) < 70 or not np.all(np.isfinite(c)) or np.any(c <= 0):
            continue
        logc = np.log(c)
        max_bar = len(c)
        day_ord = int(g["day_ord"].iloc[0])
        for anchor in ANCHORS:
            if anchor > max_bar:
                continue
            window = znorm(logc[anchor - W:anchor])
            row = {
                "ticker": tk,
                "session_date": day,
                "day_ord": day_ord,
                "anchor": anchor,
                **{f"w_{i:02d}": float(v) for i, v in enumerate(window)},
            }
            for h in HORIZONS:
                row[f"fwd_{h}"] = float(logc[anchor - 1 + h] - logc[anchor - 1]) if anchor + h <= max_bar else np.nan
            rows.append(row)
    return pd.DataFrame(rows)
