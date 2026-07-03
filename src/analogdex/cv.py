"""Combinatorial purged cross-validation (Lopez de Prado) over SESSION DAYS.

In-sample days are split into N_GROUPS=6 contiguous groups; every C(6,2)=15
choice of 2 test groups is one split. Purging removes train anchors whose
forward window [t, t+h] falls inside or within EMBARGO_DAYS of any test day.
The holdout year never enters any split; it is touched exactly once by
scripts/q5_holdout_once.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np

N_GROUPS = 6
EMBARGO_DAYS = 1


@dataclass(frozen=True)
class Split:
    split_id: int
    test_groups: tuple[int, int]
    train_day_ords: np.ndarray
    test_day_ords: np.ndarray


def make_splits(day_ords: np.ndarray, h_max_days: int = 1) -> list[Split]:
    """day_ords: sorted unique in-sample day ordinals. h_max_days: horizon in
    DAYS the forward window can span (intraday horizons never cross a session,
    so 1 is exact; kept explicit for the purge width)."""
    days = np.asarray(sorted(set(int(d) for d in day_ords)))
    groups = np.array_split(days, N_GROUPS)
    splits = []
    for sid, (i, j) in enumerate(combinations(range(N_GROUPS), 2)):
        test = np.concatenate([groups[i], groups[j]])
        tset = set(test.tolist())
        purge_width = EMBARGO_DAYS + (h_max_days - 1)
        bad = set()
        for d in test:
            for off in range(-purge_width, purge_width + 1):
                bad.add(int(d) + off)
        train = np.array([d for d in days if d not in tset and d not in bad])
        splits.append(Split(sid, (i, j), train, test))
    assert len(splits) == 15
    return splits
