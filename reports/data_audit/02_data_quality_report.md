# Phase 1 data quality

Use SMARD as the German reference. Onshore wind and solar differ across providers even after unit alignment. Keep provider series separate. Check [source feasibility](01_source_feasibility.md) before any join. The stitched archive lacks run identifiers and can contain historical backfills. No silver series has proven historical release times.

Counts include parallel providers and explicit null slots. Samples and metadata probes are excluded. See [series_quality.csv](series_quality.csv) for site-level limits and [monthly.csv](monthly.csv) for coverage. Gaps count absent timestamps between endpoints per source, variable, site and cadence. Missing counts refer to null cells on returned grids. A complete grid can contain no usable values.

Screening flags nonfinite values, negative production, wind speed or radiation, nonpositive load, direction outside 0–360 degrees, temperature outside ±60 C, wind above 100 m/s or radiation above 1600 W/m². These are review thresholds. No rows were clipped. Delivery-local is a Berlin-aware Parquet timestamp. UTC is used for equality. German quarter-hour MWh are multiplied by four only for comparison with average MW. Differences can reflect scope or revisions. Energy-Charts overlap uses price only. UTC year counts reflect local market boundaries.

## Dimensions and storage

```text
{
  "rows": 11867931,
  "missing": 711064,
  "duplicates": 0,
  "gaps": 0,
  "flagged": 0,
  "files": 116,
  "responses": 142,
  "bronze_bytes": 181794263,
  "silver_bytes": 338929870,
  "negative_slots": 2199,
  "negative_hours": 2049.75,
  "price_only_instants": 0,
  "load_days_by_quarters": {
    "96": 2543,
    "92": 7,
    "100": 7
  }
}
```

## Schema

```text
                column_name               column_type
0            event_time_utc  TIMESTAMP WITH TIME ZONE
1         delivery_time_utc  TIMESTAMP WITH TIME ZONE
2            delivery_local  TIMESTAMP WITH TIME ZONE
3               native_time                   VARCHAR
4                      zone                   VARCHAR
5                  variable                   VARCHAR
6                     value                    DOUBLE
7                      unit                   VARCHAR
8                    source                   VARCHAR
9                      site                   VARCHAR
10              revision_id                   VARCHAR
11                  minutes                    BIGINT
12                   raw_id                   VARCHAR
13         available_at_utc  TIMESTAMP WITH TIME ZONE
14  forecast_issue_time_utc  TIMESTAMP WITH TIME ZONE
15             quality_flag                   VARCHAR
```

## Time checks and populated provenance fields

```text
   clock_errors  available  issued  revisions
0             0          0       0          0
```

## Series summary

```text
           source                           variable     unit  minutes        n  missing  duplicates  gaps  flagged        low       high                     first                      last
0            ERA5                shortwave_radiation     W/m²       60   368208        0           0     0        0      0.000    938.000 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
1            ERA5                     temperature_2m       °C       60   368208        0           0     0        0    -21.300     38.200 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
2            ERA5                wind_direction_100m        °       60   368208        0           0     0        0      0.000    360.000 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
3            ERA5                    wind_speed_100m      m/s       60   368208        0           0     0        0      0.000     30.770 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
4            ERA5                     wind_speed_10m      m/s       60   368208        0           0     0        0      0.000     22.900 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
5   Energy-Charts                    day_ahead_price  EUR/MWh       15     8836        0           0     0        0     -5.090    508.380 2025-09-30 22:00:00+00:00 2025-12-31 22:45:00+00:00
6   Energy-Charts                    day_ahead_price  EUR/MWh       60    59159        0           0     0        0   -500.000    936.280 2018-12-31 23:00:00+00:00 2025-09-30 21:00:00+00:00
7   Energy-Charts                               load       MW       15   245472        0           0     0        0  27932.900  81613.800 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
8   Energy-Charts                            load_da       MW       15   245472        0           0     0        0  30388.900  77752.200 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
9   Energy-Charts                      physical_flow       GW       15  2875584    46840           0     0        0    -18.987     17.593 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
10  Energy-Charts                              solar       MW       15   245472        0           0     0        0      0.000  50718.100 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
11  Energy-Charts                           solar_da       MW       15   245472        0           0     0        0      0.000  50595.200 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
12  Energy-Charts                      wind_offshore       MW       15   245472        0           0     0        0      0.000   8356.500 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
13  Energy-Charts                   wind_offshore_da       MW       15   245472        0           0     0        0     12.200   6843.400 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
14  Energy-Charts                       wind_onshore       MW       15   245472        0           0     0        0     42.000  47761.900 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
15  Energy-Charts                    wind_onshore_da       MW       15   245472        0           0     0        0    151.000  46641.500 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
16       GFS_day1  shortwave_radiation_previous_day1     W/m²       60   262944   160344           0     0        0      0.000    927.000 2024-01-19 12:00:00+00:00 2025-12-31 23:00:00+00:00
17       GFS_day1       temperature_2m_previous_day1       °C       60   262944    14760           0     0        0    -16.400     37.900 2021-03-24 00:00:00+00:00 2025-12-31 23:00:00+00:00
18       GFS_day1  wind_direction_100m_previous_day1        °       60   262944   164340           0     0        0      0.000    360.000 2024-02-16 06:00:00+00:00 2025-12-31 23:00:00+00:00
19       GFS_day1      wind_speed_100m_previous_day1      m/s       60   262944   164340           0     0        0      0.000     31.260 2024-02-16 06:00:00+00:00 2025-12-31 23:00:00+00:00
20       GFS_day1       wind_speed_10m_previous_day1      m/s       60   262944   160344           0     0        0      0.000     24.900 2024-01-19 12:00:00+00:00 2025-12-31 23:00:00+00:00
21          SMARD                               load      MWh       15   245472        0           0     0        0   6983.250  20403.500 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
22          SMARD                            load_da      MWh       15   245472       96           0     0        0   7597.250  19438.000 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
23          SMARD                              solar      MWh       15   245472        0           0     0        0      0.000  13209.000 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
24          SMARD                           solar_da      MWh       15   245472        0           0     0        0      0.000  12648.750 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
25          SMARD                      wind_offshore      MWh       15   245472        0           0     0        0      0.000   2091.890 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
26          SMARD                   wind_offshore_da      MWh       15   245472        0           0     0        0      3.000   1710.750 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
27          SMARD                       wind_onshore      MWh       15   245472        0           0     0        0     10.500  12151.750 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
28          SMARD                    wind_onshore_da      MWh       15   245472        0           0     0        0     37.750  11660.500 2018-12-31 23:00:00+00:00 2025-12-31 22:45:00+00:00
29       stitched                shortwave_radiation     W/m²       60   368208        0           0     0        0      0.000    935.000 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
30       stitched                     temperature_2m       °C       60   368208        0           0     0        0    -17.700     37.300 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
31       stitched                wind_direction_100m        °       60   368208        0           0     0        0      0.000    360.000 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
32       stitched                    wind_speed_100m      m/s       60   368208        0           0     0        0      0.000     33.240 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
33       stitched                     wind_speed_10m      m/s       60   368208        0           0     0        0      0.000     24.510 2019-01-01 00:00:00+00:00 2025-12-31 23:00:00+00:00
```

## DE-LU prices by local year and interval length

```text
              slots  minimum  maximum  negative_hours   hours
t    minutes                                                 
2019 60        8760   -90.01   121.46          211.00  8760.0
2020 60        8784   -83.94   200.04          298.00  8784.0
2021 60        8760   -69.00   620.00          139.00  8760.0
2022 60        8760   -19.04   871.00           69.00  8760.0
2023 60        8760  -500.00   524.27          301.00  8760.0
2024 60        8784  -135.45   936.28          457.00  8784.0
2025 15        8836    -5.09   508.38           49.75  2209.0
     60        6551  -250.32   583.40          525.00  6551.0
```

## Lowest and highest prices in EUR/MWh

```text
                                                  t   value
t                                                          
2023-07-02 14:00:00+02:00 2023-07-02 12:00:00+00:00 -500.00
2023-07-02 15:00:00+02:00 2023-07-02 13:00:00+00:00 -399.00
2023-07-02 13:00:00+02:00 2023-07-02 11:00:00+00:00 -266.92
2025-05-11 13:00:00+02:00 2025-05-11 11:00:00+00:00 -250.32
2025-05-11 14:00:00+02:00 2025-05-11 12:00:00+00:00 -230.98
2024-12-12 17:00:00+01:00 2024-12-12 16:00:00+00:00  936.28
2022-08-29 19:00:00+02:00 2022-08-29 17:00:00+00:00  871.00
2022-08-29 20:00:00+02:00 2022-08-29 18:00:00+00:00  860.89
2022-08-30 19:00:00+02:00 2022-08-30 17:00:00+00:00  855.46
2022-08-24 19:00:00+02:00 2022-08-24 17:00:00+00:00  850.00
```

## Local days with nonstandard duration in hours

```text
2019-03-31    23.0
2019-10-27    25.0
2020-03-29    23.0
2020-10-25    25.0
2021-03-28    23.0
2021-10-31    25.0
2022-03-27    23.0
2022-10-30    25.0
2023-03-26    23.0
2023-10-29    25.0
2024-03-31    23.0
2024-10-27    25.0
2025-03-30    23.0
2025-10-26    25.0
```

## SMARD distributions in average MW

```text
variable       load      solar  wind_offshore  wind_onshore       wind
count     245472.00  245472.00      245472.00     245472.00  245472.00
mean       54740.65    6223.54        2858.27      11923.11   14781.37
std         9691.26    9745.51        1928.00       9476.98   10783.44
min        27933.00       0.00           0.00         42.00      42.00
1%         35992.00       0.00          31.00        646.00     970.71
50%        54609.50     110.20        2655.00       9162.40   11989.00
99%        74482.00   37893.58        6645.37      39310.00   43761.29
max        81614.00   52836.00        8367.56      48607.00   53151.00
```

## Coincident German quarter-hours across providers

```text
           variable  matched  paired  mean_abs_difference_mw
0              load   245472  245472                   0.219
1           load_da   245472  245376                   0.244
2             solar   245472  245472                 213.232
3          solar_da   245472  245472                   0.133
4     wind_offshore   245472  245472                   1.607
5  wind_offshore_da   245472  245472                   0.244
6      wind_onshore   245472  245472                 197.699
7   wind_onshore_da   245472  245472                   0.243
```

## UTC hour marks with a non-null series

```text
utc_year         2019    2020    2021    2022    2023    2024    2025
source                                                               
ERA5           8760.0  8784.0  8760.0  8760.0  8760.0  8784.0  8760.0
Energy-Charts  8760.0  8784.0  8760.0  8760.0  8760.0  8784.0  8759.0
GFS_day1          0.0     0.0  6792.0  8760.0  8712.0  8340.0  8760.0
SMARD          8760.0  8784.0  8760.0  8760.0  8760.0  8784.0  8759.0
stitched       8760.0  8784.0  8760.0  8760.0  8760.0  8784.0  8760.0
```

## GFS day-one hours with all five fields at all six points

```text
   utc_year  hourly_grid  complete_weather_hours
0      2021         8760                       0
1      2022         8760                       0
2      2023         8760                       0
3      2024         8784                    7674
4      2025         8760                    8760
```

