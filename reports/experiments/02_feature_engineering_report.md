# From measured intervals to supervised hours

## Contract

The canonical hourly table has 61,368 rows and 26 columns. UTC delivery start is the index. Local timestamps retain Berlin offsets. [Phase 1](../data_audit/01_source_feasibility.md) documents the geography. Four SMARD 15-minute MWh values sum to energy in one hour. Dividing by one hour gives the same numeric value as average MW. Four complete Energy-Charts MW values are averaged for the separate provider audit. Physical GW flows are averaged and multiplied by 1,000. Positive values indicate imports. The supplied total is used once. No missing link is assumed zero.

Hourly price is the original DE-LU auction result until October 2025 and then the equally weighted average of four complete 15-minute EUR/MWh prices for flat delivery. The separate price_quarters.parquet preserves native quarters. The Phase 2 price table is a future research input only.

Combined wind is onshore plus offshore. Residual load is German grid load less wind and solar. Penetration is (wind + solar) / grid load, excluding biomass and hydro. It can exceed one. No future realization of any fundamental enters the price features.

## Information clock

[EPEX SPOT's July 2024 trading brochure](https://www.epexspot.com/sites/default/files/2024-07/Trading%20brochure%20July%202024.pdf#page=5) lists noon gate closure for the coupled auction. Adopt **11:00 Europe/Berlin on the preceding local date** with a one-hour planning buffer. No exceptional historical gate schedule is reconstructed. Each row forecasts one delivery hour directly from that origin. A pooled model per target uses elapsed horizon and clock features except in the deliberately historical-only ablation. Keep all hours on 23/24/25-hour days.

An observation starting at s is eligible when s + 1 hour + 3 hours ≤ origin. This conservative delay is assumed, and revised snapshots can still differ from the as-published history. Latest eligible start is 07:00 local on the origin day. A 24-hour delivery lag for noon delivery points to noon on the origin day and is unavailable. The fixed feature schema admits 48/72/168/336 elapsed-hour lags. The 1/3/6/12/24-hour changes are anchored at the last eligible observation. Local persistence backs up by whole dates and selects the later fold if repeated. Rolling summaries use 24 or 168 complete hours ending at the last eligible start. The [registry](feature_registry.csv) gives formulas, inputs and policies.

Calendar features include nine nationwide holidays using fixed dates and Easter offsets ([Bundesbank calendar](https://www.bundesbank.de/resource/blob/812344/ecd4a6ffa321251650c0294faf0eb82c/mL/feiertage-in-deutschland-2-data.pdf)). Regional and Luxembourg holidays, school breaks and bridge days are omitted. Season zero is December–February. Weekdays start on Monday at zero.

## Information sets and exclusions

| Track | Features | Training hours | Validation hours | Total rows per target including sealed split |
|---|---:|---:|---:|---:|
| A · historical | 162 | 43,464 | 8,784 | 61,008 |
| B · ERA5 oracle | 225 | 43,464 | 8,784 | 61,008 |
| C · nominal GFS | 226 | 5,423 | 2,209 | 16,392 |

Each track has separate load, wind, solar and price files. The timestamp index is additional to 170/234/235 data columns for fundamentals and 169/233/234 for price. Empty hours in any required feature remove the entire origin. Operator data are a separate benchmark column and never part of the feature list. The first fourteen days of 2019 are warm-up. The training day immediately before each validation start is removed because its targets would not all be available at the first validation origin. Validation targets never overlap the locked delivery period. Purge again before any future test refit.

A and B train from 15 January 2019 through 30 December 2023. All local 2024 is validation. C starts 17 February 2024 after complete wind-height coverage begins. Training ends 29 September. Validation is October–December. The final 2025 partition is excluded by the development reader. [Split manifest](split_manifest.json) includes SHA-256 hashes and each origin's UTC delivery range.

B includes realized future ERA5 fields as an explicit oracle. C uses [GFS previous-day](https://open-meteo.com/en/docs/previous-runs-api) forecasts. For delivery t and origin o, take forecast valid time v = min(t, o + 21 hours). Under the assumed 24-hour lead and three-hour release buffer, v − 24 hours + 3 hours ≤ o. Later hours reuse the last nominally eligible forecast, with forecast age as a feature. This is a carry-forward proxy for later delivery hours. The archive lacks verified issue and publication timestamps. There is no claim of operational eligibility. C base is trained and scored on C's same rows without weather.

Weather inputs cover five land points plus a single offshore point. Compute direction components before averaging and use equal land weights. The offshore site itself represents the marine region. Cubed speed captures nonlinearity without turbine cut-in, rated power or cut-out behaviour. Heating and cooling thresholds of 18 and 22 °C are fixed exploratory choices.

## Training policy

Fixed chronological validation is used for the small model search. Annual expanding folds are used for out-of-fold predictions. StandardScaler is fitted inside each Ridge pipeline. There is no imputation or target-driven feature selection. Compare Ridge alpha 30, LightGBM with 12 or 31 leaves, and histogram XGBoost depth 5. Both tree families use 100 rounds, learning rate 0.08, two threads and seed 1729. Compare raw and zero-floored generation separately. Operator forecast values receive no historical availability assumption. These are development comparisons only.
