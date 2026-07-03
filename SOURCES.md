# SOURCES.md — Annotated bibliography

Compiled 2026-07-03 from primary sources. Each entry: what it is → what it pins
down in this design.

## A. The idea's home literature (pattern/analog forecasting) and its ceiling

1. **Lo, Mamaysky, Wang (2000), "Foundations of Technical Analysis"** — Journal of
   Finance 55(4). Kernel-regression chart patterns carry *some* incremental
   information; profitability not established. → The 25-year-old ceiling for
   shape-conditioned forecasting; H1 must clear it net of costs.
2. **Park & Irwin (2007), "What do we know about the profitability of technical
   analysis?"** — J. Economic Surveys 21(4). Reported technical-rule profits
   shrink under proper out-of-sample tests, costs, and data-snooping control.
   → Why §6 requires DM + DSR + costs simultaneously.
3. **k-NN / case-based stock forecasting line** — e.g., improved/weighted KNN and
   voting-ensemble KNN studies on Chinese indices (francis-press.com collection);
   referential multivariate kNN on S&P 500 (Springer LNCS); Hurst/ApEn-conditioned
   NN prediction (arXiv:0712.1624, 0708.4178). Accuracy/hit-ratio evaluations,
   costs and multiplicity typically absent. → The idea's exact template exists;
   its evaluation standard is what this protocol fixes.
4. **Cao, Wang et al.-style CBR/pattern-matching papers** (Complexity 2019;
   ScienceDirect "pattern graph tracking") — same family, same limitations.
5. **Forecasting Earnings Using k-Nearest Neighbors** — The Accounting Review 99(3),
   2024. A k-NN analog method on *fundamental* features earns risk-adjusted
   returns exceeding alternative forecasts. → The honest positive example: analog
   methods work when the feature is economically meaningful. The open question H1
   tests is whether curve-fit labels are such a feature.
6. **Matrix Profile line (Keogh group)** — MP/STAMP/STOMP/VALMOD: exact,
   scalable all-pairs subsequence similarity, motif and discord discovery
   (MDPI Engineering Proc. 5(1):45; Springer VALMOD chapter; PMC noisy-data MP
   study). Finance applications are descriptive (regimes, crisis similarity),
   not cost-aware alpha. → Basis for the raw-shape kNN control (trial #10):
   z-normalized window distance is exactly MP-style similarity.

## B. Known intraday structure the signal must beat (not rediscover)

7. **Heston, Korajczyk, Sadka (2010), "Intraday Patterns in the Cross-section of
   Stock Returns"** — Journal of Finance 65 (arXiv:1005.3535). Striking return
   continuation at half-hour intervals at exact daily multiples, lasting ≥40
   trading days; short-term reversal is temporary liquidity imbalances (<1 hour)
   plus bid-ask bounce. → Three design consequences: 5-min (not 1-min)
   resolution; anchor slot inside the state; the HKS same-slot baseline
   (trial #13).
8. **Gao, Han, Li, Zhou (2018) intraday momentum** (first-half-hour →
   last-half-hour; cited within the HKS follow-on literature) → context for what
   intraday predictability that survives looks like: index-level, tiny, crowded.

## C. Costs from bars (no quote data needed)

9. **Corwin & Schultz (2012), "A Simple Way to Estimate Bid-Ask Spreads from
   Daily High and Low Prices"** — Journal of Finance 67(2):719–760. High/low
   ratios over 1- and 2-day intervals identify the spread; easy to compute;
   generally outperforms other low-frequency estimators. → costs.py
   implementation (overnight adjustment, alpha truncation, monthly means).
10. **Nieto (2018)** — J. Empirical Finance 48: CS is downward biased for
    non-continuously traded / high-volatility assets. → Why the universe is
    top-ADV megacaps and why a 0.5 bp floor guards the low side.
11. **Ardia, Guidotti, Kroencke (2024), "Efficient estimation of bid-ask spreads
    from open, high, low, and close prices" (EDGE)** — J. Financial Economics.
    More efficient OHLC estimator; validates the CS simulation setup. → Optional
    robustness estimator; not required for megacaps.

## D. Validation and multiplicity discipline

12. **Bailey & López de Prado (2014), "The Deflated Sharpe Ratio"** — J. Portfolio
    Management 40(5):94–107. Corrects Sharpe for selection under multiple testing
    and non-normality. → §6 criterion 3; n_trials = docs/TRIALS.md count.
13. **López de Prado — purged/embargoed CV and CPCV** ("The 10 Reasons Most ML
    Funds Fail", GARP whitepaper; purged CV reference material). → cv.py.
14. **Arian, Norouzi, et al. (2024), "Backtest overfitting in the machine
    learning era"** — Knowledge-Based Systems (+ SSRN 4778909): in controlled
    synthetic environments CPCV dominates walk-forward on Probability of Backtest
    Overfitting and DSR. → Why Q4 uses CPCV rather than a single walk-forward.

## E. Resolution limits (carryover from the decision memo)

15. **Ultra-high-frequency predictability limits** — entropy-based randomness
    test (arXiv:2312.16637); Hurst-exponent EMH tests (arXiv:0712.1624,
    0708.4178). Measurable structure at minute scale ≠ tradeable edge after
    costs. → A-1 (5-min floor on resolution).
