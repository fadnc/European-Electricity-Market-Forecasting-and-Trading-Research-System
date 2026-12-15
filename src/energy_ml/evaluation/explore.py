"""Descriptive analysis on development years only."""

import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import periodogram
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf

from energy_ml.datasets.hourly import G, R

COLS = ["load", "wind", "solar", "price"]
COLORS = ["#134664", "#14846d", "#d69923", "#ab414d"]


def save(fig, name, title):
    fig.suptitle(title, fontsize=14, fontweight="bold", x=0.06, ha="left")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(R / "figures" / (name + ".png"), dpi=145, bbox_inches="tight")
    plt.close(fig)


def panel(x, kind, name, title):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6))
    for k, col, ax in zip(COLS, COLORS, axes.flat):
        if kind == "hist":
            ax.hist(x[k], bins=65, color=col, log=True)
            ax.set_ylabel("Hours · log scale")
        else:
            ax.plot(x.index, x[k], color=col, lw=1.7)
        ax.set_title(k + " · " + ("EUR/MWh" if k == "price" else "MW"))
        ax.grid(alpha=0.18)
    save(fig, name, title)


def explore():
    h = pd.read_parquet(G / "hourly.parquet")
    h = h[h.delivery_local.dt.year < 2025].copy()
    e = pd.read_parquet(G / "ERA5.parquet").reindex(h.index)
    for name, key in [
        ("speed", "wind_speed_100m"),
        ("temp", "temperature_2m"),
        ("sun", "shortwave_radiation"),
    ]:
        h[name] = e[key].drop(columns="offshore").mean(axis=1)
    h["negative"] = (h.price < 0) * 100
    local = h.delivery_local.dt
    x = h[COLS]
    panel(x, "hist", "eda_hist", "Hourly distributions · 2019–2024")
    for key, index in [
        ("hour", local.hour),
        ("weekday", local.weekday),
        ("month", local.month),
        ("year", local.year),
    ]:
        panel(
            x.groupby(index).mean(),
            "line",
            "eda_" + key,
            "Mean by local " + key + " · 2019–2024",
        )
    day = x.groupby(local.date).mean()
    panel(day, "line", "eda_daily", "Local daily means · 2019–2024")
    annual = x.groupby(local.year).agg(["mean", "std", "median"])
    annual.to_csv(R / "annual.csv")
    stats = []
    fig, axes = plt.subplots(4, 3, figsize=(13, 10))
    fig2, decomp = plt.subplots(4, 3, figsize=(13, 9))
    for k, col, row, dec in zip(COLS, COLORS, axes, decomp):
        y = x[k].to_numpy()
        a = acf(y, nlags=336, fft=True)
        row[0].plot(a, color=col)
        row[1].plot(pacf(y, nlags=72, method="ld"), color=col)
        freq, p = periodogram(y)
        mask = (freq > 1 / (365 * 24)) & (freq <= 0.5)
        row[2].loglog(1 / freq[mask], p[mask], lw=0.45, color=col)
        for ax, title in zip(
            row, ["ACF · hours", "PACF · hours", "Power vs period · hours"]
        ):
            ax.set_title(k + " / " + title, fontsize=10)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ad = adfuller(day[k], maxlag=14, autolag=None)
            kp = kpss(day[k], nlags="auto")
        stats.append(
            {
                "target": k,
                "acf24": a[24],
                "acf168": a[168],
                "adf": ad[0],
                "adf_p": ad[1],
                "kpss": kp[0],
                "kpss_p": kp[1],
                "dominant_hours": 1 / freq[mask][p[mask].argmax()],
            }
        )
        fit = STL(y[-24 * 56 :], period=24).fit()
        for ax, component, vec in zip(
            dec, ["trend", "daily", "remainder"], [fit.trend, fit.seasonal, fit.resid]
        ):
            ax.plot(vec, color=col, lw=0.8)
            ax.set_title(k + " / " + component)
    save(fig, "eda_dependence", "Serial dependence and spectrum · elapsed hours")
    save(fig2, "eda_stl", "STL · last 56 days of 2024 · hourly index")
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    associations = {}
    for ax, (u, v) in zip(
        axes.flat,
        [
            ("speed", "wind"),
            ("temp", "load"),
            ("sun", "solar"),
            ("residual", "price"),
            ("penetration", "negative"),
            ("wind", "price"),
        ],
    ):
        z = h[[u, v]].dropna()
        associations[u + " vs " + v] = z[u].corr(z[v])
        if v == "negative":
            g = z.groupby(pd.cut(z[u], bins=15), observed=True).mean()
            ax.plot(g[u], g[v], "o-", color=COLORS[3])
        else:
            ax.hexbin(z[u], z[v], bins="log", gridsize=40, mincnt=1, cmap="viridis")
        ax.set_xlabel(u)
        ax.set_ylabel(v + " (%)" if v == "negative" else v)
    save(
        fig,
        "eda_links",
        "Hourly associations · logarithmic density or binned frequency",
    )
    rates = h.groupby(
        pd.cut(h.penetration, [-np.inf, 0.25, 0.5, 0.75, 1, np.inf]), observed=True
    ).negative.agg(["mean", "size"])
    tables = {
        "Hourly distributions": x.describe(),
        "Annual means": x.groupby(local.year).mean(),
        "Dependence and daily stationarity": pd.DataFrame(stats).set_index("target"),
        "Pearson associations": pd.Series(associations),
        "Negative hours (%) by wind + solar share": rates,
        "Extreme prices": pd.concat([h.nsmallest(3, "price"), h.nlargest(3, "price")])[
            ["delivery_local", "price", "residual"]
        ],
    }
    with (R / "01_eda_report.md").open("w", encoding="utf8") as out:
        print(
            "# Development EDA · 2019–2024\n\nAll electricity fundamentals are average MW. Prices are EUR/MWh. The five-land-point ERA5 means are retrospective. The first delivery hour precedes the weather grid. Associations are descriptive.\n",
            file=out,
        )
        for title, table in tables.items():
            print(
                "## "
                + title
                + "\n\n```text\n"
                + table.round(4).to_string()
                + "\n```\n",
                file=out,
            )
        for k in COLS:
            g = h.groupby(local.hour)[k].mean()
            print(
                f"- {k} has its largest local hourly mean at {g.idxmax():02d}:00 and smallest at {g.idxmin():02d}:00.",
                file=out,
            )
        print(
            """
Daily ADF uses a constant and 14 lags. KPSS uses level stationarity and automatic bandwidth. KPSS p-values at 0.01 or 0.10 are tabulation bounds. Rejection of both nulls can reflect structural breaks. The hourly periodogram excludes cycles longer than one year. STL illustrates a daily component in the final eight weeks. Neither diagnostic guarantees stability.

Solar has a pronounced daily cycle and a mass at zero. Demand varies across working days and weekends. Wind remains persistent across adjacent hours. Temperature aggregates mask nonlinear heating and cooling effects. Solar radiation and wind speed are physically related proxies for generation. High wind and solar shares coincide with negative-price risk. The 2022 price regime raises the risk of temporal distribution shift.

[Provider differences](provider_differences.csv) use matched hourly Energy-Charts minus SMARD values. Onshore signed differences change from +80 MW in 2021 to −432 MW in 2022. Solar differences reach −392 MW in 2024 while load remains close. These variable-specific changes persist after time and unit alignment. No constant conversion explains them. Coverage and revisions remain possible explanations. Keep SMARD as the only label provider.
""",
            file=out,
        )


if __name__ == "__main__":
    explore()
