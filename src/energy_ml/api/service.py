"""Shared read-only application boundary. Run from the repository root."""

import hashlib
import json
import os
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from energy_ml.backtesting.utility import BERLIN, decide, origins, settle

R = Path("reports/experiments")
ROOT = Path("reports/research")
V = Path("data/gold/v3")
RECEIPT = json.loads((ROOT / "final_evaluation_receipt.json").read_bytes())
SPEC = json.loads(Path("configs/locked_v3.json").read_bytes())
C = json.loads(Path("configs/final_evaluation.yaml").read_bytes())
MODE = os.environ.get("ENERGY_MODE", "replay" if V.exists() else "demo")
if MODE not in {"replay", "demo"}:
    raise ValueError("Use replay or demo. Shadow is a separate manual job.")
UNITS = {
    "power": "MW",
    "energy": "MWh",
    "price": "EUR/MWh",
    "cost": "EUR",
    "probability": "fraction",
    "penetration": "fraction",
    "delivery": "Europe/Berlin",
}
TABLES = {
    "metrics": "final_test_leaderboard",
    "regimes": "final_test_leaderboard",
    "calibration": "final_test_calibration",
    "ablations": "price_ablation_results",
    "bootstrap": "final_test_bootstrap",
    "events": "final_test_classification",
    "quantiles": "final_quantiles",
    "utility": "decision_utility_results",
    "importance": "P03_attribution",
    "propagation": "propagation",
    "windows": "price_leaderboard",
    "validation": "classification_leaderboard",
    "pinball": "probabilistic_leaderboard",
}
REPORTS = {
    p.stem: p
    for folder in [ROOT, R, Path("reports/data_audit")]
    for p in folder.glob("*.md")
    if p.stat().st_size > 100
}


class Unavailable(RuntimeError):
    pass


def checked(path, expected=None):
    if not path.is_file():
        raise Unavailable("Missing " + path.name)
    b = path.read_bytes()
    if path.suffix not in {".pkl", ".parquet", ".png"}:
        b = b.replace(b"\r\n", b"\n")
    if hashlib.sha256(b).hexdigest() != (
        expected or RECEIPT["artifacts"][path.as_posix()]
    ):
        raise Unavailable("Checksum mismatch " + path.name)
    return b


def integrity():
    cfg = Path("configs/final_evaluation.yaml").read_bytes()
    doc = (ROOT / "final_evaluation_protocol.md").read_bytes()
    if (
        hashlib.sha256((cfg + doc).replace(b"\r\n", b"\n")).hexdigest()
        != RECEIPT["protocol"]
    ):
        raise Unavailable("Protocol mismatch")
    checked(Path("configs/locked_v3.json"))
    checked(R / "final_test_manifest.json")


@lru_cache(maxsize=24)
def table(key):
    path = R / (TABLES[key] + ".csv")
    source = BytesIO(checked(path)) if path.as_posix() in RECEIPT["artifacts"] else path
    df = pd.read_csv(source)
    if key == "windows":
        df = df[df.name.isin(["P03_lgb", "P03_12m", "P03_24m", "P03_36m"])]
    if key in ("metrics", "regimes"):
        df = df[(df.dimension == "all") == (key == "metrics")]
    return df


def report(name):
    path = REPORTS[name]
    public = Path("configs/publication_reports.json")
    if MODE == "demo" and public.is_file():
        digest = json.loads(public.read_bytes()).get(path.as_posix())
        if digest:
            return checked(path, digest).decode()
    if path.as_posix() in RECEIPT["artifacts"]:
        return checked(path).decode()
    return path.read_text(encoding="utf8")


def records(df):
    return json.loads(
        df.to_json(orient="records", date_format="iso", double_precision=14)
    )


def demo():
    t = pd.date_range("2025-01-01", periods=168, tz="UTC", freq="h") - pd.Timedelta(
        hours=1
    )
    h = t.tz_convert(BERLIN).hour.to_numpy()
    i = np.arange(len(t))
    f = pd.DataFrame(index=t)
    f["delivery_local"] = t.tz_convert(BERLIN)
    f["forecast_origin"] = origins(t)
    f["horizon"] = (t - f.forecast_origin).dt.total_seconds() / 3600
    f["load"] = 52000 - 9500 * np.cos(h * np.pi / 12)
    f["solar"] = 28000 * np.maximum(0, np.sin((h - 6) * np.pi / 12))
    f["wind"] = 18000 + 14500 * np.cos(i / 13)
    f["residual"] = f.load - f.wind - f.solar
    f["penetration"] = 1 - f.residual / f.load
    f["price"] = f.residual / 360 + 12 * np.sin(i / 2)
    for k in ("load", "wind", "solar"):
        for j, n in enumerate(("A_" + k, "B_" + k, "C_" + k, k + "_da")):
            f[n] = f[k] * (1 + 0.12 * np.cos(i / (2 + j)))
    for j, k in enumerate(
        ("P03_36m", "P03_lgb", "P09_lgb", "price_day1", "price_day7")
    ):
        f[k] = f.price + 15 * np.cos(i / (j + 2))
    f["negative"] = 1 / (1 + np.exp(f.P03_36m / 10))
    for q in [5, 10, 25, 50, 75, 90, 95]:
        f["q" + str(q)] = f.P09_lgb + (q - 50) * 0.65
    for l in [50, 80, 90]:
        f[f"lo{l}"] = f.P09_lgb - l / 3
        f[f"hi{l}"] = f.P09_lgb + l / 3
    return f


@lru_cache(maxsize=2)
def frame(mode=MODE):
    integrity()
    if mode == "demo":
        return demo()
    if mode != "replay":
        raise Unavailable("No eligible shadow forecast")
    parts = []
    for key in ["predictions", "outcomes", "decisions"]:
        path = V / (key + ".parquet")
        df = pd.read_parquet(BytesIO(checked(path)))
        if not df.index.equals(
            pd.date_range("2025-01-01", periods=8760, tz=BERLIN, freq="h").tz_convert(
                "UTC"
            )
        ):
            raise Unavailable("Delivery grid mismatch")
        parts.append(
            df
            if key != "decisions"
            else df.drop(columns="forecast_origin").add_prefix("frozen_")
        )
    return pd.concat(parts, axis=1)


def window(day: date, end: date | None = None, mode=MODE):
    f = frame(mode)
    end = end or day
    if (
        not f.delivery_local.iloc[0].date()
        <= day
        <= end
        <= f.delivery_local.iloc[-1].date()
        or (end - day).days >= 31
    ):
        raise ValueError("Outside available coverage or exceeds 31 days")
    start = pd.Timestamp(day, tz=BERLIN)
    return f.loc[
        (f.index >= start)
        & (f.index < pd.Timestamp(end, tz=BERLIN) + pd.DateOffset(days=1))
    ].copy()


def metadata():
    f = frame()
    return {
        "mode": MODE,
        "synthetic": MODE == "demo",
        "start": str(f.delivery_local.iloc[0].date()),
        "end": str(f.delivery_local.iloc[-1].date()),
        "hours": len(f),
        "units": UNITS,
        "champion": "P03_36m",
        "protocol": RECEIPT["protocol"],
        "research": "Measured 2025 results, separate from synthetic examples",
        "shadow": "blocked pending verified vintages",
    }


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    day: date
    energy: float = Field(default=6, gt=0, le=25000)
    power: float = Field(default=1, gt=0, le=1000)
    risk: float = Field(default=0.25, ge=0, le=10)
    fee: float = Field(default=0, ge=0, le=1000)


def schedule(s: Scenario):
    f = window(s.day)
    cfg = dict(
        SPEC, energy_mwh=s.energy, max_mw=s.power, risk=s.risk, fees_per_mwh=[s.fee]
    )
    if s.energy > len(f) * s.power:
        raise ValueError("Energy exceeds daily capacity")
    d = decide(
        f[["forecast_origin", "price_day1", "P03_36m", "lo80", "hi80", "negative"]],
        cfg,
        C["event_rules"][0]["threshold"],
    )
    out, _, summary, _ = settle(d, f.price, cfg)
    return out[list(summary.policy) + ["actual_price", "forecast_origin"]].assign(
        forecast=f.P03_36m
    ), summary


def timeline(df):
    return records(
        df.assign(berlin=[t.isoformat() for t in df.index.tz_convert(BERLIN)])
        .rename_axis("delivery_time_utc")
        .reset_index()
    )
