# Locked evaluation protocol · v2

This protocol was selected using development data through 2024. The final period is all local 2025 deliveries. No test scores exist at freeze. [Machine settings](../../configs/final_evaluation.yaml) specify exact inputs, fitted estimator parameters, event thresholds, calibration offsets and dataset hashes. Verify the SHA-256 receipt over the LF-normalized YAML followed by this document before evaluation. Archive any deviation separately.

## One pass

Use the saved P03 36-month LightGBM, calibrated P09 quantile family and three P03 event classifiers without further price fitting. If recovery is necessary, reproduce development predictions before unlocking. Keep preselected previous-eligible-day persistence as the primary skill reference and weekly persistence as secondary. Point selection minimizes 2024 MAE in historical Track A. Event selection maximizes average precision. Quantiles minimize mean pinball loss. Retain unadjusted and adjusted intervals. Compare the expanding P03 and P09 point specifications as secondary diagnostics.

Use the preceding local 11:00 origin and complete local delivery days. Hourly actuals require a three-hour delay after interval end. Preserve both autumn folds and signed prices. Limit the forecast-weather and retrospective tracks to research. Do not inject actual future fundamentals, revised weather, operator forecasts or later-published prices into live claims. There is no verified as-of archive.

For P09 test fundamentals only, fit the fixed Phase 2 Track A 31-leaf LightGBM separately per target using development features and complete training days through 30 December 2024. Enforce label eligibility against the first 2025 origin, keeping prior exclusions. Floor generation at zero. Reject nonpositive predicted load. Build the derived features from predicted values per origin. If any required day is incomplete, record it and exclude the entire day in paired comparisons. Do not use observed substitutes.

## Scoring

Evaluate hourly EUR/MWh for the full year, January–September and October–December separately. From October average four complete quarter prices for a flat hourly delivery. For a secondary native-resolution diagnostic repeat the hourly prediction across four quarters and score against the retained native prices with duration weighting. Never present it as a quarter-specific model. Report missingness and counts.

Report MAE, RMSE, median absolute error, signed bias, R² and MAE skill. Give exploratory paired 95% circular block intervals with 1,500 draws at 168 and 336 hours. Break down by local season, hour, elapsed horizon, training volatility quartiles, negative hours, high prices, predicted ramps and realized penetration and residual-load quartiles. Realized strata serve analysis only.

For negative and extreme events report counts, prevalence, ROC AUC, average precision, precision, recall, F1, balanced accuracy, Brier and log loss, confusion matrix and contiguous-episode recall. Use null for undefined metrics. For quantiles report pinball and empirical frequencies after within-row sorting. Apply frozen signed offsets and enforce nesting around the median. Score interval coverage, width and interval score for each level. The p99 threshold is a fallback with no positive calibration examples.

## Governance

Do not change features, training dates, thresholds, preprocessing, calibration, selections or weights based on test outcomes. Save one immutable evaluation and disclose failed hypotheses. Further iterations require a new prospective holdout. A later nonfinancial utility study can compare fixed negative-price alerts with always-alert and never-alert policies using a preregistered false-negative cost of two units and false-positive cost of one. No transaction or P&L interpretation.
