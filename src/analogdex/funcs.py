"""Function dictionary: 7 bounded, well-posed families on x in [-1, 0], y z-scored.

Right edge of the window is t = now (the user's "center of the function is always
on t = now"). tan and inverse families are EXCLUDED by design: poles inside the
window make parameters unidentifiable on noisy data, so their labels are noise
(PROTOCOL.md amendment A-2). ReLU is included as the well-posed 'hinge' family.

Each family: name, n_params, predict(params, x), bounds (lo, hi), deterministic
multi-starts. Everything is pure numpy so the fit engine can vectorize windows.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass(frozen=True)
class Family:
    name: str
    n_params: int
    predict: Callable[[np.ndarray, np.ndarray], np.ndarray]
    lo: np.ndarray
    hi: np.ndarray
    starts: np.ndarray  # (n_starts, n_params)


def _mk(name, n, fn, lo, hi, starts) -> Family:
    return Family(name, n, fn,
                  np.asarray(lo, float), np.asarray(hi, float),
                  np.asarray(starts, float))


FAMILIES: dict[str, Family] = {}

FAMILIES["linear"] = _mk(
    "linear", 2, lambda p, x: p[0] + p[1] * x,
    [-4, -8], [4, 8], [[0.0, 0.0]])

FAMILIES["exponential"] = _mk(
    "exponential", 3, lambda p, x: p[0] + p[1] * np.exp(p[2] * x),
    [-6, -6, 0.2], [6, 6, 6.0],
    [[0, 1, 1.5], [0, -1, 1.5], [0, 1, 4.0]])

FAMILIES["logistic"] = _mk(
    "logistic", 4, lambda p, x: p[0] + p[1] / (1.0 + np.exp(-(x - p[2]) / p[3])),
    [-6, -8, -1.2, 0.03], [6, 8, 0.2, 0.8],
    [[0, 2, -0.7, 0.1], [0, -2, -0.3, 0.2], [0, 2, -0.5, 0.4]])

FAMILIES["gompertz"] = _mk(
    "gompertz", 4, lambda p, x: p[0] + p[1] * np.exp(-np.exp(-(x - p[2]) / p[3])),
    [-6, -8, -1.2, 0.03], [6, 8, 0.2, 0.8],
    [[0, 2, -0.7, 0.1], [0, -2, -0.3, 0.2], [0, 2, -0.5, 0.4]])

FAMILIES["power_shift"] = _mk(
    "power_shift", 4,
    lambda p, x: p[0] + p[1] * np.sign(x - p[2]) * np.abs(x - p[2]) ** p[3],
    [-6, -8, -1.4, 0.5], [6, 8, 0.4, 3.0],
    [[0, 1, -1.2, 2.0], [0, 1, 0.2, 0.7], [0, -1, -0.5, 1.5]])

FAMILIES["sine"] = _mk(
    "sine", 4, lambda p, x: p[0] + p[1] * np.sin(2 * np.pi * (x - p[2]) / p[3]),
    [-4, 0.2, -0.5, 0.111], [4, 6, 0.5, 1.0],
    [[0, 1, 0.0, 0.2], [0, 1, 0.1, 0.5], [0, 1, -0.1, 0.9]])

FAMILIES["hinge"] = _mk(  # ReLU-style piecewise ramp
    "hinge", 3, lambda p, x: p[0] + p[1] * np.maximum(0.0, x - p[2]),
    [-4, -10, -1.0], [4, 10, -0.02],
    [[0, 2, -0.7], [0, -2, -0.3], [0, 4, -0.15]])

FAMILY_NAMES = list(FAMILIES)          # fit order is fixed and registered

# Label space (PROTOCOL amendment A-6): logistic and gompertz are shape twins that
# are not reliably distinguishable on 36 noisy points (a known growth-curve
# identifiability issue), so BOTH map to the single output label 'sigmoid'.
# Splitting them would halve state occupancy for no informational gain.
LABEL_MAP = {"logistic": "sigmoid", "gompertz": "sigmoid"}
LABELS = ["linear", "exponential", "sigmoid", "power_shift", "sine", "hinge", "none"]
COMPLEXITY_PENALTY = 0.05              # penalized = loss * (1 + 0.05*(p-2))  [registered, synthetic-calibrated]
LINEAR_TIEBREAK = 0.90                 # fancy family must beat linear by >10% [registered, synthetic-calibrated]
