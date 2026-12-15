import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import acf

from energy_ml.datasets.gold import TARGETS
from energy_ml.datasets.hourly import A, G, R

from .explore import COLORS, save
from .scores import metrics


def comparison():
    scores = pd.concat(
        [pd.read_csv(p) for p in sorted(A.glob("scores_*.csv"))], ignore_index=True
    )
    scores["prediction"] = scores.id + np.where(scores["clip"], "_clip", "")
    scores.sort_values(["target", "track", "mae"]).to_csv(
        R / "experiment_leaderboard.csv", index=False
    )
    ml = scores[scores.config != "benchmark"]
    primary = scores[~scores["clip"] & (scores.model != "lgb_small")]
    primary[primary.config != "benchmark"].to_csv(
        R / "feature_ablation_results.csv", index=False
    )
    shap = pd.concat([pd.read_csv(p) for p in sorted(A.glob("shap_*.csv"))])
    shap.to_csv(R / "shap.csv", index=False)
    group_rows = []
    for (tr, k), s in scores.groupby(["track", "target"]):
        d = pd.read_parquet(A / f"pred_{tr}_{k}.parquet")
        ref = f"{tr}_{k}_day7_benchmark"
        for key in ["hour", "horizon", "season", "weekend", "level", "ramp"]:
            for label, part in d.groupby(key):
                y, b = part.target.to_numpy(), part[ref].to_numpy()
                for col in s.prediction:
                    group_rows.append(
                        dict(
                            prediction=col,
                            dimension=key,
                            group=label,
                            **metrics(y, part[col].to_numpy(), b),
                        )
                    )
    pd.DataFrame(group_rows).to_csv(A / "segmented_metrics.csv", index=False)
    best = ml.loc[ml.groupby(["track", "target"]).mae.idxmin()]
    best.to_csv(R / "best_models.csv", index=False)
    for tr in "ABC":
        fig, axes = plt.subplots(3, 4, figsize=(15, 9))
        for k, row, col in zip(TARGETS, axes, COLORS):
            d = pd.read_parquet(A / f"pred_{tr}_{k}.parquet")
            ident = best.query("track==@tr and target==@k").prediction.iloc[0]
            p = d[ident]
            err = p - d.target
            row[0].plot(d.target.to_numpy()[:168], color="#444444", label="actual")
            row[0].plot(p.to_numpy()[:168], color=col, label="forecast")
            row[0].set_ylabel(k + " · MW")
            row[0].legend(fontsize=7)
            row[1].hist(err, bins=50, color=col)
            row[2].plot(acf(err, nlags=96, fft=True), color=col)
            row[3].plot(err.abs().groupby(d.horizon).mean(), color=col)
        for ax, title in zip(
            axes[0],
            [
                "First week · elapsed hours",
                "Error · MW",
                "Residual ACF · hours",
                "MAE by horizon · h",
            ],
        ):
            ax.set_title(title)
        save(fig, "forecast_" + tr, "Track " + tr + " · validation MAE winners")
    for family in ["benchmark", "ablation", "shap"]:
        fig, axes = plt.subplots(1, 3, figsize=(14, 5))
        for ax, k, col in zip(axes, TARGETS, COLORS):
            x = primary.query("target==@k and track=='A'")
            if family == "benchmark":
                v = (
                    x[x.config.isin(["benchmark", "base"])]
                    .set_index("model")
                    .mae.sort_values()
                )
            elif family == "ablation":
                x = primary.query("target==@k and model=='lgb'").copy()
                v = x.set_index(x.track + " " + x.config).mae
            else:
                v = (
                    shap[shap.id == "A_" + k + "_lgb_base"]
                    .set_index("feature")
                    .mean_abs_shap.nlargest(10)
                )
            ax.barh(v.index, v.values, color=col)
            ax.set_title(k)
            ax.set_xlabel("MW")
        save(
            fig,
            family,
            {
                "benchmark": "Track A · validation MAE",
                "ablation": "LightGBM MAE · A/B full 2024, C Q4 only",
                "shap": "Track A LightGBM · mean absolute TreeSHAP · 128 cases",
            }[family],
        )
    for title, filename, table, notes in [
        (
            "Retrospective benchmarks",
            "03_baseline_results",
            primary.query("config=='benchmark' and track!='B'"),
            "A and B have identical validation targets. C uses October–December. Last uses the last eligible actual. Day1 and day7 use the Berlin clock hour, stepping back on unavailability or a missing DST hour. Seasonal mean is a training-only weekday/hour cell. Drift corrects weekly persistence by the median training error per hour. Operator is a retrospective SMARD reference and is excluded from predictors. Benchmark computation is charged to inference.",
        ),
        (
            "Fundamental forecasts",
            "04_fundamental_forecasting_results",
            best,
            "Lowest validation MAE among fitted variants per target and track. Selection on this validation set gives optimistic estimates. No locked scores. A uses assumed history, B adds oracle ERA5, C adds nominally eligible GFS or uses its matched base. Never rank C against full-year A/B. Negative outputs were retained and separately clipped at zero for fitted wind and solar models.",
        ),
    ]:
        with (R / (filename + ".md")).open("w", encoding="utf8") as out:
            print("# " + title + "\n\n" + notes + "\n", file=out)
            print(
                "Errors are MW. Bias is prediction minus actual. NMAE divides MAE by the mean absolute target on the scored sample. Skill is one minus MAE divided by day7 MAE. Undefined ratios remain null. Fit and inference times are seconds.\n",
                file=out,
            )
            print(
                "```text\n"
                + table[
                    [
                        "prediction",
                        "n",
                        "mae",
                        "rmse",
                        "nmae",
                        "bias",
                        "r2",
                        "skill",
                        "fit_s",
                        "infer_s",
                    ]
                ]
                .round(4)
                .to_string(index=False)
                + "\n```",
                file=out,
            )
            if filename.startswith("04"):
                print(
                    "\n## Matched feature comparisons · unclipped validation MAE\n\n```text",
                    file=out,
                )
                print(
                    primary.query("config!='benchmark'")
                    .pivot(
                        index=["target", "track", "config"],
                        columns="model",
                        values="mae",
                    )
                    .round(1)
                    .to_string(),
                    file=out,
                )
                print(
                    "```\n\n[Leaderboard](experiment_leaderboard.csv) includes clipping pairs and small-tree trials. [Importance](shap.csv) uses native TreeSHAP. Segmented scores in artifacts/phase2/segmented_metrics.csv use training 25th and 75th percentiles and the training 90th percentile of absolute hourly changes. The first change is unknown. Interpret SHAP as model attribution only.",
                    file=out,
                )
                print(
                    f"\nUnique fitted trials took {ml.drop_duplicates('id').fit_s.sum():.1f} summed fit seconds. Peak process working set was {scores.peak_mb.max():.1f} decimal MB. Sizes in bytes and prediction times are in the leaderboard. Timings exclude preprocessing, OOF, tracking and plots.",
                    file=out,
                )
                oof = pd.read_parquet(G / "oof.parquet")
                print(
                    "\n## Expanding annual predictions\n\nFixed Track A LightGBM with 31 leaves. The first year supplies training history only. A day purged from the main development split is absent. No validation-selected winner supplies downstream features.\n\n```text",
                    file=out,
                )
                print(
                    oof.groupby("fold")
                    .agg(
                        training=("train_n", "first"),
                        predictions=("model", "size"),
                        last_label=("train_end", "max"),
                        first_origin=("forecast_origin", "min"),
                    )
                    .to_string(),
                    file=out,
                )
                print("```", file=out)


if __name__ == "__main__":
    comparison()
