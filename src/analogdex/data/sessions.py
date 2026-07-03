"""Regular-trading-hours session frame construction from raw Alpaca 5-min bars.

Rules (registered):
- Keep bars with New York time 09:30 <= t < 16:00 only (RTH; 78 slots max).
- bar_idx = 1-indexed slot from 09:30 (slot = minutes_since_930 // 5 + 1); missing
  slots stay missing — NEVER forward-fill volume or fabricate prices.
- Sessions with < 70 present bars (half days, halts, data gaps) are dropped whole
  (symbols.FULL_SESSION_MIN_BARS); this removes early-close days mechanically.
- No overnight positions anywhere downstream: windows and forward returns are
  within-session by construction (symbols.py).
"""
from __future__ import annotations

import pandas as pd

NY = "America/New_York"


def to_session_frame(bars: pd.DataFrame) -> pd.DataFrame:
    """bars: columns [symbol, t (ISO ts), c] from the Alpaca loader.
    Returns [ticker, session_date, bar_idx, close]."""
    df = bars.rename(columns={"symbol": "ticker", "c": "close"}).copy()
    ts = pd.to_datetime(df["t"], utc=True).dt.tz_convert(NY)
    df["session_date"] = ts.dt.date
    mins = ts.dt.hour * 60 + ts.dt.minute - (9 * 60 + 30)
    df["bar_idx"] = mins // 5 + 1
    df = df[(mins >= 0) & (mins < 390)]
    df = df[["ticker", "session_date", "bar_idx", "close"]]
    df = df.drop_duplicates(["ticker", "session_date", "bar_idx"], keep="last")
    return df.sort_values(["ticker", "session_date", "bar_idx"]).reset_index(drop=True)
