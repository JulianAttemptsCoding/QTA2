# AnalogDex Results

Verdict: **PARKED-CONFIRMED**

- Winner from Q4: trial 6 `dictionary_k2_h24` (k=2, h=24)
- Holdout: 2025-07-01 to 2026-06-30
- Q3 artifacts: q3_20260703T132735Z
- DSR uses n_trials=13 and CV Sharpe variance 77.840236

## Pass Criteria

| criterion | value | pass |
| --- | --- | --- |
| IC > 0, 95% CI excludes 0 | -0.0124 [-0.0352, 0.0105] | False |
| DM beats momentum | dm=-10.1423, p=0.0000, n=7493 | True |
| DM beats AR(1) | dm=0.4832, p=0.6290, n=7493 | False |
| DSR >= 0.95 | 0.0000 | False |
| Net total return >= SPY B&H | -0.5469 vs 0.2225 | False |

## Cost Attribution And Controls

| model | gross_sharpe | net_sharpe | gross_total_return | net_total_return | trades | abstain_rate | ic |
| --- | --- | --- | --- | --- | --- | --- | --- |
| winner | 0.7547 | -26.4997 | 0.0157 | -0.5469 | 2200 | 0.1670 | -0.0124 |
| placebo | -0.8037 | -30.2524 | -0.0176 | -0.5761 | 2278 | 0.1773 | -0.0150 |
| raw_knn_h12 | 1.4899 | -68.0235 | 0.0460 | -0.9630 | 8992 | 0.0000 | -0.0030 |
| momentum | 0.0047 | -34.0278 | -0.0008 | -0.8113 | 4500 | 0.0000 | -0.0113 |
| ar1 | -1.0006 | -41.9386 | -0.0346 | -0.8177 | 4500 | 0.0000 | -0.0196 |
| hks | 1.0653 | -35.0242 | 0.0455 | -0.8025 | 4500 | 0.0000 | 0.0070 |

## Per-Ticker Robustness

| ticker | signals | ic | long_short_bias |
| --- | --- | --- | --- |
| AAPL | 418 | 0.0077 | 0.0000 |
| ADBE | 421 | -0.0071 | 0.0095 |
| AMD | 414 | -0.0651 | -0.0072 |
| AMZN | 416 | -0.0453 | -0.0192 |
| AVGO | 409 | 0.0430 | -0.0147 |
| COIN | 422 | -0.0226 | -0.0474 |
| COST | 401 | 0.0042 | -0.0574 |
| CSCO | 409 | 0.0350 | -0.0049 |
| GOOGL | 420 | 0.0064 | -0.0024 |
| INTC | 413 | -0.0143 | -0.0387 |
| META | 415 | -0.0616 | -0.0602 |
| MSFT | 417 | 0.0161 | -0.0480 |
| MU | 405 | 0.0498 | 0.0395 |
| NVDA | 442 | -0.0012 | 0.0158 |
| PYPL | 416 | -0.0013 | -0.0192 |
| QCOM | 419 | -0.0432 | -0.0597 |
| TSLA | 413 | -0.1038 | -0.0242 |
| TXN | 423 | -0.0165 | -0.0449 |

Nothing here is investment advice.
