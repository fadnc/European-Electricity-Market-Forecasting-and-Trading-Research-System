# EnergyQuant interview questions

Practise answering each question in under a minute, then use the answer notes to check your reasoning and numbers.

1. **What problem does EnergyQuant solve?**

   It studies day-ahead DE-LU prices and tests whether forecasted fundamentals help beyond calendar and price history. The application makes the frozen results explorable through replay and a synthetic demo.

2. **What did you build end to end?**

   Source acquisition and checksum receipts, UTC-normalized Parquet, chronological features and model fitting, frozen evaluation, a constrained scheduling experiment, and a dashboard, API and evidence-bound assistant.

3. **Why are 11.87 million source rows different from 61,368 canonical hours?**

   Source rows span providers, variables, sites and native frequencies. The canonical count is the number of hourly delivery intervals placed on the modelling grid.

4. **How did you handle geography and units across providers?**

   Keep German generation separate from DE-LU market prices and distinguish measured energy from average power. Convert with the actual interval duration and align by UTC delivery time.

5. **Why store timestamps in UTC and still use Berlin time?**

   UTC uniquely identifies each delivery interval, including the repeated autumn hour. Berlin time defines the local delivery date, calendar features, and day-ahead issuance time.

6. **How did you prevent forecast-time leakage?**

   Anchor each forecast at 11:00 Berlin on the previous day. Enforce interval end plus three hours before using historical values and labels. Purge ineligible labels at boundaries and keep realized future weather out of operational claims. Publication vintages remain unverified.

7. **Why train the downstream model on out-of-fold fundamental forecasts?**

   It should learn on upstream predictions with errors similar to those it will see at inference. Chronological folds create these predictions using earlier data. Realized fundamentals are only suitable for oracle diagnostics.

8. **How did you select and evaluate the champion?**

   Select on development data through 2024 and freeze the model, event thresholds and calibration. Evaluate against 8,760 hours in 2025. That holdout is now consumed.

9. **Why compare against daily and weekly persistence?**

   Daily and weekly patterns already provide predictive signal. Use an eligible previous-day price and an eligible weekly reference. The frozen LightGBM improved their MAE by 15.40% and 19.00%, respectively.

10. **Did predicted fundamentals actually improve price forecasts?**

    Expanding P09 gained €0.74/MWh over matched expanding P03 in 2025. The earlier validation ordering reversed. The 168-hour block interval [−€0.13, €1.60] includes zero. Comparing P09 directly with the champion also changes the training-window length.

11. **Why use a paired block bootstrap?**

    Resample both models at the same delivery indices and preserve dependence within contiguous blocks. The study used circular blocks of 168 and 336 hours. The intervals describe the archived paired loss series and omit model refit uncertainty.

12. **Why report both MAE and RMSE?**

    MAE expresses typical absolute error in price units. RMSE weights large misses more heavily. The champion scored €26.58/MWh MAE and €38.73/MWh RMSE. Percentage errors can mislead when prices approach zero or turn negative.

13. **Why report average precision alongside AUROC?**

    Rare events can rank well despite low practical precision or recall. Negative-price AUROC was 0.921 and average precision was 0.543. The P99 classifier faced one positive hour and caught none at its fixed threshold.

14. **How did you generate and calibrate the price intervals?**

    Fit seven conditional quantiles with pinball loss, sort predictions within each hour to eliminate crossing and apply signed offsets estimated from earlier chronological residuals. Nest the resulting intervals. Market shift and serial dependence limit guarantees.

15. **What does the 90.40% versus 58.68% coverage gap tell you?**

    Annual marginal coverage can mask failure in a regime. The second statistic conditions on realized negative prices. It is a diagnostic of historical undercoverage and cannot directly select intervals at issuance.

16. **What changed when the market switched to quarter-hour prices?**

    From October 2025 the hourly targets average four equal-duration quarter prices. Repeating an hourly forecast across four quarters measures resolution mismatch. No native quarter-hour forecast was fitted.

17. **How does the flexible-load optimisation work?**

    Minimize forecast-weighted energy cost with equal daily energy and an hourly power cap. In the absence of ramp or other intertemporal constraints, filling cheaper feasible hours first solves the linear problem. Compare the hypothetical settlement against fixed, persistence and hindsight schedules.

18. **Why didn’t the interval-width penalty improve scheduling?**

    The fixed penalty uses marginal hourly widths and does not model day-wide dependence. It modestly lowered daily cost variation but raised total cost and worsened the predefined cost-risk score in this experiment.

19. **How does the assistant verify an answer?**

    LangGraph picks an allowlisted deterministic tool, retrieves bounded evidence and compares reported numbers and citations against a repeated lookup. A failed verification withholds the claim. The 23-question benchmark evaluated offline routing and evidence use.

20. **What would you build or measure next?**

    Archive timestamped publication and forecast vintages, then preregister a new evaluation period. Test native quarter-hour forecasts and joint daily uncertainty before adding realistic constraints or making operational claims.

[Interview walkthrough](interview.md) · [Statistical methods](STATISTICS.md) · [Final research report](../reports/research/final_research_report.md)
