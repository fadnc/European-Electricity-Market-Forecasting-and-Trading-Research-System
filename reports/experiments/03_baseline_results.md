# Retrospective benchmarks

A and B have identical validation targets. C uses October–December. Last uses the last eligible actual. Day1 and day7 use the Berlin clock hour, stepping back on unavailability or a missing DST hour. Seasonal mean is a training-only weekday/hour cell. Drift corrects weekly persistence by the median training error per hour. Operator is a retrospective SMARD reference and is excluded from predictors. Benchmark computation is charged to inference.

Errors are MW. Bias is prediction minus actual. NMAE divides MAE by the mean absolute target on the scored sample. Skill is one minus MAE divided by day7 MAE. Undefined ratios remain null. Fit and inference times are seconds.

```text
                     prediction    n        mae       rmse   nmae       bias      r2   skill  fit_s  infer_s
          A_load_last_benchmark 8784  8027.6003 10345.7152 0.1515  1529.4110 -0.2878 -2.0374    0.0   0.0001
          A_load_day1_benchmark 8784  5725.6294  7757.0887 0.1080   -32.4117  0.2760 -1.1664    0.0   0.0001
          A_load_day7_benchmark 8784  2642.9116  4089.4368 0.0499   -33.3376  0.7988  0.0000    0.0   0.0001
 A_load_seasonal_mean_benchmark 8784  4450.5395  5422.6818 0.0840  2390.9486  0.6462 -0.6840    0.0   0.0086
         A_load_drift_benchmark 8784  2643.1670  4089.4678 0.0499    -8.3792  0.7988 -0.0001    0.0   0.0052
      A_load_operator_benchmark 8784  1962.6556  2551.5237 0.0370  -400.8346  0.9217  0.2574    0.0   0.0001
         A_solar_last_benchmark 8784  7021.7391 11129.3837 0.9767 -4203.5179 -0.0294 -1.8719    0.0   0.0001
         A_solar_day1_benchmark 8784  2048.4593  4248.1090 0.2849     0.0377  0.8500  0.1622    0.0   0.0001
         A_solar_day7_benchmark 8784  2444.9865  4960.0935 0.3401   -10.5997  0.7955  0.0000    0.0   0.0001
A_solar_seasonal_mean_benchmark 8784  4340.6346  7388.7415 0.6038 -1556.8645  0.5463 -0.7753    0.0   0.0044
        A_solar_drift_benchmark 8784  2445.0356  4960.1825 0.3401   -17.8705  0.7955 -0.0000    0.0   0.0023
     A_solar_operator_benchmark 8784   568.6304  1163.9281 0.0791    99.5184  0.9887  0.7674    0.0   0.0001
          A_wind_last_benchmark 8784  8638.7772 11117.2575 0.5490   334.0593  0.0280  0.2096    0.0   0.0001
          A_wind_day1_benchmark 8784  9100.7481 11749.7849 0.5783    23.1402 -0.0858  0.1673    0.0   0.0001
          A_wind_day7_benchmark 8784 10929.4152 14208.3510 0.6945   444.2253 -0.5877  0.0000    0.0   0.0001
 A_wind_seasonal_mean_benchmark 8784  9028.8629 11321.5913 0.5738 -1319.9472 -0.0081  0.1739    0.0   0.0043
         A_wind_drift_benchmark 8784 10931.6330 14209.6067 0.6947   463.4128 -0.5880 -0.0002    0.0   0.0033
      A_wind_operator_benchmark 8784  1382.7657  1965.7834 0.0879    22.3014  0.9696  0.8735    0.0   0.0001
          C_load_last_benchmark 2209  8090.9249 10506.4607 0.1473  1448.9878 -0.3108 -1.7989    0.0   0.0001
          C_load_day1_benchmark 2209  5167.7166  7102.1433 0.0941   -26.9255  0.4010 -0.7876    0.0   0.0001
          C_load_day7_benchmark 2209  2890.7976  4287.6707 0.0526   270.3807  0.7817  0.0000    0.0   0.0001
 C_load_seasonal_mean_benchmark 2209  5161.4097  6361.0534 0.0940 -3836.7929  0.5195 -0.7855    0.0   0.0027
         C_load_drift_benchmark 2209  2894.2741  4284.3591 0.0527   201.0908  0.7820 -0.0012    0.0   0.0013
      C_load_operator_benchmark 2209  2492.0955  3094.9282 0.0454 -1685.3373  0.8863  0.1379    0.0   0.0001
         C_solar_last_benchmark 2209  2776.8334  5841.6441 1.0010 -2647.9554 -0.2515 -1.2603    0.0   0.0001
         C_solar_day1_benchmark 2209  1019.8130  2570.0308 0.3676   139.8705  0.7578  0.1699    0.0   0.0001
         C_solar_day7_benchmark 2209  1228.5199  2768.7567 0.4429   326.3316  0.7188  0.0000    0.0   0.0001
C_solar_seasonal_mean_benchmark 2209  7267.1622 11035.8944 2.6196  7264.0711 -3.4668 -4.9154    0.0   0.0025
        C_solar_drift_benchmark 2209  1306.1088  2842.5474 0.4708   472.6247  0.7037 -0.0632    0.0   0.0012
     C_solar_operator_benchmark 2209   455.8900  1050.1179 0.1643   264.6999  0.9596  0.6289    0.0   0.0001
          C_wind_last_benchmark 2209  9848.4770 12514.9392 0.5536   596.0241 -0.0379  0.2635    0.0   0.0001
          C_wind_day1_benchmark 2209 10426.3910 13150.5008 0.5861  -115.0658 -0.1459  0.2203    0.0   0.0001
          C_wind_day7_benchmark 2209 13372.5465 17080.6386 0.7517   896.0574 -0.9332  0.0000    0.0   0.0002
 C_wind_seasonal_mean_benchmark 2209 10877.2020 13709.9630 0.6114 -5042.6754 -0.2455  0.1866    0.0   0.0027
         C_wind_drift_benchmark 2209 13367.5268 17078.7306 0.7514   770.1589 -0.9328  0.0004    0.0   0.0017
      C_wind_operator_benchmark 2209  1448.2783  2033.2367 0.0814  -205.1463  0.9726  0.8917    0.0   0.0001
```
