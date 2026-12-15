"""Matched point search and dedicated stacking holdout."""

import json

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from scipy.optimize import nnls
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from energy_ml.datasets.price import LOCAL, SEED, A, R, data, fit, inner
from energy_ml.evaluation.scores import metrics


def tree(j=0, objective="regression", **extra):
    return LGBMRegressor(
        n_jobs=2,
        random_state=SEED,
        verbosity=-1,
        force_col_wise=True,
        max_bin=63,
        n_estimators=[85, 130][j],
        learning_rate=[0.08, 0.055][j],
        num_leaves=[15, 31][j],
        min_child_samples=[80, 35][j],
        reg_lambda=[2, 1][j],
        subsample=0.9,
        subsample_freq=1,
        objective=objective,
        **extra,
    )


def estimator(name, j=0):
    if name == "lgb":
        return tree(j)
    if name == "xgb":
        return XGBRegressor(
            n_estimators=[85, 130][j],
            max_depth=[4, 6][j],
            reg_lambda=2,
            learning_rate=0.075,
            tree_method="hist",
            max_bin=64,
            subsample=0.9,
            n_jobs=2,
            random_state=SEED,
        )
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=[20, 500][j]))
    return make_pipeline(
        StandardScaler(),
        ElasticNet(alpha=[0.15, 0.5][j], l1_ratio=0.25, max_iter=1500, tol=0.002),
    )


def weights(x, y):
    inv = 1 / np.maximum(np.abs(x - y[:, None]).mean(axis=0), 1e-9)
    return {
        "equal": np.ones(x.shape[1]) / x.shape[1],
        "inverse": inv / inv.sum(),
        "nnls": nnls(x, y)[0],
    }


def point():
    tr, v, c = data()
    algs = ["ridge", "enet", "lgb", "xgb"]
    trials = []
    for year in (2022, 2023):
        t, b = inner(tr, year)
        for alg in algs:
            for j in range(2):
                cols = c["P03"]
                p = fit(
                    f"search_{year}_{alg}_{j}",
                    estimator(alg, j),
                    t[cols],
                    t.target,
                    b[cols],
                )
                trials.append(
                    dict(
                        year=year, model=alg, variant=j, mae=np.abs(b.target - p).mean()
                    )
                )
    trials = pd.DataFrame(trials)
    trials.to_csv(R / "price_search.csv", index=False)
    chosen = (
        trials.groupby(["model", "variant"])
        .mae.mean()
        .unstack()
        .idxmin(axis=1)
        .to_dict()
    )
    t, b = inner(tr)
    persistence = ["price_last", "price_day1", "price_day7"]
    ref = min(persistence, key=lambda k: (b[k] - b.target).abs().mean())
    p = v[persistence + ["price_median168"]].copy()
    p["seasonal"] = (
        tr.groupby(["weekday", "hour"])
        .target.mean()
        .reindex(pd.MultiIndex.from_frame(v[["weekday", "hour"]]))
        .to_numpy()
    )
    p["drift"] = v.price_day7 + v.hour.map(
        (tr.target - tr.price_day7).groupby(tr.hour).median()
    )
    for code, cols in c.items():
        for alg in algs:
            name = code + "_" + alg
            m = estimator(alg, chosen[alg])
            p[name] = fit(name, m, tr[cols], tr.target, v[cols])
            if alg == "lgb" and code in ("P03", "P09"):
                s = m.booster_.predict(
                    v[cols].sample(192, random_state=SEED),
                    pred_contrib=True,
                    num_threads=2,
                )
                pd.Series(
                    np.abs(s[:, :-1]).mean(axis=0), index=cols, name="mean_abs_SHAP"
                ).sort_values(ascending=False).to_csv(R / (code + "_attribution.csv"))
    for code in ["P03", "P09"]:
        cols = c[code]
        for policy in ["12m", "24m", "36m", "weighted", "omit2022", "l1", "fair"]:
            t = tr
            kw = {}
            if policy.endswith("m"):
                t = tr[
                    tr[LOCAL] >= v[LOCAL].min() - pd.DateOffset(months=int(policy[:-1]))
                ]
            if policy == "weighted":
                kw["sample_weight"] = np.exp2(
                    -(tr.index.max() - tr.index).total_seconds().to_numpy()
                    / (365 * 86400)
                )
            if policy == "omit2022":
                t = tr[tr[LOCAL].dt.year != 2022]
            name = code + "_" + policy
            m = tree(
                chosen["lgb"], policy if policy in ("l1", "fair") else "regression"
            )
            p[name] = fit(name, m, t[cols], t.target, v[cols], **kw)
    # Dedicated 2023 blending data, fixed candidates independent of search outcomes.
    t, b = inner(tr)
    blend = {}
    for k in ["P03", "P09"]:
        for alg in ("lgb", "xgb", "ridge"):
            cols = c[k]
            blend[k + "_" + alg] = fit(
                "blend_" + k + "_" + alg,
                estimator(alg),
                t[cols],
                t.target,
                pd.concat([b, v])[cols],
            )
    mat = pd.DataFrame(blend)
    w = weights(mat.iloc[: len(b)].to_numpy(), b.target.to_numpy())
    for key, a in w.items():
        p["ensemble_" + key] = mat.iloc[len(b) :].to_numpy() @ a
    (A / "point_settings.json").write_text(
        json.dumps(
            dict(
                reference=ref,
                variants=chosen,
                members=list(blend),
                weights={k: a.tolist() for k, a in w.items()},
            ),
            indent=2,
        )
    )
    p.to_parquet(A / "points.parquet")
    out = []
    for name in p:
        err = (p[name] - v.target).abs()
        tag = (
            "oracle"
            if name.startswith("P10")
            else "operator"
            if name.startswith("P11")
            else "A"
        )
        out.append(
            dict(
                name=name,
                track=tag,
                median_ae=err.median(),
                **metrics(v.target, p[name], p[ref]),
            )
        )
    board = pd.DataFrame(out).sort_values("mae")
    board.to_csv(R / "price_leaderboard.csv", index=False)
    board[board.name.str.match("^P.._(ridge|enet|lgb|xgb)$")].to_csv(
        R / "price_ablation_results.csv", index=False
    )


if __name__ == "__main__":
    point()
