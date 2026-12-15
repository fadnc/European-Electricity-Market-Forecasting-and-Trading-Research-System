# Project guidance

Phase 4 has consumed the 2025 holdout. Preserve both protocol versions, the receipt and original outputs. Use a new prospective period for future confirmation. Keep hypothetical utility distinct from execution. Archive any corrected analyses separately with an explicit change record.

See [the research workflow](docs/FLOW.md) and [architecture](docs/ARCHITECTURE.md) for the research plan and repository layout.

- Treat research questions as hypotheses. Report null results, exclusions and coverage. Never fill gaps with invented market data.
- Store original public responses with request, hash and retrieval time. Refuse changed payloads under an existing key. Keep secrets, environments, raw data and large outputs out of Git.
- Preserve UTC instants, local delivery folds, provider geography, units and interval length. Separate power and interval energy. Retain valid negative prices.
- Do not equate initialization, publication, delivery and acquisition. Fail closed on missing availability in as-of joins. Never use future realizations, reanalysis or revised snapshots as live inputs.
- Use chronological folds with purged boundaries and fold-local preprocessing. Keep 2025 out of model and threshold selection. Document any protocol change before evaluating it.
- Run CPU-first with bounded batches. Test cache integrity, keys, schema, DST, missingness and leakage before downstream work. Rebuild the manifest and audit after data changes.
- Phase 1 ends at data feasibility. No models, execution, position simulation or agents in this stage.

## Phase 2

- Use SMARD for German targets and Energy-Charts for DE-LU prices, flows and separate provider checks. Follow reports/experiments/02_feature_engineering_report.md.
- Use whole local delivery days and freeze historical inputs at the assumed 11:00 origin on the prior date. Enforce the reporting delay on training labels as well as inputs. Never infer publication evidence from the assumed delay.
- Keep historical, oracle and GFS scenarios separate. Use operator forecasts only as comparative benchmarks. Block target and operator columns from the feature whitelist.
- Run the development reader with the locked partition excluded. Any future test refit requires another boundary purge. Retain raw and constrained predictions.
- Only chronological OOF fundamentals may enter downstream training. Check fold end times, origin alignment and the missing warm-up and purge periods. Leave price modelling, trading and agents for later phases.

## Phase 3

- Restrict price research to the v2 development cohort and the exact feature whitelists. P10 and P11 are segregated retrospective comparisons. Exclude them from final candidates.
- Keep the frozen estimator files, calibration offsets and thresholds intact. Verify configs/final_evaluation.sha256 before a separately authorized final evaluation. Do not choose changes from 2025 results.
- Never interpret historical snapshot accuracy as evidence of live availability or trading profit.
