# Publication checklist

## Local portfolio

- [x] Put the research question, dataset scale, chronological method, headline result, limitation, architecture and startup instructions at the top of README.
- [x] Verify the portfolio screenshots in Edge against historical replay.
- [x] Verify the archived champion, matched comparison and synthetic-demo separation.
- [x] Install from the lock without ignored artifacts or private credentials.
- [ ] Add an explicit software license before inviting third-party reuse. Public code visibility does not grant reuse rights.

## Research publication

- [x] Reproduce report arithmetic and artifact integrity.
- [ ] Add a literature review with external benchmarks and avoid novelty claims until that review is complete.
- [ ] Provide an independently repeatable, appropriately licensed data subset or a manifest-based acquisition recipe with documented vintage differences.
- [ ] Resolve source-level redistribution for raw payloads, replay, and derived visuals before wider release. Confirm figure provenance and credit per provider.
- [ ] Add verified auction-time publication vintages and a newly preregistered period before claiming prospective validation.

## Reference review

Checked 29 external URLs across the research and experiment reports for access. Direct HTTP, browser retrieval and archived payloads gave different results. The following assessment distinguishes what each citation supports from what the study assumes.

|Citation family|Assessment|
|---|---|
|ENTSO-E and EU coupling|Supports coupled auction design and the 2025 resolution transition. Use the transition notice for the exact trading and delivery dates. [Transition confirmation](https://www.nordpoolgroup.com/en/message-center-container/newsroom/exchange-message-list/2025/q3/market-coupling-steering-committee-confirms-go-live-of--15-minute-mtu-in-sdac-on-trading-day-30-september-2025-for-delivery-day-1-october-2025/)|
|EPEX timing|The February 2024 brochure confirms noon closure and possible result release from 12:57. Direct PDF requests were refused by the host in this environment. Browser retrieval recovered the cited February 2024 text. It does not establish first-release times for archive observations. [Trading brochure](https://www.epexspot.com/sites/default/files/2024-02/Trading%20brochure%202024.pdf#page=5)|
|EU transparency|Articles 6, 12, 14 and 16 are the proper policy references. Direct endpoint access returned empty or unavailable responses during this audit. Confirm article-level wording before publication. [Transparency regulation](https://eur-lex.europa.eu/eli/reg/2013/543/oj/eng)|
|SMARD zone, negative prices, flows and forecasts|The cited articles resolved and cover the distinct topics. General publication guidance does not prove the time of a particular archived record. [Forecast data](https://www.smard.de/page/en/wiki-article/6080/206318)|
|Holiday calendar|Original Bundesbank link returned 404. The replacement supports nationwide versus regional holidays in 2025. The frozen feature remains a fixed-date and Easter-offset rule. [Bundesbank 2025 calendar](https://www.bundesbank.de/resource/blob/749314/de7685b814950661317775bed56add08/mL/feiertage-in-deutschland-1-data.pdf)|
|Weather, OPSD, ERA5 and alternative archives|Open-Meteo distinguishes historical weather, previous runs and single runs. NOAA, DWD, CDS and OPSD catalog links support discovery, with observed historical data coverage determined from receipts. The direct ERA5 STAC link only returned a JavaScript shell. Directory and catalog links do not establish availability for individual historical origins. [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) · [OPSD archive](https://data.open-power-system-data.org/time_series/2020-10-06/)|
|Transparency Platform reuse|The token guide and reuse list were discoverable. Scope comes from the listed fields and terms rather than from a platform-wide grant. [Reuse list](https://m-transparency.entsoe.eu/content/static_content/Static%20content/terms%20and%20conditions/220218_List_of_Data_available_for_reuse.pdf)|

## Redistribution

SMARD's data page specifies CC BY 4.0 for its market-data section and requests credit as Bundesnetzagentur | SMARD.de. It also flags licensing questions specific to wholesale prices. The Energy-Charts schema and archived response carry source-specific terms. Resolve the wholesale-price scope and attribution for every distributed derivative before shipping a replay bundle. [SMARD data use](https://www.smard.de/en/datennutzung) · [Energy-Charts schema](https://api.energy-charts.info/openapi.json)

Open-Meteo data attribution and the non-commercial terms for access to the free API are separate. Check underlying Copernicus and NOAA notices as well as distribution methodology. The clean demo uses synthetic hourly curves and separates measured scores. [Open-Meteo terms](https://open-meteo.com/en/terms)
