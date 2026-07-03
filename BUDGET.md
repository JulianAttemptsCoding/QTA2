# Vertex Budget Ledger

Hard stop: estimated cumulative Vertex spend >= $10.

| UTC | Phase/Task | Job ID | Machine | Spot/On-demand | Wall hours | $/hr assumption | Est cost | Cumulative | Notes |
|---|---|---|---|---|---:|---:|---:|---:|---|
| 2026-07-03T08:40:27Z | Q0/START | none | n/a | n/a | 0.00 | 0.00 | 0.00 | 0.00 | No Vertex jobs launched yet. |
| 2026-07-03T09:14:09Z | Q0/B-003 probe | projects/987318647780/locations/us-central1/customJobs/8095434743555817472 | n2-standard-4 | on-demand | 0.0842 | 0.25 | 0.03 | 0.03 | Five-minute Vertex image probe; log marker ANALOGDEX_VERTEX_PROBE: PASS. |
| 2026-07-03T12:47:34Z | Q3/B-301 failed attempt | projects/987318647780/locations/us-central1/customJobs/9220032828631154688 | n2-standard-16 | spot | 0.00 | 0.25 | 0.00 | 0.03 | Failed before useful compute due worker arg parsing; fixed before relaunch. |
| 2026-07-03T12:47:34Z | Q3/B-301 monolithic partial | projects/987318647780/locations/us-central1/customJobs/8288069180742172672 | n2-standard-16 | spot | 0.71 | 0.25 | 0.18 | 0.21 | Cancelled after 63 shard files to relaunch disjoint ticker groups. |
| 2026-07-03T12:47:34Z | Q3/B-301 fit g1 | projects/987318647780/locations/us-central1/customJobs/8734066281340207104 | n2-standard-16 | spot | 0.48 | 0.25 | 0.12 | 0.33 | Succeeded; ticker group TSLA,NVDA,AAPL,MSFT,AMZN. |
| 2026-07-03T12:47:34Z | Q3/B-301 fit g2 | projects/987318647780/locations/us-central1/customJobs/9019481907724812288 | n2-standard-16 | spot | 0.54 | 0.25 | 0.13 | 0.46 | Succeeded; ticker group AMD,META,GOOGL,AVGO,INTC. |
| 2026-07-03T12:47:34Z | Q3/B-301 fit g3 | projects/987318647780/locations/us-central1/customJobs/8440769355607703552 | n2-standard-16 | spot | 0.65 | 0.25 | 0.16 | 0.62 | Succeeded; ticker group ADBE,PYPL,COIN,QCOM,MU. |
| 2026-07-03T12:47:34Z | Q3/B-301 fit g4 | projects/987318647780/locations/us-central1/customJobs/6839739688077492224 | n2-standard-16 | spot | 0.76 | 0.25 | 0.19 | 0.81 | Succeeded; ticker group COST,TXN,CSCO,SPY,QQQ. |
| 2026-07-03T16:22:00Z | Q3/B-301 corrected fit g1 | projects/987318647780/locations/us-central1/customJobs/847207802651803648 | n2-standard-16 | spot | 0.79 | 0.25 | 0.20 | 1.01 | Succeeded; corrected run q3_20260703T132735Z; ticker group TSLA,NVDA,AAPL,MSFT,AMZN. |
| 2026-07-03T16:22:00Z | Q3/B-301 corrected fit g2 | projects/987318647780/locations/us-central1/customJobs/3240026579669090304 | n2-standard-16 | spot | 0.78 | 0.25 | 0.20 | 1.21 | Succeeded; corrected run q3_20260703T132735Z; ticker group AMD,META,GOOGL,AVGO,INTC. |
| 2026-07-03T16:22:00Z | Q3/B-301 corrected fit g3 | projects/987318647780/locations/us-central1/customJobs/5458893821079191552 | n2-standard-16 | spot | 1.19 | 0.25 | 0.30 | 1.51 | Succeeded; corrected run q3_20260703T132735Z; ticker group ADBE,PYPL,COIN,QCOM,MU. |
| 2026-07-03T16:22:00Z | Q3/B-301 corrected fit g4 | projects/987318647780/locations/us-central1/customJobs/2795296116466253824 | n2-standard-16 | spot | 2.68 | 0.25 | 0.67 | 2.18 | Succeeded; corrected run q3_20260703T132735Z; ticker group COST,TXN,CSCO,SPY,QQQ. |
| 2026-07-03T16:33:00Z | Q3/B-302 corrected kNN | projects/987318647780/locations/us-central1/customJobs/4285055207265533952 | n2-standard-32 | spot | 0.08 | 0.50 | 0.04 | 2.22 | Succeeded; corrected run q3_20260703T132735Z; wrote 20 kNN ticker shards. |
