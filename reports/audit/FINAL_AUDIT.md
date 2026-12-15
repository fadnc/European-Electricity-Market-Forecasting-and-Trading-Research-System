# Independent EnergyQuant audit

The frozen headline results reproduced from stored forecasts and outcomes. The application is suitable for local portfolio review. Academic submission still needs a literature review, stronger disclosure around data vintages and a source-by-source redistribution decision. The 2025 evaluation cannot provide another independent confirmation.

## Recalculation

118 arithmetic checks passed. The verifier reads stored Parquet directly and derives paired block-bootstrap samples by explicit wrapped indices, independently of the production prefix sums. It reproduces both block lengths, 1,500 samples and seed 1729. It also rebuilds interval bounds from frozen offsets, recomputes interval scores and settlements and checks daily energy and power on every local day. [Code](../../scripts/verify_study.py) · [Metric verification](METRIC_VERIFICATION.csv)

|Measure|Recalculated|
|---|---:|
|Frozen P03 MAE / RMSE|26.5758 / 38.7305 EUR/MWh|
|Daily / weekly persistence MAE|31.4130 / 32.8112 EUR/MWh|
|Champion relative gain, daily / weekly|15.40% / 19.00%|
|Expanding P03 / P09 MAE|25.9730 / 25.2374 EUR/MWh|
|Matched cascade gain, 168-hour 95% interval|0.7355 [−0.1270, 1.6024] EUR/MWh|
|Track A load / wind / solar MAE|1683.60 / 7751.57 / 2133.49 MW|
|Negative-price AUROC / average precision|0.92064 / 0.54307|
|Mean pinball loss, rearranged quantiles|8.68843 EUR/MWh|
|Calibration at nominal 90%, overall / negative hours|90.40% / 58.68%|
|Hypothetical annual fixed / forecast cost, no fees|€153,565.34 / €106,125.11|

The audit derived origin from each local date at 11:00 on the preceding day and compared all 8,760 timestamps. It independently looked up 48/72/168/336-hour lags, last and rolling means for load, wind, solar and price, and reconstructed both clock-hour persistence benchmarks. It inspected 43,824 unique OOF rows, verified target year versus fold, complete local days and a four-hour separation from the last training label start to each issuance. OOF history ends before the first locked delivery. The upstream locked refit separately ends before the first locked origin with the required label delay.

A separate hash audit verified 142 archived responses, 11,867,931 normalized rows, both gold manifests, 25 estimator files and 44 Phase 4 receipt entries. The protocol and research trees match the base snapshot. The Phase 4 README receipt is checked against its historic Git object. No scoring job, tuning or refit ran.

## Findings

|Severity|Finding|Disposition|
|---|---|---|
|High|Delivery timestamps plus a three-hour delay cannot establish historical publication vintages for a revised data archive.|Historical replay only. Operational claims need prospective timestamped inputs.|
|Medium|P09's advantage versus P03 is confounded by the training-window change. The matched estimate reverses validation and both block lengths include zero.|Keep the unsupported cascade conclusion and the preselected champion.|
|Medium|Rare high outcomes and negative-hour interval undercoverage make tail claims fragile. Schedule costs omit realistic operational and settlement constraints.|Disclose counts, conditional coverage and assumptions.|
|Medium|Previously, verified Parquet and CSV files were opened a second time to parse them, and the chat could submit text outside the validated range or retain unlimited history.|Parse verified bytes directly. Validate and bound chat input and state.|
|Medium|An ordered quantile score describes the rearranged ensemble, since ordering can change which raw model supplies each quantile.|Label the score scope in the registry.|
|Low|Research screenshots clipped axis labels. The README buried research scale and the main result.|Adjust chart margins, regenerate captures and move the evidence above the first image.|
|Low|A machine with several Python versions could replace the new app environment on a later unpinned uv run.|Pin the documented start commands to the same 3.12 interpreter as installation.|
|Low|One holiday reference returned 404. Several references could be verified through alternate official access, while some archive and licensing details remain provisional.|Record replacements and unresolved claims in the checklist. Preserve original reports.|

## Operational checks

Installed the documented uv app group with Python 3.12 in a fresh clone without raw data, gold files, pretrained estimators or private credentials. The app tests passed with only the local estimator test skipped. Built and started both Linux containers in demo and replay. Tested 25 HTTP requests per mode. Verified all eight replay pages, edited a schedule and queried the assistant in Edge. Inspected four screenshots. The full Python suite passed 71 tests. Dependency compatibility, application lint and lock checks passed. GitHub Actions was reviewed locally and needs no private credential. The hosted workflow and optional LLM providers were outside the executed audit.

Run the independent arithmetic with PYTHONPATH=src and python scripts/verify_study.py from the repository root. The script regenerates only the audit CSV. See the [security review](SECURITY_REVIEW.md) and [publication checklist](PUBLICATION_CHECKLIST.md).
