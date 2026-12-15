# DE-LU hourly prices · 2024 validation

**Predicted fundamentals did not consistently improve price MAE.** The best eligible validation result was 24.026 EUR/MWh for calendar and historical price LightGBM trained on the latest 36 months. Its RMSE was 38.477, median absolute error 16.728, bias +3.007 and R² 0.467. Selection across many candidates makes these development scores optimistic. No claims of executable trading or verified availability are warranted.

## Cohort and forecast clock

The v1 fixed LightGBM file had 43,824 unique Track A rows, 2020–2024. Origins, local delivery, folds, training endpoints, complete predictions, nonnegative generation, strictly positive demand and derived arithmetic passed checks. The 2019 warm-up and 31 December 2023 purge are absent. Excluding 31 January 2020 from every fit because of missing operator load leaves 35,016 training and 8,784 validation rows. Gold v2 has 196 columns plus the UTC index. Realized and operator fields are isolated in a companion file. The [manifest](price_split_manifest.json) contains hashes and exact feature lists. Only 2020–2024 local deliveries enter v2.

Use 11:00 Berlin on D−1. The [EPEX SPOT trading brochure](https://www.epexspot.com/sites/default/files/2024-02/Trading%20brochure%202024.pdf#page=5) gives an earliest normal publication around 12:57 for coupled auction results. D−1 delivery prices ordinarily clear on D−2. A normal schedule cannot verify a first-release vintage for each archived price. Retain Phase 2's conservative hour-end plus three hours for history, including price. Day1 steps back another local date when required. Repeated dates retain both UTC instants. Each forecast uses a complete local delivery day. The first predicted ramp on each day is zero by convention.

## Benchmarks and matched ablations

Last price MAE 44.80, previous eligible day 33.41, weekly 32.73, weekday/hour training mean 44.66, trailing 168-hour median 32.80 and weekly persistence corrected by median training error per hour 32.72. Day1 won the 2023 persistence comparison and remains the skill denominator even though weekly was stronger in 2024. Skill is 1 − MAE/model-reference MAE, with the candidate MAE in the numerator. Prices remain signed.

[P01–P11 results](price_ablation_results.csv) use common observations. P01 calendar only, P02 price history, P03 both, P04 adds delayed German history. P05 and P06 add predicted demand or renewables to P04. P07 adds both, P08 adds predicted residual load and penetration, P09 also uses predicted ramps and daily summaries. P10 and P11 augment P04 with future actual and operator fundamentals respectively. They are separate diagnostics, excluded from selection. No additional weather OOF was generated. Phase 2 B and C are not mixed into A.

LightGBM MAE moved from 24.50 (P03) to 24.41 (P04), 24.67 (P07), 25.01 (P08) and 24.88 (P09). XGBoost P05 reached 24.26 versus 24.53 for P03. With P09 it rose to 25.24. The [leaderboard](price_leaderboard.csv) includes all 67 point forecasts. No SHAP attribution is causal.

## Search and uncertainty

Two candidates per family were compared by mean MAE over expanding 2022 and 2023 folds using P03 and a whole-day purge. These choices were shared across feature sets. [Inner results](price_search.csv) include losing variants. The averaging trial used separate fixed first variants of Ridge, XGBoost and LightGBM trained before 2023 on P03 and P09. Weights used 2023 only and constituent models remained fixed. Equal, inverse MAE and nonnegative least squares produced 24.71, 24.71 and 24.96 MAE respectively.

[Paired circular moving-block bootstrap](price_bootstrap.csv) uses 1,500 draws at 168 hours to retain weekly dependence and 336 hours for sensitivity. Positive means lower MAE after adding predictors. LightGBM P03→P09 gain −0.379, exploratory 95% interval [−1.438, 0.622]. P04→P09 −0.471 [−1.223, 0.228]. XGBoost P03→P09 −0.703 [−1.717, 0.168]. The longer blocks also include zero. No familywise significance claims are made. The intervals condition on fixed development selections.

Point diagnostics (local research archive)
Ablations (local research archive)
