# Locked hourly DE-LU point forecasts

All errors in EUR/MWh. One frozen prediction per hour, n = 8760.

|Policy|Validation MAE|Test MAE|RMSE|Skill vs eligible daily|
|---|---:|---:|---:|---:|
|P03 36 months, primary|24.026|26.576|38.731|15.40%|
|P03 expanding|24.498|25.973|38.215|17.32%|
|P09 expanding|24.877|25.237|36.718|19.66%|
|Daily|33.410|31.413|48.230|0|
|Weekly|32.734|32.811|49.378|−4.45%|

Champion bias was +6.26 and R² .447. Absolute errors at p50/90/95/99 and maximum were 18.00, 61.25, 76.20, 135.94 and 424.57. MAE reached 56.03 on 576 negative hours versus 24.50 elsewhere and 250.12 on 15 hours above 355. Across realized residual-load groups it was 33.90 low, 18.11 middle and 31.24 high. These are hindsight slices.

At 168-hour blocks, paired 95% intervals for baseline minus champion MAE are [2.70,6.89] daily and [3.80,8.87] weekly. P09 beats the champion by 1.338 [0.320,2.423], but both training window and features change. Holding the expanding window fixed gives 0.736 [−0.127,1.602], reversing validation (−0.379). The 336-hour interval [−0.009,1.492] also includes zero. The champion remains frozen.

[Monthly, seasonal, hourly, horizon and regime scores](final_test_leaderboard.csv) · [All paired comparisons](final_test_bootstrap.csv) · Error plots (local research archive)
