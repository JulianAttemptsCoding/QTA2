import numpy as np
import pandas as pd

from analogdex.costs import MIN_HALF_SPREAD, monthly_half_spread, per_side_cost
from analogdex.cv import EMBARGO_DAYS, make_splits
from analogdex.evals import (block_bootstrap_ci, deflated_sharpe,
                             diebold_mariano, hit_rate, information_coefficient)


def _sim_ohlc(spread: float, n_days: int = 750, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, price = [], 100.0
    dates = pd.bdate_range("2023-01-02", periods=n_days)
    for d in dates:
        steps = np.exp(rng.normal(0, 0.02 / np.sqrt(78), 78)).cumprod()
        mids = price * steps
        rows.append({"date": d,
                     "high": mids.max() * (1 + spread / 2),
                     "low": mids.min() * (1 - spread / 2),
                     "close": mids[-1]})
        price = mids[-1]
    return pd.DataFrame(rows).set_index("date")


def test_corwin_schultz_recovers_order_of_magnitude():
    est = monthly_half_spread(_sim_ohlc(0.010)).mean() * 2
    assert 0.003 < est < 0.03, est
    est0 = monthly_half_spread(_sim_ohlc(0.0)).mean() * 2
    assert est0 < est
    assert per_side_cost(0.0) >= MIN_HALF_SPREAD


def test_cpcv_split_geometry_and_purge():
    days = np.arange(120)
    splits = make_splits(days, h_max_days=1)
    assert len(splits) == 15
    for s in splits:
        tset = set(s.test_day_ords.tolist())
        assert len(tset) == 40 and not tset & set(s.train_day_ords.tolist())
        for tr in s.train_day_ords:
            assert min(abs(tr - t) for t in tset) > EMBARGO_DAYS


def test_ported_stats_still_behave():
    rng = np.random.default_rng(0)
    r = rng.normal(0, 0.02, 300)
    assert information_coefficient(r, r) > 0.99
    assert hit_rate(np.sign(r), r) == 1.0
    dm, p = diebold_mariano(np.abs(rng.normal(0.8, 0.1, 300)),
                            np.abs(rng.normal(1.0, 0.1, 300)))
    assert dm < 0 and p < 0.05
    assert deflated_sharpe(0.08, 252, 0.0, 3.0, 200, 0.02) < \
           deflated_sharpe(0.08, 252, 0.0, 3.0, 1, 0.0)


def test_block_bootstrap_ci_covers_mean():
    rng = np.random.default_rng(4)
    day_ords = np.repeat(np.arange(120), 3)
    vals = rng.normal(0.5, 1.0, len(day_ords))
    lo, hi = block_bootstrap_ci(vals, day_ords, reps=400)
    assert lo < 0.5 < hi and (hi - lo) < 1.0
