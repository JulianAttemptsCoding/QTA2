"""Leakage checks for frozen session snapshots."""
from __future__ import annotations

import numpy as np
import pandas as pd

from analogdex.symbols import HORIZONS, symbolize_panel


def sample_forward_geometry_checks(
    session_frame: pd.DataFrame, n: int = 20, seed: int = 103
) -> list[dict]:
    rng = np.random.default_rng(seed)
    grouped = list(session_frame.groupby(["ticker", "session_date"], sort=True))
    if not grouped:
        raise ValueError("session_frame is empty")
    picks = rng.choice(len(grouped), size=min(n, len(grouped)), replace=False)
    checks: list[dict] = []
    for idx in picks:
        (ticker, session_date), group = grouped[int(idx)]
        g = group.sort_values("bar_idx")
        present = set(int(v) for v in g["bar_idx"].to_numpy())
        rows = symbolize_panel(g)
        for _, row in rows.iterrows():
            anchor = int(row["anchor"])
            for h in HORIZONS:
                value = row[f"fwd_{h}"]
                finite = bool(np.isfinite(value))
                inside = anchor + h in present
                checks.append(
                    {
                        "ticker": ticker,
                        "session_date": str(session_date),
                        "anchor": anchor,
                        "h": h,
                        "finite": finite,
                        "inside_session": inside,
                        "passed": finite == inside,
                    }
                )
    return checks


def leakage_check_passed(checks: list[dict]) -> bool:
    return bool(checks) and all(bool(c["passed"]) for c in checks)
