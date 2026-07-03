"""The analog library: point-in-time, recency-weighted conditional distributions.

State key = (anchor_slot, last-k symbol tuple on the anchor grid, loss tercile of
the newest symbol). Occurrences are pooled across tickers ("the rest of the
market's data") — sign statistics are scale-free so pooling is legitimate.

Weighting is transparent and data-driven ONLY: exponential recency with a 60
trading-day half-life. (The originally floated LSTM/MIP/AHP weightings are
excluded by protocol — see PROTOCOL.md A-4 — because they multiply the trial
count and AHP is subjective; if raw conditional distributions carry nothing,
learned re-weightings of them are not going to rescue the idea.)

Point-in-time rule: a query at session s may use occurrences with
session < s - EMBARGO_DAYS only. Enforced here; unit-tested.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

HALF_LIFE_DAYS = 60
EMBARGO_DAYS = 1
MIN_EFF_COUNT = 30.0
P_ENTER = 0.55


def build_states(sym: pd.DataFrame, k: int, bounds: tuple[float, float]) -> pd.DataFrame:
    """sym: symbolize_panel output. Adds state columns for a given k.
    The k-history runs along the anchor grid WITHIN ticker (may cross sessions)."""
    from analogdex.symbols import tercile_of
    df = sym.sort_values(["ticker", "session_date", "anchor"]).copy()
    df["tercile"] = [tercile_of(v, bounds) for v in df["pen_loss"].to_numpy()]
    hist = df.groupby("ticker")["symbol"]
    parts = [df["symbol"]]
    for lag in range(1, k):
        parts.append(hist.shift(lag).fillna("BOS"))
    df["state"] = list(zip(df["anchor"],
                           *[p.to_numpy() for p in reversed(parts)],
                           df["tercile"]))
    df["day_ord"] = pd.factorize(df["session_date"].astype(str).to_numpy(), sort=True)[0]
    return df


@dataclass(frozen=True)
class Forecast:
    p_up: float
    exp_ret: float
    n_eff: float

    @property
    def abstain(self) -> bool:
        return self.n_eff < MIN_EFF_COUNT

    @property
    def side(self) -> int:
        if self.abstain:
            return 0
        if self.p_up >= P_ENTER:
            return 1
        if self.p_up <= 1.0 - P_ENTER:
            return -1
        return 0


def query(lib: pd.DataFrame, state, query_day_ord: int, h: int) -> Forecast:
    """lib: state-built frame restricted to ALLOWED training occurrences already
    (CV split or expanding in-sample); embargo enforced again here defensively."""
    fwd = f"fwd_{h}"
    m = lib[(lib["state"] == state)
            & (lib["day_ord"] < query_day_ord - EMBARGO_DAYS)
            & np.isfinite(lib[fwd])]
    if len(m) == 0:
        return Forecast(0.5, 0.0, 0.0)
    age = (query_day_ord - m["day_ord"].to_numpy()).astype(float)
    w = 0.5 ** (age / HALF_LIFE_DAYS)
    sw = w.sum()
    n_eff = float(sw * sw / (w * w).sum())
    r = m[fwd].to_numpy()
    p_up = float((w * (r > 0)).sum() / sw)
    exp_ret = float((w * r).sum() / sw)
    return Forecast(p_up, exp_ret, n_eff)
