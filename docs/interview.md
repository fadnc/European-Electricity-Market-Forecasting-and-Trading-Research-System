# Explain EnergyQuant in an interview

## Opening answer

> EnergyQuant is a reproducible study of next-day electricity prices in Germany–Luxembourg. I tested whether adding predicted demand, wind and solar improved forecasts beyond historical prices and calendar features. I built the data pipeline, evaluated a frozen LightGBM on 8,760 hours in 2025, and exposed the results in a dashboard and API. The frozen model achieved €26.58/MWh MAE, 15.40% below eligible daily persistence. Adding predicted fundamentals helped in the matched test comparison, but the validation ranking reversed and the confidence interval included zero.

## Technical walkthrough

|Topic|What to explain|
|---|---|
|Data engineering|The 11.87 million normalized observations include multiple sources and resolutions. The canonical grid has 61,368 delivery hours. SMARD fundamentals cover Germany, while Energy-Charts prices cover the DE-LU bidding zone. Preserve units and geography and store source receipts and hashes.|
|Forecast time|Issue forecasts at 11:00 Berlin on the preceding date. Use UTC for interval identity and Berlin for local delivery dates. Spring and autumn transition days have 23 and 25 hours. A delivery-relative 24-hour lag can still be unavailable at issuance.|
|Leakage controls|Require interval end plus an assumed three-hour delay before using historical observations or training labels. Fit upstream models on earlier data to generate chronological out-of-fold predictions for downstream training. Purge training rows at fold boundaries. The archive cannot verify actual publication times.|
|Model selection|Use development data through 2024 to choose the champion, thresholds and calibration. Evaluate the frozen selections across 2025. P03 uses calendar and price history. Matched expanding P03 and P09 isolate the feature change more closely than a comparison against the 36-month champion.|
|Uncertainty|Sort seven separately fitted quantiles to remove crossing, then apply the frozen chronological interval adjustment. The nominal 90% interval covered 90.40% overall and 58.68% of negative-price hours.|
|Decision utility|For a flexible 6 MWh daily load with a 1 MW cap, rank hours by forecast price before looking at realized prices. Historical settlement gave €106,125.11 for the point-forecast schedule and €153,565.34 for fixed hours at zero fees. These are hypothetical procurement costs under the study constraints.|
|Delivery and verification|A shared Python service feeds FastAPI and Streamlit. A checksum-based model registry supports controlled local inference. LangGraph routes questions to deterministic tools and checks reported numbers against evidence. The audit independently reproduced 118 numerical checks.|

## Three-minute demo

1. Open the market overview and identify the active mode. The public demo displays synthetic hourly curves with measured study metrics in separate tables.
2. Compare the frozen price model with daily persistence. Open the matched expanding P03 and P09 results and explain why a test gain of €0.74/MWh with a 95% interval of [−€0.13, €1.60] leaves the cascade hypothesis unsupported.
3. Show negative-hour interval coverage, then increase the hypothetical daily energy requirement from 6 to 7 MWh. Explain how the power cap and the number of elapsed hours determine feasibility.
4. Ask the assistant “Why is the P09 comparison against the champion confounded?” Show the tool trace and source. Close with the next experiment, a new prospective period with timestamped input vintages.

## Results worth remembering

|Measure|Verified value|
|---|---:|
|2025 test size|8,760 hours|
|Frozen champion MAE / RMSE|€26.58 / €38.73 per MWh|
|MAE improvement over daily / weekly persistence|15.40% / 19.00%|
|Negative-price AUROC / average precision|0.921 / 0.543|
|Mean quantile pinball loss|€8.688/MWh|
|Nominal 90% coverage overall / on negative hours|90.40% / 58.68%|

Bound claims to the experiment. Historical availability is assumed, extreme events are sparse, the primary model forecasts hourly prices, and the schedule omits operational frictions. The 23-question assistant benchmark measured the deterministic workflow. It provides no hosted-LLM performance result.

[Practice questions](interview_questions.md) · [Demo walkthrough](DEMO_SCRIPT.md) · [Architecture](ARCHITECTURE.md) · [Independent audit](../reports/audit/FINAL_AUDIT.md)
