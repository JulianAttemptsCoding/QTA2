"""Transaction-cost model: Corwin-Schultz high-low spread + fees.

CS (Journal of Finance 2012): daily high/low pairs over 1- and 2-day intervals
identify the spread because variance scales with the interval while the spread
does not. Standard implementation details: overnight adjustment via prior close,
negative 2-day estimates handled by truncating alpha at 0, monthly per-ticker
mean of daily estimates, floored at MIN_HALF_SPREAD. Known bias: downward for
thinly traded / very volatile names (Nieto 2018) — irrelevant here because the
universe is top-ADV megacaps; still, the floor guards the low side.

Per-side cost = half_spread + FEES. A zero-cost column is always reported so a
failure can be attributed to costs vs absence of signal.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEES = 0.00001            # 0.1 bp per side (SEC/TAF-ish, commission-free broker)
MIN_HALF_SPREAD = 0.00005  # 0.5 bp floor per side


def cs_daily_spreads(daily: pd.DataFrame) -> pd.Series:
    """daily: columns [high, low, close] indexed by date, one ticker. Returns the
    daily CS spread estimate s_t (fraction of price, can be 0 after truncation)."""
    h, l, c = daily["high"].to_numpy(float), daily["low"].to_numpy(float), \
        daily["close"].to_numpy(float)
    n = len(daily)
    if n < 3:
        return pd.Series(np.nan, index=daily.index)
    # overnight adjustment: if today's range gaps past yesterday's close, shift
    ha, la = h.copy(), l.copy()
    for t in range(1, n):
        if l[t] > c[t - 1]:
            adj = l[t] - c[t - 1]
            ha[t] -= adj; la[t] -= adj
        elif h[t] < c[t - 1]:
            adj = c[t - 1] - h[t]
            ha[t] += adj; la[t] += adj
    beta = np.full(n, np.nan)
    gamma = np.full(n, np.nan)
    for t in range(1, n):
        if min(la[t], la[t - 1]) <= 0:
            continue
        b1 = np.log(ha[t] / la[t]) ** 2
        b0 = np.log(ha[t - 1] / la[t - 1]) ** 2
        beta[t] = b0 + b1
        h2 = max(ha[t], ha[t - 1]); l2 = min(la[t], la[t - 1])
        gamma[t] = np.log(h2 / l2) ** 2
    k = 3.0 - 2.0 * np.sqrt(2.0)
    with np.errstate(invalid="ignore"):
        alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    alpha = np.where(np.isfinite(alpha), np.maximum(alpha, 0.0), np.nan)
    s = 2.0 * (np.exp(alpha) - 1.0) / (1.0 + np.exp(alpha))
    return pd.Series(s, index=daily.index)


def monthly_half_spread(daily: pd.DataFrame) -> pd.Series:
    """Monthly mean of daily CS spreads / 2, floored. Index: period 'YYYY-MM'."""
    s = cs_daily_spreads(daily)
    m = s.groupby(pd.PeriodIndex(s.index, freq="M")).mean() / 2.0
    return m.clip(lower=MIN_HALF_SPREAD).rename("half_spread")


def per_side_cost(half_spread: float) -> float:
    return float(max(half_spread, MIN_HALF_SPREAD) + FEES)
