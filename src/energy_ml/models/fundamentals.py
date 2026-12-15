"""Fixed direct pooled horizon experiments. Run with bounded BLAS threads."""

import json
import pickle
import time

import numpy as np
import pandas as pd
import psutil
from lightgbm import LGBMRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from energy_ml.datasets.gold import TARGETS, G, R, digest, eligible, purged
from energy_ml.datasets.hourly import A
from energy_ml.evaluation.scores import metrics, segments

SEED = 1729
REG = pd.read_csv(R / "feature_registry.csv")
MANIFEST = json.loads((R / "split_manifest.json").read_text())["tracks"]
clock = time.perf_counter


def development(track, k):
    path = G / f"{track}_{k}.parquet"
    assert digest(path) == MANIFEST[track]["files"][k]["sha256"]
    d = pd.read_parquet(path, filters=[("split", "!=", "locked")])
    if d.delivery_local.dt.year.max() > 2024 or not d.index.is_unique:
        raise ValueError("development isolation")
    return d


def columns(track, config):
    r = REG[REG.track == track]
    if config == "base":
        r = r[r.group.isin(["calendar", "history"])]
    elif config != "all":
        r = r[r.group == config]
    return list(r.feature)


def model(name):
    options = {
        "n_estimators": 100,
        "learning_rate": 0.08,
        "n_jobs": 2,
        "random_state": SEED,
    }
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=30))
    if name == "xgb":
        return XGBRegressor(**options, max_depth=5, tree_method="hist", max_bin=64)
    if name == "lgb_small":
        return LGBMRegressor(
            **options, num_leaves=12, verbosity=-1, force_col_wise=True, max_bin=63
        )
    return LGBMRegressor(
        **options, num_leaves=31, verbosity=-1, force_col_wise=True, max_bin=63
    )


def baseline(name, k, train, val):
    if name in ("last", "day1", "day7"):
        return val[k + "_" + name].to_numpy()
    if name == "operator":
        return val.operator.to_numpy()
    keys = ["weekday", "hour"]
    if name == "seasonal_mean":
        return (
            train.groupby(keys)
            .target.mean()
            .reindex(pd.MultiIndex.from_frame(val[keys]))
            .to_numpy()
        )
    # Weekly drift correction estimated only on earlier training labels.
    residual = train.target - train[k + "_day7"]
    offset = residual.groupby(train.hour).median()
    return (val[k + "_day7"] + val.hour.map(offset)).to_numpy()


def check(train, val):
    if (
        not eligible(train.index, val.forecast_origin.min()).all()
        or train.index.intersection(val.index).size
    ):
        raise ValueError("future training label")


def experiment(track, k):
    d = development(track, k)
    train, val = d[d.split == "train"], d[d.split == "validation"]
    check(train, val)
    assert val.operator.notna().all()
    y = val.target.to_numpy()
    ref = baseline("day7", k, train, val)
    cases = [
        (b, "benchmark")
        for b in ("last", "day1", "day7", "seasonal_mean", "drift", "operator")
    ]
    configs = {
        "A": ["calendar", "history", "base"],
        "B": ["all"],
        "C": ["base", "all"],
    }[track]
    cases += [(n, c) for c in configs for n in ("ridge", "lgb", "xgb", "lgb_small")]
    pred = val[
        ["forecast_origin", "delivery_local", "target", "horizon", "hour"]
    ].copy()
    for key, v in segments(train, val).items():
        pred[key] = v
    scores, importance = [], []
    for name, c in cases:
        ident = f"{track}_{k}_{name}_{c}"
        size = fit = 0
        params = {}
        if c == "benchmark":
            start = clock()
            p = baseline(name, k, train, val)
            infer = clock() - start
        else:
            cols = columns(track, c)
            x, z = train[cols], val[cols]
            m = model(name)
            start = clock()
            m.fit(x, train.target)
            fit = clock() - start
            start = clock()
            p = m.predict(z).astype(float)
            infer = clock() - start
            artifact = A / (ident + ".pkl")
            artifact.write_bytes(pickle.dumps(m))
            size = artifact.stat().st_size
            params = m.get_params()
            if name == "lgb" and c in ("all", "base"):
                # LightGBM native TreeSHAP including intercept in the final column.
                contrib = m.booster_.predict(
                    z.sample(min(128, len(z)), random_state=SEED),
                    pred_contrib=True,
                    num_threads=2,
                )
                for col, v in zip(cols, np.abs(contrib[:, :-1]).mean(axis=0)):
                    importance.append({"id": ident, "feature": col, "mean_abs_shap": v})
        assert np.isfinite(p).all(), ident
        record = {
            "id": ident,
            "track": track,
            "target": k,
            "model": name,
            "config": c,
            "train_n": len(train),
            "fit_s": fit,
            "infer_s": infer,
            "bytes": size,
            "peak_mb": psutil.Process().memory_info().peak_wset / 1e6,
            "dataset_hash": MANIFEST[track]["files"][k]["sha256"],
        }
        (A / (ident + ".json")).write_text(
            json.dumps(dict(record, params=params, seed=SEED), default=str)
        )
        for clip in [False, True] if k != "load" and c != "benchmark" else [False]:
            out = np.maximum(0, p) if clip else p
            pred[ident + ("_clip" if clip else "")] = out
            scores.append(dict(record, clip=clip, **metrics(y, out, ref)))
        print(ident, round(fit, 2), round(scores[-1]["mae"], 2), flush=True)
    pred.to_parquet(A / f"pred_{track}_{k}.parquet")
    pd.DataFrame(scores).to_csv(A / f"scores_{track}_{k}.csv", index=False)
    pd.DataFrame(importance).to_csv(A / f"shap_{track}_{k}.csv", index=False)


def oof():
    blocks = []
    for year in range(2020, 2025):
        frame = None
        for k in TARGETS:
            d = development("A", k)
            hold = d[d.delivery_local.dt.year == year]
            tr = purged(d[d.delivery_local.dt.year < year], hold.forecast_origin.min())
            check(tr, hold)
            cols = columns("A", "base")
            m = model("lgb").fit(tr[cols], tr.target)
            if frame is None:
                frame = hold[["forecast_origin", "delivery_local"]].assign(
                    fold=year,
                    track="A",
                    model="lgb_base_fixed",
                    train_end=tr.index.max(),
                    train_n=len(tr),
                )
            assert hold.index.equals(frame.index)
            frame["pred_" + k] = m.predict(hold[cols]).clip(min=0)
        renew = frame.pred_wind + frame.pred_solar
        frame["pred_residual"] = frame.pred_load - renew
        frame["pred_penetration"] = renew / frame.pred_load
        blocks.append(frame)
        print("OOF", year, len(frame), flush=True)
    pd.concat(blocks).to_parquet(G / "oof.parquet")


if __name__ == "__main__":
    for track in "ABC":
        for target in TARGETS:
            experiment(track, target)
    oof()
