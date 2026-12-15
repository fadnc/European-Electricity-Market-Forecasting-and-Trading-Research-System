# Source feasibility and study design

## Decision

Proceed with retrospective German load, wind and solar research and a separate DE-LU price target. Germany alone is not an exact zonal load or generation aggregate. Luxembourg is included in the price, while the physical flow data use Germany as the reporting country. No acquired table provides a defensible publication history. Do not backtest execution or label forecasts operational.

[Source inventory](source_inventory.csv) contains observed ranges and units. [Manifest](dataset_manifest.json) records request parameters, bytes, retrieval UTC, hashes and each bulk file's silver counterpart. Acquisition log (local research archive) includes rejected requests, rate limits and retries. Early exploratory connectivity checks were outside the pipeline. Successful bulk responses and named probes are preserved in bronze. Samples and index files have no silver counterpart. A fresh download may reflect revisions.

## Electricity

- **Bundesnetzagentur / SMARD.de**. [Download portal](https://www.smard.de/en/downloadcenter/download-market-data/) and [CC BY 4.0 terms](https://www.smard.de/en/datennutzung). Public POST to https://www.smard.de/nip-download-manager/nip/download/market-data with DE and discrete resolution. January 2024 returned 2,976 German local quarters per series. Bulk 2019–2025 used annual files. Load 5000410, forecast 6000411, onshore/offshore/PV 1004067/1001225/1004068 and forecast 2000123/2003791/2000125. The CSV header identifies the variable and interval MWh. The forecast family follows the selected modules and [TSO product descriptions](https://www.smard.de/page/en/wiki-article/6080/206318). The separate Energy-Charts day-ahead series closely matches these values. Forecast exports omit original publication and subsequent update times. Treat as retrospective benchmarks. The SMARD load forecast is absent throughout 31 January 2020. No cross-provider filling.
- **Fraunhofer ISE [Energy-Charts](https://api.energy-charts.info/)**. Public GET, CC BY 4.0 unless otherwise indicated. Credit SMARD for the price feed as specified in its payload. Used /public_power for German net public generation and load, /public_power_forecast with forecast_type=day-ahead for four variables, /price with bzn=DE-LU, and /cbpf for Germany. The January sample returned 744 hourly prices and 2,976 quarters for each power stream. Date-only queries represent German local delivery days. Split price requests at 1 October 2025 to avoid mixing resolutions. Physical flows are GW, positive into Germany. The reported sum overlaps the individual links. Belgium and Norway are absent in 2019 and have 23,420 null slots each in 2020 before the first populated value on 1 September local. Do not infer zero exchange. No timestamped revision history in these endpoints. Rate limits were encountered and retried.
- German actuals and forecast series align on quarter-hour UTC starts. After converting interval MWh to MW the providers differ by about 198 MW on average in absolute onshore measurements and 213 MW for solar. Possible causes include plant scope and revisions. This audit does not establish the cause. Prefer one internally consistent provider, SMARD, for residual load and targets. These feeds can share upstream records and cannot establish independent validation.
- **[ENTSO-E Transparency Platform](https://transparency.entsoe.eu/)**. Anonymous A65 load call returned HTTP 401. No token was found. Candidate documents include A65 actual/forecast load, A75 actual generation, A69 wind/PV forecasts, A44 prices and A11 flows. Times, coverage, nulls and vintage recovery remain unverified. A document creation stamp alone would not establish first publication. Check the [reuse list](https://m-transparency.entsoe.eu/content/static_content/Static%20content/terms%20and%20conditions/220218_List_of_Data_available_for_reuse.pdf) and current platform terms by item. Follow the [registration procedure](https://transparencyplatform.zendesk.com/hc/en-us/articles/12845911031188-How-to-get-security-token). Register on the platform, verify by email, request access from transparency@entsoe.eu with subject “RESTful API access” and the registered address in the body. After approval log in, use account settings to generate a security token and store locally as ENTSOE_API_KEY. No email was sent. The discovery script intentionally tests anonymous access.
- **[Open Power System Data](https://data.open-power-system-data.org/time_series/2020-10-06/)**. Retrieved public time-series package metadata for DOI 10.25832/time_series/2020-10-06. The declared Europe-wide range ends September 2020. Public 15/30/60-minute CSV resources exist in metadata. Their individual availability, nulls and upstream reuse rights were not verified. This frozen release cannot cover the test period.

## Weather and provenance

[Open-Meteo](https://open-meteo.com/) provides attributed CC BY 4.0 data. Public service quotas and noncommercial conditions apply separately. Credit Open-Meteo and the model providers. For all bulk requests use six fixed latitude/longitude points in this order. Model grid cells vary. Bronze stores actual returned coordinates. Silver site is the requested location label.

| Site | Latitude | Longitude | Rationale |
|---|---:|---:|---|
| north |54.2|9.6|Schleswig-Holstein wind corridor|
| coast |53.6|8.6|North Sea coastal transition|
| east |52.4|12.7|Brandenburg inland plain|
| central |50.9|10.4|Central inland conditions|
| south |48.3|11.5|Bavarian demand and solar conditions|
| offshore |54.5|6.4|North Sea marine wind|

These are exploratory spatial proxies. No fitted spatial weights or spatial averages were applied. For a first sensitivity analysis use equal-weight land means across all five land points when complete, separate offshore features, circular means of direction via sine and cosine and site dispersion. Future capacity or population weights require dated data. Keep 10 m and 100 m speeds separate. Preserve radiation's provider timestamp and check its preceding-hour convention before alignment. Weather requests span UTC years. The earliest German delivery hour falls in December 2018 UTC outside the weather grid. Restrict joins to actual intersections.

1. [Historical Forecast](https://open-meteo.com/en/docs/historical-forecast-api) returned continuous hourly values including 2019 and 2020. The default model blend lacks individual run identities. Early values may be backfilled. Treat the entire stitched feed as retrospective, with no claim of day-ahead lead.
2. [Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) with gfs_global and previous_day1 provides archived forecasts by nominal lead. Temperature first appears 24 March 2021 UTC. Radiation and 10 m speed start 19 January 2024 at 12 UTC. Both 100 m wind variables start 16 February 2024 at 06 UTC. January was structurally valid with nulls. A February check confirmed later wind coverage. The forecast for a late hour of D at a fixed one-day offset can be produced after noon on D−1. Do not derive issue times by subtracting 24 hours. January ICON-EU, ICON global and ECMWF comparison probes also had missing values.
3. [Single Runs](https://open-meteo.com/en/docs/single-runs-api) returned a six-location ECMWF IFS sample initialized 1 June 2024 00 UTC. Documentation identifies hindcasts in the historical archive. Initialization is distinct from publication. The [NOAA GFS archive](https://registry.opendata.aws/noaa-gfs-pds/) returned a real 24-hour GRIB index for 1 January 2024 00 UTC. Only the index was retrieved. [DWD](https://opendata.dwd.de/weather/nwp/) directory access succeeded but the tested ICON-EU path returned 404. None supplies verified receipt times in this snapshot.
4. [Historical Weather](https://open-meteo.com/en/docs/historical-weather-api) explicitly requested ERA5 for 2019–2025. Reanalysis assimilates observations retrospectively. It is distinct from raw station observations, which were not acquired. Use only for retrospective explanation or an explicitly labeled oracle sensitivity test. [CDS ERA5](https://cds.climate.copernicus.eu/stac-browser/collections/reanalysis-era5-single-levels) metadata succeeded, while direct data retrieval was not attempted without credentials. The dataset is hourly from 1940 under CC BY 4.0. Early releases can be revised. [Register at CDS](https://cds.climate.copernicus.eu/how-to-api), verify the account, log in, accept the dataset licence in the Download tab, and copy the API URL and personal token into the private home .cdsapirc using the displayed url and key fields. Do not commit it.

## Feasibility for this snapshot

| Research task | Status | Basis |
|---|---|---|
| Day-ahead demand | Partially supported | Complete German grid-load targets, incomplete zonal scope and unknown input vintages |
| Day-ahead wind | Partially supported | Both German components available, limited fixed-lead archive |
| Day-ahead price | Partially supported | Complete DE-LU targets, structural resolution change and no historical input release times |
| Weather features | Partially supported | Six locations, limited common lead coverage |
| Operator comparison | Partially supported | Retrospective German forecasts with missing load day and no first release record |
| Residual load | Fully supported | Consistent German actuals, conditional on the stated definition |
| Probabilistic forecasting | Fully supported | Retrospective chronological quantile and coverage evaluation on complete labels |
| Genuine point-in-time evaluation | Blocked | No verified row-level publication history |
| Historical commercial simulation | Blocked | No executable order records, timestamped arbitrage legs, costs or validated decision-time inputs |

## Proposed protocol

Use local delivery dates. Train on 2019–2023, validate by rolling monthly origins in 2024, then reserve all 2025 for one final evaluation after choices are frozen. The required descriptive quality checks include 2025. No forecasting or tuning has used it. Split price performance by the October regime break. Keep native quarters and define a separate flat-hour price target for comparable seven-year experiments. Fit transformations within each fold and purge overlapping horizons.

**Retrospective track.** Start with calendar and explicitly delayed persistence references for German demand and wind. Score provider forecasts only on common populated slots. Treat as-of delays as assumptions. Restrict forecast-weather comparisons to common complete hours. A separate exploratory GFS experiment can train from 17 February through September 2024, validate October–December 2024 and use the same 2025 holdout. It has limited seasonal history.

**Operational track.** Remains blocked. Require archived cycle identity, first publication, change history and independent evidence of availability by the proposed 11:00 Berlin cutoff on D−1. Record retrieval separately. Use only revisions observable by the cutoff. Exclude future reanalysis, future actuals and forecasts published after closure.
