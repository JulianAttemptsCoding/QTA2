"""Non-deep sequence-persistence model over fitted shape symbols.

This module keeps the user's "LSTM-like memory" idea, but implements it as a
finite-memory empirical transition library:

state = (anchor slot, last m fitted symbols, current fit-loss bin)

Forecasts are recency-weighted conditional distributions with point-in-time
embargo and progressive backoff to shorter suffixes when the exact state is too
sparse. There is no neural-network training path here.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterable

import numpy as np
import pandas as pd

from analogdex.study_eval import daily_ohlc_for_costs, total_return


@dataclass(frozen=True)
class ShapeTransitionParams:
    memory: int
    horizon: int
    half_life_days: float
    min_eff_count: float
    p_enter: float
    min_abs_signal: float
    loss_bins: int = 3
    embargo_days: int = 1

    @property
    def trial_name(self) -> str:
        return (
            f"seq_m{self.memory}_h{self.horizon}_hl{int(self.half_life_days)}"
            f"_ne{int(self.min_eff_count)}_p{int(round(self.p_enter * 100))}"
            f"_edge{int(round(self.min_abs_signal * 10000))}bp"
        )


@dataclass(frozen=True)
class WeightedOutcome:
    p_up: float
    exp_ret: float
    n_eff: float


def iter_param_grid(grid: dict) -> Iterable[ShapeTransitionParams]:
    keys = ["memory", "horizons_bars", "half_life_days", "min_eff_count", "p_enter", "min_abs_signal"]
    values = [grid[k] for k in keys]
    for memory, horizon, half_life, min_eff, p_enter, min_edge in product(*values):
        yield ShapeTransitionParams(
            memory=int(memory),
            horizon=int(horizon),
            half_life_days=float(half_life),
            min_eff_count=float(min_eff),
            p_enter=float(p_enter),
            min_abs_signal=float(min_edge),
            loss_bins=int(grid.get("loss_bins", 3)),
            embargo_days=int(grid.get("embargo_days", 1)),
        )


def active_tradables(
    session_frame: pd.DataFrame,
    tradables: list[str],
    start,
    end,
    min_sessions: int,
) -> list[str]:
    sf = session_frame.copy()
    sf["session_date"] = pd.to_datetime(sf["session_date"]).dt.date
    start_d = pd.Timestamp(start).date()
    end_d = pd.Timestamp(end).date()
    mask = sf["ticker"].isin(tradables) & (sf["session_date"] >= start_d) & (sf["session_date"] <= end_d)
    counts = sf.loc[mask, ["ticker", "session_date"]].drop_duplicates().groupby("ticker").size()
    return [t for t in tradables if int(counts.get(t, 0)) >= min_sessions]


def loss_edges(pen_losses: np.ndarray, n_bins: int) -> np.ndarray:
    vals = np.asarray(pen_losses, float)
    vals = vals[np.isfinite(vals)]
    if n_bins < 2:
        return np.array([], dtype=float)
    if len(vals) < max(10, n_bins * 5):
        raise ValueError("not enough finite penalized losses to fit loss bins")
    qs = [100.0 * i / n_bins for i in range(1, n_bins)]
    return np.percentile(vals, qs)


def add_day_ord(sym: pd.DataFrame) -> pd.DataFrame:
    out = sym.copy()
    out["session_date"] = pd.to_datetime(out["session_date"]).dt.date
    if "day_ord" not in out.columns:
        out["day_ord"] = pd.factorize(out["session_date"].astype(str).to_numpy(), sort=True)[0]
    return out


def prepare_sequence_frame(
    sym: pd.DataFrame,
    memory: int,
    edges: np.ndarray,
) -> pd.DataFrame:
    if memory < 1:
        raise ValueError("memory must be >= 1")
    df = add_day_ord(sym).sort_values(["ticker", "session_date", "anchor"]).reset_index(drop=True)
    pen = df["pen_loss"].to_numpy(float)
    bins = np.searchsorted(edges, pen, side="right").astype(int)
    bins[~np.isfinite(pen)] = len(edges)
    df["loss_bin"] = bins
    grouped = df.groupby("ticker", sort=False)["symbol"]
    for lag in range(1, memory):
        df[f"symbol_lag_{lag}"] = grouped.shift(lag).fillna("BOS")
    df["state_d0"] = [(int(anchor),) for anchor in df["anchor"].to_numpy()]
    for depth in range(1, memory + 1):
        states = []
        for row in df.itertuples(index=False):
            symbols = []
            for lag in range(depth - 1, 0, -1):
                symbols.append(str(getattr(row, f"symbol_lag_{lag}")))
            symbols.append(str(row.symbol))
            states.append((int(row.anchor), *symbols, int(row.loss_bin)))
        df[f"state_d{depth}"] = states
    next_symbol = df.groupby("ticker", sort=False)["symbol"].shift(-1)
    df["next_symbol"] = next_symbol
    df["next_symbol_changed"] = next_symbol.notna() & (next_symbol != df["symbol"])
    return df


def fit_loss_edges_from_history(sym: pd.DataFrame, backtest_start, n_bins: int) -> np.ndarray:
    df = add_day_ord(sym)
    start_d = pd.Timestamp(backtest_start).date()
    hist = df[pd.to_datetime(df["session_date"]).dt.date < start_d]
    return loss_edges(hist["pen_loss"].to_numpy(float), n_bins=n_bins)


def _build_group_index(frame: pd.DataFrame, state_col: str, fwd_col: str) -> dict[object, np.ndarray]:
    fwd = frame[fwd_col].to_numpy(float)
    days = frame["day_ord"].to_numpy(int)
    states = frame[state_col].tolist()
    groups: dict[object, list[int]] = {}
    for idx in np.flatnonzero(np.isfinite(fwd)):
        groups.setdefault(states[int(idx)], []).append(int(idx))
    out: dict[object, np.ndarray] = {}
    for key, vals in groups.items():
        arr = np.asarray(vals, dtype=int)
        order = np.argsort(days[arr], kind="mergesort")
        out[key] = arr[order]
    return out


def _weighted_outcome(
    refs: np.ndarray | None,
    query_day_ord: int,
    days: np.ndarray,
    fwd: np.ndarray,
    params: ShapeTransitionParams,
) -> WeightedOutcome | None:
    if refs is None or len(refs) == 0:
        return None
    ref_days = days[refs]
    n_allowed = int(np.searchsorted(ref_days, query_day_ord - params.embargo_days, side="left"))
    if n_allowed <= 0:
        return None
    use = refs[:n_allowed]
    age = (query_day_ord - days[use]).astype(float)
    weights = 0.5 ** (age / params.half_life_days)
    sw = float(weights.sum())
    if sw <= 0:
        return None
    realized = fwd[use]
    n_eff = float(sw * sw / np.square(weights).sum())
    return WeightedOutcome(
        p_up=float((weights * (realized > 0.0)).sum() / sw),
        exp_ret=float((weights * realized).sum() / sw),
        n_eff=n_eff,
    )


def sequence_forecasts(
    sym: pd.DataFrame,
    params: ShapeTransitionParams,
    backtest_start,
    backtest_end,
    tradables: list[str],
    edges: np.ndarray | None = None,
) -> pd.DataFrame:
    fwd_col = f"fwd_{params.horizon}"
    if fwd_col not in sym.columns:
        raise ValueError(f"missing horizon column {fwd_col}")
    if edges is None:
        edges = fit_loss_edges_from_history(sym, backtest_start, params.loss_bins)
    frame = prepare_sequence_frame(sym, params.memory, edges)
    days = frame["day_ord"].to_numpy(int)
    fwd = frame[fwd_col].to_numpy(float)
    group_index = {
        depth: _build_group_index(frame, f"state_d{depth}", fwd_col)
        for depth in range(params.memory + 1)
    }
    start_d = pd.Timestamp(backtest_start).date()
    end_d = pd.Timestamp(backtest_end).date()
    dates = pd.to_datetime(frame["session_date"]).dt.date
    query_mask = (
        (dates >= start_d)
        & (dates <= end_d)
        & frame["ticker"].isin(tradables)
        & np.isfinite(fwd)
    ).to_numpy()
    rows = []
    state_values = {depth: frame[f"state_d{depth}"].tolist() for depth in range(params.memory + 1)}
    for idx in np.flatnonzero(query_mask):
        chosen: tuple[int, WeightedOutcome] | None = None
        best_seen: tuple[int, WeightedOutcome] | None = None
        for depth in range(params.memory, -1, -1):
            state = state_values[depth][int(idx)]
            outcome = _weighted_outcome(group_index[depth].get(state), int(days[idx]), days, fwd, params)
            if outcome is None:
                continue
            best_seen = (depth, outcome)
            if outcome.n_eff >= params.min_eff_count:
                chosen = (depth, outcome)
                break
        if chosen is None:
            chosen = best_seen
        if chosen is None:
            depth = -1
            outcome = WeightedOutcome(0.5, 0.0, 0.0)
        else:
            depth, outcome = chosen
        side = 0
        abstain = outcome.n_eff < params.min_eff_count
        if not abstain:
            if outcome.p_up >= params.p_enter and outcome.exp_ret >= params.min_abs_signal:
                side = 1
            elif outcome.p_up <= 1.0 - params.p_enter and outcome.exp_ret <= -params.min_abs_signal:
                side = -1
        r = frame.iloc[int(idx)]
        rows.append(
            {
                "ticker": r["ticker"],
                "session_date": r["session_date"],
                "day_ord": int(r["day_ord"]),
                "anchor": int(r["anchor"]),
                "h": params.horizon,
                "trial": params.trial_name,
                "signal": outcome.exp_ret,
                "p_up": outcome.p_up,
                "n_eff": outcome.n_eff,
                "side": side,
                "realized": float(r[fwd_col]),
                "abstain": bool(abstain),
                "state_depth": int(depth),
                "confidence": float(np.sqrt(max(outcome.n_eff, 0.0)) * abs(outcome.p_up - 0.5)),
            }
        )
    return pd.DataFrame(rows)


def transition_outcome_summary(frame: pd.DataFrame, horizon: int) -> pd.DataFrame:
    fwd_col = f"fwd_{horizon}"
    needed = frame[np.isfinite(frame[fwd_col].to_numpy(float)) & frame["next_symbol"].notna()].copy()
    if needed.empty:
        return pd.DataFrame(
            columns=["anchor", "symbol", "loss_bin", "next_symbol", "n", "p_up", "mean_fwd", "next_change_rate"]
        )
    grouped = needed.groupby(["anchor", "symbol", "loss_bin", "next_symbol"], sort=True)
    out = grouped.agg(
        n=(fwd_col, "size"),
        p_up=(fwd_col, lambda s: float((s.to_numpy(float) > 0.0).mean())),
        mean_fwd=(fwd_col, "mean"),
        next_change_rate=("next_symbol_changed", "mean"),
    ).reset_index()
    return out.sort_values(["n", "anchor", "symbol"], ascending=[False, True, True]).reset_index(drop=True)


def equal_initial_weight_buy_hold_daily(
    daily: pd.DataFrame,
    tradables: list[str],
    start,
    end,
) -> pd.Series:
    d = daily_ohlc_for_costs(daily)
    start_d = pd.Timestamp(start).date()
    end_d = pd.Timestamp(end).date()
    d = d[(d["ticker"].isin(tradables)) & (d["date"] >= start_d) & (d["date"] <= end_d)].copy()
    if d.empty:
        return pd.Series(dtype=float, name="buy_hold")
    pivot = d.pivot_table(index="date", columns="ticker", values="close", aggfunc="last").sort_index()
    pivot = pivot.ffill()
    if pivot.empty:
        return pd.Series(dtype=float, name="buy_hold")
    start_prices = pivot.iloc[0].dropna()
    if start_prices.empty:
        return pd.Series(0.0, index=pivot.index, name="buy_hold")
    portfolio_value = pivot[start_prices.index].divide(start_prices, axis=1).mean(axis=1)
    daily_ret = portfolio_value.pct_change().replace([np.inf, -np.inf], np.nan).fillna(0.0)
    daily_ret.name = "buy_hold"
    return daily_ret


def buy_hold_score(daily_returns: pd.Series) -> dict:
    arr = daily_returns.to_numpy(float)
    if len(arr) < 2 or float(np.std(arr, ddof=1)) <= 1e-18:
        sharpe = 0.0
    else:
        sharpe = float(np.sqrt(252.0) * np.mean(arr) / np.std(arr, ddof=1))
    return {
        "trial": "equal_weight_buy_hold",
        "h": 0,
        "rows": int(len(arr)),
        "signals": int(len(arr)),
        "abstain_rate": 0.0,
        "trades": 0,
        "ic": 0.0,
        "hit": 0.5,
        "gross_sharpe": sharpe,
        "net_sharpe": sharpe,
        "gross_total_return": total_return(arr),
        "net_total_return": total_return(arr),
    }
