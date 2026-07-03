"""Registered baselines the dictionary signal must beat (docs/TRIALS.md).

B1 momentum   : forecast fwd_h = trailing h-bar within-session return at t.
B2 ar1        : rolling AR(1) on the per-(ticker,slot) series of fwd_h returns.
B3 hks        : Heston-Korajczyk-Sadka periodicity — mean of the SAME anchor
                slot's fwd_h over the prior 5 sessions (return continuation at
                daily multiples).
B4 knn_raw    : raw-shape analog — z-normalized Euclidean k-NN (k=50) over past
                windows, forecast = mean of neighbors' fwd_h. This is the
                'does function-labeling add anything over raw shape matching'
                control (matrix-profile-style similarity search).
PL placebo    : dictionary pipeline on within-ticker SHUFFLED symbols
                (validity check: must show ~zero information).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def momentum_forecast(bars_by_key: dict, ticker: str, day, anchor: int, h: int) -> float:
    c = bars_by_key.get((ticker, day))
    if c is None or anchor - h < 1 or anchor > len(c):
        return np.nan
    lc = np.log(c)
    return float(lc[anchor - 1] - lc[anchor - 1 - h])


def hks_forecast(sym_states: pd.DataFrame, ticker: str, day_ord: int,
                 anchor: int, h: int, lookback: int = 5) -> float:
    fwd = f"fwd_{h}"
    m = sym_states[(sym_states["ticker"] == ticker)
                   & (sym_states["anchor"] == anchor)
                   & (sym_states["day_ord"] < day_ord)
                   & (sym_states["day_ord"] >= day_ord - lookback)
                   & np.isfinite(sym_states[fwd])]
    return float(m[fwd].mean()) if len(m) else np.nan


def ar1_forecast(series: np.ndarray, window: int = 250) -> float:
    """1-step AR(1) forecast from the trailing window of a fwd_h series."""
    s = series[np.isfinite(series)][-window:]
    if len(s) < 30:
        return np.nan
    x, y = s[:-1], s[1:]
    vx = x.var()
    if vx < 1e-18:
        return np.nan
    b = float(np.cov(x, y, bias=True)[0, 1] / vx)
    a = float(y.mean() - b * x.mean())
    return a + b * float(s[-1])


def knn_raw_forecast(windows: np.ndarray, fwds: np.ndarray, day_ords: np.ndarray,
                     q_window: np.ndarray, q_day_ord: int,
                     k: int = 50, embargo_days: int = 1) -> float:
    """windows: (N, W) z-normalized past windows; strictly past-only + embargo."""
    ok = day_ords < q_day_ord - embargo_days
    if ok.sum() < k:
        return np.nan
    Wm, f = windows[ok], fwds[ok]
    good = np.isfinite(f)
    Wm, f = Wm[good], f[good]
    if len(f) < k:
        return np.nan
    d = ((Wm - q_window[None, :]) ** 2).sum(axis=1)
    idx = np.argpartition(d, k)[:k]
    return float(f[idx].mean())


def znorm(w: np.ndarray) -> np.ndarray:
    w = np.asarray(w, float)
    sd = w.std()
    return (w - w.mean()) / sd if sd > 1e-12 else np.zeros_like(w)


def shuffle_symbols_within_ticker(sym: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = sym.copy()
    for tk, g in out.groupby("ticker"):
        out.loc[g.index, "symbol"] = rng.permutation(g["symbol"].to_numpy())
    return out
