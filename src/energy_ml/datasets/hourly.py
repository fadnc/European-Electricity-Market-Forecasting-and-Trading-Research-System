"""Physical conversions and provider separation for DE and DE-LU."""

from pathlib import Path

import pandas as pd

from energy_ml.validation.silver import BERLIN, OUT

G = Path("data/gold/v1")
R = Path("reports/experiments")
A = Path("artifacts/phase2")
T = "delivery_time_utc"
for p in (G, R, A, R / "figures"):
    p.mkdir(parents=True, exist_ok=True)


def aggregate(q, unit):
    if unit not in ("MWh", "MW", "GW", "EUR/MWh"):
        raise ValueError(unit)
    if not q.index.is_unique or (q.index.minute % 15).any() or q.index.second.any():
        raise ValueError("invalid quarter grid")
    x = q.resample("h").sum(min_count=4)
    return x * {"MWh": 1, "MW": 0.25, "GW": 250, "EUR/MWh": 0.25}[unit]


def source(pattern, provider, unit, step=15):
    files = sorted(OUT.glob(pattern + ".parquet"))
    cols = [T, "site", "variable", "source", "value", "unit", "minutes"]
    d = pd.concat([pd.read_parquet(p, columns=cols) for p in files], ignore_index=True)
    if (
        set(d.source) != {provider}
        or (unit and set(d.unit) != {unit})
        or (step and set(d.minutes) != {step})
    ):
        raise ValueError(pattern)
    return d


def weather(pattern, provider):
    d = source(pattern, provider, None, 60)
    d.variable = d.variable.str.replace("_previous_day1", "", regex=False)
    units = {
        "temperature_2m": "°C",
        "wind_direction_100m": "°",
        "wind_speed_100m": "m/s",
        "wind_speed_10m": "m/s",
        "shortwave_radiation": "W/m²",
    }
    if not d.variable.map(units).eq(d.unit).all():
        raise ValueError("weather units")
    d.pivot(index=T, columns=["variable", "site"], values="value").to_parquet(
        G / f"{provider}.parquet"
    )


def build():
    ec = "Energy-Charts"
    q = source("smard_*", "SMARD", "MWh").pivot(
        index=T, columns="variable", values="value"
    )
    h = aggregate(q, "MWh")
    for suffix in ("", "_da"):
        h["wind" + suffix] = h["wind_onshore" + suffix] + h["wind_offshore" + suffix]
    h["residual"] = h.load - h.wind - h.solar
    h["penetration"] = (h.wind + h.solar) / h.load
    power = source("power_*", ec, "MW").pivot(
        index=T, columns="variable", values="value"
    )
    dif = aggregate(power, "MW") - h[power.columns]
    dif = dif[dif.index.tz_convert(BERLIN).year < 2025]
    yearly = dif.groupby(dif.index.tz_convert(BERLIN).year)
    pd.concat(
        {
            "mean_EC_minus_SMARD": yearly.mean(),
            "MAE": dif.abs().groupby(dif.index.tz_convert(BERLIN).year).mean(),
        },
        axis=1,
    ).to_csv(R / "provider_differences.csv")
    flow = source("flow_*", ec, "GW").pivot(index=T, columns="site", values="value")
    h = h.join(aggregate(flow, "GW").add_prefix("flow_"))
    p = source("price_*", ec, "EUR/MWh", None).set_index(T).sort_index()
    switch = pd.Timestamp("2025-10-01", tz=BERLIN)
    before, after = p[p.index < switch], p[p.index >= switch]
    assert before.minutes.eq(60).all() and after.minutes.eq(15).all()
    after.to_parquet(G / "price_quarters.parquet")
    h["price"] = pd.concat([before.value, aggregate(after.value, "EUR/MWh")])
    grid = pd.date_range(
        "2019", "2026", freq="h", inclusive="left", tz=BERLIN
    ).tz_convert("UTC")
    assert (
        h.index.equals(grid)
        and not h[["price", "wind", "load", "solar"]].isna().any().any()
    )
    h["delivery_local"] = h.index.tz_convert(BERLIN)
    h.to_parquet(G / "hourly.parquet")
    weather("era5_*", "ERA5")
    weather("previous_*", "GFS_day1")
    print(h.shape, flush=True)


if __name__ == "__main__":
    build()
