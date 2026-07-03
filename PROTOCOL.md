# PROTOCOL.md — Pre-registered falsification protocol, v1.1
# (function-dictionary / analog-library medium-frequency idea)

Registered BEFORE any market data is touched. The four PASS criteria in §6 are
frozen: they may not be edited after Q0; genuine impossibilities are handled via
dated addenda in §8, never by weakening §6. Expected outcome, stated up front:
NULL. A null here is decisive evidence, not a shrug — that is the point of the
study. Nothing in this repository is investment advice.

## 1. Hypothesis under test (the user's idea, made falsifiable)

H1: The identity and quality of the best-fitting parametric curve over the recent
intraday price window ("function symbol"), tracked as a short symbol history,
carries exploitable information about the sign of the next 30–120 minutes of
returns, net of realistic transaction costs, beyond what trivial alternatives
(momentum, AR(1), time-of-day periodicity, raw shape matching) already capture.

## 2. Data and universe (registered)

- 5-minute regular-hours bars, Alpaca (free plan; feed verified at gate Q0), plus
  daily OHLC for spread estimation.
- Universe: top 18 US common stocks by median daily dollar volume over the
  pre-sample window 2023-01-03→2023-06-30, plus SPY and QQQ as context/benchmark
  only (never traded). Rule details: `src/analogdex/data/universe.py`.
- In-sample: 2023-07-03→2025-06-30. Holdout: 2025-07-01→2026-06-30, touched
  exactly once by `scripts/q5_holdout_once.py`.

## 3. Feature construction (registered; constants in configs/dictionary.yaml)

- Window W=36 bars (3 h), same-session only, right edge = decision time
  (the "center of the function is always on t = now").
- Robust fit (Huber, box-bounded, deterministic multi-starts, Jacobian-condition
  validity) of 7 families: linear, exponential, logistic, gompertz, power_shift
  ((x−a)^n−b incl. roots via n∈[0.5,3]), sine (period 20–180 min), hinge (ReLU).
- Symbol = penalized-loss argmin with a linear tie-break (complexity penalty
  0.05/extra-param; nonlinear must beat linear by >10%); logistic and gompertz
  map to one output label "sigmoid" (§8 A-6). Loss recorded; tercile is a
  TRAIN-split artifact.
- Anchors: bars {36, 48, 60, 72} of each ≥70-bar session; the anchor slot is part
  of the state (explicit time-of-day control).
- State = (anchor slot, last k symbols on the anchor grid, loss tercile of the
  newest symbol), k ∈ {1, 2, 3}.

## 4. Forecast rule (registered)

Point-in-time pooled cross-ticker library; occurrences usable at query day q iff
their session day < q − 1 (1-day embargo). Exponential recency weight, half-life
60 trading days. Abstain unless N_eff ≥ 30. Enter long if weighted P(up) ≥ 0.55,
short if ≤ 0.45; hold exactly h bars, h ∈ {6, 12, 24}; always flat at the close
(no overnight risk anywhere). Equal notional per ticker; non-overlapping per
ticker. The ONLY weighting is the recency kernel (§8 A-4).

## 5. Validation, costs, and accounting (registered)

- CPCV: 6 contiguous day-groups over the in-sample, all C(6,2)=15 splits;
  purge = forward-window overlap, embargo = 1 day; terciles and library rebuilt
  per train split. Winner = the single (k, h) with the best median net Sharpe
  across splits; only the winner advances to the holdout.
- Costs: per side = monthly Corwin–Schultz half-spread (overnight-adjusted,
  negatives truncated, floor 0.5 bp) + 0.1 bp fees; a zero-cost column is always
  reported so failure is attributable (costs vs no signal).
- Multiplicity: every selectable configuration is one registered trial in
  docs/TRIALS.md (n = 13; §7). DSR uses that count and the cross-trial SR
  variance from the CV stage. The placebo is a validity check, never selectable.

## 6. PASS criteria (all four required, evaluated once, on the holdout year)

1. Pooled holdout IC of the winner's forecast > 0 with a circular block-bootstrap
   (10-day blocks, 2000 reps) 95% CI excluding 0.
2. Diebold–Mariano: the winner beats BOTH momentum and AR(1) at p < 0.05.
3. Net-of-cost long/short Sharpe over the holdout with DSR ≥ 0.95 at n_trials=13.
4. Net-of-cost total return ≥ SPY buy-and-hold over the same holdout window.

PASS on all four ⇒ idea revived; escalate to a fresh-OOS research plan.
FAIL on any ⇒ verdict PARKED-CONFIRMED; the study is archived as evidence.
Either verdict is a successful completion of this protocol.

## 7. Registered trials (ledger: docs/TRIALS.md; 13 rows, frozen)

Rows 1–9: dictionary configs (k ∈ {1,2,3}) × (h ∈ {6,12,24}).
Row 10: raw-shape k-NN control (z-normalized window distance, k=50, h=12) — the
"does function-labeling add anything over direct shape matching" test.
Rows 11–13: momentum, AR(1), HKS same-slot periodicity (each at the winner's h
for DM; counted as trials out of conservatism).

## 8. Amendment log (design decisions made pre-data, with reasons)

- A-1 Universe/resolution: 20 liquid megacaps at 5-min replaces "5 tickers at
  1-min". Sub-hour reversal in the data is liquidity noise and bid-ask bounce
  (Heston–Korajczyk–Sadka 2010); 5 names give no cross-sectional power; megacap
  spreads give the idea its best net-of-cost shot.
- A-2 tan and inverse families EXCLUDED: poles inside the window make the fits
  unidentifiable on noisy data, so their labels would be noise.
- A-3 W=36 same-session windows with hourly anchors (original sketch said 60
  bars): a 60-bar window cannot coexist with a 24-bar forward horizon inside a
  78-bar session; the anchor slot enters the state as the time-of-day control.
- A-4 LSTM / MIP / LP / AHP weighting layers are excluded: AHP is subjective
  pairwise weighting with no place in a data-driven pipeline; learned
  re-weightings multiply the registered trial count; and if the raw conditional
  distributions carry nothing, re-weighting them cannot create information.
  The one sanctioned future extension is ridge on state indicators — as NEW
  registered trials in a NEW protocol version.
- A-5 Pooled cross-ticker library (the "rest of the market's data" reading of
  the idea); per-ticker libraries are reported as robustness only.
- A-6 logistic + gompertz merge to one "sigmoid" label: shape twins that are not
  reliably separable on 36 noisy points (classic growth-curve identifiability);
  the smoke test measured the label split halving state occupancy for zero
  informational gain.
- A-7 hinge (ReLU ramp) family ADDED in well-posed 3-parameter form, honoring
  the ReLU item in the original idea list.
