# Conditional price uncertainty

Seven separate LightGBM fits at 5, 10, 25, 50, 75, 90 and 95% for each of P03 and P09 used the pre-2023 fit partition. The third model averages corresponding raw quantiles. [Pinball and frequency results](probabilistic_leaderboard.csv) show mean loss of 8.677, 8.281 and 8.304 respectively. At least one crossing occurred on 41.5%, 66.7% and 38.9% of hours. Predictions were sorted within each hour before scoring. Quantile losses are for rearranged forecasts.

Use 2023 only for signed conformalized quantile corrections. For nominal coverage c take the ceil((n+1)c) order statistic of max(lower−y, y−upper), capped at n. Expand both endpoints by this amount, permitting inward movement for negative scores. Enforce nesting outward from the median. Recalibrate the equal-weight quantile combination separately.

| P09 nominal | Raw coverage | Corrected coverage | Corrected width | Corrected interval score |
|---|---:|---:|---:|---:|
|50%|52.56%|45.99%|41.90|89.85|
|80%|74.29%|75.63%|78.82|131.38|
|90%|84.15%|87.59%|104.60|164.86|

Calibration improved the two wider intervals but hurt central coverage. The score adds 2/(1−c) times distance outside the interval to its width. Serial dependence and changing regimes undermine exchangeability. Future coverage is not guaranteed. [All interval results](calibration_results.csv) and [breakdowns](interval_segments.csv) include horizons, seasons, negative prices and volatility.

Fan and coverage (local research archive)
