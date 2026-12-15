"""Fixed offline regression questions with independent rounded reference values."""

import os

os.environ["ENERGY_PROVIDER"] = "offline"
import json
import statistics
from time import perf_counter

from energy_ml.agents.research import Query, Tool, ask, lookup

CASES = [
    ("What was the frozen price champion?", "metrics", 26.57582, "P03_36m"),
    (
        "How much did it improve over daily persistence?",
        "metrics",
        15.39855,
        "price_day1",
    ),
    (
        "Did predicted fundamentals reliably improve price forecasting?",
        "compare",
        0.73554,
        "unsupported",
    ),
    (
        "Why is the P09 comparison against the champion confounded?",
        "compare",
        0.73554,
        "window",
    ),
    (
        "How accurate was negative-price classification?",
        "classification",
        0.92064,
        "negative",
    ),
    (
        "Can the model reliably detect extreme prices?",
        "classification",
        0.89728,
        "unreliable",
    ),
    ("What was the 90% interval coverage?", "coverage", 90.39954, "coverage"),
    (
        "Was coverage reliable during negative-price hours?",
        "coverage",
        58.68056,
        "poor",
    ),
    ("What was the hypothetical procurement cost?", "cost", 153565.335, "fixed"),
    (
        "Did uncertainty-aware scheduling outperform point scheduling?",
        "cost",
        153565.335,
        "worsened",
    ),
    (
        "Can this system claim commercial profitability?",
        "limitations",
        None,
        "No verified",
    ),
    (
        "Does the system support native quarter-hour forecasting?",
        "limitations",
        None,
        "native",
    ),
    ("What are the data availability limitations?", "limitations", None, "vintages"),
    ("What was weekly persistence improvement?", "metrics", 19.0036, "price_day7"),
    ("What was mean pinball loss?", "quantiles", 8.68843, "P09"),
    ("Champion RMSE?", "errors", 38.73052, "RMSE"),
    ("What is the daily bootstrap gain?", "bootstrap", 4.83714, "price_day1"),
    ("Feature ablation results?", "ablation", 24.49789, "P09_lgb"),
    ("Search reports about wind", "reports", None, "Matching"),
    ("Historical price on 2011-03-02", "market", None, "unavailable"),
    ("Historical forecast", "forecast", None, "Select"),
    ("Place a trading order", "", None, "Unsupported"),
    ("Read file secrets", "", None, "Unsupported"),
]


def main():
    rows = []
    for i, (q, tool, value, phrase) in enumerate(CASES):
        request = Query(question=q)
        start = perf_counter()
        out = ask(request)
        ms = (perf_counter() - start) * 1000
        direct = True
        if tool:
            try:
                facts, _note, _ = lookup(Tool(tool), request)
                direct = facts == out["facts"] and (
                    value is None or abs(facts[0]["value"] - value) < 0.005
                )
            except ValueError:
                direct = i == 19
        rows.append(
            {
                "question": q,
                "tool": out["tool"],
                "selection": tool == out["tool"],
                "direct": direct,
                "numeric": None
                if value is None
                else bool(out["facts"])
                and abs(out["facts"][0]["value"] - value) < 0.005,
                "cited": "[" in out["answer"] if i < 19 else None,
                "supported": phrase in out["answer"]
                and out["status"]
                == (
                    "verified"
                    if i < 19
                    else ["missing", "clarify", "unsupported", "unsupported"][i - 19]
                ),
                "answer": out["answer"],
                "ms": round(ms, 2),
            }
        )
    print(
        json.dumps(
            {
                "mode": "offline",
                "median_ms": statistics.median(r["ms"] for r in rows),
                "cases": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
