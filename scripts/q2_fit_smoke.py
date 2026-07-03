"""GATE Q2 smoke: full pipeline on SYNTHETIC data with a planted regularity.

Ticker AAA: the 3h window before anchor 48 is a rising logistic ramp, always
followed by +~40bp drift over the next 6 bars. Ticker BBB: pure noise.
PASS iff (1) the dictionary labels the planted windows as sigmoid-family >=50%,
(2) non-abstaining library forecasts at (AAA, anchor 48) hit the sign >=70%,
(3) a within-ticker symbol-shuffle placebo shows weaker signal than the real one.
No network, no market data; runtime ~1 min (it performs ~9k robust fits).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analogdex.baselines import shuffle_symbols_within_ticker
from analogdex.library import build_states, query
from analogdex.symbols import symbolize_panel, tercile_bounds

N_SESSIONS, LIB_DAYS = 70, 60
RAMP = 0.006
DRIFT = 0.0007
NOISE = 0.0005


def make_session(rng, planted: bool) -> np.ndarray:
    inc = rng.normal(0, NOISE, 78)
    if planted:
        xs = np.linspace(-1, 0, 36)
        ramp = RAMP / (1.0 + np.exp(-(xs + 0.4) / 0.08))
        inc[12:48] += np.diff(ramp, prepend=ramp[0])
        inc[48:54] += DRIFT
    logc = np.cumsum(inc)
    return 100.0 * np.exp(logc - logc[0])


def main() -> None:
    rng = np.random.default_rng(0)
    rows = []
    dates = pd.bdate_range("2030-01-01", periods=N_SESSIONS).date
    for tk, planted in [("AAA", True), ("BBB", False)]:
        for d in dates:
            c = make_session(rng, planted)
            for i, px in enumerate(c, start=1):
                rows.append({"ticker": tk, "session_date": d, "bar_idx": i, "close": px})
    bars = pd.DataFrame(rows)

    sym = symbolize_panel(bars)
    lib_mask = sym["session_date"] < dates[LIB_DAYS]
    planted_rows = sym[(sym.ticker == "AAA") & (sym.anchor == 48) & lib_mask]
    sig_frac = planted_rows["symbol"].isin(["sigmoid", "hinge"]).mean()

    bounds = tercile_bounds(sym.loc[lib_mask, "pen_loss"].to_numpy())
    st = build_states(sym, k=1, bounds=bounds)

    def run(states: pd.DataFrame) -> tuple[float, int]:
        hits = tot = 0
        for _, r in states[(states.ticker == "AAA") & (states.anchor == 48)
                           & (states.day_ord >= LIB_DAYS)].iterrows():
            f = query(states, r["state"], int(r["day_ord"]), h=6)
            if f.side != 0 and np.isfinite(r["fwd_6"]):
                tot += 1
                hits += int(np.sign(f.side) == np.sign(r["fwd_6"]))
        return (hits / tot if tot else float("nan")), tot

    hit, n = run(st)
    st_pl = build_states(shuffle_symbols_within_ticker(sym), k=1, bounds=bounds)
    hit_pl, n_pl = run(st_pl)

    print(f"planted sigmoid-label fraction: {sig_frac:.2f}")
    print(f"real    hit-rate: {hit:.2f} on n={n} trades")
    print(f"placebo hit-rate: {hit_pl if n_pl else float('nan'):.2f} on n={n_pl} trades")
    assert sig_frac >= 0.60, "GATE Q2 FAIL: dictionary missed the planted shape"
    assert n >= 5 and hit >= 0.70, "GATE Q2 FAIL: library did not exploit the analog"
    assert (n_pl == 0) or (hit >= hit_pl), "GATE Q2 FAIL: placebo as good as real"
    print("GATE Q2 SMOKE: PASS")


if __name__ == "__main__":
    main()
