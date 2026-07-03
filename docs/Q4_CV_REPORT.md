# Q4 CPCV Report

Overall: **DONE**

- Registered trial rows confirmed before stats: 13
- Snapshot run id: q1_20260703T095527Z
- Q3 artifact run id: q3_20260703T132735Z
- CPCV splits: 15
- Tradable tickers: 18; context-only tickers excluded from P&L: SPY, QQQ
- Winner (Protocol selectable dictionary config): trial 6 `dictionary_k2_h24`, median net Sharpe -14.0389
- DSR trial Sharpe variance for Q5: 77.840236
- Placebo median net Sharpe: -19.3806; max config median -13.1753

## Registered Trial Medians

| trial_id | trial | k | h | median_net_sharpe | median_abstain_rate | median_trades |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | dictionary_k1_h6 | 1 | 6 | -28.6637 | 0.0313 | 3595.0000 |
| 2 | dictionary_k1_h12 | 1 | 12 | -21.8722 | 0.0306 | 1082.0000 |
| 3 | dictionary_k1_h24 | 1 | 24 | -15.8766 | 0.0294 | 1336.0000 |
| 4 | dictionary_k2_h6 | 2 | 6 | -31.6032 | 0.3077 | 3604.0000 |
| 5 | dictionary_k2_h12 | 2 | 12 | -23.3055 | 0.3010 | 2045.0000 |
| 6 | dictionary_k2_h24 | 2 | 24 | -14.0389 | 0.2944 | 1349.0000 |
| 7 | dictionary_k3_h6 | 3 | 6 | -26.2699 | 0.7219 | 1883.0000 |
| 8 | dictionary_k3_h12 | 3 | 12 | -19.5209 | 0.7201 | 1007.0000 |
| 9 | dictionary_k3_h24 | 3 | 24 | -14.5620 | 0.7175 | 835.0000 |
| 10 | raw_knn_h12 | None | 12 | -36.5590 | 0.0000 | 5936.0000 |
| 11 | momentum_h24 | None | 24 | -25.7307 | 0.0000 | 2983.0000 |
| 12 | ar1_h24 | None | 24 | -24.0069 | 0.0000 | 2970.0000 |
| 13 | hks_h24 | None | 24 | -2.3671 | 0.9758 | 72.0000 |

## Dictionary Split Net Sharpe

| split_id | trial_id | trial | net_sharpe | abstain_rate | trades |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | dictionary_k1_h6 | 0.0000 | 1.0000 | 0 |
| 1 | 1 | dictionary_k1_h6 | -15.2102 | 0.5383 | 3595 |
| 2 | 1 | dictionary_k1_h6 | -13.0489 | 0.5140 | 1134 |
| 3 | 1 | dictionary_k1_h6 | -14.2129 | 0.5093 | 1577 |
| 4 | 1 | dictionary_k1_h6 | -11.0831 | 0.5081 | 1397 |
| 5 | 1 | dictionary_k1_h6 | -44.3410 | 0.0527 | 5001 |
| 6 | 1 | dictionary_k1_h6 | -34.3527 | 0.0419 | 3722 |
| 7 | 1 | dictionary_k1_h6 | -34.8893 | 0.0313 | 3870 |
| 8 | 1 | dictionary_k1_h6 | -28.6637 | 0.0300 | 3650 |
| 9 | 1 | dictionary_k1_h6 | -54.1965 | 0.0153 | 5954 |
| 10 | 1 | dictionary_k1_h6 | -60.7948 | 0.0208 | 5477 |
| 11 | 1 | dictionary_k1_h6 | -31.4228 | 0.0175 | 4275 |
| 12 | 1 | dictionary_k1_h6 | -36.3196 | 0.0156 | 2199 |
| 13 | 1 | dictionary_k1_h6 | -20.9100 | 0.0234 | 2702 |
| 14 | 1 | dictionary_k1_h6 | -24.5005 | 0.0124 | 2667 |
| 0 | 2 | dictionary_k1_h12 | 0.0000 | 1.0000 | 0 |
| 1 | 2 | dictionary_k1_h12 | -13.2600 | 0.5352 | 1042 |
| 2 | 2 | dictionary_k1_h12 | -10.5531 | 0.5141 | 600 |
| 3 | 2 | dictionary_k1_h12 | -12.8592 | 0.5095 | 830 |
| 4 | 2 | dictionary_k1_h12 | -10.7158 | 0.5092 | 636 |
| 5 | 2 | dictionary_k1_h12 | -48.3666 | 0.0524 | 3157 |
| 6 | 2 | dictionary_k1_h12 | -29.4321 | 0.0387 | 2231 |
| 7 | 2 | dictionary_k1_h12 | -29.8610 | 0.0306 | 2391 |
| 8 | 2 | dictionary_k1_h12 | -28.1528 | 0.0292 | 2253 |
| 9 | 2 | dictionary_k1_h12 | -24.2421 | 0.0138 | 1490 |
| 10 | 2 | dictionary_k1_h12 | -29.6146 | 0.0193 | 1619 |
| 11 | 2 | dictionary_k1_h12 | -26.7701 | 0.0190 | 1473 |
| 12 | 2 | dictionary_k1_h12 | -21.8722 | 0.0133 | 1038 |
| 13 | 2 | dictionary_k1_h12 | -20.3173 | 0.0233 | 1082 |
| 14 | 2 | dictionary_k1_h12 | -20.3229 | 0.0135 | 985 |
| 0 | 3 | dictionary_k1_h24 | 0.0000 | 1.0000 | 0 |
| 1 | 3 | dictionary_k1_h24 | -10.7416 | 0.5445 | 1027 |
| 2 | 3 | dictionary_k1_h24 | -9.9522 | 0.5094 | 891 |
| 3 | 3 | dictionary_k1_h24 | -10.0227 | 0.5099 | 825 |
| 4 | 3 | dictionary_k1_h24 | -7.8635 | 0.5094 | 479 |
| 5 | 3 | dictionary_k1_h24 | -26.2143 | 0.0518 | 1909 |
| 6 | 3 | dictionary_k1_h24 | -20.2813 | 0.0335 | 1401 |
| 7 | 3 | dictionary_k1_h24 | -21.9402 | 0.0294 | 1783 |
| 8 | 3 | dictionary_k1_h24 | -16.2767 | 0.0259 | 1411 |
| 9 | 3 | dictionary_k1_h24 | -20.6822 | 0.0094 | 1857 |
| 10 | 3 | dictionary_k1_h24 | -19.2138 | 0.0194 | 1623 |
| 11 | 3 | dictionary_k1_h24 | -15.1324 | 0.0194 | 1336 |
| 12 | 3 | dictionary_k1_h24 | -18.7015 | 0.0091 | 1236 |
| 13 | 3 | dictionary_k1_h24 | -12.7881 | 0.0218 | 1048 |
| 14 | 3 | dictionary_k1_h24 | -15.8766 | 0.0138 | 1560 |
| 0 | 4 | dictionary_k2_h6 | 0.0000 | 1.0000 | 0 |
| 1 | 4 | dictionary_k2_h6 | -14.8282 | 0.6953 | 2649 |
| 2 | 4 | dictionary_k2_h6 | -14.2499 | 0.6261 | 1420 |
| 3 | 4 | dictionary_k2_h6 | -14.5356 | 0.6026 | 1888 |
| 4 | 4 | dictionary_k2_h6 | -12.3067 | 0.5962 | 1611 |
| 5 | 4 | dictionary_k2_h6 | -45.1397 | 0.3976 | 3799 |
| 6 | 4 | dictionary_k2_h6 | -42.9156 | 0.3665 | 3106 |
| 7 | 4 | dictionary_k2_h6 | -50.1285 | 0.3077 | 3687 |
| 8 | 4 | dictionary_k2_h6 | -31.2966 | 0.2997 | 3691 |
| 9 | 4 | dictionary_k2_h6 | -48.5658 | 0.2450 | 4998 |
| 10 | 4 | dictionary_k2_h6 | -55.9406 | 0.2696 | 4487 |
| 11 | 4 | dictionary_k2_h6 | -34.3236 | 0.2329 | 3848 |
| 12 | 4 | dictionary_k2_h6 | -47.9405 | 0.1843 | 3331 |
| 13 | 4 | dictionary_k2_h6 | -26.8871 | 0.2435 | 3604 |
| 14 | 4 | dictionary_k2_h6 | -31.6032 | 0.1826 | 4135 |
| 0 | 5 | dictionary_k2_h12 | 0.0000 | 1.0000 | 0 |
| 1 | 5 | dictionary_k2_h12 | -12.8059 | 0.7038 | 1074 |
| 2 | 5 | dictionary_k2_h12 | -12.8843 | 0.6254 | 692 |
| 3 | 5 | dictionary_k2_h12 | -14.1534 | 0.5982 | 1133 |
| 4 | 5 | dictionary_k2_h12 | -10.5554 | 0.6022 | 1018 |
| 5 | 5 | dictionary_k2_h12 | -40.8587 | 0.3922 | 2951 |
| 6 | 5 | dictionary_k2_h12 | -32.7774 | 0.3529 | 2260 |
| 7 | 5 | dictionary_k2_h12 | -41.4772 | 0.2944 | 2702 |
| 8 | 5 | dictionary_k2_h12 | -23.3055 | 0.3010 | 2458 |
| 9 | 5 | dictionary_k2_h12 | -35.8846 | 0.2417 | 2144 |
| 10 | 5 | dictionary_k2_h12 | -34.6849 | 0.2629 | 2254 |
| 11 | 5 | dictionary_k2_h12 | -22.0001 | 0.2384 | 2045 |
| 12 | 5 | dictionary_k2_h12 | -35.0215 | 0.1760 | 1815 |
| 13 | 5 | dictionary_k2_h12 | -20.1947 | 0.2426 | 1897 |
| 14 | 5 | dictionary_k2_h12 | -24.8465 | 0.1785 | 2179 |
| 0 | 6 | dictionary_k2_h24 | 0.0000 | 1.0000 | 0 |
| 1 | 6 | dictionary_k2_h24 | -10.9732 | 0.7068 | 789 |
| 2 | 6 | dictionary_k2_h24 | -12.2663 | 0.6209 | 892 |
| 3 | 6 | dictionary_k2_h24 | -12.0391 | 0.5971 | 873 |
| 4 | 6 | dictionary_k2_h24 | -7.6391 | 0.6004 | 338 |
| 5 | 6 | dictionary_k2_h24 | -24.8906 | 0.3812 | 1746 |
| 6 | 6 | dictionary_k2_h24 | -27.9220 | 0.3455 | 1804 |
| 7 | 6 | dictionary_k2_h24 | -26.8043 | 0.2899 | 1895 |
| 8 | 6 | dictionary_k2_h24 | -13.5574 | 0.2944 | 1349 |
| 9 | 6 | dictionary_k2_h24 | -22.6082 | 0.2357 | 1640 |
| 10 | 6 | dictionary_k2_h24 | -25.2110 | 0.2574 | 1688 |
| 11 | 6 | dictionary_k2_h24 | -14.0389 | 0.2319 | 1219 |
| 12 | 6 | dictionary_k2_h24 | -27.9306 | 0.1730 | 1742 |
| 13 | 6 | dictionary_k2_h24 | -15.1495 | 0.2293 | 1299 |
| 14 | 6 | dictionary_k2_h24 | -9.5645 | 0.1737 | 1610 |
| 0 | 7 | dictionary_k3_h6 | 0.0000 | 1.0000 | 0 |
| 1 | 7 | dictionary_k3_h6 | -12.8335 | 0.9113 | 779 |
| 2 | 7 | dictionary_k3_h6 | -12.8180 | 0.8112 | 1149 |
| 3 | 7 | dictionary_k3_h6 | -13.9130 | 0.7850 | 1349 |
| 4 | 7 | dictionary_k3_h6 | -11.5078 | 0.7936 | 1251 |
| 5 | 7 | dictionary_k3_h6 | -28.9786 | 0.8386 | 1438 |
| 6 | 7 | dictionary_k3_h6 | -26.2699 | 0.7812 | 1475 |
| 7 | 7 | dictionary_k3_h6 | -26.7602 | 0.7153 | 2112 |
| 8 | 7 | dictionary_k3_h6 | -18.5194 | 0.7219 | 1883 |
| 9 | 7 | dictionary_k3_h6 | -37.6309 | 0.6349 | 2798 |
| 10 | 7 | dictionary_k3_h6 | -37.8216 | 0.6471 | 2671 |
| 11 | 7 | dictionary_k3_h6 | -29.6781 | 0.6207 | 2468 |
| 12 | 7 | dictionary_k3_h6 | -37.2367 | 0.5701 | 2548 |
| 13 | 7 | dictionary_k3_h6 | -25.8064 | 0.6231 | 2498 |
| 14 | 7 | dictionary_k3_h6 | -29.3718 | 0.5688 | 2954 |
| 0 | 8 | dictionary_k3_h12 | 0.0000 | 1.0000 | 0 |
| 1 | 8 | dictionary_k3_h12 | -9.8177 | 0.9086 | 250 |
| 2 | 8 | dictionary_k3_h12 | -12.8927 | 0.8097 | 665 |
| 3 | 8 | dictionary_k3_h12 | -13.2370 | 0.7863 | 777 |
| 4 | 8 | dictionary_k3_h12 | -9.5785 | 0.7898 | 749 |
| 5 | 8 | dictionary_k3_h12 | -19.5209 | 0.8413 | 663 |
| 6 | 8 | dictionary_k3_h12 | -20.4604 | 0.7802 | 928 |
| 7 | 8 | dictionary_k3_h12 | -21.8127 | 0.7177 | 1129 |
| 8 | 8 | dictionary_k3_h12 | -13.3613 | 0.7201 | 1007 |
| 9 | 8 | dictionary_k3_h12 | -28.2537 | 0.6268 | 1239 |
| 10 | 8 | dictionary_k3_h12 | -28.1272 | 0.6450 | 1295 |
| 11 | 8 | dictionary_k3_h12 | -17.6331 | 0.6145 | 1432 |
| 12 | 8 | dictionary_k3_h12 | -30.4115 | 0.5705 | 1476 |
| 13 | 8 | dictionary_k3_h12 | -20.9837 | 0.6226 | 1397 |
| 14 | 8 | dictionary_k3_h12 | -20.4897 | 0.5698 | 1603 |
| 0 | 9 | dictionary_k3_h24 | 0.0000 | 1.0000 | 0 |
| 1 | 9 | dictionary_k3_h24 | -9.2043 | 0.8996 | 279 |
| 2 | 9 | dictionary_k3_h24 | -11.1612 | 0.8072 | 548 |
| 3 | 9 | dictionary_k3_h24 | -12.1661 | 0.7892 | 651 |
| 4 | 9 | dictionary_k3_h24 | -8.6917 | 0.7920 | 574 |
| 5 | 9 | dictionary_k3_h24 | -14.5620 | 0.8264 | 665 |
| 6 | 9 | dictionary_k3_h24 | -18.6015 | 0.7679 | 749 |
| 7 | 9 | dictionary_k3_h24 | -19.4486 | 0.7106 | 936 |
| 8 | 9 | dictionary_k3_h24 | -11.7690 | 0.7175 | 835 |
| 9 | 9 | dictionary_k3_h24 | -22.7849 | 0.6194 | 973 |
| 10 | 9 | dictionary_k3_h24 | -21.2888 | 0.6438 | 976 |
| 11 | 9 | dictionary_k3_h24 | -15.2256 | 0.6104 | 1077 |
| 12 | 9 | dictionary_k3_h24 | -21.7270 | 0.5776 | 979 |
| 13 | 9 | dictionary_k3_h24 | -14.2227 | 0.6229 | 954 |
| 14 | 9 | dictionary_k3_h24 | -15.8463 | 0.5848 | 1185 |
