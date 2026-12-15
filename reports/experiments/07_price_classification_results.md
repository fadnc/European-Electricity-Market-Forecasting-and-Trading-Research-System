# Negative and high-price events

Models fit through 30 December 2022, with 2023 used for thresholds and 2024 for evaluation. No resampling or class weighting was applied to preserve natural frequencies. Logistic regression uses training-only scaling. Compare [all probabilities and decisions](classification_leaderboard.csv) against a constant fit-period frequency. Thresholds maximize 2023 F1, with a 0.5 default when either class is missing. The original [degenerate threshold attempt](failed_single_class_threshold.csv) picked near-zero p99 thresholds with no positives and is invalid for selection. This correction followed inspection of the failed run. The resulting p99 rule remains exploratory.

- Negative means strictly below zero. 481 training hours (1.83%) and 457 validation hours (5.20%). P03 LightGBM gave AP 0.441 vs frequency 0.052, AUROC 0.893, F1 0.481, precision 0.463, recall 0.501 and Brier 0.0418. It detected 229 hours and missed 228, with 266 false positives. P08 LightGBM AP was only 0.217. Adding the entire bundle did not help. This comparison does not isolate penetration alone.
- Extreme prices strictly exceed training quantiles €396.655 and €560.342/MWh. P95 had two calibration positives and 25 validation positives. P03 logistic gave AP 0.132 and recall 0.12, detecting three of seven episodes. P08 XGBoost had the highest F1 of 0.124. P99 had no calibration positives and ten validation positives in four episodes. P03 logistic AP was 0.038 and recall zero. A high AUROC is insufficient evidence of useful alarms.

Episode recall counts contiguous positive runs with any detected hour. Reliability uses equal-count bins. Selection uses AP among fitted models with threshold outcomes reported separately.

Negative (local research archive)
High (local research archive)
Extreme (local research archive)
