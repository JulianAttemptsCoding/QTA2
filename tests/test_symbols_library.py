import numpy as np
import pandas as pd

from analogdex.library import EMBARGO_DAYS, Forecast, build_states, query
from analogdex.symbols import (ANCHORS, HORIZONS, symbolize_panel, symbolize_session,
                               tercile_bounds, tercile_of)


def test_symbolize_session_anchor_and_horizon_geometry():
    rng = np.random.default_rng(1)
    closes = 100 * np.exp(np.cumsum(rng.normal(0, 0.0005, 78)))
    rows = symbolize_session(closes)
    assert [r["anchor"] for r in rows] == list(ANCHORS)
    by = {r["anchor"]: r for r in rows}
    assert np.isfinite(by[72]["fwd_6"])
    assert np.isnan(by[72]["fwd_12"]) and np.isnan(by[60]["fwd_24"])
    assert np.isfinite(by[36][f"fwd_{max(HORIZONS)}"])


def test_short_session_dropped():
    assert symbolize_session(100 + np.arange(60, dtype=float)) == []


def test_symbolize_panel_uses_actual_bar_idx_for_gaps():
    rows = []
    missing = {47}
    for idx in range(1, 79):
        if idx in missing:
            continue
        rows.append({"ticker": "AAA", "session_date": "2024-01-02", "bar_idx": idx, "close": 100.0 + idx})
    sym = symbolize_panel(pd.DataFrame(rows))
    assert 48 not in set(sym["anchor"])
    assert 36 in set(sym["anchor"])


def test_terciles():
    b = tercile_bounds(np.linspace(0.1, 1.0, 100))
    assert tercile_of(0.05, b) == 0 and tercile_of(0.5, b) == 1 and tercile_of(2.0, b) == 2
    assert tercile_of(np.inf, b) == 2


def _toy_sym(n_days: int) -> pd.DataFrame:
    rows = []
    for d in range(n_days):
        rows.append({"ticker": "AAA", "session_date": f"2024-01-{d+1:02d}",
                     "anchor": 48, "symbol": "logistic", "pen_loss": 0.2,
                     "close": 100.0, "fwd_6": 0.001, "fwd_12": 0.001, "fwd_24": 0.001})
    return pd.DataFrame(rows)


def test_point_in_time_embargo():
    sym = _toy_sym(10)
    df = build_states(sym, k=1, bounds=(0.5, 1.0))
    state = df["state"].iloc[0]
    lib = df
    # occurrences exist on days 0..9; query at day 5 may use only days < 5 - EMBARGO
    f = query(lib, state, query_day_ord=5, h=6)
    assert f.n_eff <= 5 - EMBARGO_DAYS + 1e-9
    f0 = query(lib, state, query_day_ord=EMBARGO_DAYS, h=6)
    assert f0.n_eff == 0.0 and f0.side == 0


def test_forecast_abstain_and_side():
    sym = _toy_sym(45)  # 44 usable at query day 45 -> n_eff > 30, all positive
    df = build_states(sym, k=2, bounds=(0.5, 1.0))
    state = df["state"].iloc[-1]
    f = query(df, state, query_day_ord=45, h=6)
    assert not f.abstain and f.p_up > 0.9 and f.side == 1
    tiny = query(df.head(3), state, query_day_ord=45, h=6)
    assert tiny.abstain and tiny.side == 0
    assert Forecast(0.9, 0.001, 5.0).side == 0  # below MIN_EFF_COUNT
