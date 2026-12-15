# Evaluating cascaded fundamental forecasts for German–Luxembourg day-ahead electricity prices and uncertainty

## Abstract

A preregistered historical model achieved hourly MAE of 26.58 EUR/MWh across all 8760 hours of 2025, 15.4% below daily persistence. Adding predicted fundamentals to a matched expanding model reduced test MAE by 0.74, reversing the validation ranking. Both block-bootstrap intervals for that difference included zero. The original hypothesis of consistent point-forecast improvement remains unsupported. Annual prediction interval coverage concealed severe conditional failures. A hypothetical flexible consumer benefited from hourly rankings under strong assumptions.

## Introduction

Supply from wind and solar changes how much demand must be met by other generators. Forecasting these quantities before forecasting price could help anticipate tight or oversupplied hours. It could also compound upstream errors. A useful comparison must hold model family and training window constant.

## Research questions

Does a cascade improve out-of-sample hourly MAE beyond the historical price specification? Do frozen intervals transfer across regimes? Can imperfect forecasts reduce hypothetical alert loss or the cost of meeting a fixed energy requirement?

## Electricity market background

Day-ahead auctions match supply and demand subject to network constraints. DE-LU prices can be negative when flexible demand is scarce and supply is costly to reduce. Hourly products and quarter-hour products expose consumers to different variation within an hour. See the [market review](01_market_fundamentals.md).

## Dataset provenance

The [audit](../data_audit/02_data_quality_report.md) covers 11,867,931 source observations. German SMARD fundamentals and DE-LU Energy-Charts prices differ in geographic footprint. Six weather locations provide incomplete spatial proxies. Keep provider series separate given unresolved generation discrepancies. The [inventory](../data_audit/source_inventory.csv) identifies source endpoints and limitations.

## Data preprocessing

The 2019–2025 grid contains 61,368 UTC hours with Berlin delivery dates. Sum interval energy and divide by elapsed hours for average MW. Use duration weights for price and retain signed observations. Residual demand subtracts wind and solar from load. Missing published timestamps remain unknown. See [feature definitions](../experiments/02_feature_engineering_report.md).

## Forecast-origin methodology

At 11:00 Berlin time on the prior date, predict all elapsed hours of the next local day. Historical observations require interval end plus three hours by assumption. This excludes some delivery-relative 24-hour lags. Publication vintages cannot be reconstructed from archive retrieval times.

## Experimental design

Development used chronological folds, 2024 validation and 43,824 hours of upstream out-of-fold forecasts. GFS validation was restricted to Q4. The [protocol](final_evaluation_protocol.md) and [execution supplement](../../configs/locked_v3.json) preceded test access. For each cascade target the fixed 31-leaf LightGBM used 52,224 eligible rows through 30 December 2024. All price estimators, thresholds and calibration offsets stayed frozen.

## Fundamental forecasting

Historical demand, wind and solar MAE increased from 1614, 7691 and 1745 MW to 1684, 7752 and 2133 MW. Wind MAE fell to 2340 with oracle ERA5 and 4387 with the GFS proxy. Timing differences preclude operational attribution. The [standalone comparison](../experiments/10_final_fundamental_results.md) also shows operator wind and solar estimates substantially outperforming historical models.

## Electricity price forecasting

The [primary 36-month P03](../experiments/11_final_price_results.md) deteriorated from 24.03 to 26.58 EUR/MWh while daily persistence improved from 33.41 to 31.41. Weekly persistence scored 32.81. Expanding P03 and P09 scored 25.97 and 25.24 against 24.50 and 24.88 in validation. Changing the champion after this comparison would contaminate the holdout.

## Probabilistic forecasting

Seven rearranged P09 quantiles yielded mean pinball loss 8.69 EUR/MWh. Despite 90.40% annual coverage at nominal 90%, the interval covered just 58.68% of negative-price hours. Realized price groups diagnose weaknesses after delivery. They cannot directly select forecast corrections at issuance.

## Negative and extreme-price classification

Negative hours accounted for 6.58%. The fixed classifier recalled 48.78% with 49.21% precision. At the two high thresholds only two of eleven and zero of one positive hours were detected. With so few events, high ranking scores cannot establish dependable alerts. See [probability diagnostics](../experiments/12_final_probabilistic_results.md).

## Error propagation

In the [exploratory validation analysis](../experiments/09_fundamental_error_propagation.md), absolute price errors correlated .370 with residual-load errors and .322 with wind errors. P08 MAE rose from 14.93 to 42.58 across residual-error quartiles. Shared shocks could affect both. Artificial joint error perturbations increased validation MAE by 1.411 at full scale. These diagnostics do not identify causal contributions.

## Market regime sensitivity

Champion MAE reached 56.03 in negative hours and 250.12 above 355 EUR/MWh. The [resolution analysis](../experiments/13_market_resolution_transition.md) found Q4 hourly MAE of 28.04 versus 26.08 earlier. Repeating hourly predictions across native quarters yielded 29.25. Seasonal variation confounds the transition.

## Locked-test evaluation

All 365 origins survived completeness checks, including one 23-hour and one 25-hour day. No target gaps or excluded days occurred. The [manifest](../experiments/final_test_manifest.json) binds the forecast inputs, predictions, decisions and outcomes. Test results are now spent evidence.

## Decision-utility experiments

Under [hypothetical scheduling](../experiments/14_decision_utility_results.md) with 6 MWh daily and a 1 MW cap, point forecasts cost EUR 106,125 versus 113,330 with persistence and 153,565 with fixed hours. The uncertainty penalty worsened the specified cost-risk score. Negative alerts reduced loss from 1152 to 880 when misses cost twice as much as false alarms. Equal penalties eliminated that advantage.

## Statistical uncertainty

Paired circular resampling used 1500 draws at seed 1729. At 168 hours per block the champion's MAE gain over daily persistence was 4.84 [2.70,6.89] EUR/MWh. The controlled P03 minus P09 difference had 95% intervals [−0.13,1.60] and [−0.01,1.49] for 168 and 336 hours. [Secondary contrasts](../experiments/final_test_bootstrap.csv) are exploratory. These intervals describe sampled temporal variation conditional on fixed fits, excluding refit uncertainty and transaction costs.

## Limitations

One year offers limited information about rare events. Revised measurements, unverified weather releases and the assumed reporting delay prevent genuine point-in-time claims. Marginal quantiles omit daily dependence. Flat hourly schedules ignore equipment constraints, executable prices and imbalance settlement. No realized profit was measured.

## Future research

Collect timestamped forecast vintages, native quarter-hour bids and releases. Preregister a new prospective sample. Compare the same windows with stronger wind forecasts and validate joint daily uncertainty against realistic load constraints.

## Conclusion

The strongest reproducible conclusion is improvement over persistence. Neither a stable incremental cascade advantage nor reliable rare-event protection follows from these results.

## References

- [EPEX SPOT trading brochure](https://www.epexspot.com/sites/default/files/2024-02/Trading%20brochure%202024.pdf#page=5)
- [ENTSO-E single day-ahead coupling](https://www.entsoe.eu/network_codes/cacm/implementation/sdac/)
- [Bundesnetzagentur SMARD](https://www.smard.de/) and [Fraunhofer ISE Energy-Charts](https://api.energy-charts.info/)
- [Open-Meteo archive documentation](https://open-meteo.com/en/docs/historical-weather-api) and [previous runs](https://open-meteo.com/en/docs/previous-runs-api)

## Reproducibility appendix

The [receipt](final_evaluation_receipt.json) records hashes, run IDs and checks. Local artifacts are required for full verification. Use the [repository guide](../../README.md) and notebooks 10–12 for read-only analysis. Keep the original evaluation intact. Any replication must use a separate archive with matching input hashes.
