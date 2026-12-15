"""Only load trusted local estimator bytes matching the frozen registry."""

import json
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from .service import SPEC, C, R, checked, integrity, records, table


@lru_cache
def registry():
    integrity()
    reg = pd.read_csv(R / "feature_registry.csv")
    splits = json.loads((R / "split_manifest.json").read_bytes())["tracks"]
    starts = {
        t: min(r["first"] for r in v["origins"] if r["split"] == "train")
        for t, v in splits.items()
    }
    items = {}
    for name, info in {**SPEC["standalone"], **C["models"]}.items():
        track = "A"
        key = name
        task = "price"
        config = name.split("_")[0]
        validation = {}
        if name in SPEC["standalone"]:
            track, task = name.split("_")
            config = info["config"]
            r = reg[reg.track == track]
            if config == "base":
                r = r[r.group.isin(["calendar", "history"])]
            elif config != "all":
                r = r[r.group == config]
            features = list(r.feature)
            model = info["id"]
            path = f"artifacts/phase2/{model}.pkl"
            start = starts[track]
        else:
            features = info["features"]
            model = name
            path = f"artifacts/phase3/{name}.pkl"
            start = "2021-01-01" if name == "P03_36m" else "2020-01-01"
        if config.startswith("q"):
            task = "quantile"
            q = int(config[1:]) / 100
            val = table("pinball")
            validation = records(val[(val.model == "P09") & (val["quantile"] == q)])[0]
            test = records(table("quantiles").query("q==@q"))[0]
            test["scope"] = "P09 ensemble quantile after row-wise rearrangement"
        elif config in ("negative", "p95", "p99"):
            task = "event"
            key = config
            suffix = name.split("_", 1)[1]
            val = table("validation")
            validation = records(val[(val.event == key) & (val.model == suffix)])[0]
            test = records(table("events").query("event==@key"))[0]
        else:
            test = records(table("metrics").query("model==@key"))[0]
            validation = {"mae": test.pop("validation_mae")}
        items[name] = {
            "id": name,
            "estimator": model,
            "task": task,
            "track": track,
            "config": config,
            "features": features,
            "start": start,
            "end": info["train_end"],
            "path": path,
            "sha256": info.get("hash") or info.get("artifact_sha256"),
            "validation": validation,
            "test": test,
            "champion": name == "P03_36m",
            "clip": info.get("clip", False),
            "availability": C["schedule"],
            "limitations": {
                "A": "Unverified publication times and rare tails",
                "B": "ERA5 retrospective oracle",
                "C": "GFS proxy with unverified availability",
            }[track],
        }
    return items


@lru_cache(maxsize=5)
def estimator(name):
    item = registry()[name]
    return pickle.loads(checked(Path(item["path"]), item["sha256"]))


def infer(name, features):
    item = registry()[name]
    if (
        not isinstance(features, pd.DataFrame)
        or list(features) != item["features"]
        or not 0 < len(features) <= 8760
        or not all(pd.api.types.is_numeric_dtype(t) for t in features.dtypes)
        or not np.isfinite(features.to_numpy(dtype=float)).all()
    ):
        raise ValueError("Expected ordered finite numeric features")
    m = estimator(name)
    if item["task"] == "event":
        return m.predict_proba(features)[:, 1]
    y = m.predict(features)
    return np.maximum(y, 0) if item["clip"] else y


def distribution(features):
    from energy_ml.evaluation.predict_locked import calibrated

    raw = np.column_stack(
        [infer(f"q{q}_P09", features) for q in (5, 10, 25, 50, 75, 90, 95)]
    )
    return pd.DataFrame(calibrated(raw), index=features.index)
