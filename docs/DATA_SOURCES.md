# Data sources

|Feed|Use|Access and provenance|
|---|---|---|
|Bundesnetzagentur / SMARD|German load, wind, solar and operator forecasts|Public market-data requests with original provider labels and units. [Portal](https://www.smard.de/en/downloadcenter/download-market-data/)|
|Fraunhofer ISE Energy-Charts|DE-LU auction prices and cross-checks|Public API. Preserve per-response source-specific license metadata, including SMARD attribution where specified. [Schema](https://api.energy-charts.info/openapi.json)|
|Open-Meteo with Copernicus ERA5|Retrospective weather oracle|Weather over six locations. ERA5 delivery weather is retrospective. [Archive documentation](https://open-meteo.com/en/docs/historical-weather-api)|
|Open-Meteo with NOAA GFS|Fixed-lead forecast proxy|Capped previous-day weather features. Actual run issue and availability at the auction are unverified. [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api)|

The corpus covers 2019–2025 with feed-specific coverage. The manifest records request metadata, retrieval times and byte checksums. The inventory distinguishes tested feeds from candidate sources such as ENTSO-E and OPSD. The published source summary reports 11,867,931 normalized rows across 116 partitions. See [dataset manifest](../reports/data_audit/dataset_manifest.json), [source inventory](../reports/data_audit/source_inventory.csv) and [reproduction commands](RESEARCH_GUIDE.md).

Keep original bronze payloads immutable. Silver stores normalized Parquet. Gold stores research features and predictions. The primary German fundamentals and the DE-LU auction price are geographically distinct. Four native quarter-hour prices map to an equal-duration hourly average after the October 2025 change. Delivery timestamps, issue times and retrieval timestamps describe different events.

No raw data, replay archive or estimators are needed for synthetic demo. Source-specific release decisions are documented in [Third-party notices](THIRD_PARTY_NOTICES.md).
