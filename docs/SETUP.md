# Set up and reproduce EnergyQuant

Run commands from the repository root. The public checkout runs the complete synthetic demo and exposes the published research summaries. Historical replay and verification of the exact 2025 results require the original local archives.

| Goal | Inputs | What you can verify |
|---|---|---|
| Run the public demo | Public checkout and Docker Compose v2 or Python 3.12 with uv | Dashboard, API, schedules, offline assistant and application tests |
| Replay 2025 forecasts | Original locked predictions, outcomes and decisions | Stored forecasts and hypothetical schedules for historical delivery dates |
| Verify the archived study | Original development Git history plus source data, feature tables and model files | Protocol and artifact hashes, chronological provenance and 118 numerical checks |
| Rebuild research on another data vintage | Full Python environment, provider access and a separate checkout | Repeat the acquisition and development workflow. Provider revisions can change results. |

## 1. Get the public version

```sh
git clone https://github.com/fadnc/European-Electricity-Market-Forecasting-and-Trading-Research-System.git energyquant
cd energyquant
```

### Docker

Start Docker with Linux containers. Then run:

```sh
docker compose up --build --wait
docker compose ps
```

Open the [dashboard](http://127.0.0.1:8501), [API explorer](http://127.0.0.1:8000/docs) or [readiness endpoint](http://127.0.0.1:8000/ready). Select a synthetic delivery date in the first week of January 2025. The dashboard labels its synthetic curves and presents measured research summaries separately. Use `docker compose down` when finished. If a port is taken, set `API_PORT` or `UI_PORT` before starting the stack.

### Python 3.12

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use the committed `uv.lock`. On Windows PowerShell:

```powershell
$env:UV_PROJECT_ENVIRONMENT = '.dist/app-env'
$env:PYTHONPATH = 'src'
$env:ENERGY_MODE = 'demo'
$env:ENERGY_PROVIDER = 'offline'
uv sync --locked --only-group app --python 3.12
uv run --no-sync --python 3.12 python -m pytest -q tests/test_app.py
uv run --no-sync --python 3.12 python -m streamlit run dashboard/app.py
```

On Bash or Zsh, use `export UV_PROJECT_ENVIRONMENT=.dist/app-env PYTHONPATH=src ENERGY_MODE=demo ENERGY_PROVIDER=offline` and run the same uv commands. In a second terminal with the same variables, start the API:

```sh
uv run --no-sync --python 3.12 python -m uvicorn energy_ml.api.main:app
```

With the API running, exercise its endpoints and run the offline assistant benchmark:

```sh
uv run --no-sync --python 3.12 python scripts/api_smoke.py http://127.0.0.1:8000
uv run --no-sync --python 3.12 python scripts/benchmark.py
```

The public application test suite skips the estimator test when model files are absent. No API keys are required for the demo. See [deployment](DEPLOYMENT.md) and [agent configuration](AGENT.md) for optional settings.

## 2. Replay the original historical results

With permission to use the archived data, place the original `predictions.parquet`, `outcomes.parquet` and `decisions.parquet` under `data/gold/v3/`. Replay verifies the expected archive hashes. Use the original development checkout if you need the archival report text and strict integrity verification.

In PowerShell:

```powershell
$env:ENERGY_MODE = 'replay'
docker compose up --build --wait
```

For Python, set the same mode before starting Streamlit or Uvicorn. Choose a Berlin delivery date in 2025. Daylight-saving days may contain 23 or 25 hours. A missing archive or checksum mismatch must be resolved with the correct files. Select demo mode explicitly when using synthetic examples.

## 3. Verify the archived study

Use an isolated copy of the original development repository with the 2025 evaluation commits, including `dd0042b`. Restore the original `data/bronze/`, `data/silver/`, `data/gold/` and `artifacts/phase2/`, `artifacts/phase3/`, `artifacts/phase4/`. Keep these directories outside version control. Refer to the [evaluation receipt](../reports/research/final_evaluation_receipt.json) and [data manifest](../reports/data_audit/dataset_manifest.json) for exact identities and hashes.

In PowerShell, use a separate full environment:

```powershell
$env:UV_PROJECT_ENVIRONMENT = '.dist/research-env'
$env:PYTHONPATH = 'src'
$env:ENERGY_MODE = 'replay'
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
uv sync --locked --python 3.12
uv run --no-sync --python 3.12 python scripts/audit_application.py
uv run --no-sync --python 3.12 python scripts/verify_study.py
uv run --no-sync --python 3.12 python -m pytest -q
```

On Bash or Zsh, export the same variables. The first script checks the original protocol, manifests, model files and receipt. The second recalculates metrics from stored forecasts and rewrites only the verification CSV. The audit recorded **118 matching numerical checks** and **71 passing tests** on the complete archive.

## 4. Rebuild the development workflow

Use a separate checkout and the full environment from step 3. Run the phases in this order using the commands in the [research guide](RESEARCH_GUIDE.md).

1. **Acquisition and normalization.** Discover source endpoints, archive raw responses, normalize silver Parquet and generate the data audit. Compare hashes with the recorded vintage. [Data sources](DATA_SOURCES.md)
2. **Hourly features and fundamentals.** Build the canonical hourly tables and origin-aware features, run chronological fundamental fits and generate out-of-fold predictions. [Forecasting workflow](FLOW.md)
3. **Price, event and uncertainty modelling.** Construct development inputs, fit the development models, reproduce validation comparisons and verify feature availability. [Statistics](STATISTICS.md)
4. **Frozen 2025 results.** Verify the existing predictions and receipt using step 3. The 2025 holdout has already been consumed. Use a new prospective period for fresh confirmation. [Protocol](../reports/research/final_evaluation_protocol.md)

Public providers may revise values or change historical coverage. A successful rebuild demonstrates the workflow. Matching the original run additionally requires the recorded input bytes and artifacts. See [third-party notices](THIRD_PARTY_NOTICES.md) before sharing any archive or derived assets.
