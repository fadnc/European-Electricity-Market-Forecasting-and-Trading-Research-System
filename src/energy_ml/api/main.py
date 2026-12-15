"""EnergyQuant HTTP transport."""

import json
import logging
import time
from datetime import date
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from energy_ml.agents.research import Query as ResearchQuery
from energy_ml.agents.research import ask

from . import service as s
from .registry import registry

app = FastAPI(title="EnergyQuant", version="1.0")
prefix = "/api/v1"


class Result(BaseModel):
    mode: str = s.MODE
    source: str
    units: dict = s.UNITS
    data: Any
    total: int | None = None


@app.middleware("http")
async def log(request: Request, next_handler):
    started = time.perf_counter()
    response = await next_handler(request)
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            {
                "route": request.url.path,
                "status": response.status_code,
                "ms": round(1000 * (time.perf_counter() - started)),
            }
        )
    )
    if (
        request.method == "GET"
        and response.status_code == 200
        and request.url.path.startswith(prefix)
    ):
        response.headers["Cache-Control"] = "private, max-age=60"
    return response


@app.exception_handler(s.Unavailable)
@app.exception_handler(FileNotFoundError)
async def missing(request, exc):
    return JSONResponse(
        {"detail": "Artifact missing or checksum invalid", "mode": s.MODE}, 503
    )


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc), "mode": s.MODE}, 422)


@app.get("/health")
def health() -> dict:
    return {"status": "up", "mode": s.MODE}


@app.get("/ready")
@app.get(prefix + "/metadata")
@app.get(prefix + "/data/coverage")
def metadata() -> Result:
    return Result(
        source="archive" if s.MODE == "replay" else "synthetic", data=s.metadata()
    )


@app.get(prefix + "/models")
def models() -> Result:
    return Result(
        source="frozen registry",
        data=[
            {k: v for k, v in r.items() if k != "features"} for r in registry().values()
        ],
    )


@app.get(prefix + "/models/{model_id}")
def model(model_id: str) -> Result:
    if model_id not in registry():
        raise HTTPException(404, "Unknown estimator")
    return Result(source="frozen registry", data=registry()[model_id])


def series(kind, day, end):
    f = s.window(day, end)
    columns = {
        "history": ["load", "wind", "solar", "residual", "penetration", "price"],
        "fundamentals": [
            x for x in f if x.endswith(("_load", "_wind", "_solar", "_da"))
        ]
        + ["load", "wind", "solar"],
        "prices": [
            "price",
            "P03_36m",
            "P03_lgb",
            "P09_lgb",
            "price_day1",
            "price_day7",
        ],
        "quantiles": [
            x
            for x in f
            if x.startswith(("q", "lo5", "lo8", "lo9", "hi5", "hi8", "hi9"))
        ],
        "events": [x for x in ("price", "negative", "p95", "p99") if x in f],
    }
    if kind != "replay":
        f = f[["forecast_origin", "horizon"] + columns[kind]]
    return Result(
        source="verified 2025 archive" if s.MODE == "replay" else "synthetic examples",
        data=s.timeline(f),
        total=len(f),
    )


@app.get(prefix + "/market/history")
def history(day: date, end: date | None = None) -> Result:
    return series("history", day, end)


@app.get(prefix + "/forecasts/{kind}")
def forecasts(
    kind: Literal["replay", "fundamentals", "prices", "quantiles", "events"],
    day: date,
    end: date | None = None,
) -> Result:
    return series(kind, day, end)


@app.get(prefix + "/evaluation/{kind}")
def evaluation(
    kind: Literal[
        "metrics",
        "regimes",
        "calibration",
        "ablations",
        "bootstrap",
        "resolution",
        "events",
        "quantiles",
        "utility",
    ],
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> Result:
    key = "regimes" if kind == "resolution" else kind
    df = s.table(key)
    if kind == "resolution":
        df = df.query("dimension=='period'")
    return Result(
        source="measured · " + s.TABLES[key] + ".csv",
        total=len(df),
        data=s.records(df.iloc[offset : offset + limit]),
    )


@app.get(prefix + "/research/reports")
def reports(name: str | None = None) -> Result:
    if name and name not in s.REPORTS:
        raise HTTPException(404, "Unknown report")
    return Result(source="reports", data=s.report(name) if name else list(s.REPORTS))


@app.post(prefix + "/optimisation/schedule")
def run(scenario: s.Scenario) -> Result:
    out, costs = s.schedule(scenario)
    return Result(
        source="hypothetical · " + s.MODE,
        data={"schedule": s.timeline(out), "costs": s.records(costs)},
    )


@app.post(prefix + "/research/query")
def query(body: ResearchQuery) -> Result:
    return Result(source="research graph", data=ask(body))
