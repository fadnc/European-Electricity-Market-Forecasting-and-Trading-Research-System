# Market regime sensitivity

2024 hourly MAE in EUR/MWh. Each training window ends with the same pre-validation purge.

| LightGBM policy | P03 | P09 |
|---|---:|---:|
| Expanding |24.50|24.88|
| 12 months |26.97|26.02|
| 24 months |24.88|26.96|
| 36 months |24.03|24.90|
| One-year exponential half-life |24.58|24.71|
| Omit 2022 |24.18|24.81|
| Absolute objective |24.84|24.31|
| Fair robust objective |27.02|30.42|

The 2022 omission slightly improved P03 relative to expanding training. The strongest window still included 2022. These are sensitivities to sample composition, without causal attribution.

[Segment MAEs and counts](price_regimes.csv) cover all models by Berlin hour, season, elapsed horizon and market conditions. Quartiles are based on the full training portion. Realized residual and penetration strata are descriptive only. Ramp uses absolute predicted residual change. Price volatility uses trailing 24-hour standard deviation at the origin. The extreme slice uses the point training p95, distinct from the classifier fit period.

P03 36-month MAE was 14.63 in low volatility and 29.34 in high volatility. Negative intervals averaged 46.66 compared with 22.78 otherwise. The 32 hours above the point training p95 averaged 335.10. Aggregate accuracy hides substantial spike risk.

History sensitivity (local research archive)
