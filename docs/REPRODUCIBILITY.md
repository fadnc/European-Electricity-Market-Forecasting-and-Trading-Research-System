# Reproducing the application

For a fresh installation and the order of the research runs, start with [the setup guide](SETUP.md).

Use Python 3.12 and uv.lock. Run commands at repository root. For a clean demo use the app dependency group and set PYTHONPATH to src. For the full study use a separate environment with uv sync --locked and restore the original private workspace archives. Keep CPU thread counts bounded.

```powershell
$env:PYTHONPATH='src'
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
uv run --locked python -m pytest -q
uv run --locked python scripts/audit_application.py
uv run --locked python scripts/benchmark.py
uv run --locked python scripts/api_smoke.py http://127.0.0.1:8000
```

The audit requires full Git history, local bronze, silver, gold, model and decision archives. It compares study files to dd0042b, verifies the original protocol and receipt, and verifies the Phase 4 README against its Git snapshot because the application replaces the landing page. It checks all 44 recorded entries, 25 model files, 142 raw responses and normalized hashes. The execution plan was committed at e561cad, results at 931b459 and receipt at dd0042b. No reevaluation is needed.

The original pipeline commands remain in [the archived guide](RESEARCH_GUIDE.md). Use only in an isolated replication with the correct vintage. Historical endpoints may revise payloads. Never repeat selection on 2025. See the [protocol](../reports/research/final_evaluation_protocol.md), [receipt](../reports/research/final_evaluation_receipt.json) and [data audit](../reports/data_audit/02_data_quality_report.md).

For the optional browser check install Playwright in a development environment with Microsoft Edge. Run python scripts/browser_check.py http://127.0.0.1:8501 against replay. This refreshes the four portfolio screenshots. It opens every page, waits for rendered plots, edits the daily requirement and asks the assistant for the champion.
