"""Robust rolling-window fit engine.

Per window: Huber-loss least squares (scipy.least_squares, f_scale=1.345) for each
family from each deterministic start, box-bounded. A fit is VALID iff the solver
converged, the loss is finite, and cond(J) < 1e8. Symbol selection uses a small
complexity penalty plus a linear tie-break (Occam guard: a fancy family must beat
the straight line by >5% penalized loss or the label is 'linear').

Failure modes handled: non-convergence -> start skipped; all starts invalid for a
family -> family skipped; no family valid -> symbol 'none'. Deterministic given
inputs (no RNG anywhere in the fit path).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from analogdex.funcs import (COMPLEXITY_PENALTY, FAMILIES, FAMILY_NAMES,
                             LABEL_MAP, LINEAR_TIEBREAK)

MAX_COND = 1e8


@dataclass(frozen=True)
class WindowFit:
    symbol: str              # merged output label (see funcs.LABEL_MAP)
    family: str              # raw winning family
    raw_loss: float          # mean Huber rho of chosen family (inf if 'none')
    pen_loss: float
    params: tuple
    losses: dict             # family -> penalized loss (valid families only)


def _fit_family(fam, x: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray] | None:
    best = None
    for start in fam.starts:
        p0 = np.clip(start, fam.lo + 1e-9, fam.hi - 1e-9)
        try:
            res = least_squares(lambda p: fam.predict(p, x) - y, p0,
                                bounds=(fam.lo, fam.hi), loss="huber",
                                f_scale=1.345, max_nfev=400)
        except Exception:
            continue
        if not np.isfinite(res.cost):
            continue
        if res.status <= 0:
            continue
        try:
            cond = np.linalg.cond(res.jac)
        except Exception:
            continue
        if not np.isfinite(cond) or cond > MAX_COND:
            continue
        loss = float(res.cost) / len(x)
        if best is None or loss < best[0]:
            best = (loss, res.x.copy())
    return best


def fit_window(y: np.ndarray) -> WindowFit:
    """y: window of prices/log-prices, oldest first; z-scored internally."""
    y = np.asarray(y, float)
    n = len(y)
    x = np.linspace(-1.0, 0.0, n)
    sd = y.std()
    if not np.isfinite(sd) or sd < 1e-12:
        return WindowFit("none", "none", np.inf, np.inf, (), {})
    z = (y - y.mean()) / sd

    losses, params_by_fam, raws = {}, {}, {}
    for name in FAMILY_NAMES:
        fam = FAMILIES[name]
        got = _fit_family(fam, x, z)
        if got is None:
            continue
        raw, p = got
        losses[name] = raw * (1.0 + COMPLEXITY_PENALTY * (fam.n_params - 2))
        raws[name] = raw
        params_by_fam[name] = p

    if not losses:
        return WindowFit("none", "none", np.inf, np.inf, (), {})
    best = min(losses, key=losses.get)
    if best != "linear" and "linear" in losses and \
            losses[best] >= LINEAR_TIEBREAK * losses["linear"]:
        best = "linear"
    return WindowFit(LABEL_MAP.get(best, best), best, raws[best], losses[best],
                     tuple(params_by_fam[best].tolist()), losses)
