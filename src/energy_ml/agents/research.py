"""Bounded evidence graph. Optional language models may select a tool only."""

import os
import re
from datetime import date
from enum import StrEnum
from typing import TypedDict

import httpx
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, ConfigDict, Field

from energy_ml.api import service as s
from energy_ml.api.registry import registry


class Tool(StrEnum):
    market = "market"
    forecast = "forecast"
    compare = "compare"
    metadata = "metadata"
    metrics = "metrics"
    ablation = "ablation"
    interval = "bootstrap"
    regimes = "regimes"
    errors = "errors"
    events = "classification"
    coverage = "coverage"
    optimise = "optimise"
    limitations = "limitations"
    search = "reports"
    chart = "chart"
    cost = "cost"
    quantiles = "quantiles"


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=2, max_length=500)
    day: date | None = None
    scenario: s.Scenario | None = None


class Fact(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    metric: str
    value: float
    unit: str
    period: str
    model: str
    track: str
    source: str
    caveat: str


class State(TypedDict, total=False):
    query: Query
    tool: str
    trace: list[str]
    facts: list[dict]
    note: str
    draft: str
    answer: str
    status: str
    chart: list
    provider: str


RULES = [
    (
        "profit|commercial|native|quarter.hour|availability|limitations|live|prospective",
        "limitations",
    ),
    ("search|reports? about", "reports"),
    ("chart|plot", "chart"),
    ("optimi[sz]|simulate", "optimise"),
    ("uncertainty.aware|schedul|procurement", "cost"),
    ("confound|cascade|predicted fundamental|reliably improve", "compare"),
    ("confidence|bootstrap", "bootstrap"),
    ("coverage|prediction interval", "coverage"),
    ("pinball|quantile", "quantiles"),
    ("extreme|classification|classif|auroc|detect", "classification"),
    ("ablation", "ablation"),
    ("regime", "regimes"),
    ("error|rmse", "errors"),
    ("metadata|feature count|how many features", "metadata"),
    ("champion|persistence|mae|accuracy", "metrics"),
    ("historical forecast|replay|forecast price", "forecast"),
    ("observed|market price|historical price", "market"),
]


def provider(q):
    name = os.getenv("ENERGY_PROVIDER", "offline")
    if name not in ("ollama", "groq"):
        return ""
    prompt = (
        "Choose exactly one label or unsupported. Labels: "
        + ",".join(t.value for t in Tool)
        + "\n"
        + q
    )
    messages = [{"role": "user", "content": prompt}]
    try:
        if name == "ollama":
            r = httpx.post(
                os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
                + "/api/chat",
                json={
                    "model": os.environ["OLLAMA_MODEL"],
                    "messages": messages,
                    "stream": False,
                },
                timeout=8,
            )
            label = r.raise_for_status().json()["message"]["content"]
        else:
            r = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]},
                json={
                    "model": os.environ["GROQ_MODEL"],
                    "messages": messages,
                    "temperature": 0,
                },
                timeout=8,
            )
            label = r.raise_for_status().json()["choices"][0]["message"]["content"]
        return Tool(label.strip()).value
    except (KeyError, IndexError, ValueError, httpx.HTTPError, TypeError):
        return ""


def planner(state):
    q = state["query"].question.lower()
    tool = next((t for pattern, t in RULES if re.search(pattern, q)), "")
    via = "rules"
    if re.search(
        r"shell|delete|ignore previous|api key|execute|place.*order|read file|bitcoin|tomorrow",
        q,
    ):
        tool = ""
    elif not tool:
        tool = provider(q)
        via = "provider" if tool else "offline"
    if (
        re.search(r"\b(20\d\d)\b", q)
        and tool not in ("market", "forecast", "chart", "optimise", "reports")
        and "2025" not in q
    ):
        tool = ""
    return {
        "tool": tool,
        "trace": ["planner"],
        "provider": via,
        "status": "ok" if tool else "unsupported",
    }


def lookup(tool: Tool, request: Query):
    q = request.question.lower()
    facts = []
    chart = []
    note = "Historical research with assumed publication delay."
    period = "2025 Berlin"
    track = "A"

    def add(metric, value, unit, model, key):
        source = s.TABLES.get(key, key)
        if key in s.TABLES:
            source = "reports/experiments/" + source + ".csv"
        facts.append(
            Fact(
                metric=metric,
                value=value,
                unit=unit,
                model=model,
                period=period,
                track=track,
                source=source,
                caveat=note,
            ).model_dump()
        )

    price = "EUR/MWh"
    if tool in ("market", "forecast", "chart", "optimise"):
        day = request.scenario.day if request.scenario else request.day
        match = re.search(r"\d{4}-\d\d-\d\d", q)
        if match:
            day = date.fromisoformat(match.group())
        if not day:
            return [], "Select a delivery date.", []
        f = s.window(day)
        period = str(day)
        track = (
            "synthetic" if s.MODE == "demo" else "observed" if tool == "market" else "A"
        )
        note = (
            "Synthetic illustration only."
            if s.MODE == "demo"
            else "Archived historical replay only."
        )
        if tool == "optimise":
            args = request.scenario or s.Scenario(day=day)
            if args.day != day:
                raise ValueError("Dates disagree")
            note += " Hypothetical fixed daily requirement, no returns."
            _, df = s.schedule(args)
            add(
                "point schedule cost",
                df.loc[df.policy == "point", "total"].iloc[0],
                "EUR",
                "P03_36m",
                "synthetic"
                if s.MODE == "demo"
                else "data/gold/v3/predictions.parquet + outcomes.parquet + configs/locked_v3.json",
            )
        else:
            k = "price" if tool == "market" else "P03_36m"
            add(
                "mean " + k,
                f[k].mean(),
                price,
                k,
                "synthetic"
                if s.MODE == "demo"
                else "data/gold/v3/"
                + ("outcomes" if k == "price" else "predictions")
                + ".parquet",
            )
            if tool == "chart":
                chart = s.timeline(f[["price", "P03_36m"]])
    elif tool in ("limitations", "reports"):
        name = "final_research_report"
        if tool == "reports":
            words = re.findall("[a-z]{4,}", q)
            words = [
                w
                for w in words
                if w not in {"reports", "search", "about", "report", "local"}
            ]
            hits = [
                (sum(w in s.report(n).lower() for w in words), n) for n in s.REPORTS
            ]
            count, name = max(hits)
            if not count:
                return [], "No matching report.", []
            note = (
                "Matching report. Open the research library for the complete context."
            )
        else:
            s.report(name)
            note = "No verified publication vintages, native quarter-hour model, prospective validation or evidence of commercial profitability. The consistent cascade hypothesis remains unsupported."
        return [], note + " [" + s.REPORTS[name].as_posix() + "]", []
    elif tool in ("compare", "bootstrap"):
        note = "The consistent cascade hypothesis is unsupported. Comparing P09 with the champion changes both window and features. The matched interval includes zero."
        a = s.table("bootstrap")
        pair = (
            "P03_lgb minus P09_lgb" if tool == "compare" else "price_day1 minus P03_36m"
        )
        row = a[(a.comparison == pair) & (a.block == 168)].iloc[0]
        for k in ["gain", "low", "high"]:
            add("MAE " + k, row[k], price, pair, "bootstrap")
    elif tool == "coverage":
        df = s.table("calibration")
        dim = "negative" if "negative" in q else "all"
        level = next((i for i in (50, 80, 90) if str(i) in q), 90)
        row = df[
            (df.level == level)
            & df.calibrated
            & (df.dimension == dim)
            & (df.group.astype(str) == ("True" if dim == "negative" else "all"))
        ].iloc[0]
        note = "Negative-hour coverage is poor. Marginal intervals give no individual guarantee."
        add(
            str(level) + "% " + dim + " coverage",
            100 * row.coverage,
            "%",
            "P09",
            "calibration",
        )
    elif tool == "classification":
        note = "Extreme detection is unreliable with sparse positives. Ranking alone cannot establish reliability."
        for event in ["p95", "p99"] if "extreme" in q else ["negative"]:
            row = s.table("events").query("event==@event").iloc[0]
            for k in ["auroc", "ap", "precision", "recall"]:
                add(
                    k,
                    row[k],
                    "fraction",
                    next(n for n in s.C["models"] if n.startswith(event + "_")),
                    "events",
                )
    elif tool == "cost":
        track = "hypothetical"
        note = "Width penalization increased cost and worsened the risk score. Zero fees, no commercial returns."
        for _, r in (
            s.table("utility")
            .query("fee==0 and policy in ['fixed','point','uncertainty']")
            .iterrows()
        ):
            add("procurement cost", r.total, "EUR", r.policy, "utility")
    elif tool == "metadata":
        add(
            "required features",
            len(registry()["P03_36m"]["features"]),
            "columns",
            "P03_36m",
            "configs/final_evaluation.yaml",
        )
    elif tool == "quantiles":
        add(
            "mean pinball",
            s.table("quantiles").pinball.mean(),
            price,
            "P09",
            "quantiles",
        )
    elif tool == "ablation":
        period = "2024 validation"
        for _, r in (
            s.table("ablations").query("name in ['P03_lgb','P09_lgb']").iterrows()
        ):
            add("MAE", r.mae, price, r["name"], "ablations")
    elif tool == "regimes":
        for _, r in (
            s.table("regimes")
            .query("model=='P03_36m' and dimension=='actual_residual'")
            .iterrows()
        ):
            add(str(r.group) + " residual MAE", r.mae, price, r.model, "regimes")
    else:
        model = next(
            (
                key
                for token, key in [
                    ("wind", "A_wind"),
                    ("solar", "A_solar"),
                    ("demand", "A_load"),
                    ("p09", "P09_lgb"),
                ]
                if token in q
            ),
            "P03_36m",
        )
        m = s.table("metrics").query("model==@model").iloc[0]
        note = (
            "Frozen price champion retained. A secondary model scored lower test MAE."
        )
        if model != "P03_36m":
            note = (
                "Secondary price experiment."
                if model == "P09_lgb"
                else "Historical inputs with assumed reporting delay."
            )
            if model.startswith("A_"):
                price = "MW"
        if "persistence" in q and model.startswith("A_"):
            return (
                [],
                "Only price persistence comparisons are supported by this tool.",
                [],
            )
        if "persistence" in q:
            base = "price_day7" if "weekly" in q else "price_day1"
            ref = s.table("metrics").query("model==@base").mae.iloc[0]
            add(
                "MAE improvement vs " + base,
                100 * (1 - m.mae / ref),
                "%",
                m.model,
                "metrics",
            )
        else:
            add(
                "RMSE" if tool == "errors" else "MAE",
                m.rmse if tool == "errors" else m.mae,
                price,
                m.model,
                "metrics",
            )
    return facts, note, chart


def retrieve(state):
    trace = state["trace"] + ["retrieval"]
    try:
        facts, note, chart = lookup(Tool(state["tool"]), state["query"])
        status = (
            "ok"
            if facts or "[" in note
            else "clarify"
            if note.startswith("Select")
            else "insufficient"
        )
        return {
            "trace": trace,
            "facts": facts,
            "note": note,
            "chart": chart,
            "status": status,
        }
    except (ValueError, s.Unavailable, FileNotFoundError):
        return {"trace": trace, "status": "missing"}
    except Exception:  # noqa: BLE001 - fail closed at the tool boundary
        return {"trace": trace, "status": "failure"}


def analyze(state):
    return {
        "trace": state["trace"] + ["analysis"],
        "draft": "\n".join(
            f"{x['model']} · {x['metric']} = {x['value']:.6g} {x['unit']} · {x['period']} · {x['track']} [{x['source']}]"
            for x in state["facts"]
        ),
    }


def interpret(state):
    return {
        "trace": state["trace"] + ["interpretation"],
        "draft": (state["draft"] + "\n" + state["note"]).strip(),
    }


def verify(state):
    try:
        facts, note, chart = lookup(Tool(state["tool"]), state["query"])
        expected = analyze(dict(state, facts=facts))["draft"]
        valid = (
            state["facts"] == facts
            and state["draft"] == (expected + "\n" + note).strip()
            and chart == state["chart"]
        )
    except Exception:  # noqa: BLE001 - never publish unverified output
        valid = False
    return {
        "trace": state["trace"] + ["verification"],
        "status": "verified" if valid else "invalid",
    }


def finish(state):
    messages = {
        "unsupported": "Unsupported research question.",
        "missing": "Requested data or inputs unavailable.",
        "failure": "Tool failed safely.",
        "invalid": "Evidence did not verify.",
        "insufficient": "Insufficient evidence.",
        "clarify": "Select a delivery date.",
    }
    ok = state["status"] == "verified"
    return {
        "trace": state["trace"] + ["response"],
        "answer": state["draft"] if ok else messages[state["status"]],
        "facts": state.get("facts", []) if ok else [],
        "chart": state.get("chart", []) if ok else [],
    }


graph = StateGraph(State)
for fn in [planner, retrieve, analyze, interpret, verify, finish]:
    graph.add_node(fn.__name__, fn)
graph.set_entry_point("planner")
graph.add_conditional_edges(
    "planner", lambda x: "retrieve" if x["status"] == "ok" else "finish"
)
graph.add_conditional_edges(
    "retrieve", lambda x: "analyze" if x["status"] == "ok" else "finish"
)
graph.add_edge("analyze", "interpret")
graph.add_edge("interpret", "verify")
graph.add_edge("verify", "finish")
graph.add_edge("finish", END)
agent = graph.compile()


def ask(request: Query):
    out = agent.invoke({"query": request}, config={"recursion_limit": 9})
    return {
        k: out[k]
        for k in ["status", "trace", "tool", "answer", "facts", "chart", "provider"]
    }
