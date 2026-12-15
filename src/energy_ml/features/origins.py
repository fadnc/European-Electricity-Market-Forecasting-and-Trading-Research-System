"""Origin-safe feature families. All indexing is UTC except explicit wall-clock lookups."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
from dateutil.easter import easter

from energy_ml.datasets.hourly import BERLIN, G

H = pd.Timedelta(hours=1)
DELAY = 3
LAGS = (1, 3, 6, 12, 24, 48, 72, 168, 336)
WINDOWS = (24, 168)
ASSUME = "hour end + 3h, assumed snapshot"
POLICY = {
    "A": ASSUME,
    "B": ASSUME + " + ERA5 delivery oracle",
    "C": ASSUME + " + GFS nominal 24h lead with 3h buffer, publication unknown",
}


def origins(t):
    local = t.tz_convert(BERLIN).tz_localize(None)
    return (local.normalize() - 13 * H).tz_localize(BERLIN).tz_convert("UTC")


def eligible(starts, origin):
    return starts + (1 + DELAY) * H <= origin


def lookup(x, times):
    return x.reindex(times).to_numpy()


def persistence(x, t, origin, days):
    # Use the last fold of repeated local hours. Fall back one more day on a missing clock hour.
    wall = x.index.tz_convert(BERLIN).tz_localize(None)
    mapping = pd.Series(x.index, index=wall).groupby(level=0).last()
    target = t.tz_convert(BERLIN).tz_localize(None)
    pick = pd.DatetimeIndex(mapping.reindex(target - days * 24 * H))
    for extra in (1, 2):
        alt = pd.DatetimeIndex(mapping.reindex(target - (days + extra) * 24 * H))
        pick = pick.where(eligible(pick, origin), alt)
    return lookup(x, pick.where(eligible(pick, origin)))


def holidays(year):
    return {
        date(year, m, d) for m, d in [(1, 1), (5, 1), (10, 3), (12, 25), (12, 26)]
    } | {easter(year) + timedelta(days=k) for k in (-2, 1, 39, 50)}


class Features:
    def __init__(self, t):
        self.t = t
        self.o = origins(t)
        self.data = {}
        self.registry = []

    def add(self, key, v, group, definition, source, unit):
        self.data[key] = v
        tracks = {"calendar": "ABC", "history": "ABC", "ERA5": "B", "GFS_day1": "C"}[
            group
        ]
        for track in tracks:
            self.registry.append(
                {
                    "feature": key,
                    "group": group,
                    "definition": definition,
                    "source": source,
                    "unit": unit,
                    "track": track,
                    "availability": POLICY[track],
                    "missing": "exclude incomplete local day",
                }
            )

    def calendar(self):
        t = self.t.tz_convert(BERLIN)
        days = set.union(*(holidays(int(y)) for y in set(t.year)))
        values = {
            "hour": t.hour,
            "weekday": t.day_of_week,
            "month": t.month,
            "season": t.month % 12 // 3,
            "weekend": (t.day_of_week >= 5).astype(int),
            "holiday": [int(d in days) for d in t.date],
            "horizon": (self.t - self.o) / H,
        }
        for key, v in values.items():
            self.add(
                key,
                v,
                "calendar",
                {
                    "holiday": "nationwide DE holiday",
                    "season": "month mod 12 div 3",
                    "horizon": "elapsed UTC delivery minus origin",
                    "weekend": "weekday >= 5",
                }.get(key, key),
                "Berlin calendar",
                "h" if key in ("hour", "horizon") else "index",
            )
        for key, phase in {
            "hour": t.hour / 24,
            "weekday": t.day_of_week / 7,
            "annual": (t.day_of_year - 1) / (365 + t.is_leap_year.astype(int)),
        }.items():
            for fn in (np.sin, np.cos):
                self.add(
                    key + "_" + fn.__name__,
                    fn(2 * np.pi * phase),
                    "calendar",
                    fn.__name__ + "(2π × elapsed fraction of cycle)",
                    key,
                    "ratio",
                )

    def history(self, h, lags=LAGS, windows=WINDOWS):
        last = self.o - (DELAY + 1) * H
        for k in (
            "load",
            "wind",
            "solar",
            "residual",
            "penetration",
            "flow_sum",
            "price",
        ):
            x = h[k]
            unit = {"price": "EUR/MWh", "penetration": "ratio"}.get(k, "MW")

            def add(s, v, definition, u=unit, k=k):
                self.add(k + "_" + s, v, "history", definition, k, u)

            for lag in lags:
                times = self.t - lag * H
                # Keep a stable schema even when called with a single early horizon.
                if lag < 37 + 1 + DELAY or not eligible(times, self.o).all():
                    continue
                add(
                    "lag" + str(lag),
                    lookup(x, times),
                    f"delivery minus {lag} elapsed hours",
                )
            add("last", lookup(x, last), "origin minus 4h")
            for n in (1, 3, 6, 12, 24):
                add(
                    "change" + str(n),
                    lookup(x.diff(n), last),
                    f"last minus {n}h earlier",
                )
            for n in windows:
                window = x.rolling(n, min_periods=n)
                for fn in ("mean", "std", "min", "max", "median"):
                    add(
                        fn + str(n),
                        lookup(getattr(window, fn)(), last),
                        f"{fn} of {n} hours ending at last",
                    )
            if k in ("load", "wind", "solar"):
                for n in (1, 7):
                    add(
                        "day" + str(n),
                        persistence(x, self.t, self.o, n),
                        f"eligible local same hour ≥{n} days earlier",
                    )
                add(
                    "ramp",
                    lookup(x.diff().abs().rolling(24).max(), last),
                    "max absolute hourly change over 24h",
                    unit + "/h",
                )

    def weather(self, provider):
        w = pd.read_parquet(G / f"{provider}.parquet")
        vt = self.t
        if provider == "GFS_day1":
            vt = self.t.where(self.t <= self.o + 21 * H, self.o + 21 * H)
            self.add(
                "weather_age",
                (self.t - vt) / H,
                provider,
                "delivery minus capped valid hour",
                "GFS_day1",
                "h",
            )
        w = w.reindex(vt)
        derived = {}
        for site in w.columns.levels[1]:
            d = w.xs(site, axis=1, level=1)
            temp = d.temperature_2m
            angle = np.deg2rad(d.wind_direction_100m)
            for name, v, u, formula in [
                ("temp", temp, "°C", "temperature_2m"),
                ("heat", (18 - temp).clip(lower=0), "K", "max(18-temp,0)"),
                ("cool", (temp - 22).clip(lower=0), "K", "max(temp-22,0)"),
                ("ws10", d.wind_speed_10m, "m/s", "wind_speed_10m"),
                ("ws100", d.wind_speed_100m, "m/s", "wind_speed_100m"),
                ("cube", d.wind_speed_100m**3, "m³/s³", "wind_speed_100m cubed"),
                ("dir_sin", np.sin(angle), "ratio", "sin(direction in radians)"),
                ("dir_cos", np.cos(angle), "ratio", "cos(direction in radians)"),
                ("radiation", d.shortwave_radiation, "W/m²", "shortwave_radiation"),
            ]:
                self.add(
                    site + "_" + name,
                    v.to_numpy(),
                    provider,
                    formula,
                    provider + " " + site,
                    u,
                )
                if site != "offshore":
                    derived.setdefault((name, u), []).append(v.to_numpy())
        for (name, u), vs in derived.items():
            self.add(
                "land_" + name,
                np.mean(vs, axis=0),
                provider,
                "equal mean over five land points",
                name,
                u,
            )
        return vt
