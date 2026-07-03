from pathlib import Path

import numpy as np
import pandas as pd

from analogdex.study_eval import enforce_nonoverlap, momentum_signal, score_forecasts, trial_count


def test_trial_count_reads_registered_rows(tmp_path: Path):
    p = tmp_path / "TRIALS.md"
    p.write_text("| # | Trial |\n|---|---|\n| 1 | a |\n| 2 | b |\n", encoding="utf-8")
    assert trial_count(p) == 2


def test_momentum_signal_uses_actual_bar_idx_not_position():
    lookup = {("AAA", "2024-01-02"): {35: 100.0, 36: 101.0, 42: 102.0}}
    assert np.isfinite(momentum_signal(lookup, "AAA", "2024-01-02", 42, 6))
    assert not np.isfinite(momentum_signal(lookup, "AAA", "2024-01-02", 41, 6))


def test_enforce_nonoverlap_skips_same_ticker_overlaps():
    df = pd.DataFrame(
        [
            {"ticker": "AAA", "session_date": "2024-01-02", "anchor": 36, "side": 1},
            {"ticker": "AAA", "session_date": "2024-01-02", "anchor": 48, "side": 1},
            {"ticker": "AAA", "session_date": "2024-01-02", "anchor": 60, "side": -1},
            {"ticker": "BBB", "session_date": "2024-01-02", "anchor": 48, "side": 1},
        ]
    )
    got = enforce_nonoverlap(df, h=12)
    assert list(got["anchor"]) == [36, 60, 48]


def test_score_forecasts_applies_round_trip_costs_and_zero_days():
    fc = pd.DataFrame(
        [
            {
                "ticker": "AAA",
                "session_date": "2024-01-02",
                "day_ord": 0,
                "anchor": 36,
                "h": 6,
                "trial": "x",
                "signal": 0.01,
                "side": 1,
                "realized": 0.02,
                "abstain": False,
            }
        ]
    )
    costs = pd.DataFrame({"ticker": ["AAA"], "month": ["2024-01"], "per_side_cost": [0.001]})
    score, daily = score_forecasts(fc, costs, ["AAA"], ["2024-01-02", "2024-01-03"], h=6, trial="x")
    assert score["trades"] == 1
    assert abs(daily.iloc[0] - 0.018) < 1e-12
    assert daily.iloc[1] == 0.0
