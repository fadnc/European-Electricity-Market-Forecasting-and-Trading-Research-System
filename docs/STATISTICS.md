# Statistics and modelling

## Samples and distribution

The 2019–2025 archive includes 11,867,931 normalized observations, with 711,064 null cells across parallel source grids, zero duplicate keys and zero absent grid slots under the audit definition. The canonical grid has 61,368 hourly delivery intervals. Native prices change from hourly to quarter-hourly in October 2025, with four equal-duration prices averaged for modelling. [Data audit](../reports/data_audit/02_data_quality_report.md)

The development EDA covers 52,608 hours from 2019–2024. The Track A feature manifest has 43,464 train, 8,784 validation and 8,760 locked rows after eligibility and warm-up. Matched price training uses 35,016 rows after its stronger exclusions. Track C has a shorter forecast archive and Q4 2024 validation. OOF Track A has 43,824 development rows before the downstream exclusions. [Split manifest](../reports/experiments/split_manifest.json) · [Price design](../reports/experiments/05_price_forecasting_results.md)

Development prices had median €66.18/MWh and ranged from −€500 to €936.28/MWh. Mean annual price was €235.45/MWh in 2022 and €78.51/MWh in 2024. Wind speed and wind output had Pearson correlation 0.946, solar radiation and PV output 0.925, and residual load and price 0.363. ERA5 correlations are retrospective. Price autocorrelation at 24 and 168 hours was 0.891 and 0.812, with strong daily and weekly dependence. The 2025 archive includes 576 negative hours (6.58%), 11 above the frozen P95 threshold and one above P99. [Development EDA](../reports/experiments/01_eda_report.md) · [Events](../reports/experiments/final_test_classification.csv)

## Feature equations

Let $t$ denote the delivery hour and $o$ its issuance time. $h=(t-o)/1\mathrm{h}$ is elapsed horizon. A delivery-relative lag $x_{t-k}$ is eligible if $t-k+4\mathrm{h}\le o$. The latest eligible start is $\ell=o-4\mathrm{h}$. For $m$ eligible hours, $\bar{x}_m=m^{-1}\sum_{j=0}^{m-1}x_{\ell-j}$ and rolling sample standard deviation is $\sqrt{\sum_j(x_{\ell-j}-\bar{x}_m)^2/(m-1)}$. Encode local hour $u$ with $\sin(2\pi u/24)$ and $\cos(2\pi u/24)$ and weekday similarly with period seven.

Residual load $R=L-W-S$ subtracts wind and solar from load. Renewable penetration is $(W+S)/L$ and may exceed one. A ramp is the difference $x_t-x_{t-1}$, in MW per hourly step for generation. Price cascade features substitute predicted fundamentals and derive daily summaries within forecast origins. [Feature code](../src/energy_ml/features/origins.py) · [Price features](../src/energy_ml/datasets/price.py)

## Regression

Linear regression predicts $x^\top\beta+b$ by minimizing squared residuals. Ridge adds $\lambda\|\beta\|_2^2$. Elastic Net combines $\ell_1$ shrinkage and $\ell_2$ stabilization, reducing sensitivity to correlated lag families when trained with fold-local scaling. Gradient boosting adds shallow trees to improve the current model along a loss gradient. LightGBM bins continuous features and grows split leaves under size and depth constraints. XGBoost uses first- and second-order gradient statistics and penalizes tree complexity and leaf weights. Leaf limits, learning rate and regularization control variance. Trees can capture price regimes and interactions between demand, renewables, calendar and historical prices. Trees offer limited extrapolation beyond observed extremes. [Estimator configurations](../src/energy_ml/models/price.py)

For signed residual $e=\hat y-y$ and $n$ rows:

|Statistic|Definition and interpretation|
|---|---|
|MAE|$n^{-1}\sum|e|$. Typical absolute error with linear penalty.|
|RMSE|$\sqrt{n^{-1}\sum e^2}$. Emphasizes costly large errors.|
|Median absolute error|$\mathrm{median}(|e|)$. Typical error less sensitive to tails.|
|Normalized MAE|$\mathrm{MAE}/\overline{|y|}$. Dimensionless for comparison with average target magnitude.|
|Bias|$\bar e$. Positive means overprediction on average.|
|$R^2$|$1-\sum e^2/\sum(y-\bar y)^2$. Can be negative out of sample.|
|Persistence skill|$1-\mathrm{MAE}_{model}/\mathrm{MAE}_{ref}$. Positive indicates improvement against a named baseline.|

MAPE divides each loss by actual price magnitude. Near-zero values dominate and a zero makes the expression undefined. Signed prices also complicate percentage interpretation. [Scoring implementation](../src/energy_ml/evaluation/scores.py)

## Classification

The negative label is $\mathbf{1}[y<0]$. High-event labels compare against frozen training-price thresholds. Logistic regression estimates $p=(1+\exp(-x^\top\beta-b))^{-1}$. Thresholding $p$ produces true positives (TP), false positives (FP), true negatives (TN) and false negatives (FN). Precision is TP/(TP+FP), recall TP/(TP+FN), and specificity TN/(TN+FP). F1 is the harmonic mean of precision and recall. Balanced accuracy averages recall and specificity. AUROC measures ranking over positive-negative pairs. Average precision weights precision across increments in recall. Its constant-score reference equals prevalence. Brier score averages $(p-y)^2$. Log loss averages $-[y\log p+(1-y)\log(1-p)]$. Losses evaluate probability quality while threshold metrics describe actual decisions. The P99 classifier scored AUROC 0.987 on one positive case and recovered zero positive alerts at its frozen threshold. [Event results](../reports/experiments/final_test_classification.csv)

## Quantiles, intervals and calibration

A conditional quantile $q_\tau(x)$ targets a cumulative probability of $\tau$. Minimize pinball loss $\rho_\tau(u)=\max(\tau u,(\tau-1)u)$ for $u=y-q_\tau(x)$. With $y=100$, forecast 90 and $\tau=0.9$, the loss is 9. A forecast of 110 would cost 1. Separate fits can cross, so sort the seven predictions row-wise. This preserves quantile order and changes the estimator from which each rank may come.

For nominal $1-\alpha$, report width $U-L$ and mean inclusion $\mathbf{1}[L\le y\le U]$. Interval score is $U-L+(2/\alpha)(\max(L-y,0)+\max(y-U,0))$. A 90% interval [70, 110] around outcome 120 has width 40 and score 240. Chronological calibration estimates a signed quantile of $\max(L-y,y-U)$ on earlier residuals, then subtracts it from the lower bound and adds it to the upper bound. The frozen procedure enforces nesting. This is a chronological conformal-style adjustment. Temporal dependence and shifts prevent a formal exchangeability guarantee here. [Interval implementation](../src/energy_ml/models/intervals.py)

Overall empirical 90% coverage was 90.40%. Conditioning on realized negative hours gives 58.68%. The former pools all hours and can hide tail failures. Marginal hourly quantiles also provide no joint distribution for a complete load schedule.

## Paired inference and propagation

Define hourly gain $d_t=|e_{base,t}|-|e_{candidate,t}|$. Sample contiguous stretches from the paired loss series, wrapping at the end, and truncate each replicate to the original sample length. Shared sampling preserves paired comparisons. The report uses 1,500 circular replicates with 168-hour blocks and a 336-hour sensitivity check. The empirical 2.5th and 97.5th percentiles describe sampling variation under these choices. They omit refit variability and are unadjusted across secondary comparisons.

The matched expanding cascade gained €0.74/MWh in 2025 with a 168-hour interval [−€0.13, €1.60]. The direction reversed from 2024. The test estimate and interval cannot establish stable improvement. Comparing P09 against the champion also changes training-window length.

Residual errors obey $e_R=e_L-e_W-e_S$. Joint dependence matters because component errors can cancel or reinforce. Validation correlations between absolute price and fundamental errors were 0.370 for residual load and 0.322 for wind. Perturbation tests replayed joint signed daily errors and evaluated downstream MAE sensitivity. These associations and controlled model-input changes do not identify causal market effects. [Propagation study](../reports/experiments/09_fundamental_error_propagation.md)

## Flexible demand

For forecast costs $\hat c_t$, choose hourly power $z_t$ to minimize $\sum_t z_t\Delta t(\hat c_t+f)$, subject to $\sum_t z_t\Delta t=E$ and $0\le z_t\le P_{\max}$. The frozen setting used $E=6$ MWh, $P_{\max}=1$ MW and $\Delta t=1$ hour. With no intertemporal constraints, transferring energy to any cheaper unfilled interval improves the linear objective. Sorting by price solves it, including negative prices and DST days. The uncertainty variant adds 0.25 times calibrated marginal 80% width to each forecast. Settlement applies realized prices after scheduling. The oracle ranks realized prices with hindsight. Real trading would require executable prices, imbalance charges and equipment constraints. [Utility protocol](../reports/experiments/14_decision_utility_results.md)

## Verified results

|Fundamentals, Track A|2024 MAE MW|2025 MAE MW|2025 RMSE MW|
|---|---:|---:|---:|
|Demand|1,613.50|1,683.60|2,239.26|
|Wind|7,691.21|7,751.57|9,523.23|
|Solar|1,745.11|2,133.49|4,272.25|

|Point price|2024 MAE EUR/MWh|2025 MAE EUR/MWh|
|---|---:|---:|
|Daily persistence|33.41|31.41|
|Weekly persistence|32.73|32.81|
|Frozen P03|24.03|26.58|
|Expanding P03|24.50|25.97|
|Expanding P09|24.88|25.24|

|Event|Positive hours|AUROC|AP|Recall|
|---|---:|---:|---:|---:|
|Negative|576|0.921|0.543|48.78%|
|P95|11|0.897|0.032|18.18%|
|P99|1|0.987|0.009|0%|

|Nominal interval|Rearranged coverage before calibration|Calibrated coverage|Calibrated width EUR/MWh|
|---|---:|---:|---:|
|50%|58.88%|53.08%|53.79|
|80%|76.82%|78.01%|90.54|
|90%|87.53%|90.40%|119.27|

Mean pinball loss was 8.688 EUR/MWh and raw crossing was 61.68%. Rearrangement removes crossings.

|Pairwise gain|Estimate EUR/MWh|168-hour 95% interval|
|---|---:|---:|
|Champion over daily|4.84|[2.70, 6.89]|
|Champion over weekly|6.24|[3.80, 8.87]|
|P09 over expanding P03|0.74|[−0.13, 1.60]|

|Schedule at zero fees|Hypothetical total EUR|
|---|---:|
|Uniform|195,615.86|
|Fixed|153,565.34|
|Daily persistence|113,329.71|
|Point forecast|106,125.11|
|Width penalty|110,585.34|
|Hindsight|98,809.76|

|Engineering measurement|Recorded result|
|---|---|
|Phase 6 full test suite|71 passed in 18.86 seconds on the local workspace|
|Offline agent routing|23/23 fixed questions|
|Offline numeric references / citations|15/15 / 19/19|
|Offline median in-process latency|7.14 ms in the recorded benchmark|
|Independent arithmetic|118/118 checks|

[Leaderboards](../reports/experiments/final_test_leaderboard.csv) · [CAL results](../reports/experiments/final_test_calibration.csv) · [Bootstrap](../reports/experiments/final_test_bootstrap.csv) · [Decision results](../reports/experiments/decision_utility_results.csv) · [Benchmark](benchmark.json)

## Limits

Temporal dependence, crisis-year price changes and post-October resolution shifts constrain generalization. Multiple development comparisons induce selection optimism. Germany and DE-LU have different footprints. Missing vintage data limits leakage claims to the assumed temporal policy. Sparse high events, cascade error propagation and conditional undercoverage remain important. The consumed 2025 holdout offers no fresh confirmation. Cost comparisons depend on hypothetical equipment flexibility and market settlement.
