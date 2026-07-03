# QC_AUDIT.md — Multi-pass QC/QA audit of the AnalogDex protocol, plan, and repo

- **Target Domain:** Empirical asset pricing / financial machine learning
  (pattern-conditioned intraday forecasting)
- **Target Standard/Venue:** Registered-report-grade negative/positive result at
  the standard of the backtest-overfitting literature (Bailey–López de Prado;
  CPCV comparison studies) + a decision-grade internal study
- **Work under audit:** PROTOCOL.md, PLAN.md, FEASIBILITY.md, README.md,
  configs/, src/, tests/, scripts/ as of this commit
- **Protocol note (honesty):** each pass was a full end-to-end re-read against
  the Master Checklist by one reviewer (me); revisions were applied immediately,
  so the repo is the POST-audit state and passes record what changed.

---

## STAGE 1: MASTER QC CHECKLIST

**Framing**
- [ ] N-01 Objective + falsifiability clear in ≤30 s of README; both verdicts valuable
- [ ] N-02 Hypothesis stated as H1 with registered PASS criteria frozen pre-data
- [ ] N-03 Honest prior stated (expected null) without sandbagging the design

**Validity**
- [ ] N-04 Leakage: point-in-time library, embargo, same-session geometry, purge — all unit-tested
- [ ] N-05 Time-of-day confound (HKS periodicity) explicitly controlled
- [ ] N-06 Feature identifiability: no ill-posed families; parsimony calibrated; label space justified
- [ ] N-07 Survivorship/selection: mechanical presample universe rule; holdout untouched until Q5

**Methodology & statistics**
- [ ] N-08 Controls: raw-shape kNN, momentum, AR(1), HKS, placebo
- [ ] N-09 CPCV with per-split distributions; winner selection rule fixed
- [ ] N-10 Costs modeled from data (CS) with documented biases; zero-cost column
- [ ] N-11 DSR with frozen conservative trial count; block-bootstrap CIs
- [ ] N-12 Abstention rule fixed; no post-hoc threshold tuning

**Engineering & compliance**
- [ ] N-13 Deterministic fits; tests green; smoke gate with planted signal + placebo
- [ ] N-14 Vertex-CPU heavy steps, shard-resume, manifests, budget ceiling
- [ ] N-15 No raw data redistribution; keys local; not-investment-advice stated

---

## STAGE 2/3: PASSES

#### [QC Pass #1 of 10]
1. **Fresh-Mind Baseline:** As originally posed ("does my function-sequence
   library predict?") the study is unfalsifiable-by-construction: any null can be
   blamed on tickers, resolution, weighting, or thresholds chosen post-hoc.
2. **Benchmark Comparison:** Registered-report logic; Bailey–López de Prado (JPM
   2014) on why selection must be priced in ex ante.
3. **Checklist Audit:** N-01 FAIL (no verdict value for a null), N-02 FAIL
   (criteria not frozen), N-03 PARTIAL.
4. **Actioned Revisions:** PROTOCOL.md written as the contract: H1, frozen §6
   criteria (IC CI, DM vs two baselines, DSR≥0.95 @ n=13, ≥ SPY B&H),
   two-verdict framing (PROTOCOL-PASS / PARKED-CONFIRMED) where both endings are
   completions; README leads with it.

#### [QC Pass #2 of 10]
1. **Fresh-Mind Baseline:** Largest validity hole in the sketch: overnight gaps
   inside windows/horizons and analog libraries that quietly include the future.
2. **Benchmark Comparison:** Purged/embargoed CV doctrine (López de Prado);
   Bergmeir-style CV-for-time-series cautions.
3. **Checklist Audit:** N-04 FAIL (embargo semantics ambiguous; sessions could
   span nights).
4. **Actioned Revisions:** Same-session-only windows and horizons (symbols.py),
   flat-at-close rule; embargo tightened to strict "day_ord < query − EMBARGO"
   in library.py and the kNN control; CPCV purge width includes the embargo;
   all three now covered by unit tests (test_point_in_time_embargo,
   test_cpcv_split_geometry_and_purge, session-geometry tests).

#### [QC Pass #3 of 10]
1. **Fresh-Mind Baseline:** If the library shows signal, the obvious rebuttals
   are "that's just time-of-day periodicity" and "raw shapes would do the same".
2. **Benchmark Comparison:** Heston–Korajczyk–Sadka (JF 2010) half-hour
   periodicity at daily multiples; Matrix-Profile similarity search (Keogh) as
   the canonical raw-shape analog.
3. **Checklist Audit:** N-05 FAIL, N-08 PARTIAL (no shape control, no placebo).
4. **Actioned Revisions:** Anchor slot inserted into the state (structural HKS
   control); HKS same-slot baseline added (trial #13); raw-shape kNN control
   added (trial #10) — the "does function-labeling add anything" test; placebo
   (within-ticker symbol shuffle) mandated in Q4/Q5 and exercised in the smoke.

#### [QC Pass #4 of 10]
1. **Fresh-Mind Baseline:** The original dictionary (tan, inverse, free powers)
   guarantees label noise: several families are unidentifiable on 36 noisy
   points, and near-twins split occupancy.
2. **Benchmark Comparison:** Growth-curve identifiability literature (logistic vs
   Gompertz indistinguishability on short noisy samples); robust-regression
   practice (Huber).
3. **Checklist Audit:** N-06 FAIL.
4. **Actioned Revisions:** tan/inverse excluded (A-2); all families box-bounded
   with deterministic multi-starts and cond(J) validity gates; parsimony
   constants calibrated on synthetic data pre-registration (penalty 0.05,
   linear tie-break 0.90 — sweep recorded); logistic+gompertz merged to one
   'sigmoid' label after the smoke measured occupancy halving (A-6); hinge added
   in well-posed form (A-7). Recovery/parsimony now unit-tested.

#### [QC Pass #5 of 10]
1. **Fresh-Mind Baseline:** "5 tickers at 1-min" is the configuration most
   likely to manufacture a false negative *and* a false positive: no
   cross-section, and sub-hour structure that is mostly microstructure.
2. **Benchmark Comparison:** HKS reversal-<1h/bid-ask-bounce finding; UHF
   entropy/Hurst limits; Corwin–Schultz reliability profile (best for liquid,
   continuously traded names — Nieto 2018 bias note).
3. **Checklist Audit:** N-07 PARTIAL, N-10 FAIL (no cost model).
4. **Actioned Revisions:** A-1 universe/resolution amendment (top-18 ADV megacaps
   + SPY/QQQ context, 5-min bars); mechanical presample ranking rule (V-1..V-4)
   frozen at Q1; CS monthly half-spreads implemented with overnight adjustment,
   truncation, 0.5 bp floor, fees; gross AND net columns mandated so failures
   are attributable.

#### [QC Pass #6 of 10]
1. **Fresh-Mind Baseline:** The weighting wish-list (LSTM, MIP, LP, AHP) is where
   the trial count explodes and subjectivity enters.
2. **Benchmark Comparison:** DSR mechanics (expected-max-SR null grows with
   trials); AHP's subjective pairwise matrices vs data-driven weighting.
3. **Checklist Audit:** N-11 PARTIAL, N-12 FAIL (thresholds tunable).
4. **Actioned Revisions:** A-4: single transparent recency kernel (half-life 60d)
   as the ONLY weighting; MIN_EFF=30 and P_ENTER=0.55 frozen in configs and
   PROTOCOL §4; 13-row TRIALS.md frozen with conservative counting (baselines
   included); ridge-on-indicators named as the only sanctioned future extension,
   requiring a new protocol version.

#### [QC Pass #7 of 10]
1. **Fresh-Mind Baseline:** Statistics pass — would the reported numbers survive
   a referee from the backtest-overfitting literature?
2. **Benchmark Comparison:** CPCV-vs-walk-forward evidence (Arian et al. 2024:
   lower PBO, better DSR behavior); DM usage at horizon h; circular block
   bootstrap practice.
3. **Checklist Audit:** N-09 PARTIAL (selection rule unstated), N-11 PARTIAL
   (no CI machinery).
4. **Actioned Revisions:** CPCV fixed at 6 groups / 15 splits with per-split
   reporting; winner rule = best median net Sharpe, stated in PROTOCOL §5 before
   data; block_bootstrap_ci (10-day blocks, 2000 reps) added to evals with a
   coverage unit test; DM ported from the previously tested module with the
   truncated-LRV horizon handling intact.

#### [QC Pass #8 of 10]
1. **Fresh-Mind Baseline:** Engineering pass — determinism, resume, and the
   smoke's evidentiary value.
2. **Benchmark Comparison:** The sibling project's gate discipline (agorasim);
   artifact-badge-style reproducibility norms.
3. **Checklist Audit:** N-13 PARTIAL (smoke initially failed: labels split, zero
   trades — the failure that motivated A-6), N-14 PARTIAL.
4. **Actioned Revisions:** Smoke redesigned as a planted-signal + placebo gate
   and now PASSES (sigmoid fraction 0.82, hit 1.00 on planted analogs, placebo
   inert); fits fully deterministic (no RNG in the fit path); shard-resume rule
   for Vertex jobs; RunManifest reused from the tested module; suite at 19/19.

#### [QC Pass #9 of 10]
1. **Fresh-Mind Baseline:** Compliance/optics: costs of being wrong here are
   reputational, not regulatory — but the advice line and data licensing still
   need to be explicit.
2. **Benchmark Comparison:** Vendor data-use norms; the sibling project's K-4
   single-account rule.
3. **Checklist Audit:** N-15 PARTIAL.
4. **Actioned Revisions:** Not-investment-advice statements in PROTOCOL/README;
   raw pulls gitignored with a no-redistribution note; keys local-only; Vertex
   budget ceiling $10 written into PLAN K-5; no GPU/LLM anywhere (removes the
   entire contamination/look-ahead class the sibling project fights).

#### [QC Pass #10 of 10]
1. **Fresh-Mind Baseline:** Final read as the referee AND as the idea's advocate:
   does the design give H1 a fair shot, and is a null decisive?
2. **Benchmark Comparison:** Median pattern-matching paper (hit-ratios, no costs,
   no multiplicity — the kNN/CBR line): this design exceeds it on every audited
   axis. The honest positive analog (kNN on fundamentals, Accounting Review
   2024) shows the method class isn't hopeless — the test isolates the feature.
3. **Checklist Audit:** N-01..N-15 PASS or PASS-with-gate (N-04/N-10 conditional
   on Q0/Q1 as designed). Residual risks accepted: (R1) CS mis-estimates costs
   at 5-min holding scales — mitigated by megacaps, floor, and the zero-cost
   column; (R2) state sparsity may drive high abstention — reported, never
   tuned away (F-4); (R3) 2-year in-sample limits library depth — F-2 addendum
   path exists.
4. **Actioned Revisions:** Copy-edits only; convergence reached (no new
   substantive findings this pass).

---

## VERDICT
The protocol converts an unfalsifiable sketch into a registered experiment with
frozen pass criteria, leakage controls that are unit-tested rather than asserted,
controls that make any outcome attributable (raw-shape kNN, HKS, placebo), a
data-driven cost model, and multiplicity discipline with a conservative frozen
trial count. Remaining uncertainty is empirical and priced into gates Q0–Q5.
