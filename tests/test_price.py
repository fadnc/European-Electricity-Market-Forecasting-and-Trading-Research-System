import hashlib
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from energy_ml.datasets.price import (
    FILE,
    LOCAL,
    OR,
    A,
    G,
    R,
    audit,
    data,
    eligible,
    inner,
    partition,
)
from energy_ml.evaluation.price import bootstrap
from energy_ml.models.events import choose, label, thresholds
from energy_ml.models.intervals import Q, offset, pinball, rearrange, stats
from energy_ml.models.price import weights


def test_loss():
    np.testing.assert_allclose(pinball(np.array([3, -3]), 0, 0.25), [0.75, 2.25])


def test_monotone():
    a = np.array([[2, 1, 3], [0, -1, -2]])
    assert (np.diff(rearrange(a), axis=1) >= 0).all()


def test_coverage():
    d = stats(np.array([0, 1, 2, 3]), np.zeros(4), np.ones(4), 0.5)
    assert d == dict(coverage=0.5, width=1, interval_score=4)
    assert offset(np.array([0, 1, 2, 3]), np.zeros(4), np.ones(4), 0.5) == 1


def test_event_boundaries():
    y = pd.Series([-1, 0, 1])
    assert label(y, "negative", 0).tolist() == [1, 0, 0]
    assert label(y, "p95", 1).sum() == 0
    assert choose([0, 0], [0.1, 0.9]) == 0.5


def test_paired_blocks():
    np.testing.assert_allclose(bootstrap(np.full(400, 3), 168, 20), [3, 3])


def test_freeze():
    paths = [
        Path("configs/final_evaluation.yaml"),
        Path("reports/research/final_evaluation_protocol.md"),
    ]
    h = hashlib.sha256(b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in paths))
    assert h.hexdigest() == paths[0].with_suffix(".sha256").read_text().strip()
    assert json.loads(paths[0].read_bytes())["test_results"] is None


@pytest.fixture(scope="module")
def dataset():
    if not FILE.exists():
        pytest.skip("requires local v2")
    return data()


def test_oof_tamper(dataset):
    t, v, _ = dataset
    d = pd.concat([t, v])
    o = pd.read_parquet(G / "oof.parquet").loc[d.index]
    audit(o, d)
    o.loc[o.index[-1], "train_end"] = o.index[-1]
    with pytest.raises(AssertionError):
        audit(o, d)


def test_no_diagnostic_leakage(dataset):
    t, v, c = dataset
    cols = pd.read_parquet(FILE).columns
    for code in list(c)[:9]:
        assert set(c[code]) <= set(cols)
        assert not any(k.startswith(("operator", "actual", "target")) for k in c[code])
    assert set(c["P03"]) <= set(c["P04"]) <= set(c["P09"])
    assert all(k in cols for k in ["pred_residual", "pred_penetration"])


def test_target_alignment(dataset):
    t, v, _ = dataset
    from energy_ml.models.fundamentals import development

    source = development("A", "price")
    # A valid historical input can fall on a purged training-label day.
    hourly = pd.read_parquet(
        G / "hourly.parquet",
        columns=["price"],
        filters=[
            (
                "delivery_time_utc",
                "<",
                pd.Timestamp("2025-01-01", tz="Europe/Berlin").tz_convert("UTC"),
            )
        ],
    )
    for d in (t, v):
        pd.testing.assert_series_equal(d.target, source.loc[d.index, "target"])
        expected = hourly.price.reindex(d.index - pd.Timedelta(hours=48))
        np.testing.assert_array_equal(d.price_lag48, expected.astype("float32"))


def test_matched(dataset):
    t, v, c = dataset
    pred = pd.read_parquet(A / "points.parquet")
    assert pred.index.equals(v.index) and pred.notna().all().all()
    assert len(t) == 35016 and len(v) == 8784
    for code in c:
        for alg in ("ridge", "enet", "xgb", "lgb"):
            meta = json.loads((A / f"{code}_{alg}.json").read_bytes())
            assert meta["train_n"] == len(t) and meta["features"] == c[code]


def test_boundaries(dataset):
    t, v, _ = dataset
    assert eligible(t.index, v[OR].min()).all()
    for y in [2022, 2023]:
        fit, cal = inner(t, y)
        assert eligible(fit.index, cal[OR].min()).all()
        assert cal.index.max() < v.index.min()


def test_threshold_isolation(dataset):
    t, v, _ = dataset
    fit, cal = inner(t)
    board = pd.read_csv(R / "classification_leaderboard.csv")
    for key, limit in thresholds(fit.target).items():
        assert np.allclose(board.loc[board.event == key, "limit"], limit)
    assert cal.target.max() < thresholds(fit.target)["p99"]


def test_lock(dataset):
    t, v, _ = dataset
    bad = v.iloc[:1].copy()
    bad[LOCAL] = bad[LOCAL] + pd.DateOffset(years=1)
    with pytest.raises(ValueError):
        partition(pd.concat([t, bad]))


def test_stack(dataset):
    t, v, c = dataset
    fit, b = inner(t)
    cfg = json.loads((A / "point_settings.json").read_bytes())
    x = []
    for name in cfg["members"]:
        m = pickle.loads((A / ("blend_" + name + ".pkl")).read_bytes())
        x.append(m.predict(pd.concat([b, v])[c[name[:3]]]))
    arr = np.column_stack(x)
    w = weights(arr[: len(b)], b.target.to_numpy())
    saved = pd.read_parquet(A / "points.parquet")
    for key, val in w.items():
        np.testing.assert_allclose(val, cfg["weights"][key])
        np.testing.assert_allclose(arr[len(b) :] @ val, saved["ensemble_" + key])


def test_calibration_and_replay(dataset):
    t, v, c = dataset
    _, b = inner(t)
    raw = np.load(A / "raw_quantiles.npz")
    board = pd.read_csv(R / "calibration_results.csv")
    for code in ("P03", "P09"):
        for i, q in enumerate(Q):
            m = pickle.loads((A / f"q{int(q * 100)}_{code}.pkl").read_bytes())
            np.testing.assert_allclose(m.predict(v[c[code]]), raw[code][len(b) :, i])
        p = rearrange(raw[code][: len(b)])
        for i, level in enumerate([0.9, 0.8, 0.5]):
            actual = offset(b.target.to_numpy(), p[:, i], p[:, -i - 1], level)
            expected = board[
                (board.model == code) & board.calibrated & (board.level == level)
            ].offset.iloc[0]
            assert np.isclose(actual, expected)


def test_saved_estimators(dataset):
    _, v, c = dataset
    for group in ("points", "events"):
        pred = pd.read_parquet(A / (group + ".parquet"))
        for name in pred:
            path = A / (name + ".pkl")
            if not path.exists():
                continue
            m = pickle.loads(path.read_bytes())
            cols = json.loads(path.with_suffix(".json").read_bytes())["features"]
            x = v[cols]
            got = m.predict(x) if group == "points" else m.predict_proba(x)[:, 1]
            np.testing.assert_allclose(got, pred[name], atol=1e-5)
