# Execution flow

## Research pipeline

|Order|Input → output|Entry point|
|---|---|---|
|1–4|Acquire source responses, archive bytes and request receipts, validate payloads, normalize to silver partitions.|ingestion.acquire, ingestion.smard, validation.silver|
|5–8|Resolve units, aggregate complete hourly cells, align UTC and Berlin delivery dates, build origin-aware features, and assign chronological train, validation and locked splits.|datasets.hourly, datasets.gold, features.origins|
|9–10|Fit demand, wind and solar models. Produce predictions for each held-out development fold with an earlier fit.|models.fundamentals|
|11–14|Fit price baselines, price and cascade regressors, event classifiers and seven quantile models. Rearrange quantiles and calibrate endpoints from earlier chronological validation.|datasets.price, models.price, models.events, models.intervals|
|15–17|Select on development data, hash the protocol and configuration, run frozen inference once, score and independently verify paired comparisons.|scripts/freeze_price.py, evaluation.lock, evaluation.predict_locked, evaluation.locked_scores, scripts/verify_study.py|
|18–20|Dispatch schedules using forecasts, settle against realized prices, bind model metadata and expose outputs in replay.|backtesting.utility, api.registry, api.service|

Use the [historical reproduction commands](RESEARCH_GUIDE.md) in a separate environment with matching acquisition receipts. Current research files contain a consumed holdout.

## Forecast clock

```text
D−1, Berlin local time                                    D, Berlin local time
07:00     08:00              11:00                       00:00 … last hour
start ─── end ── assumed 3 h ─▶ origin produces forecasts ─── delivery ──▶ observe/score
```

This example uses an ordinary day. Eligibility is based on UTC elapsed time. The last usable interval starts four hours before origin. Delivery lags must independently meet the same cutoff. Rolling windows end at that last usable start. Refits also purge ineligible labels and retain complete local days. A daylight-saving transition changes the number of delivery hours and can repeat a Berlin clock label. The historical reporting delay is an assumption. Retrieval of a revised archive supplies no first-publication evidence.

## Chronological development folds

```text
fit eligible dates through 2019 ─ purge ─ predict 2020
fit eligible dates through 2020 ─ purge ─ predict 2021
fit eligible dates through 2021 ─ purge ─ predict 2022
fit eligible dates through 2022 ─ purge ─ predict 2023
fit eligible dates through 2023 ─ purge ─ predict 2024
```

The first fit requires feature warm-up and 2023 skips boundary hours. Join upstream predictions by elapsed delivery and align origins. Derive residual load, penetration and daily summaries from predictions. This lets the downstream model see upstream forecast errors during fitting. The frozen cascade then uses fixed historical-only refits with eligible labels through 30 December 2024. See the [forecast design](../reports/experiments/05_price_forecasting_results.md).

## Application and agent requests

```mermaid
flowchart LR
  U[Researcher] --> I[Dashboard or API]
  I --> V[Validate date and parameters]
  V --> S[Shared application service]
  S --> C[Verified replay or synthetic frame]
  C --> R[Response]
  R --> D[Interactive view]
```

Online requests consume archived forecasts. Controlled local Python inference calls a separately verified registry using an ordered numeric feature matrix.

```mermaid
sequenceDiagram
  Researcher->>Planner: Research question and optional date
  Planner->>Retrieval: Select an allowlisted tool
  Retrieval->>Analysis: Read bounded evidence
  Analysis->>Interpretation: Pass numbers and provenance
  Interpretation->>Verifier: Render result and caveats
  Verifier->>Retrieval: Repeat deterministic lookup
  Verifier-->>Researcher: Verified answer or structured abstention
```

## Flexible load and deployment

Select a Berlin date and set daily MWh, maximum MW, fees and width penalty. Reject requirements above the available elapsed hours times the cap. Rank forecast costs and assign energy to cheapest hours first. Settle completed schedules against observed prices, then compute uniform, fixed-clock, persistence and hindsight comparisons. The interactive scenario uses hypothetical historical settlement.

Run `docker compose up --build --wait` from a clean checkout. Check `http://127.0.0.1:8000/ready` and open `http://127.0.0.1:8501`. Set ENERGY_MODE=replay only when verified data/gold/v3 files are available. Demo uses local synthetic curves and separately displays measured research summaries. For the locked Python 3.12 install, see [Quick start](../README.md#quick-start).
