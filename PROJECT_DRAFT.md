# European Electricity Market Forecasting and Trading Research System

> Status: Proposed research and engineering project | Version: 0.1

## 1. Project overview

Develop a reproducible quantitative research platform that transforms European electricity market and weather data into validated forecasts, uncertainty estimates, and simulated trading decisions. The platform will also investigate whether agentic AI can accelerate research workflows without compromising statistical rigor.

This is a portfolio research project, not a live trading system. No real capital will be deployed.

## 2. Research objectives

1. Forecast hourly electricity demand and wind generation at a day-ahead horizon.
2. Investigate whether weather and fundamental forecasts improve day-ahead electricity price prediction.
3. Compare statistical, tree-based and neural forecasting approaches against strong naive baselines.
4. Quantify forecast uncertainty and evaluate calibration across market regimes.
5. Evaluate whether forecast improvements translate into better simulated commercial decisions after costs.
6. Measure whether agentic automation improves research productivity and data quality.

### Research hypotheses

- H1: Weather and calendar features improve demand and wind forecasts over seasonal persistence.
- H2: Forecast supply-demand fundamentals improve price forecasts over historical price-only models.
- H3: Ensembles improve out-of-sample robustness relative to individual models.
- H4: Calibrated probabilistic forecasts support more robust simulated decisions than point forecasts alone.
- H5: An agentic research assistant reduces manual analysis time without increasing material errors.

These are hypotheses to test, not promised results. Report negative findings.

## 3. Initial scope

| Dimension | Proposed choice |
|---|---|
| Market | Germany-Luxembourg bidding zone (DE-LU) |
| Resolution | Hourly, with explicit handling of native sub-hourly data |
| Candidate period | 2019–2025, subject to availability and consistent definitions |
| Primary target | Day-ahead wind generation and electricity demand |
| Secondary target | Day-ahead electricity price |
| Forecast horizon | Next delivery day, using only information available at forecast issuance |
| Trading scope | Historical simulation only; no execution or brokerage integration |
| Expansion | France, Netherlands, cross-border flows, solar and intraday markets |

Use UTC internally, retain local delivery timestamps and handle daylight-saving days correctly. Audit market resolution changes, bidding-zone definitions and missing periods before fixing the study window.

## 4. Candidate data sources

| Source | Candidate variables | Access considerations |
|---|---|---|
| [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/) | Actual load, generation, day-ahead prices, published forecasts, cross-border flows | Check registration, API limits, licensing and publication timestamps |
| [SMARD](https://www.smard.de/) | German electricity market time series | Check export terms and variable definitions |
| [Open Power System Data](https://open-power-system-data.org/) | Historical power-system datasets | Check coverage and freshness |
| [Open-Meteo](https://open-meteo.com/) | Weather observations and historical forecast products | Confirm historical forecast issuance coverage and licensing |
| [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/) | ERA5 reanalysis and geographical weather features | Reanalysis is not an operational forecast; use only for retrospective analysis or clearly labelled oracle experiments |

Sources are candidates, not verified downloads. Do not assume every variable is available for the entire period.

### Data contract

Store `event_time_utc`, `available_at_utc`, `forecast_issue_time_utc` (where applicable), `delivery_time_utc`, `zone`, `variable`, `value`, `unit`, `source`, `revision_id`, and `quality_flag`. Preserve raw data and provenance. Build point-in-time joins using availability timestamps. If historical vintages cannot be recovered, explicitly downgrade claims to retrospective forecasting.

## 5. Architecture

```mermaid
flowchart TD
    A[Electricity market sources] --> C[Raw immutable data]
    B[Weather forecast sources] --> C
    C --> D[Validation and normalization]
    D --> E[Point-in-time feature pipeline]
    E --> F[Versioned training datasets]
    F --> G[Baseline and ML training]
    G --> H[Forecast evaluation and calibration]
    H --> I[Simulated commercial decisions]
    I --> J[Research dashboard and reports]
    D --> K[Agentic research assistant]
    H --> K
    K --> J
```

## 6. Data engineering

- Bronze: immutable raw responses, checksums, request metadata and acquisition logs.
- Silver: normalized Parquet tables with explicit schemas, units and time zones.
- Gold: point-in-time feature tables, target definitions and split manifests.
- Validate uniqueness, missingness, units, timestamps, revisions, coverage and physical plausibility. Negative electricity prices are valid observations, not automatic outliers.
- Use DuckDB and Polars/Pandas initially. Add distributed processing only if profiling justifies it.
- Record dataset versions, feature definitions and lineage. Keep credentials out of Git.

## 7. Feature engineering

- Calendar: hour, weekday, holiday, season, cyclical encodings.
- Historical: lagged prices, demand and generation; rolling mean, variance and extrema calculated strictly from available history.
- Weather: forecast wind speed and direction, temperature, radiation and spatial aggregates; investigate capacity-weighted wind features if capacity data are available.
- Fundamentals: forecast residual load (demand minus wind and solar), published generation forecasts and available cross-border information.
- Regimes: renewable penetration, scarcity proxies and volatility based on information available at issuance.

Avoid actual future demand, actual future weather, revised values unavailable at issuance, centered rolling windows and random row splits.

## 8. Modelling and experiments

| Stage | Models | Purpose |
|---|---|---|
| Baselines | Last available value, same hour previous day/week, published operator forecast where available | Establish meaningful reference performance |
| Statistical | Linear/Ridge regression, seasonal ARIMA or ETS | Interpretability and temporal baselines |
| ML | LightGBM, XGBoost | Nonlinear interactions and tabular features |
| Deep learning | LSTM, optional TCN or temporal Transformer | Test whether sequence modelling earns its complexity |
| Probabilistic | Quantile regression, conformal intervals with time-aware calibration | Forecast uncertainty |
| Ensemble | Validation-weighted or stacked forecasts | Robustness across regimes |

Start with separate demand and wind models. Price forecasting follows only after the data and evaluation foundations are reliable. Compare price models with and without predicted fundamentals; use out-of-fold forecasts for downstream training rather than in-sample predictions. Tune only on training/validation folds. Record seeds, configurations, data hashes, runtime and model artifacts with MLflow.

## 9. Evaluation protocol

- Reserve a final contiguous test period before model selection; proposed 2025 if coverage permits.
- Use expanding-window or rolling-origin validation on earlier data. Fit transformations separately per fold. Purge boundary samples whose target windows overlap later partitions.
- Match forecast issuance to actual market information deadlines; document the precise cutoff after verifying market rules.
- Evaluate per horizon, season, hour, price regime and extreme-event subset.
- Use block bootstrap confidence intervals or appropriate paired forecast comparisons to account for temporal dependence.

| Task | Metrics |
|---|---|
| Demand and wind | MAE, RMSE, normalized MAE, skill relative to baseline |
| Prices | MAE, RMSE, bias, negative-price and spike performance |
| Probabilistic forecasts | Pinball loss, interval coverage, interval width, calibration plots |
| Engineering | Runtime, memory, failure rate, reproducibility, cost |

Avoid MAPE for zero or negative prices. Report both aggregate and disaggregated results. Do not optimize on the locked test set.

## 10. Simulated trading research

Distinguish price forecasting from an executable trading strategy. A forecast of the day-ahead clearing price alone does not establish a realizable profit opportunity.

Start with forecast-driven decision simulations, then investigate a simplified day-ahead versus intraday spread strategy only if timestamped executable-price proxies and relevant market data are available. Define decision time, instrument, settlement, volume constraints and cost assumptions before backtesting. Do not assume execution at a known future clearing price.

- Compare no-trade and simple benchmark policies.
- Include fees, slippage, volume limits and sensitivity analysis.
- Report net simulated P&L, drawdown, turnover, exposure and risk-adjusted performance with clearly defined sampling frequency.
- Use chronological strategy development and a locked holdout. Track every strategy variant to reduce selection bias.
- If execution data are inadequate, report forecast-driven decision utility instead of claiming realistic trading profitability.

## 11. Agentic AI research assistant

Build this only after the deterministic pipeline is operational.

Proposed LangGraph workflow: planner → data auditor → experiment analyst → report writer → verification step.

Tools: read-only DuckDB queries, schema checks, approved metric functions, MLflow artifact retrieval and documentation retrieval. Use structured outputs and cite dataset/run identifiers. Keep calculations deterministic; do not allow the LLM to invent metrics, modify holdout labels, or execute trades. Require human approval for changes to research protocols.

Evaluate against a manual or scripted baseline using a fixed set of data-quality and experiment-analysis tasks. Measure factual correctness, issue detection precision/recall, tool-call success, latency, token cost and human review time. Synthetic data generation is an optional controlled experiment, not a substitute for genuine market observations.

## 12. Engineering stack

Python, NumPy, Pandas/Polars, DuckDB, PyArrow/Parquet, scikit-learn, LightGBM, XGBoost, statsmodels, PyTorch, MLflow, Pydantic/Pandera, pytest, Git, Docker, GitHub Actions, FastAPI and Streamlit. LangGraph for the optional agent. Use local CPU-first experiments and GPU only when justified. Cloud deployment is optional after reproducibility is established.

## 13. Proposed repository structure

```text
european-energy-ml/
├── README.md
├── PROJECT_DRAFT.md
├── AGENTS.md
├── pyproject.toml
├── configs/
├── data/                 # ignored raw and processed datasets
├── notebooks/            # numbered exploratory research
├── src/energy_ml/
│   ├── ingestion/
│   ├── validation/
│   ├── features/
│   ├── datasets/
│   ├── models/
│   ├── evaluation/
│   ├── backtesting/
│   ├── agents/
│   └── api/
├── tests/
├── scripts/
├── dashboard/
├── reports/
│   ├── data_audit/
│   ├── experiments/
│   └── final_research_report.md
├── artifacts/
└── .github/workflows/
```

## 14. Proposed 30-day roadmap

| Days | Work | Exit criterion |
|---|---|---|
| 1–4 | Market fundamentals, source access, repository setup, data audit | Source inventory and timestamp/coverage report |
| 5–8 | Normalization, validation, point-in-time joins | Reproducible validated dataset and split manifest |
| 9–12 | EDA and baseline forecasting | Baseline results and leakage tests |
| 13–17 | Tree models, statistical models, feature ablations | Comparable validation results |
| 18–21 | Price modelling and uncertainty | Calibration and forecast error report |
| 22–25 | Decision simulation and robustness | Documented assumptions and out-of-sample results |
| 26–28 | Agentic research assistant | Fixed-task evaluation against baseline |
| 29–30 | Packaging, dashboard, final report | Reproducible demo and research write-up |

Timeline is provisional. Data access and point-in-time integrity take precedence over adding models or agents.

## 15. Success criteria and deliverables

- Reproducible ingestion and dataset construction with documented provenance.
- Automated tests for timestamp leakage, feature alignment, missing data and metric correctness.
- Baseline and model comparisons on identical chronological splits.
- Honest reporting of forecast skill, uncertainty and failure cases, even if advanced models do not win.
- Decision simulation with explicit limitations, not unsupported profit claims.
- Agent evaluation with measurable productivity and correctness outcomes.
- GitHub repository, architecture diagram, dashboard/demo, experiment logs and a research-style report including methodology, ablations, limitations and future work.

## 16. First milestone: Day 1 data feasibility audit

1. Initialize Git and Python environment; create repository skeleton and `.gitignore`.
2. Document the DE-LU market, day-ahead auction timeline and delivery conventions.
3. Investigate source access, licenses, available years, resolution and historical forecast vintages.
4. Acquire a small sample (one month) of load, wind generation, prices and available weather forecasts.
5. Inspect schemas, units, time zones, duplicates, missingness and publication metadata.
6. Produce `reports/data_audit/01_source_feasibility.md` and a machine-readable source inventory.
7. Decide the feasible study period and whether a genuine point-in-time evaluation is possible before bulk downloading or training.

## 17. Career relevance

This project targets quantitative data science and ML engineering roles such as Cobblestone Energy's Junior Data Scientist position. It demonstrates time-series forecasting, statistical reasoning, data engineering, reproducible experimentation, commercial decision analysis and practical LLM integration. It is intentionally not just another RAG application.

All results remain to be measured. Do not add performance figures to a resume until experiments have been executed and verified.
