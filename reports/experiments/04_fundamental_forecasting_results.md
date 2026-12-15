# Fundamental forecasts

Lowest validation MAE among fitted variants per target and track. Selection on this validation set gives optimistic estimates. No locked scores. A uses assumed history, B adds oracle ERA5, C adds nominally eligible GFS or uses its matched base. Never rank C against full-year A/B. Negative outputs were retained and separately clipped at zero for fitted wind and solar models.

Errors are MW. Bias is prediction minus actual. NMAE divides MAE by the mean absolute target on the scored sample. Skill is one minus MAE divided by day7 MAE. Undefined ratios remain null. Fit and inference times are seconds.

```text
           prediction    n       mae      rmse   nmae      bias     r2  skill  fit_s  infer_s
      A_load_xgb_base 8784 1613.5008 2201.8881 0.0304 -107.7398 0.9417 0.3895 1.4341   0.0145
A_solar_lgb_base_clip 8784 1745.1136 3491.5134 0.2427 -220.7858 0.8987 0.2862 1.7195   0.0187
A_wind_lgb_small_base 8784 7691.2089 9447.0826 0.4888  647.5688 0.2981 0.2963 1.5628   0.0144
       B_load_xgb_all 8784 1488.3118 2050.0012 0.0281  -67.6147 0.9494 0.4369 2.1148   0.0187
 B_solar_xgb_all_clip 8784 1282.8577 2554.5234 0.1784 -897.2760 0.9458 0.4753 2.0263   0.0192
       B_wind_lgb_all 8784 1887.6085 2542.2929 0.1200 -562.9609 0.9492 0.8273 4.2661   0.0366
 C_load_lgb_small_all 2209 2452.3151 3408.9546 0.0447  -62.8507 0.8620 0.1517 0.4145   0.0094
 C_solar_lgb_all_clip 2209 1222.6780 2791.3262 0.4407  822.9448 0.7142 0.0048 0.5450   0.0068
 C_wind_lgb_small_all 2209 4701.9254 6335.9652 0.2643  225.3197 0.7340 0.6484 0.3628   0.0061
```

## Matched feature comparisons · unclipped validation MAE

```text
model                      lgb    ridge      xgb
target track config
load   A     base       1657.4   1949.6   1613.5
             calendar   2707.4   3838.3   2678.6
             history    2180.1   2483.6   2251.0
       B     all        1518.6   1838.2   1488.3
       C     all        2503.3   3311.9   2496.7
             base       2522.9   3494.0   2531.6
solar  A     base       1751.8   2196.1   1802.1
             calendar   2263.0   4975.1   2274.1
             history    1778.4   2200.6   1815.8
       B     all        1287.6   1903.6   1289.3
       C     all        1232.4   3860.8   1321.5
             base       1717.0   3928.9   1806.7
wind   A     base       7785.2   7711.7   7804.7
             calendar   8310.2   7959.3   8242.3
             history    7927.5   7828.1   7872.7
       B     all        1887.6   2530.9   1899.3
       C     all        4886.3   7597.4   4919.4
             base      11917.6  13792.4  10406.3
```

[Leaderboard](experiment_leaderboard.csv) includes clipping pairs and small-tree trials. [Importance](shap.csv) uses native TreeSHAP. Segmented scores in artifacts/phase2/segmented_metrics.csv use training 25th and 75th percentiles and the training 90th percentile of absolute hourly changes. The first change is unknown. Interpret SHAP as model attribution only.

Unique fitted trials took 68.6 summed fit seconds. Peak process working set was 774.2 decimal MB. Sizes in bytes and prediction times are in the leaderboard. Timings exclude preprocessing, OOF, tracking and plots.

## Expanding annual predictions

Fixed Track A LightGBM with 31 leaves. The first year supplies training history only. A day purged from the main development split is absent. No validation-selected winner supplies downstream features.

```text
      training  predictions                last_label              first_origin
fold
2020      8400         8784 2019-12-30 22:00:00+00:00 2019-12-31 10:00:00+00:00
2021     17184         8760 2020-12-30 22:00:00+00:00 2020-12-31 10:00:00+00:00
2022     25944         8760 2021-12-30 22:00:00+00:00 2021-12-31 10:00:00+00:00
2023     34704         8736 2022-12-30 22:00:00+00:00 2022-12-31 10:00:00+00:00
2024     43464         8784 2023-12-30 22:00:00+00:00 2023-12-31 10:00:00+00:00
```
