# Development EDA · 2019–2024

All electricity fundamentals are average MW. Prices are EUR/MWh. The five-land-point ERA5 means are retrospective. The first delivery hour precedes the weather grid. Associations are descriptive.

## Hourly distributions

```text
             load        wind       solar       price
count  52608.0000  52608.0000  52608.0000  52608.0000
mean   55001.2639  14715.2706   5857.3239     95.6492
std     9730.7147  10807.3610   9103.6372     99.0187
min    30902.7500     46.5000      0.0000   -500.0000
25%    47097.0000   5974.9375      2.5000     36.4800
50%    54869.6250  11861.1250    174.3750     66.1800
75%    62639.7500  21407.0625   9261.8750    115.1400
max    81319.5000  52875.5000  46897.5000    936.2800
```

## Annual means

```text
                      load        wind      solar     price
delivery_local
2019            56777.1209  14167.9378  4761.0684   37.6666
2020            55254.6490  14795.8038  5212.2385   30.4707
2021            57602.9153  12965.2315  5277.5053   96.8499
2022            55056.6152  14353.0947  6361.5782  235.4461
2023            52326.6818  16270.2104  6340.6426   95.1755
2024            52994.4055  15736.3270  7189.0293   78.5120
```

## Dependence and daily stationarity

```text
         acf24  acf168     adf   adf_p    kpss  kpss_p  dominant_hours
target
load    0.7988  0.9135 -5.4086  0.0000  1.5838  0.0100           24.00
wind    0.5827  0.2316 -7.1834  0.0000  0.1601  0.1000         2104.32
solar   0.9494  0.8969 -2.8669  0.0493  0.3983  0.0779           24.00
price   0.8911  0.8117 -3.5754  0.0062  1.8348  0.0100           12.00
```

## Pearson associations

```text
speed vs wind              0.9462
temp vs load              -0.1646
sun vs solar               0.9248
residual vs price          0.3631
penetration vs negative    0.3662
wind vs price             -0.2656
```

## Negative hours (%) by wind + solar share

```text
                 mean   size
penetration
(-inf, 0.25]   0.0000  18270
(0.25, 0.5]    0.0051  19627
(0.5, 0.75]    2.4117  11444
(0.75, 1.0]   34.6068   3141
(1.0, inf]    88.0952    126
```

## Extreme prices

Timestamped example rows are retained in the local research archive.

- load has its largest local hourly mean at 11:00 and smallest at 02:00.
- wind has its largest local hourly mean at 21:00 and smallest at 10:00.
- solar has its largest local hourly mean at 12:00 and smallest at 03:00.
- price has its largest local hourly mean at 19:00 and smallest at 03:00.

Daily ADF uses a constant and 14 lags. KPSS uses level stationarity and automatic bandwidth. KPSS p-values at 0.01 or 0.10 are tabulation bounds. Rejection of both nulls can reflect structural breaks. The hourly periodogram excludes cycles longer than one year. STL illustrates a daily component in the final eight weeks. Neither diagnostic guarantees stability.

Solar has a pronounced daily cycle and a mass at zero. Demand varies across working days and weekends. Wind remains persistent across adjacent hours. Temperature aggregates mask nonlinear heating and cooling effects. Solar radiation and wind speed are physically related proxies for generation. High wind and solar shares coincide with negative-price risk. The 2022 price regime raises the risk of temporal distribution shift.

[Provider differences](provider_differences.csv) use matched hourly Energy-Charts minus SMARD values. Onshore signed differences change from +80 MW in 2021 to −432 MW in 2022. Solar differences reach −392 MW in 2024 while load remains close. These variable-specific changes persist after time and unit alignment. No constant conversion explains them. Coverage and revisions remain possible explanations. Keep SMARD as the only label provider.
