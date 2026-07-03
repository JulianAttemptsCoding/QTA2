import pandas as pd

from analogdex.data.leakage import leakage_check_passed, sample_forward_geometry_checks


def test_forward_geometry_checks_match_finite_horizons():
    rows = []
    for idx in range(1, 79):
        rows.append(
            {
                "ticker": "AAA",
                "session_date": pd.Timestamp("2024-01-02").date(),
                "bar_idx": idx,
                "close": 100.0 + idx,
            }
        )
    checks = sample_forward_geometry_checks(pd.DataFrame(rows), n=1, seed=1)
    assert leakage_check_passed(checks)
    assert any(c["anchor"] == 72 and c["h"] == 12 and not c["finite"] for c in checks)
    assert any(c["anchor"] == 48 and c["h"] == 24 and c["finite"] for c in checks)
