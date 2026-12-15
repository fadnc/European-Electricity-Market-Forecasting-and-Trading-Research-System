import json

import numpy as np
import pandas as pd
import pytest

from energy_ml.datasets.gold import split
from energy_ml.datasets.hourly import BERLIN, A, G, R, aggregate
from energy_ml.evaluation.scores import metrics
from energy_ml.features.origins import Features, H, eligible, origins, persistence
from energy_ml.validation.silver import digest


def test_energy_power_and_price():
    t = pd.date_range("2024-01-01", periods=4, freq="15min", tz="UTC")
    s = pd.Series([1.0, 2.0, 3.0, 4.0], index=t)
    assert aggregate(s, "MWh").iloc[0] == 10
    assert aggregate(s, "GW").iloc[0] == 2500
    assert aggregate(s, "MW").iloc[0] == 2.5
    assert aggregate(-s, "EUR/MWh").iloc[0] == -2.5
    assert aggregate(s.iloc[:-1], "MWh").isna().all()
    with pytest.raises(ValueError):
        aggregate(s, "kWh")
    with pytest.raises(ValueError):
        aggregate(pd.concat([s, s]), "MW")


@pytest.mark.parametrize(
    "day,n", [("2024-03-31", 23), ("2024-10-27", 25), ("2024-04-01", 24)]
)
def test_complete_local_day(day, n):
    t = pd.date_range(day, periods=n, freq="h", tz=BERLIN).tz_convert("UTC")
    o = origins(t)
    assert o.nunique() == 1 and o.tz_convert(BERLIN)[0].hour == 11
    assert t.tz_convert(BERLIN).normalize()[0] - o[0] in [12 * H, 13 * H, 14 * H]
    assert eligible(t - 48 * H, o).all()
    assert not eligible(t - 24 * H, o).all()


def test_frozen_history_and_rolling():
    t = pd.date_range("2024-01-01", periods=600, freq="h", tz="UTC")
    h = pd.DataFrame(
        {
            k: np.arange(len(t), dtype=float)
            for k in (
                "load",
                "wind",
                "solar",
                "residual",
                "penetration",
                "flow_sum",
                "price",
            )
        },
        index=t,
    )
    u = t[480:495]
    f = Features(u)
    f.history(h)
    assert "load_lag24" not in f.data
    last = f.o[0] - 4 * H
    assert f.data["load_mean24"][0] == h.load.loc[last - 23 * H : last].mean()
    assert f.data["wind_change3"][0] == 3
    for instant, origin in zip(u, f.o):
        changed = h.copy()
        changed.loc[~eligible(t, origin)] = -9999
        g = Features(pd.DatetimeIndex([instant]))
        g.history(changed)
        for k in g.data:
            assert g.data[k][0] == f.data[k][u.get_loc(instant)]


def test_local_persistence_rolls_back():
    idx = pd.date_range("2024-01-01", periods=400, freq="h", tz="UTC")
    s = pd.Series(idx.hour + idx.day * 100, index=idx)
    u = idx[[240, 255]]
    assert list(persistence(s, u, origins(u), 1)) == [s.iloc[216], s.iloc[207]]
    assert list(persistence(s, u, origins(u), 7)) == [s.iloc[72], s.iloc[87]]


def test_metrics():
    a = metrics([1, 3], [2, 2], [3, 1])
    assert a == {
        "n": 2,
        "mae": 1,
        "rmse": 1,
        "nmae": 0.5,
        "bias": 0,
        "r2": 0,
        "skill": 0.5,
    }
    assert np.isnan(metrics([0], [0], [0])["skill"])


def test_split_berlin_midnight():
    t = pd.date_range("2024-12-31 22:00", periods=2, freq="h", tz="UTC").tz_convert(
        BERLIN
    )
    assert list(split("A", t)) == ["validation", "locked"]


local = pytest.mark.skipif(
    not (G / "oof.parquet").exists(), reason="requires local phase 2 build"
)


@local
@pytest.mark.parametrize("tr", list("ABC"))
def test_gold_alignment_and_isolation(tr):
    from energy_ml.models.fundamentals import check, columns, development

    records = json.loads((R / "split_manifest.json").read_text())["tracks"][tr]
    h = pd.read_parquet(G / "hourly.parquet")
    for k in ("load", "wind", "solar", "price"):
        assert records["files"][k]["sha256"] == digest(G / f"{tr}_{k}.parquet")
        d = development(tr, k)
        assert (
            d.index.is_monotonic_increasing and d.delivery_local.dt.year.max() == 2024
        )
        np.testing.assert_array_equal(h.loc[d.index, k], d.target)
        assert (origins(d.index) == d.forecast_origin).all()
        assert (d.horizon == (d.index - d.forecast_origin) / H).all()
        assert not set(columns(tr, "all")) & {"operator", "target", "price", "residual"}
        assert d[columns(tr, "all")].notna().all().all()
        sizes = d.groupby("forecast_origin").size()
        assert set(sizes) <= {23, 24, 25}
        check(d[d.split == "train"], d[d.split == "validation"])
        with pytest.raises(ValueError):
            check(d, d)
        if tr == "C":
            assert (d.weather_valid_utc - 24 * H + 3 * H <= d.forecast_origin).all()
        if tr == "A":
            assert "weather_valid_utc" not in d


@local
def test_oof_and_scoring():
    d = pd.read_parquet(G / "oof.parquet")
    assert d.index.is_unique and eligible(d.train_end, d.forecast_origin).all()
    assert (d.delivery_local.dt.year == d.fold).all() and d.fold.max() == 2024
    assert set(d.fold) == set(range(2020, 2025))
    np.testing.assert_allclose(
        d.pred_residual, d.pred_load - d.pred_wind - d.pred_solar, atol=0.01
    )
    rows = pd.read_csv(R / "experiment_leaderboard.csv")
    for (track, k), part in rows.groupby(["track", "target"]):
        p = pd.read_parquet(A / f"pred_{track}_{k}.parquet")
        assert p.delivery_local.dt.year.eq(2024).all()
        for r in part.itertuples():
            assert np.isclose(r.mae, (p.target - p[r.prediction]).abs().mean())
            if r.clip:
                np.testing.assert_allclose(p[r.prediction], p[r.id].clip(lower=0))


@local
def test_repeatable_small_fit():
    from energy_ml.models.fundamentals import development, model

    d = development("A", "load").iloc[:500]
    x = d[["hour", "weekday", "load_day7"]]

    def prediction():
        return model("lgb").fit(x.iloc[:400], d.target.iloc[:400]).predict(x.iloc[400:])

    np.testing.assert_allclose(prediction(), prediction())


@local
def test_forecast_weather_never_uses_later_values():
    from energy_ml.models.fundamentals import development

    gfs = pd.read_parquet(G / "GFS_day1.parquet")
    d = development("C", "load")
    expected = pd.DatetimeIndex(
        [min(t, o + 21 * H) for t, o in zip(d.index, d.forecast_origin)]
    )
    assert (d.weather_valid_utc == expected).all()
    np.testing.assert_allclose(
        d.north_ws100, gfs.wind_speed_100m.north.reindex(expected), rtol=1e-6
    )


@local
def test_complete_days_and_no_post_cutoff_mutation():
    from energy_ml.models.fundamentals import columns, development

    d = development("A", "load")
    local = d.delivery_local.dt.normalize()
    assert (
        d.groupby(local).size()
        == pd.Series(
            pd.date_range("2019", "2025", inclusive="left", freq="h", tz=BERLIN)
        )
        .dt.normalize()
        .value_counts()
        .reindex(sorted(local.unique()))
    ).all()
    h = pd.read_parquet(G / "hourly.parquet")
    sample = d.index[-25:]
    f = Features(sample)
    f.calendar()
    f.history(h)
    rebuilt = pd.DataFrame(f.data, index=sample, dtype="float32")
    pd.testing.assert_frame_equal(d.loc[sample, columns("A", "base")], rebuilt)
