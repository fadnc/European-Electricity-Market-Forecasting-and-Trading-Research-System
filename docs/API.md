# HTTP interface

Explore [OpenAPI](http://127.0.0.1:8000/docs) after startup. GET /health checks the process. GET /ready validates the selected mode on first load. Restart to refresh immutable snapshots. Successful versioned GETs allow private caching for one minute.

All paths below use /api/v1.

|Method|Path|Input|
|---|---|---|
|GET|/metadata, /data/coverage|Active mode, coverage, units, champion and protocol|
|GET|/models, /models/{model_id}|Use P03_36m for the preselected champion|
|GET|/market/history|day and optional inclusive end, YYYY-MM-DD Berlin|
|GET|/forecasts/{kind}|Same dates. replay, fundamentals, prices, events or quantiles|
|GET|/evaluation/{kind}|metrics, regimes, calibration, ablations, bootstrap, resolution, events, quantiles or utility. offset defaults to 0 and limit to 100 with maximum 500|
|GET|/research/reports|Optional name from the returned catalog|
|POST|/optimisation/schedule|{"day":"2025-01-01","energy":6,"power":1,"risk":0.25,"fee":0}|
|POST|/research/query|{"question":"What was the negative-price AUROC?"} or a question with an optional day or scenario|

Responses carry mode, source, units, data and optional total. Measured evaluation tables remain historical in demo mode. Synthetic examples do not include extreme classifier outputs. P03_36m, P03_lgb and P09_lgb identify the champion and two secondary experiments. q5 through q95 are ordered quantiles. lo and hi identify calibrated bounds. Only replay includes archived decisions.

Date windows are bounded to 31 days. Invalid parameters or impossible schedules return 422. Unknown models and reports return 404. Unavailable replay files or failed checksums return 503. Research tool abstentions are structured responses with status and trace. Logs contain route, HTTP status and elapsed milliseconds.

```powershell
$root = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$root/forecasts/prices?day=2025-01-01"
Invoke-RestMethod "$root/optimisation/schedule" -Method Post -ContentType application/json -Body '{"day":"2025-01-01","energy":7.5}'
```
