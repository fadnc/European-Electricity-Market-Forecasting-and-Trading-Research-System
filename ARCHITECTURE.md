# Architecture

EnergyQuant investigates how much historical load, wind and solar forecasts help explain DE-LU day-ahead price risk. It supports local historical replay and an independent synthetic demo. The manual shadow collector archives responses only. Research acquisition, fitting and sealed evaluation execute offline. Request handling uses verified artifacts and deterministic tools.

```mermaid
flowchart LR
  subgraph Research
    X[SMARD, Energy-Charts, Open-Meteo] --> I[Acquire and validate payload]
    I --> B[Bronze and checksums]
    B --> S[Silver Parquet normalization]
    S --> G[UTC hourly gold features]
    G --> M[Chronological model training]
    M --> E[Frozen evaluation and MLflow]
  end
  E --> R[Read-only registry and replay]
  R --> P[Shared application service]
  P --> F[FastAPI]
  P --> D[Streamlit]
  P --> A[LangGraph]
  A --> F
  A --> D
```

## Data and models

Bronze pairs provider bytes with request and retrieval receipts. Silver records delivery and event times, source, variable, native timestamps, units and values. Issue and availability fields remain unknown when providers supply no evidence. DuckDB queries normalized Parquet for the research data audit. Application replay reads bounded slices from verified Parquet with pandas. Gold divides hourly data into chronological partitions with UTC primary keys and Berlin calendar features. Local dates can contain 23, 24 or 25 elapsed hours. See [data sources](DATA_SOURCES.md).

```mermaid
flowchart LR
  C[Calendar and eligible price history] --> P03[P03 LightGBM]
  P03 --> R[Hourly point forecasts]
```

```mermaid
flowchart LR
  H[Eligible load, wind and solar history] --> F[Three chronological upstream fits]
  F --> O[OOF development forecasts]
  O --> D[Residual load, penetration, ramps, daily summaries]
  P[Price history and calendar] --> M[P09 expanding model]
  D --> M
  M --> X[Price forecasts and separate quantile fits]
```

Track A uses assumed historical eligibility. Track B adds oracle ERA5 and Track C uses capped GFS proxy weather. Price training uses Track A inputs. Negative and extreme alerts are separate binary classifiers with thresholds selected on development data. Seven P09 quantiles are sorted and calibrated with fixed chronological offsets and nested bounds. P03 remains the preselected point champion. See [statistics](STATISTICS.md) and [execution flow](FLOW.md).

The lifecycle runs through purged chronological validation, local pickle serialization, local MLflow runs and a frozen receipt. Registry entries bind required features, checksums, training ranges and metrics. Replay never needs estimator deserialization. The local inference loader opens only a checksum-matching registered estimator and validates finite, ordered numeric inputs.

EnergyQuant separates the completed study from its consumers. FastAPI and Streamlit import the same service directly. Each process can serve the archive independently without network calls between them.

|Boundary|Implementation and invariant|
|---|---|
|Collection|ingestion/cache.py retains source request receipts. validation/silver.py normalizes provider units. scripts/shadow.py isolates new responses from the historical manifest.|
|Features|datasets/hourly.py builds hourly data. features/origins.py determines eligible history. datasets/price.py aligns chronological upstream predictions.|
|Study|models/fundamentals.py, models/price.py and models/intervals.py produced the stored estimators. Phase 4 outputs are immutable inputs to the app.|
|Registry|api/registry.py joins nine standalone and thirteen price-family models with their features, hashes and scores. Three auxiliary cascade refits are audited separately. Only trusted local pickles can enter the lazy loader.|
|Application|api/service.py checks protocol and receipt hashes, joins the UTC grid, enforces bounds and calls backtesting/utility.py. Each daily selection is copied. The immutable snapshot is cached per process until restart.|
|Interfaces|api/main.py serves typed requests. dashboard/app.py draws Plotly charts. agents/research.py only routes predefined queries.|
|Operations|The lightweight image needs neither model binaries nor training dependencies for replay. Local estimator calls require the full environment and matching binaries.|

For controlled Python inference call registry.infer with an identifier and a numeric DataFrame in the exact registered feature order. distribution applies the frozen quantile correction and offsets. Schema validation cannot establish publication eligibility. Never treat these functions as live endpoints. No arbitrary model path, SQL or shell tool is exposed.

UTC keys preserve repeated Berlin hours. Series carry explicit local offsets. Market prices and power remain in EUR/MWh and MW. Summary tables retain the original study units. Diagnostic labels describe retrospective conditioning.

## Request and deployment boundaries

Pydantic validates date selections, scenarios and research queries. FastAPI groups coverage, model, evaluation, forecast and research endpoints. Unavailable archive inputs return a service error. Cached read-only snapshots persist per process. Streamlit renders market, fundamentals, point price, probability, event risk, flexible load, research library and assistant views with Plotly.

```mermaid
flowchart LR
  P[Planner] --> R[Retrieval]
  R --> A[Analysis]
  A --> I[Interpretation]
  I --> V[Verification]
  V --> F[Final response]
  P -. Unsupported .-> F
  R -. Missing or insufficient evidence .-> F
```

The assistant invokes one of 17 typed tools and repeats deterministic lookup to verify numerical claims and chart values. Rules run offline by default. Optional Groq or Ollama routing selects an allowlisted tool for unmatched questions. Tools cannot open user-specified paths, issue SQL or execute commands. [Agent reference](docs/AGENT.md)

Compose runs the two interfaces separately on loopback. Both read the same mounted replay files. Demo works without mounts containing data. The API exposes liveness and readiness, Streamlit exposes its health endpoint, and CI exercises locked dependencies, tests, secret checks and image builds. [Deployment](docs/DEPLOYMENT.md)

CPU-first fits suit hourly tabular workloads. Trees handle nonlinear interactions and calendar effects. Parquet provides typed columnar storage and DuckDB supports audit queries without a separate server. FastAPI and Streamlit reuse the same Python services. LangGraph makes supported and failing paths traceable. Historical replay is appropriate until publication vintages and a prospective validation sample exist.
