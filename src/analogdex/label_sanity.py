"""Real-label sanity summaries for Q2."""
from __future__ import annotations

import math

import pandas as pd


def shannon_entropy(values: pd.Series) -> float:
    counts = values.value_counts(normalize=True)
    if counts.empty:
        return 0.0
    return float(-(counts * counts.map(math.log2)).sum())


def summarize_labels(sym: pd.DataFrame) -> dict:
    if sym.empty:
        return {
            "n_rows": 0,
            "none_rate": 1.0,
            "top_label": None,
            "top_label_frac": 0.0,
            "warn_single_label": False,
            "kill_none": True,
        }
    label_frac = sym["symbol"].value_counts(normalize=True)
    top_label = str(label_frac.index[0])
    top_frac = float(label_frac.iloc[0])
    none_rate = float((sym["symbol"] == "none").mean())
    return {
        "n_rows": int(len(sym)),
        "none_rate": none_rate,
        "top_label": top_label,
        "top_label_frac": top_frac,
        "warn_single_label": top_frac > 0.70,
        "kill_none": none_rate > 0.30,
    }


def entropy_by_ticker_slot(sym: pd.DataFrame) -> pd.DataFrame:
    if sym.empty:
        return pd.DataFrame(columns=["ticker", "anchor", "n", "entropy_bits", "top_label", "top_frac"])
    rows = []
    for (ticker, anchor), g in sym.groupby(["ticker", "anchor"], sort=True):
        frac = g["symbol"].value_counts(normalize=True)
        rows.append(
            {
                "ticker": ticker,
                "anchor": int(anchor),
                "n": int(len(g)),
                "entropy_bits": shannon_entropy(g["symbol"]),
                "top_label": str(frac.index[0]),
                "top_frac": float(frac.iloc[0]),
            }
        )
    return pd.DataFrame(rows)
