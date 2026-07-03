from pathlib import Path

import numpy as np
import pandas as pd

from analogdex.baselines import (ar1_forecast, hks_forecast, knn_raw_forecast,
                                 momentum_forecast, shuffle_symbols_within_ticker,
                                 znorm)
from analogdex.infra import RunManifest


def test_momentum_on_linear_ramp():
    key = ("AAA", "2024-01-02")
    closes = np.exp(0.001 * np.arange(78))
    f = momentum_forecast({key: closes}, "AAA", "2024-01-02", anchor=48, h=6)
    assert abs(f - 0.006) < 1e-9


def test_hks_uses_prior_five_same_slot_days():
    rows = [{"ticker": "AAA", "anchor": 48, "day_ord": d,
             "fwd_6": 0.01 if d % 2 == 0 else -0.01} for d in range(10)]
    df = pd.DataFrame(rows)
    f = hks_forecast(df, "AAA", day_ord=10, anchor=48, h=6)   # days 5..9
    assert abs(f - (0.01 * 2 - 0.01 * 3) / 5) < 1e-12


def test_ar1_and_knn_and_shuffle():
    rng = np.random.default_rng(5)
    s = [0.0]
    for _ in range(400):
        s.append(0.6 * s[-1] + rng.normal(0, 0.1))
    assert np.isfinite(ar1_forecast(np.asarray(s)))

    q = znorm(np.sin(np.linspace(0, 3, 36)))
    windows = np.vstack([q] * 80 + [znorm(rng.normal(0, 1, 36)) for _ in range(80)])
    fwds = np.array([0.02] * 80 + [-0.05] * 80)
    day_ords = np.arange(160) // 4
    f = knn_raw_forecast(windows, fwds, day_ords, q, q_day_ord=100, k=50)
    assert abs(f - 0.02) < 1e-9

    sym = pd.DataFrame({"ticker": ["AAA"] * 6 + ["BBB"] * 6,
                        "symbol": list("abcdef") + list("uvwxyz")})
    sh = shuffle_symbols_within_ticker(sym)
    assert sorted(sh[sh.ticker == "AAA"].symbol) == list("abcdef")
    assert sorted(sh[sh.ticker == "BBB"].symbol) == list("uvwxyz")


def test_manifest_roundtrip(tmp_path: Path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("run_id: x\n")
    m = RunManifest.create("x", "Q2", cfg, persona_bank_hash="n/a",
                           prompt_hashes={}, model_ids=[], seed=1)
    p = m.write(tmp_path)
    assert p.exists() and "config_sha256" in p.read_text()
