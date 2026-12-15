"""Paired uncertainty, regime slices and controlled upstream perturbations."""

import pickle

import numpy as np
import pandas as pd

from energy_ml.datasets.price import KEYS, OR, PRED, SEED, A, R, data, enrich


def bootstrap(diff, block=168, n=1500):
    rng = np.random.default_rng(SEED)
    d = np.asarray(diff)
    # Circular moving blocks. Prefix sums avoid storing bootstrap panels.
    cs = np.r_[0, np.cumsum(np.r_[d, d[:block]])]
    starts = rng.integers(len(d), size=(n, int(np.ceil(len(d) / block))))
    lengths = np.minimum(block, len(d) - np.arange(starts.shape[1]) * block)
    means = (cs[starts + lengths] - cs[starts]).sum(axis=1) / len(d)
    return np.quantile(means, [0.025, 0.975])


def regimes(t, v):
    z = {
        "season": v.season,
        "hour": v.hour,
        "horizon": v.horizon,
        "negative": v.target < 0,
        "extreme": v.target > t.target.quantile(0.95),
    }
    for key in [
        "actual_penetration",
        "actual_residual",
        "price_std24",
        "pred_residual_ramp",
    ]:
        a, b = t[key], v[key]
        if "ramp" in key:
            a, b = a.abs(), b.abs()
        z[key] = pd.cut(
            b,
            [-np.inf, *a.quantile([0.25, 0.75]), np.inf],
            labels=["low", "middle", "high"],
        )
    return pd.DataFrame(z)


def noise(t, v, rng):
    # Resample whole multivariate error days, preserving hourly profiles and DST lengths.
    err = t[PRED].to_numpy() - t[["actual_" + k for k in KEYS]].to_numpy()
    pool = {}
    for ids in t.groupby(OR).indices.values():
        pool.setdefault(len(ids), []).append(ids)
    result = np.zeros((len(v), 3))
    for ids in v.groupby(OR).indices.values():
        choices = pool[len(ids)]
        result[ids] = err[choices[rng.integers(len(choices))]]
    return result


def analyse():
    t, v, c = data()
    p = pd.read_parquet(A / "points.parquet")
    assert p.index.equals(v.index) and p.notna().all().all()
    errors = p.sub(v.target, axis=0).abs()
    ci = []
    for alg in ("ridge", "enet", "lgb", "xgb"):
        for first, last in [
            ("P03", "P04"),
            ("P03", "P09"),
            ("P04", "P07"),
            ("P04", "P08"),
            ("P04", "P09"),
        ]:
            diff = errors[first + "_" + alg] - errors[last + "_" + alg]
            for block in [168, 336]:
                lo, hi = bootstrap(diff, block)
                ci.append(
                    dict(
                        algorithm=alg,
                        base=first,
                        added=last,
                        block=block,
                        gain=diff.mean(),
                        lower=lo,
                        upper=hi,
                    )
                )
    pd.DataFrame(ci).to_csv(R / "price_bootstrap.csv", index=False)
    slices = []
    for key, z in regimes(t, v).items():
        means = errors.groupby(z, observed=True).mean()
        means["count"] = z.value_counts()
        means["dimension"] = key
        slices.append(means.rename_axis("group").reset_index())
    pd.concat(slices).to_csv(R / "price_regimes.csv", index=False)
    rows = []
    for pre, code in [("pred_", "P08"), ("operator_", "P11"), ("actual_", "P10")]:
        for k in KEYS + ["residual", "penetration"]:
            e = (v[pre + k] - v["actual_" + k]).abs()
            pe = errors[code + "_lgb"]
            rows.append(
                dict(
                    source=pre,
                    key=k,
                    input_mae=e.mean(),
                    price_mae=pe.mean(),
                    abs_corr=e.corr(pe) if e.std() > 0 else np.nan,
                    bottom_quartile=pe[e <= e.quantile(0.25)].mean(),
                    top_quartile=pe[e >= e.quantile(0.75)].mean(),
                )
            )
    pd.DataFrame(rows).to_csv(R / "propagation.csv", index=False)
    model = pickle.loads((A / "P09_lgb.pkl").read_bytes())
    rng = np.random.default_rng(SEED)
    sims = []
    for rep in range(10):
        perturb = noise(t, v, rng)
        for scale in [0.25, 0.5, 1]:
            x = v.copy()
            vals = np.maximum(0, x[PRED].to_numpy() + scale * perturb)
            vals[:, 0] = np.maximum(t.pred_load.min(), vals[:, 0])
            x[PRED] = vals
            enrich(x, "pred_")
            y = model.predict(x[c["P09"]])
            sims.append(
                dict(
                    rep=rep,
                    scale=scale,
                    mae=np.abs(y - v.target).mean(),
                    delta=np.abs(y - v.target).mean() - errors.P09_lgb.mean(),
                )
            )
    pd.DataFrame(sims).to_csv(R / "price_sensitivity.csv", index=False)


if __name__ == "__main__":
    analyse()
