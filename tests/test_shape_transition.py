import json
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from analogdex.shape_transition import (
    ShapeTransitionParams,
    buy_hold_score,
    equal_initial_weight_buy_hold_daily,
    fit_loss_edges_from_history,
    prepare_sequence_frame,
    sequence_forecasts,
    transition_outcome_summary,
)


def _sym(days=70, symbols=("linear",)):
    rows = []
    dates = pd.bdate_range("2024-01-02", periods=days)
    for i, day in enumerate(dates):
        sym = symbols[i % len(symbols)]
        rows.append(
            {
                "ticker": "AAA",
                "session_date": day.date(),
                "anchor": 48,
                "symbol": sym,
                "pen_loss": 0.1 + 0.001 * (i % 5),
                "close": 100.0 + i,
                "fwd_6": 0.001,
                "fwd_12": 0.002 if i < 45 else -0.002,
                "fwd_24": 0.003,
            }
        )
    return pd.DataFrame(rows)


def test_sequence_forecast_is_point_in_time_and_selects_side():
    sym = _sym()
    params = ShapeTransitionParams(
        memory=2,
        horizon=12,
        half_life_days=60,
        min_eff_count=5,
        p_enter=0.57,
        min_abs_signal=0.0005,
    )
    fc = sequence_forecasts(sym, params, "2024-02-20", "2024-02-23", ["AAA"])
    assert not fc.empty
    first = fc.iloc[0]
    assert first["n_eff"] >= 5
    assert first["p_up"] == 1.0
    assert first["side"] == 1


def test_sequence_backoff_reaches_anchor_state_when_exact_state_sparse():
    sym = _sym(days=80, symbols=("linear", "sine", "hinge", "sigmoid"))
    params = ShapeTransitionParams(
        memory=3,
        horizon=12,
        half_life_days=60,
        min_eff_count=10,
        p_enter=0.57,
        min_abs_signal=0.0001,
    )
    fc = sequence_forecasts(sym, params, "2024-03-01", "2024-03-05", ["AAA"])
    assert not fc.empty
    assert fc["state_depth"].min() == 0
    assert fc["n_eff"].max() >= 10


def test_loss_edges_are_fit_from_pre_backtest_history_only():
    sym = _sym(days=40)
    sym.loc[pd.to_datetime(sym["session_date"]) >= pd.Timestamp("2024-02-01"), "pen_loss"] = 999.0
    edges = fit_loss_edges_from_history(sym, "2024-02-01", 3)
    assert edges.max() < 1.0


def test_transition_summary_records_next_symbol_and_forward_outcome():
    sym = _sym(days=20, symbols=("linear", "sine"))
    edges = np.array([0.101, 0.103])
    frame = prepare_sequence_frame(sym, memory=2, edges=edges)
    summary = transition_outcome_summary(frame, horizon=12)
    assert {"anchor", "symbol", "loss_bin", "next_symbol", "n", "p_up", "mean_fwd"}.issubset(summary.columns)
    assert set(summary["next_symbol"]) == {"linear", "sine"}


def test_equal_weight_buy_hold_uses_initial_weights():
    daily = pd.DataFrame(
        [
            {"symbol": "AAA", "t": "2024-01-02T00:00:00Z", "h": 10, "l": 9, "c": 10},
            {"symbol": "BBB", "t": "2024-01-02T00:00:00Z", "h": 20, "l": 19, "c": 20},
            {"symbol": "AAA", "t": "2024-01-03T00:00:00Z", "h": 20, "l": 19, "c": 20},
            {"symbol": "BBB", "t": "2024-01-03T00:00:00Z", "h": 20, "l": 19, "c": 20},
        ]
    )
    ret = equal_initial_weight_buy_hold_daily(daily, ["AAA", "BBB"], "2024-01-02", "2024-01-03")
    score = buy_hold_score(ret)
    assert abs(score["net_total_return"] - 0.5) < 1e-12


def test_vertex_worker_adds_day_ord_before_baselines(tmp_path, monkeypatch):
    worker_path = Path(__file__).resolve().parents[1] / "scripts" / "shape_transition_vertex_worker.py"
    spec = importlib.util.spec_from_file_location("shape_transition_vertex_worker_under_test", worker_path)
    worker = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(worker)

    dates = pd.bdate_range("2024-01-02", periods=38)
    sym_rows = []
    session_rows = []
    daily_rows = []
    for i, day in enumerate(dates):
        day_date = day.date()
        sym_rows.append(
            {
                "ticker": "AAA",
                "session_date": day_date,
                "anchor": 48,
                "symbol": "linear" if i % 2 else "sine",
                "pen_loss": 0.1 + 0.001 * (i % 7),
                "close": 100.0 + i,
                "fwd_12": 0.001 if i % 3 else -0.001,
                "fwd_24": 0.002 if i % 4 else -0.002,
            }
        )
        for bar_idx, close in [(24, 99.0 + i), (36, 100.0 + i), (48, 101.0 + i)]:
            session_rows.append({"ticker": "AAA", "session_date": day_date, "bar_idx": bar_idx, "close": close})
        daily_rows.append(
            {
                "symbol": "AAA",
                "t": day.isoformat(),
                "h": 102.0 + i,
                "l": 98.0 + i,
                "c": 101.0 + i,
            }
        )

    snap = tmp_path / "snapshot"
    out = tmp_path / "out"
    snap.mkdir()
    cfg = {
        "experiment": {
            "name": "unit",
            "start": "2024-01-02",
            "backtest_start": "2024-02-15",
            "end": "2024-02-23",
            "timeframe": "5Min",
            "context_only": [],
        },
        "model_grid": {
            "memory": [2],
            "horizons_bars": [12],
            "half_life_days": [45],
            "min_eff_count": [2],
            "p_enter": [0.55],
            "min_abs_signal": [0.0],
            "loss_bins": 3,
            "embargo_days": 1,
        },
        "scoring": {"min_backtest_sessions_per_ticker": 2},
    }
    (snap / "config_resolved.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    (snap / "universe.json").write_text(
        json.dumps({"run_id": "unit", "traded_symbols": ["AAA"], "context_only": []}),
        encoding="utf-8",
    )
    pd.DataFrame(session_rows).to_parquet(snap / "session_frame.parquet", index=False)
    pd.DataFrame(daily_rows).to_parquet(snap / "daily_ohlc.parquet", index=False)
    monkeypatch.setattr(worker, "symbolize_parallel", lambda session_frame, fit_workers: pd.DataFrame(sym_rows))

    summary = worker.run_backtest(snap, out, fit_workers=1)
    assert summary["symbolized_rows"] == len(sym_rows)
    assert (out / "scores.csv").exists()
    assert "day_ord" in pd.read_parquet(out / "symbolized.parquet").columns
