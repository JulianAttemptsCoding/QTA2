"""Shared Q4/Q5 evaluation helpers for the registered AnalogDex study."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from analogdex.baselines import ar1_forecast, shuffle_symbols_within_ticker
from analogdex.costs import monthly_half_spread, per_side_cost
from analogdex.evals import hit_rate, information_coefficient
from analogdex.library import EMBARGO_DAYS, MIN_EFF_COUNT, P_ENTER, build_states

IN_SAMPLE_START = pd.Timestamp("2023-07-03").date()
IN_SAMPLE_END = pd.Timestamp("2025-06-30").date()
HOLDOUT_START = pd.Timestamp("2025-07-01").date()
HOLDOUT_END = pd.Timestamp("2026-06-30").date()
CONTEXT_TICKERS = {"SPY", "QQQ"}
HORIZONS = (6, 12, 24)
WINDOW_COLS = [f"w_{i:02d}" for i in range(36)]


def trial_count(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    return len(re.findall(r"^\|\s*\d+\s*\|", text, flags=re.MULTILINE))


def snapshot_path(manifest_path: Path, suffix: str) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry = next(f for f in manifest["files"] if f["relative_path"].endswith(suffix))
    return Path(entry["path"])


def normalize_session_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["session_date"] = pd.to_datetime(out["session_date"]).dt.date
    return out


def load_fit_artifacts(shard_dir: Path) -> pd.DataFrame:
    files = sorted(shard_dir.glob("fit_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no fit_*.parquet files under {shard_dir}")
    df = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
    df = normalize_session_dates(df)
    return df.sort_values(["ticker", "session_date", "anchor"]).reset_index(drop=True)


def load_knn_artifacts(shard_dir: Path) -> pd.DataFrame:
    files = sorted(shard_dir.glob("knn_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no knn_*.parquet files under {shard_dir}")
    df = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
    df = normalize_session_dates(df)
    return df.sort_values(["ticker", "session_date", "anchor"]).reset_index(drop=True)


def tradable_tickers(symbols: list[str]) -> list[str]:
    return [s for s in symbols if s not in CONTEXT_TICKERS]


def date_mask(df: pd.DataFrame, start, end) -> pd.Series:
    dates = pd.to_datetime(df["session_date"]).dt.date
    return (dates >= start) & (dates <= end)


def daily_ohlc_for_costs(daily: pd.DataFrame) -> pd.DataFrame:
    out = daily.rename(columns={"symbol": "ticker", "h": "high", "l": "low", "c": "close"}).copy()
    out["date"] = pd.to_datetime(out["t"]).dt.date
    return out[["ticker", "date", "high", "low", "close"]]


def build_cost_table(daily: pd.DataFrame) -> pd.DataFrame:
    rows = []
    d = daily_ohlc_for_costs(daily)
    for ticker, g in d.groupby("ticker", sort=True):
        panel = g.sort_values("date").set_index(pd.to_datetime(g.sort_values("date")["date"]))
        spreads = monthly_half_spread(panel[["high", "low", "close"]])
        for period, half in spreads.items():
            rows.append({"ticker": ticker, "month": str(period), "per_side_cost": per_side_cost(float(half))})
    return pd.DataFrame(rows)


def build_close_lookup(session_frame: pd.DataFrame) -> dict[tuple[str, object], dict[int, float]]:
    sf = normalize_session_dates(session_frame)
    out: dict[tuple[str, object], dict[int, float]] = {}
    for (ticker, day), g in sf.groupby(["ticker", "session_date"], sort=False):
        out[(ticker, day)] = {
            int(r.bar_idx): float(r.close)
            for r in g[["bar_idx", "close"]].itertuples(index=False)
            if np.isfinite(r.close) and float(r.close) > 0
        }
    return out


def momentum_signal(close_lookup: dict[tuple[str, object], dict[int, float]], ticker: str, day, anchor: int, h: int) -> float:
    closes = close_lookup.get((ticker, day))
    if not closes or anchor not in closes or (anchor - h) not in closes:
        return float("nan")
    return float(math.log(closes[anchor]) - math.log(closes[anchor - h]))


def restore_day_ord(states: pd.DataFrame, sym: pd.DataFrame) -> pd.DataFrame:
    day_map = sym[["session_date", "day_ord"]].drop_duplicates().set_index("session_date")["day_ord"]
    out = states.copy()
    out["day_ord"] = out["session_date"].map(day_map).astype(int)
    return out


def states_for_k(sym: pd.DataFrame, k: int, train_mask: np.ndarray, placebo: bool = False, seed: int = 7) -> pd.DataFrame:
    source = shuffle_symbols_within_ticker(sym, seed=seed) if placebo else sym
    bounds = tuple(np.percentile(sym.loc[train_mask & np.isfinite(sym["pen_loss"].to_numpy()), "pen_loss"], [33.3, 66.7]))
    return restore_day_ord(build_states(source, k=k, bounds=bounds), sym)


def _state_group_indices(states: pd.DataFrame, train_mask: np.ndarray, fwd_col: str) -> dict[object, np.ndarray]:
    good = train_mask & np.isfinite(states[fwd_col].to_numpy())
    groups: dict[object, list[int]] = {}
    state_values = states["state"].tolist()
    for idx in np.flatnonzero(good):
        groups.setdefault(state_values[idx], []).append(int(idx))
    return {k: np.asarray(v, dtype=int) for k, v in groups.items()}


def state_forecasts(states: pd.DataFrame, train_mask: np.ndarray, query_mask: np.ndarray, h: int, trial: str) -> pd.DataFrame:
    fwd_col = f"fwd_{h}"
    groups = _state_group_indices(states, train_mask, fwd_col)
    days = states["day_ord"].to_numpy(int)
    fwd = states[fwd_col].to_numpy(float)
    state_values = states["state"].tolist()
    rows = []
    base_cols = ["ticker", "session_date", "day_ord", "anchor"]
    for idx in np.flatnonzero(query_mask & np.isfinite(fwd)):
        refs = groups.get(state_values[idx])
        p_up = 0.5
        exp_ret = 0.0
        n_eff = 0.0
        side = 0
        if refs is not None:
            ok = days[refs] < int(days[idx]) - EMBARGO_DAYS
            refs = refs[ok]
            if len(refs):
                age = (int(days[idx]) - days[refs]).astype(float)
                weights = 0.5 ** (age / 60.0)
                sw = float(weights.sum())
                if sw > 0:
                    rr = fwd[refs]
                    n_eff = float(sw * sw / np.square(weights).sum())
                    p_up = float((weights * (rr > 0)).sum() / sw)
                    exp_ret = float((weights * rr).sum() / sw)
                    if n_eff >= MIN_EFF_COUNT:
                        if p_up >= P_ENTER:
                            side = 1
                        elif p_up <= 1.0 - P_ENTER:
                            side = -1
        row = states.iloc[idx][base_cols].to_dict()
        row.update({"h": h, "trial": trial, "signal": exp_ret, "p_up": p_up,
                    "n_eff": n_eff, "side": side, "realized": float(fwd[idx]),
                    "abstain": n_eff < MIN_EFF_COUNT})
        rows.append(row)
    return pd.DataFrame(rows)


def raw_knn_forecasts(knn: pd.DataFrame, train_mask: np.ndarray, query_mask: np.ndarray,
                      h: int = 12, k: int = 50, trial: str = "raw_knn") -> pd.DataFrame:
    fwd_col = f"fwd_{h}"
    base_train = knn[train_mask & np.isfinite(knn[fwd_col].to_numpy())].copy()
    queries = knn[query_mask & np.isfinite(knn[fwd_col].to_numpy())].copy()
    rows = []
    for qday, qg in queries.groupby("day_ord", sort=True):
        lib = base_train[base_train["day_ord"] < int(qday) - EMBARGO_DAYS]
        qx = qg[WINDOW_COLS].to_numpy(float)
        signal = np.full(len(qg), np.nan)
        if len(lib) >= k:
            tree = cKDTree(lib[WINDOW_COLS].to_numpy(float))
            _, idx = tree.query(qx, k=k, workers=-1)
            signal = lib[fwd_col].to_numpy(float)[idx].mean(axis=1)
        for pos, (_, r) in enumerate(qg.iterrows()):
            sig = float(signal[pos]) if np.isfinite(signal[pos]) else float("nan")
            rows.append({
                "ticker": r["ticker"], "session_date": r["session_date"], "day_ord": int(r["day_ord"]),
                "anchor": int(r["anchor"]), "h": h, "trial": trial, "signal": sig,
                "p_up": float("nan"), "n_eff": float(k if np.isfinite(sig) else 0.0),
                "side": int(np.sign(sig)) if np.isfinite(sig) and sig != 0 else 0,
                "realized": float(r[fwd_col]), "abstain": not np.isfinite(sig),
            })
    return pd.DataFrame(rows)


def baseline_forecasts(sym: pd.DataFrame, train_mask: np.ndarray, query_mask: np.ndarray,
                       h: int, kind: str, close_lookup: dict | None = None) -> pd.DataFrame:
    fwd_col = f"fwd_{h}"
    lib = sym[train_mask & np.isfinite(sym[fwd_col].to_numpy())]
    rows = []
    grouped = {
        key: g.sort_values("day_ord")[["day_ord", fwd_col]].to_numpy()
        for key, g in lib.groupby(["ticker", "anchor"], sort=False)
    }
    for _, r in sym[query_mask & np.isfinite(sym[fwd_col].to_numpy())].iterrows():
        signal = float("nan")
        if kind == "momentum":
            if close_lookup is None:
                raise ValueError("close_lookup required for momentum")
            signal = momentum_signal(close_lookup, r["ticker"], r["session_date"], int(r["anchor"]), h)
        elif kind == "hks":
            hist = grouped.get((r["ticker"], int(r["anchor"])))
            if hist is not None:
                vals = hist[(hist[:, 0] < int(r["day_ord"])) & (hist[:, 0] >= int(r["day_ord"]) - 5), 1]
                if len(vals):
                    signal = float(np.mean(vals))
        elif kind == "ar1":
            hist = grouped.get((r["ticker"], int(r["anchor"])))
            if hist is not None:
                vals = hist[hist[:, 0] < int(r["day_ord"]) - EMBARGO_DAYS, 1]
                signal = ar1_forecast(vals)
        else:
            raise ValueError(f"unknown baseline {kind}")
        rows.append({
            "ticker": r["ticker"], "session_date": r["session_date"], "day_ord": int(r["day_ord"]),
            "anchor": int(r["anchor"]), "h": h, "trial": kind, "signal": signal,
            "p_up": float("nan"), "n_eff": float("nan"),
            "side": int(np.sign(signal)) if np.isfinite(signal) and signal != 0 else 0,
            "realized": float(r[fwd_col]), "abstain": not np.isfinite(signal),
        })
    return pd.DataFrame(rows)


def enforce_nonoverlap(forecasts: pd.DataFrame, h: int) -> pd.DataFrame:
    if forecasts.empty:
        return forecasts.copy()
    f = forecasts.sort_values(["ticker", "session_date", "anchor"]).copy()
    selected = []
    last_exit: dict[tuple[str, object], int] = {}
    for idx, r in f.iterrows():
        if int(r.get("side", 0)) == 0:
            continue
        key = (r["ticker"], r["session_date"])
        if int(r["anchor"]) > last_exit.get(key, -1):
            selected.append(idx)
            last_exit[key] = int(r["anchor"]) + h
    return f.loc[selected].copy()


def _cost_lookup(costs: pd.DataFrame) -> dict[tuple[str, str], float]:
    return {(r.ticker, r.month): float(r.per_side_cost) for r in costs.itertuples(index=False)}


def score_forecasts(forecasts: pd.DataFrame, costs: pd.DataFrame, tradables: list[str],
                    all_dates: list, h: int, trial: str) -> tuple[dict, pd.Series]:
    if forecasts.empty:
        daily = pd.Series(0.0, index=pd.Index(all_dates, name="session_date"))
        return _empty_score(trial, h), daily
    f = forecasts[forecasts["ticker"].isin(tradables)].copy()
    finite_signal = np.isfinite(f["signal"].to_numpy(float)) & ~f["abstain"].to_numpy(bool)
    finite_realized = np.isfinite(f["realized"].to_numpy(float))
    ic = information_coefficient(f.loc[finite_signal & finite_realized, "signal"].to_numpy(float),
                                 f.loc[finite_signal & finite_realized, "realized"].to_numpy(float))
    trades = enforce_nonoverlap(f[finite_realized], h)
    lookup = _cost_lookup(costs)
    if len(trades):
        months = pd.PeriodIndex(pd.to_datetime(trades["session_date"]), freq="M").astype(str)
        c = np.array([lookup.get((tk, mo), per_side_cost(0.0)) for tk, mo in zip(trades["ticker"], months)], dtype=float)
        gross = trades["side"].to_numpy(float) * trades["realized"].to_numpy(float)
        net = gross - 2.0 * c
        trades = trades.assign(gross_ret=gross, net_ret=net)
        hit = hit_rate(trades["side"].to_numpy(float), trades["realized"].to_numpy(float))
        td = trades.groupby(["session_date", "ticker"])[["gross_ret", "net_ret"]].sum().reset_index()
        daily_net = (td.groupby("session_date")["net_ret"].sum() / max(len(tradables), 1)).reindex(all_dates, fill_value=0.0)
        daily_gross = (td.groupby("session_date")["gross_ret"].sum() / max(len(tradables), 1)).reindex(all_dates, fill_value=0.0)
    else:
        hit = 0.5
        daily_net = pd.Series(0.0, index=pd.Index(all_dates, name="session_date"))
        daily_gross = daily_net.copy()
    net_sharpe = annualized_sharpe(daily_net.to_numpy(float))
    gross_sharpe = annualized_sharpe(daily_gross.to_numpy(float))
    score = {
        "trial": trial,
        "h": h,
        "rows": int(len(f)),
        "signals": int(finite_signal.sum()),
        "abstain_rate": float(1.0 - finite_signal.mean()) if len(finite_signal) else 1.0,
        "trades": int(len(trades)),
        "ic": float(ic),
        "hit": float(hit),
        "gross_sharpe": float(gross_sharpe),
        "net_sharpe": float(net_sharpe),
        "gross_total_return": total_return(daily_gross.to_numpy(float)),
        "net_total_return": total_return(daily_net.to_numpy(float)),
    }
    return score, daily_net


def _empty_score(trial: str, h: int) -> dict:
    return {"trial": trial, "h": h, "rows": 0, "signals": 0, "abstain_rate": 1.0,
            "trades": 0, "ic": 0.0, "hit": 0.5, "gross_sharpe": 0.0,
            "net_sharpe": 0.0, "gross_total_return": 0.0, "net_total_return": 0.0}


def annualized_sharpe(daily_returns: np.ndarray) -> float:
    r = np.asarray(daily_returns, float)
    if len(r) < 2 or float(np.std(r, ddof=1)) <= 1e-18:
        return 0.0
    return float(np.sqrt(252.0) * np.mean(r) / np.std(r, ddof=1))


def total_return(daily_returns: np.ndarray) -> float:
    r = np.asarray(daily_returns, float)
    return float(np.prod(1.0 + r) - 1.0) if len(r) else 0.0


def skew_kurtosis(values: np.ndarray) -> tuple[float, float]:
    v = np.asarray(values, float)
    if len(v) < 3:
        return 0.0, 3.0
    sd = float(np.std(v, ddof=0))
    if sd <= 1e-18:
        return 0.0, 3.0
    z = (v - float(np.mean(v))) / sd
    return float(np.mean(z ** 3)), float(np.mean(z ** 4))
