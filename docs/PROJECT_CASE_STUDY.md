# Project case study

EnergyQuant asked whether predicted demand, wind and solar improve DE-LU prices. The data problem required aligning interval energy, average power, German national series, zonal prices and two weather products. Immutable request receipts and UTC joins preserve the inputs and daylight-saving folds.

An assumed reporting delay and purged chronological folds limit temporal leakage. For the cascade, upstream models predict the held-out year before those predictions become downstream features. The strongest validation price model used historical inputs alone. On the consumed holdout, the expanding cascade improved against the matched historical specification by €0.74/MWh, with uncertainty spanning zero. The validation ranking went the other way. The preregistered champion stays selected.

A nominal 90% interval covered 90.40% overall and 58.68% at negative prices. Hourly marginal coverage misses important price regimes and does not define joint daily risk. In the flexible-load scenario, forecasts ranked cheaper hours and lowered hypothetical costs. Adding the tested uncertainty penalty increased the predefined cost-risk score. These are conditional research findings.

A shared service exposed the verified archive to FastAPI, eight Streamlit views and a read-only LangGraph research assistant. The audit recalculated 118 statistics from stored forecasts and outcomes, rebuilt bootstrap samples independently and verified the frozen receipt. For a portfolio demo, use the [walkthrough](DEMO_SCRIPT.md) and [architecture](../ARCHITECTURE.md).
