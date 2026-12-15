# German fundamentals in 2025

Each comparison uses 8,760 elapsed hours. Entries are validation → test MAE in MW. A uses assumed history, B uses oracle ERA5 and C uses capped GFS. C validation covers Q4 alone, making its apparent gains sensitive to season. Operator scores are retrospective on the same hours.

|Target|A|B|C|Operator test|A test RMSE|A bias|A R²|A weekly skill|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Load|1614 → 1684|1488 → 1539|2452 → 2051|1933|2239|31|.940|35.0%|
|Wind|7691 → 7752|1888 → 2340|4702 → 4387|1375|9523|1142|.191|32.3%|
|Solar|1745 → 2133|1283 → 1985|1223 → 1937|677|4272|−810|.884|28.8%|

Normalized A MAEs were 3.17%, 51.07% and 25.33%. Wind presents the largest relative obstacle. Its RMSE rose from 9467 MW in ordinary hours to 9850 across 1254 ramp hours despite slightly lower ramp MAE. The first ramp lacks a predecessor. A beats operator demand here but neither operator vintages nor GFS publication times are verified. B and C never feed the price models. Standalone comparisons use the saved Phase 2 winners. The cascade uses separate fixed historical refits.

[All slices and baselines](final_test_leaderboard.csv) · Forecast plots (local research archive)
