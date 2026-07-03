import numpy as np

from analogdex.fitting import fit_window
from analogdex.funcs import FAMILIES, FAMILY_NAMES


def test_families_finite_and_bounded_on_grid():
    x = np.linspace(-1, 0, 36)
    for name in FAMILY_NAMES:
        fam = FAMILIES[name]
        mid = (fam.lo + fam.hi) / 2.0
        y = fam.predict(mid, x)
        assert np.all(np.isfinite(y)), name
        for s in fam.starts:
            assert np.all(s >= fam.lo - 1e-12) and np.all(s <= fam.hi + 1e-12), name


def test_logistic_recovered_on_sigmoid_data():
    x = np.linspace(-1, 0, 36)
    truth = 2.0 / (1.0 + np.exp(-(x + 0.4) / 0.08))
    hits = 0
    for seed in range(20):
        rng = np.random.default_rng(seed)
        y = truth + rng.normal(0, 0.10, 36)
        if fit_window(y).symbol == "sigmoid":
            hits += 1
    assert hits >= 14, hits


def test_linear_recovered_and_parsimony_on_noise():
    x = np.linspace(-1, 0, 36)
    lin_hits = noise_lin = 0
    for seed in range(20):
        rng = np.random.default_rng(100 + seed)
        if fit_window(1.0 + 2.0 * x + rng.normal(0, 0.10, 36)).symbol == "linear":
            lin_hits += 1
        if fit_window(rng.normal(0, 1.0, 36)).symbol == "linear":
            noise_lin += 1
    assert lin_hits >= 16, lin_hits
    assert noise_lin >= 14, noise_lin


def test_clean_sine_and_hinge_identified():
    x = np.linspace(-1, 0, 36)
    rng = np.random.default_rng(0)
    y_sin = 1.0 * np.sin(2 * np.pi * (x - 0.1) / 0.5) + rng.normal(0, 0.02, 36)
    assert fit_window(y_sin).symbol == "sine"
    y_h = 3.0 * np.maximum(0.0, x + 0.4) + rng.normal(0, 0.02, 36)
    assert fit_window(y_h).symbol in {"hinge", "power_shift"}
    assert fit_window(y_h).family in {"hinge", "power_shift"}


def test_degenerate_window_is_none():
    assert fit_window(np.ones(36)).symbol == "none"
