import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import ConfusionMatrixDisplay, precision_recall_curve, roc_curve

from energy_ml.datasets.price import A, F, R, data
from energy_ml.evaluation.price import regimes

BLUE, TEAL, RED = "#204465", "#007a73", "#c04b35"


def save(fig, name, title):
    fig.suptitle(title, x=0.06, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(F / (name + ".png"), dpi=140, bbox_inches="tight")
    plt.close(fig)


def figures():
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.prop_cycle": plt.cycler(color=[BLUE, TEAL, RED, "#a07718"]),
        }
    )
    t, v, _ = data()
    p = pd.read_parquet(A / "points.parquet")
    y = v.target
    scores = pd.read_csv(R / "price_leaderboard.csv").set_index("name")
    primary = "P03_36m"
    fig, axes = plt.subplots(2, 2, figsize=(12, 7))
    ax = axes.flat
    ax[0].plot(y.values[:168], label="Actual")
    ax[0].plot(p[primary].values[:168], label="LightGBM")
    ax[0].set(xlabel="First week · elapsed hours", ylabel="EUR/MWh")
    ax[0].legend()
    err = p[primary] - y
    ax[1].hist(err, bins=100, log=True, color=TEAL)
    ax[1].set(xlabel="Prediction minus price · EUR/MWh", ylabel="Hours · log scale")
    err.abs().groupby(v.horizon).mean().plot(ax=ax[2], marker=".")
    ax[2].set(xlabel="Hours from origin", ylabel="MAE · EUR/MWh")
    scores.loc[
        [
            "price_last",
            "price_day1",
            "price_day7",
            "seasonal",
            "P03_lgb",
            primary,
            "P09_lgb",
        ],
        "mae",
    ].plot.barh(ax=ax[3], color=BLUE)
    ax[3].set(xlabel="MAE · EUR/MWh", ylabel="")
    save(
        fig, "point", "DE-LU · 2024 validation · P03 with 36 months of training history"
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for model in ["lgb", "xgb", "ridge", "enet"]:
        codes = [f"P{i:02d}" for i in range(1, 12)]
        axes[0].plot(
            codes,
            scores.loc[[c + "_" + model for c in codes], "mae"],
            ".-",
            label=model,
        )
    axes[0].axvspan(8.5, 10.4, alpha=0.12, color=RED)
    axes[0].set(
        ylabel="Validation MAE · EUR/MWh",
        xlabel="P10 / P11 use retrospective information",
    )
    axes[0].legend()
    shap = pd.read_csv(R / "P09_attribution.csv", index_col=0).iloc[:12, 0]
    shap.sort_values().plot.barh(ax=axes[1], color=TEAL)
    axes[1].set_xlabel("Mean absolute TreeSHAP · EUR/MWh")
    save(
        fig, "ablation", "Matched feature sets and P09 LightGBM attribution · 192 cases"
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    ids = ["lgb", "12m", "24m", "36m", "weighted", "omit2022"]
    for code in ["P03", "P09"]:
        axes[0].plot(
            ids, scores.loc[[code + "_" + i for i in ids], "mae"], "o-", label=code
        )
    axes[0].legend()
    axes[0].set(
        ylabel="MAE · EUR/MWh", xlabel="Training policy · lgb uses expanding history"
    )
    z = regimes(t, v)
    rows = {key: err.abs()[z[key] == True].mean() for key in ["negative", "extreme"]}
    for k in [
        "actual_penetration",
        "actual_residual",
        "price_std24",
        "pred_residual_ramp",
    ]:
        rows[k + " high"] = err.abs()[z[k] == "high"].mean()
    pd.Series(rows).plot.barh(ax=axes[1], color=RED)
    axes[1].set_xlabel("P03 36-month MAE · EUR/MWh")
    save(fig, "regime", "Training history and retrospective error slices")
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    ax = axes.flat
    ax[0].hexbin(v.pred_residual, y, gridsize=38, bins="log", mincnt=1, cmap="viridis")
    ax[0].set(xlabel="Predicted residual load · MW", ylabel="Price · EUR/MWh")
    events = pd.read_parquet(A / "events.parquet")
    bins = pd.qcut(v.pred_penetration, 20)
    for k in ["negative", "negative_P08_lgb"]:
        ax[1].plot(
            v.pred_penetration.groupby(bins, observed=True).mean(),
            events[k].groupby(bins, observed=True).mean(),
            label=k,
        )
    ax[1].legend()
    ax[1].set(xlabel="Predicted wind + solar share", ylabel="Negative probability")
    x = (v.pred_residual - v.actual_residual).abs()
    bins = pd.qcut(x, 15)
    ax[2].plot(
        x.groupby(bins, observed=True).mean(),
        (p.P08_lgb - y).abs().groupby(bins, observed=True).mean(),
        "o-",
    )
    ax[2].set(xlabel="Absolute residual-load error · MW", ylabel="Price MAE · EUR/MWh")
    s = pd.read_csv(R / "price_sensitivity.csv")
    ax[3].scatter(s.scale, s.delta, color=RED, alpha=0.7)
    ax[3].set(xlabel="Synthetic error multiplier", ylabel="Change in MAE · EUR/MWh")
    save(
        fig,
        "propagation",
        "Forecast errors and controlled sensitivity · association only",
    )
    board = pd.read_csv(R / "classification_leaderboard.csv")
    for key in ["negative", "p95", "p99"]:
        fig, axes = plt.subplots(2, 2, figsize=(10, 7))
        ax = axes.flat
        yt = events[key]
        top = board[board.event == key].nlargest(1, "ap").iloc[0]
        for model in ("P03_logistic", "P03_lgb", "P03_xgb", "P08_lgb"):
            prob = events[key + "_" + model]
            pr, rec, _ = precision_recall_curve(yt, prob)
            ax[0].plot(rec, pr, label=model)
            fp, tp, _ = roc_curve(yt, prob)
            ax[1].plot(fp, tp)
            observed, expected = calibration_curve(
                yt, prob, n_bins=10, strategy="quantile"
            )
            ax[2].plot(expected, observed, ".-")
        ax[0].axhline(yt.mean(), color="grey", ls=":")
        ax[0].legend()
        ax[0].set(xlabel="Recall", ylabel="Precision")
        ax[1].set(xlabel="False positive rate", ylabel="True positive rate")
        ax[2].set(xlabel="Mean forecast probability", ylabel="Observed fraction")
        ax[2].axline((0, 0), slope=1, ls=":", color="grey")
        ConfusionMatrixDisplay(np.array([[top.tn, top.fp], [top.fn, top.tp]])).plot(
            ax=ax[3], cmap="Blues", colorbar=False
        )
        ax[3].set_title(top.model)
        save(fig, key, "Event discrimination and reliability · " + key)
    fig, axes = plt.subplots(2, 1, figsize=(11, 7))
    q = pd.read_parquet(A / "intervals.parquet").iloc[:168]
    for level, alpha in [(90, 0.15), (80, 0.25), (50, 0.35)]:
        axes[0].fill_between(
            range(len(q)),
            q[f"P09_lo{level}"],
            q[f"P09_hi{level}"],
            color=TEAL,
            alpha=alpha,
            label=str(level) + "%",
        )
    axes[0].plot(y.values[:168], lw=1, label="Actual")
    axes[0].plot(q.P09_q50.values, color=RED, lw=1, label="Median")
    axes[0].legend(ncol=5)
    axes[0].set(xlabel="First week · elapsed hours", ylabel="Price · EUR/MWh")
    cal = pd.read_csv(R / "calibration_results.csv")
    for key, g in cal.groupby("model"):
        for flag, b in g.groupby("calibrated"):
            axes[1].plot(
                b.width,
                b.coverage,
                "o-" if flag else "x:",
                label=key + (" corrected" if flag else " raw"),
            )
    axes[1].legend(ncol=3)
    axes[1].set(xlabel="Mean width · EUR/MWh", ylabel="Empirical coverage")
    save(fig, "intervals", "P09 calibrated fan and coverage trade-offs · 50%, 80%, 90%")


if __name__ == "__main__":
    figures()
