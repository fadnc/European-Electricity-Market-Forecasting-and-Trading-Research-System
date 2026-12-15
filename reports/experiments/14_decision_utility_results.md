# Hypothetical flexibility and alert utility

The [frozen rules](../../configs/locked_v3.json) allocate 6 MWh each Berlin day at 0–1 MW. Six cheapest elapsed hours win with stable UTC ties, except uniform allocation. Fixed ranks historical hourly means. Uncertainty adds one quarter of marginal 80% width to champion estimates. Marginals cannot describe joint daily risk. All 365 days satisfy identical requirements including DST. Prices enter only after scheduling. Hindsight runs separately.

|Policy|EUR at zero fee|EUR/MWh|
|---|---:|---:|
|Uniform|195615.86|89.32|
|Fixed|153565.34|70.12|
|Persistence|113329.71|51.75|
|Point|106125.11|48.46|
|Uncertainty|110585.34|50.50|
|Hindsight|98809.76|45.12|

Point cost was 47440.22 below fixed but up to 103.96 higher on a single day. Width penalization cut daily SD from 270.78 to 268.35 while increasing mean daily cost plus 0.25 SD from 358.45 to 370.06. Fees of 2 and 5 EUR/MWh added 4380 and 10950 uniformly across 2190 MWh. These hypothetical comparisons omit execution, imbalance, ramp and equipment costs.

At two loss units per missed negative hour and one per false alarm, classifier loss was 880 versus 1152 for never or historical frequency, 8184 for always and zero with hindsight. Equal penalties reversed the advantage (585 vs 576 for never). At four per miss the comparison was 1470 vs 2304. No threshold was optimized here.

[Costs](decision_utility_results.csv) · [Monthly comparisons](final_monthly_costs.csv) · [Alerts](final_alerts.csv) · Schedules (local research archive)
