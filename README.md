# EnergyQuant

**Day-ahead electricity forecasting and quantitative research for Germany–Luxembourg.** EnergyQuant tested whether demand, wind and solar forecasts improve price accuracy using 11.87 million normalized observations, chronological development folds and 8,760 held-out hours in 2025.

- **€26.58/MWh price MAE**, 15.40% below eligible daily persistence.
- **90.40% coverage** for the nominal 90% price interval, falling to **58.68%** on negative-price hours.
- **118 independently reproduced numerical checks**. The matched cascade confidence interval spans zero. Consistent improvement from predicted fundamentals remains unsupported.

[Setup and reproduction](docs/SETUP.md) · [Architecture](docs/ARCHITECTURE.md) · [Execution flow](docs/FLOW.md) · [Statistics](docs/STATISTICS.md) · [Final research report](reports/research/final_research_report.md) · [Independent audit](reports/audit/FINAL_AUDIT.md)

![EnergyQuant market overview in synthetic demonstration mode](docs/images/demo.png)

## Quick start

Run from the repository root with Docker and Compose v2.

```sh
docker compose up --build --wait
```

Open [the dashboard](http://127.0.0.1:8501) and [the API explorer](http://127.0.0.1:8000/docs). Demo mode uses clearly labelled synthetic hourly curves. Measured 2025 results appear in separate research tables. No API key is required.

For a local Python 3.12 installation in PowerShell:

```powershell
$env:UV_PROJECT_ENVIRONMENT = '.dist/app-env'
uv sync --locked --only-group app --python 3.12
$env:PYTHONPATH = 'src'
$env:ENERGY_MODE = 'demo'
uv run --no-sync --python 3.12 python -m streamlit run dashboard/app.py
```

For the standalone API, use the same variables and run `uv run --no-sync --python 3.12 python -m uvicorn energy_ml.api.main:app`. Set `ENERGY_MODE=replay` only with the verified original replay Parquet files. [Reproducibility](docs/REPRODUCIBILITY.md) · [API](docs/API.md) · [Deployment](docs/DEPLOYMENT.md)

## What is inside

```mermaid
flowchart LR
  A[Market and weather sources] --> B[Parquet, provenance and UTC features]
  B --> C[Chronological training and frozen evaluation]
  C --> D[Shared replay services]
  D --> E[FastAPI and Streamlit]
  D --> F[LangGraph research assistant]
```

|Area|Implementation|
|---|---|
|Data and modelling|SMARD, Energy-Charts and Open-Meteo. Parquet, DuckDB audits, LightGBM, XGBoost and local MLflow.|
|Research|Point, event and quantile forecasts, paired block bootstrap and hypothetical flexible-load costs.|
|Interface|Eight Streamlit and Plotly views, FastAPI endpoints and 17 deterministic research tools.|
|Repository|Implementation in `src/`, tests in `tests/`, study evidence in `reports/`, analysis in `notebooks/` and reproducibility commands in `scripts/`.|

Use the [three-minute walkthrough](docs/DEMO_SCRIPT.md), read the [case study](docs/PROJECT_CASE_STUDY.md), or practise with the [interview guide](docs/interview.md) and [20 interview questions](docs/interview_questions.md). The archive cannot establish auction-time publication vintages. The 2025 holdout has been consumed. Schedule results use hypothetical historical settlement and do not measure commercial returns.

Original software is [MIT licensed](LICENSE). Data credit and source-specific conditions are in [Data sources](docs/DATA_SOURCES.md) and [Third-party notices](docs/THIRD_PARTY_NOTICES.md). See the [reference errata](docs/ERRATA.md) and [publication inventory policy](docs/PUBLICATION.md).
