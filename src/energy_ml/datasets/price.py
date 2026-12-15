"""Price research on aligned development deliveries. Never evaluate the sealed partition."""

import json
import pickle
import time

import numpy as np
import pandas as pd
import psutil

from energy_ml.datasets.hourly import A as OLD
from energy_ml.datasets.hourly import G, R
from energy_ml.features.origins import eligible, origins, persistence
from energy_ml.models.fundamentals import check, columns, development
from energy_ml.validation.silver import digest

D = G.parent / "v2"
A = OLD.parent / "phase3"
F = R / "price_figures"
for p in (D, A, F):
    p.mkdir(parents=True, exist_ok=True)
SEED = 1729
KEYS = ["load", "wind", "solar"]
PRED = ["pred_" + k for k in KEYS]
OR = "forecast_origin"
LOCAL = "delivery_local"
FILE = D / "price_A.parquet"
MAN = R / "price_split_manifest.json"


def audit(o, d):
    assert (
        o.index.is_unique
        and o.index.equals(d.index)
        and o.index.is_monotonic_increasing
    )
    assert o.notna().all().all() and o.fold.eq(d[LOCAL].dt.year).all()
    assert o.fold.max() == 2024 and set(o.fold) == set(range(2020, 2025))
    assert o.model.eq("lgb_base_fixed").all() and o.track.eq("A").all()
    assert (
        (origins(o.index) == o[OR]).all()
        and o[OR].equals(d[OR])
        and o[LOCAL].equals(d[LOCAL])
    )
    assert eligible(o.train_end, o[OR]).all()
    for _, part in o.groupby("fold"):
        assert part.train_end.nunique() == 1 and eligible(
            part.train_end.max(), part[OR].min()
        )
    assert (o.pred_load > 0).all() and (o[PRED] >= 0).all().all()
    assert np.isfinite(o.select_dtypes("number")).all().all()
    np.testing.assert_allclose(
        o.pred_load - o.pred_wind - o.pred_solar, o.pred_residual, atol=0.01
    )
    np.testing.assert_allclose(
        (o.pred_wind + o.pred_solar) / o.pred_load, o.pred_penetration
    )


def enrich(d, prefix):
    load, wind, pv = [d[prefix + k].astype(float) for k in KEYS]
    if (load <= 0).any() or (wind < 0).any() or (pv < 0).any():
        raise ValueError("implausible fundamental")
    d[prefix + "residual"] = load - wind - pv
    d[prefix + "penetration"] = (wind + pv) / load
    if prefix == "pred_":
        for col in PRED + ["pred_residual", "pred_penetration"]:
            group = d.groupby(OR)[col]
            d[col + "_ramp"] = group.diff().fillna(0)
            for fn in ("min", "mean", "max"):
                d[col + "_" + fn] = group.transform(fn)
    return d


def build():
    full = development("A", "price")
    o = pd.read_parquet(G / "oof.parquet")
    d = full[full[LOCAL].dt.year >= 2020].copy()
    audit(o, d)
    d = d.join(o[PRED])
    for k in KEYS:
        src = development("A", k)
        assert full.index.equals(src.index)
        d["actual_" + k] = src.target
        d["operator_" + k] = src.operator
    for n in (1, 7):
        d[f"price_day{n}"] = persistence(full.target, d.index, d[OR], n)
    missing = d.isna().any(axis=1).groupby(d[OR]).transform("any")
    excluded = d.loc[missing, LOCAL].dt.date.astype(str).unique().tolist()
    d = d[~missing].copy()
    for pre in ("pred_", "actual_", "operator_"):
        enrich(d, pre)
    cal = columns("A", "calendar")
    hist = columns("A", "history")
    prices = [k for k in hist if k.startswith("price_")] + ["price_day1", "price_day7"]
    base = cal + hist + ["price_day1", "price_day7"]
    groups = [
        cal,
        prices,
        cal + prices,
        base,
        base + PRED[:1],
        base + PRED[1:],
        base + PRED,
        base + PRED + ["pred_residual", "pred_penetration"],
        base + [k for k in d if k.startswith("pred_")],
        base + [k for k in d if k.startswith("actual_")],
        base + [k for k in d if k.startswith("operator_")],
    ]
    configs = {f"P{i:02d}": g for i, g in enumerate(groups, 1)}
    diag = [k for k in d if k.startswith(("operator_", "actual_"))]
    d[diag].to_parquet(D / "retrospective_only.parquet")
    d.drop(columns=diag).to_parquet(FILE)
    tr, v = partition(d)
    check(tr, v)
    m = dict(
        version="v2",
        sha256=digest(FILE),
        diagnostic_hash=digest(D / "retrospective_only.parquet"),
        oof_hash=digest(G / "oof.parquet"),
        oof_rows=len(o),
        rows=len(d),
        columns=len(d.columns) - len(diag),
        excluded_days=excluded,
        locked="2025 excluded",
        features=configs,
        counts=d.split.value_counts().to_dict(),
        folds=o.groupby("fold").size().to_dict(),
        bounds={
            s: [
                str(g.index.min()),
                str(g.index.max()),
                str(g[OR].min()),
                str(g[OR].max()),
            ]
            for s, g in d.groupby("split")
        },
    )
    MAN.write_text(json.dumps(m, indent=2))
    print(m["counts"], m["columns"], excluded, flush=True)


def partition(d):
    if d[LOCAL].dt.year.max() > 2024 or set(d.split) != {"train", "validation"}:
        raise ValueError("locked or invalid rows")
    return d[d.split == "train"], d[d.split == "validation"]


def data():
    m = json.loads(MAN.read_text())
    assert (
        digest(FILE) == m["sha256"]
        and digest(D / "retrospective_only.parquet") == m["diagnostic_hash"]
    )
    d = pd.read_parquet(FILE).join(pd.read_parquet(D / "retrospective_only.parquet"))
    tr, v = partition(d)
    check(tr, v)
    return tr, v, m["features"]


def inner(tr, year=2023):
    v = tr[tr[LOCAL].dt.year == year]
    t = tr[
        (tr[LOCAL].dt.year < year)
        & (
            tr[LOCAL].dt.normalize()
            < v[LOCAL].min().normalize() - pd.DateOffset(days=1)
        )
    ]
    check(t, v)
    return t, v


def fit(name, model, x, y, z, proba=False, **kw):
    start = time.perf_counter()
    model.fit(x, y, **kw)
    elapsed = time.perf_counter() - start

    def predict(m):
        return m.predict_proba(z)[:, 1] if proba else m.predict(z)

    start = time.perf_counter()
    p = predict(model)
    infer = time.perf_counter() - start
    path = A / (name + ".pkl")
    path.write_bytes(pickle.dumps(model))
    np.testing.assert_allclose(
        p, predict(pickle.loads(path.read_bytes())), rtol=1e-6, atol=1e-6
    )
    info = dict(
        name=name,
        fit_s=elapsed,
        infer_s=infer,
        peak_mb=psutil.Process().memory_info().peak_wset / 1e6,
        bytes=path.stat().st_size,
        parameters=str(model.get_params()),
        features=list(x),
        train_n=len(x),
        train_end=str(x.index.max()),
        predict_start=str(z.index.min()),
    )
    (A / (name + ".json")).write_text(json.dumps(info))
    print(name, round(elapsed, 2), flush=True)
    return p


if __name__ == "__main__":
    build()
