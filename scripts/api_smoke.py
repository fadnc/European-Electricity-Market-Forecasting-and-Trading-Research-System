"""Read-only smoke checks for either a local ASGI test client or a running server."""

import sys

import requests


def smoke(get, post):
    day = "?day=2025-01-01"
    paths = [
        "metadata",
        "data/coverage",
        "models",
        "models/P03_36m",
        "market/history" + day,
        "research/reports",
    ]
    paths += [
        "forecasts/" + k + day
        for k in ("fundamentals", "events", "prices", "quantiles", "replay")
    ]
    paths += [
        "evaluation/" + k
        for k in (
            "metrics",
            "regimes",
            "calibration",
            "ablations",
            "bootstrap",
            "resolution",
            "events",
            "quantiles",
            "utility",
        )
    ]
    for path in ["/health", "/ready", "/openapi.json"] + [
        "/api/v1/" + p for p in paths
    ]:
        r = get(path)
        assert r.status_code == 200, (path, r.text[:100])
        assert r.json()
    for path, payload in [
        ("research/query", {"question": "Frozen champion?"}),
        ("optimisation/schedule", {"day": "2025-01-01"}),
    ]:
        r = post("/api/v1/" + path, json=payload)
        assert r.status_code == 200 and r.json()["data"]
    print(len(paths) + 5, "HTTP checks passed")


if __name__ == "__main__":
    smoke(
        lambda p: requests.get(sys.argv[1] + p, timeout=30),
        lambda p, **kw: requests.post(sys.argv[1] + p, timeout=30, **kw),
    )
