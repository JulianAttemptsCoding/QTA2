"""Anchor-grid symbolization of intraday sessions.

Sessions are regular-hours 5-minute bars (78 per full day). Windows are W=36 bars
(3 hours), SAME-SESSION ONLY (never span an overnight gap), right edge = decision
time. Symbols are computed at fixed hourly anchor bars {36, 48, 60, 72} (1-indexed
within the session), so the anchor SLOT is part of the downstream state — this is
the explicit control for time-of-day periodicity (Heston-Korajczyk-Sadka 2010).

Output row per (ticker, session_date, anchor): symbol, pen_loss, close, and the
forward h-bar within-session log returns for each registered horizon.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analogdex.fitting import fit_window

W = 36
ANCHORS = (36, 48, 60, 72)      # 1-indexed bar within session
HORIZONS = (6, 12, 24)          # forward bars (30m, 1h, 2h)
FULL_SESSION_MIN_BARS = 70      # sessions with fewer bars (half days/gaps) skipped


def symbolize_session(closes: np.ndarray) -> list[dict]:
    """closes: within-session 5-min closes, chronological. Returns anchor rows."""
    c = np.asarray(closes, float)
    n = len(c)
    if n < FULL_SESSION_MIN_BARS or not np.all(np.isfinite(c)) or np.any(c <= 0):
        return []
    logc = np.log(c)
    rows = []
    for a in ANCHORS:
        if a > n:
            continue
        fit = fit_window(logc[a - W:a])
        row = {"anchor": a, "symbol": fit.symbol, "pen_loss": fit.pen_loss,
               "close": c[a - 1]}
        for h in HORIZONS:
            row[f"fwd_{h}"] = float(logc[a - 1 + h] - logc[a - 1]) if a + h <= n else np.nan
        rows.append(row)
    return rows


def symbolize_panel(bars: pd.DataFrame) -> pd.DataFrame:
    """bars: columns [ticker, session_date, bar_idx (1..78), close]; RTH only."""
    out = []
    for (tk, day), g in bars.sort_values(["ticker", "session_date", "bar_idx"]) \
                            .groupby(["ticker", "session_date"], sort=True):
        if len(g) < FULL_SESSION_MIN_BARS:
            continue
        by_idx = {
            int(r.bar_idx): float(r.close)
            for r in g[["bar_idx", "close"]].itertuples(index=False)
            if np.isfinite(r.close) and float(r.close) > 0
        }
        if len(by_idx) < FULL_SESSION_MIN_BARS:
            continue
        log_by_idx = {i: float(np.log(c)) for i, c in by_idx.items()}
        for a in ANCHORS:
            needed = list(range(a - W + 1, a + 1))
            if a not in by_idx or any(i not in by_idx for i in needed):
                continue
            window = np.array([log_by_idx[i] for i in needed], dtype=float)
            fit = fit_window(window)
            row = {"anchor": a, "symbol": fit.symbol, "pen_loss": fit.pen_loss,
                   "close": by_idx[a]}
            for h in HORIZONS:
                row[f"fwd_{h}"] = float(log_by_idx[a + h] - log_by_idx[a]) if a + h in log_by_idx else np.nan
            out.append({"ticker": tk, "session_date": day, **row})
    return pd.DataFrame(out)


def tercile_bounds(pen_losses: np.ndarray) -> tuple[float, float]:
    """Train-split artifact: 33/67 percentiles of finite penalized losses."""
    v = pen_losses[np.isfinite(pen_losses)]
    if len(v) < 10:
        return (np.inf, np.inf)
    return (float(np.percentile(v, 33.3)), float(np.percentile(v, 66.7)))


def tercile_of(pen_loss: float, bounds: tuple[float, float]) -> int:
    if not np.isfinite(pen_loss):
        return 2
    lo, hi = bounds
    return 0 if pen_loss <= lo else (1 if pen_loss <= hi else 2)
