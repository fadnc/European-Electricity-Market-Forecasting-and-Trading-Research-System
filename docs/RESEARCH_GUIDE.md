# European electricity market research

## Phase 4 · Completed 2025 evaluation

Read the [research report](../reports/research/final_research_report.md), [leaderboard](../reports/experiments/final_test_leaderboard.csv) and [receipt](../reports/research/final_evaluation_receipt.json). The 2025 holdout has been used. Frozen P03 scored 26.58 EUR/MWh MAE. The matched cascade improvement remains uncertain.

With the project environment and original local data/gold/v3 and artifacts/phase4 archives, run `python -m pytest -q` and `python scripts/notebooks.py 10 11 12` for read-only analysis of predictions. Notebook execution updates notebook outputs, so use a copy for receipt checks. Local MLflow experiment locked_v3 uses the existing Phase 2 SQLite store.

The archived execution order was evaluation.lock, evaluation.predict_locked, evaluation.locked_scores, evaluation.final_figures under energy_ml, followed by scripts/track_locked.py. Preserve the original freeze and outputs. Do not repeat selection or evaluation on this holdout. Earlier phase descriptions reflect their status at completion.

## Phase 3 · DE-LU prices

The [point study](../reports/experiments/05_price_forecasting_results.md) compares matched calendar, price and fundamental models. See [regimes](../reports/experiments/06_market_regime_results.md), [events](../reports/experiments/07_price_classification_results.md), [intervals](../reports/experiments/08_probabilistic_forecasting_results.md) and [error propagation](../reports/experiments/09_fundamental_error_propagation.md). The [evaluation protocol](../reports/research/final_evaluation_protocol.md) is frozen. No test evaluation was performed.

After Phase 2, use the same environment and CPU limits. Reproduce in a separate checkout with the Phase 1 and 2 local inputs to avoid overwriting frozen artifacts. Leave the signed configuration and historical failed threshold CSV intact.

```sh
uv run python -m energy_ml.datasets.price
uv run python -m energy_ml.models.price
uv run python -m energy_ml.models.events
uv run python -m energy_ml.models.intervals
uv run python -m energy_ml.evaluation.price
uv run python -m energy_ml.evaluation.price_figures
uv run python scripts/track_price.py
uv run python scripts/notebooks.py 06 07 08 09
uv run python -m pytest -q
```

The development tables live in data/gold/v2. Validation predictions, model files, parameters, time measurements and MLflow archives are in artifacts/phase3. Phase 3 uses the same tracking database as Phase 2, under experiment price_v2. The checked-in reports describe this specific snapshot. The write-once freeze script is excluded from replay. Verify the receipt before any later test access.

## Phase 2 · fundamental forecasts

The [feature protocol](../reports/experiments/02_feature_engineering_report.md) defines the assumed information clock. Compare [development EDA](../reports/experiments/01_eda_report.md), [benchmarks](../reports/experiments/03_baseline_results.md), [model results](../reports/experiments/04_fundamental_forecasting_results.md) and [all validation trials](../reports/experiments/experiment_leaderboard.csv). The 2025 delivery split remains locked. The DE-LU price dataset is prepared for later work.

After Phase 1, run from the repository root with the locked Python 3.12 environment. In PowerShell set `$env:OMP_NUM_THREADS='2'`, `$env:OPENBLAS_NUM_THREADS='2'` and `$env:MKL_NUM_THREADS='2'` to match the local run. The code uses two tree workers and a Windows process memory counter.

```sh
uv run python -m energy_ml.datasets.hourly
uv run python -m energy_ml.datasets.gold
uv run python -m energy_ml.evaluation.explore
uv run python -m energy_ml.models.fundamentals
uv run python -m energy_ml.evaluation.compare
uv run python scripts/diagnostics.py
uv run python scripts/track.py
uv run python scripts/notebooks.py
uv run python -m pytest -q
```

Gold v1 contains 12 supervised Parquet tables, hourly inputs, native quarter prices and the chronological OOF table. The stored timestamp is the delivery index. Use the registry whitelist in `energy_ml.models.fundamentals.columns` and the split-filtered development reader. Never pass whole tables into a model. Rebuilding v1 replaces local derived outputs. Change the version directory before revising the protocol. Only load locally generated, trusted model files.

Artifacts under `artifacts/phase2/` include fitted estimators, parameters, prediction tables, segmented metrics and an MLflow database. Inspect the nine grouped runs using `uv run mlflow ui --backend-store-uri sqlite:///artifacts/phase2/tracking.db --host 127.0.0.1`. The notebooks recompute EDA, verify features and score stored predictions. The training module fits the estimators. Separate [training diagnostics](../reports/experiments/training_diagnostics.csv) are in-sample and must never enter downstream features.

## Phase 1 · sources and acquisition

Phase 1 audits German electricity fundamentals, DE-LU auction prices and six weather locations. The current snapshot supports retrospective research. It lacks historical publication vintages.

## Reproduce from the repository root

Use Python 3.12 with uv. The lockfile pins the environment. On a system without uv, install it with `python -m pip install uv`. The commands below use public endpoints and require no keys.

```sh
uv sync --locked --python 3.12
uv run python -m energy_ml.ingestion.discover
uv run python -m energy_ml.ingestion.acquire
uv run python -m energy_ml.ingestion.smard
uv run python -m energy_ml.ingestion.acquire --full
uv run python -m energy_ml.validation.silver
uv run python scripts/audit.py
uv run python scripts/inventory.py
uv run python -m pytest -q
```

Discovery checks include an expected unauthorized ENTSO-E response. SMARD checks January 2024 before annual exports. The other acquisition command validates January before expanding. Retry interrupted commands to reuse verified files. Use `--full wind_offshore` to resume one feed. The silver builder accepts `--resume` when transformation code is unchanged. For a fresh vintage use a separate workspace. Public histories can change. Compare hashes before claiming an identical replication.

Bronze holds immutable payloads and receipts. Silver contains one Parquet file per bulk request. Gold is reserved for a future point-in-time pipeline. The audit notebook writes figures and tables. Discovery probes stay in bronze, including an extra February GFS sanity check. No synthetic market values or models are included.

## Reading order

1. [Market fundamentals](../reports/research/01_market_fundamentals.md)
2. [Sources, feasibility and splits](../reports/data_audit/01_source_feasibility.md)
3. [Quality report](../reports/data_audit/02_data_quality_report.md) and [executed notebook](../notebooks/01_data_audit.ipynb)
4. [Inventory](../reports/data_audit/source_inventory.csv), [manifest](../reports/data_audit/dataset_manifest.json) and acquisition events (local research archive)

Data credit goes to Bundesnetzagentur / SMARD.de, Fraunhofer ISE Energy-Charts, Open-Meteo and underlying weather providers including Copernicus Climate Change Service and NOAA. Derived tables and figures convert times, select fields and summarize values. See the feasibility report for terms and geographic limits.
