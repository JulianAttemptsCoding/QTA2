# Q2 Real-Label Sanity Report

Month: `2023-07`

Overall: **PASS**

- Rows: 1556
- None rate: 0.00%
- Top label: sigmoid (34.25%)

## Symbol Distribution

| Symbol | Count | Fraction |
|---|---:|---:|
| sigmoid | 533 | 34.25% |
| sine | 520 | 33.42% |
| power_shift | 214 | 13.75% |
| linear | 143 | 9.19% |
| hinge | 137 | 8.80% |
| exponential | 9 | 0.58% |

## Ticker-Slot Entropy

| Ticker | Anchor | n | Entropy bits | Top label | Top fraction |
|---|---:|---:|---:|---|---:|
| AAPL | 36 | 20 | 1.819 | sigmoid | 55.00% |
| AAPL | 48 | 20 | 1.675 | sine | 45.00% |
| AAPL | 60 | 20 | 1.883 | sine | 35.00% |
| AAPL | 72 | 20 | 2.364 | sine | 35.00% |
| ADBE | 36 | 19 | 1.930 | sigmoid | 47.37% |
| ADBE | 48 | 19 | 1.700 | sigmoid | 42.11% |
| ADBE | 60 | 19 | 2.142 | sigmoid | 36.84% |
| ADBE | 72 | 19 | 1.885 | sigmoid | 47.37% |
| AMD | 36 | 20 | 2.019 | sigmoid | 35.00% |
| AMD | 48 | 20 | 2.126 | sigmoid | 35.00% |
| AMD | 60 | 20 | 2.122 | sigmoid | 40.00% |
| AMD | 72 | 20 | 2.158 | sigmoid | 45.00% |
| AMZN | 36 | 20 | 1.923 | sine | 50.00% |
| AMZN | 48 | 20 | 1.819 | sine | 55.00% |
| AMZN | 60 | 20 | 1.680 | sine | 50.00% |
| AMZN | 72 | 20 | 1.785 | sine | 50.00% |
| AVGO | 36 | 19 | 1.712 | sine | 47.37% |
| AVGO | 48 | 19 | 1.892 | sigmoid | 42.11% |
| AVGO | 60 | 19 | 2.155 | sine | 31.58% |
| AVGO | 72 | 19 | 2.129 | sine | 42.11% |
| COIN | 36 | 20 | 1.544 | sine | 55.00% |
| COIN | 48 | 20 | 1.685 | sine | 50.00% |
| COIN | 60 | 20 | 1.839 | sine | 45.00% |
| COIN | 72 | 20 | 2.121 | sigmoid | 35.00% |
| COST | 36 | 19 | 1.897 | sine | 36.84% |
| COST | 48 | 19 | 1.429 | sigmoid | 57.89% |
| COST | 60 | 19 | 2.234 | sine | 31.58% |
| COST | 72 | 19 | 2.018 | sine | 42.11% |
| CSCO | 36 | 19 | 1.933 | sine | 52.63% |
| CSCO | 48 | 19 | 1.723 | sigmoid | 52.63% |
| CSCO | 60 | 19 | 1.780 | sigmoid | 47.37% |
| CSCO | 72 | 19 | 2.103 | sigmoid | 42.11% |
| GOOGL | 36 | 20 | 1.839 | sine | 45.00% |
| GOOGL | 48 | 20 | 1.926 | sigmoid | 35.00% |
| GOOGL | 60 | 20 | 1.843 | sigmoid | 50.00% |
| GOOGL | 72 | 20 | 1.713 | sine | 45.00% |
| INTC | 36 | 19 | 1.847 | sigmoid | 42.11% |
| INTC | 48 | 19 | 2.115 | sine | 31.58% |
| INTC | 60 | 19 | 1.873 | sigmoid | 42.11% |
| INTC | 72 | 19 | 2.104 | power_shift | 31.58% |
| META | 36 | 19 | 1.780 | sigmoid | 47.37% |
| META | 48 | 19 | 1.700 | sigmoid | 42.11% |
| META | 60 | 19 | 2.249 | sigmoid | 26.32% |
| META | 72 | 19 | 1.813 | sine | 42.11% |
| MSFT | 36 | 19 | 1.845 | sine | 42.11% |
| MSFT | 48 | 19 | 1.360 | sigmoid | 52.63% |
| MSFT | 60 | 19 | 1.894 | sigmoid | 52.63% |
| MSFT | 72 | 19 | 2.018 | sine | 42.11% |
| MU | 36 | 19 | 1.886 | sigmoid | 36.84% |
| MU | 48 | 19 | 2.102 | sigmoid | 36.84% |
| MU | 60 | 19 | 1.976 | sigmoid | 36.84% |
| MU | 72 | 19 | 1.845 | sine | 42.11% |
| NVDA | 36 | 20 | 1.802 | sigmoid | 40.00% |
| NVDA | 48 | 20 | 1.684 | sigmoid | 40.00% |
| NVDA | 60 | 20 | 2.058 | sigmoid | 45.00% |
| NVDA | 72 | 20 | 1.680 | sigmoid | 50.00% |
| PYPL | 36 | 19 | 2.076 | sigmoid | 36.84% |
| PYPL | 48 | 19 | 2.042 | sigmoid | 36.84% |
| PYPL | 60 | 19 | 2.215 | sine | 31.58% |
| PYPL | 72 | 19 | 2.018 | sine | 42.11% |
| QCOM | 36 | 19 | 1.847 | sine | 42.11% |
| QCOM | 48 | 19 | 1.483 | sigmoid | 47.37% |
| QCOM | 60 | 19 | 1.509 | sigmoid | 47.37% |
| QCOM | 72 | 19 | 2.104 | sine | 31.58% |
| QQQ | 36 | 20 | 2.009 | sigmoid | 40.00% |
| QQQ | 48 | 20 | 2.088 | sine | 35.00% |
| QQQ | 60 | 20 | 2.148 | sigmoid | 30.00% |
| QQQ | 72 | 20 | 2.195 | sine | 30.00% |
| SPY | 36 | 20 | 2.133 | sine | 30.00% |
| SPY | 48 | 20 | 1.675 | sigmoid | 45.00% |
| SPY | 60 | 20 | 2.253 | power_shift | 30.00% |
| SPY | 72 | 20 | 2.226 | hinge | 35.00% |
| TSLA | 36 | 20 | 2.023 | sine | 50.00% |
| TSLA | 48 | 20 | 2.064 | sigmoid | 35.00% |
| TSLA | 60 | 20 | 1.939 | sine | 40.00% |
| TSLA | 72 | 20 | 1.977 | sine | 45.00% |
| TXN | 36 | 19 | 2.076 | power_shift | 36.84% |
| TXN | 48 | 19 | 1.607 | sine | 47.37% |
| TXN | 60 | 19 | 2.189 | sigmoid | 31.58% |
| TXN | 72 | 19 | 2.121 | sine | 36.84% |
