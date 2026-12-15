"""Independent arithmetic on archived predictions. No fits or model selection."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

r = Path("reports/experiments")
v = Path("data/gold/v3")
g = v.parent / "v1"
p, y, x, d = [
    pd.read_parquet(v / (key + ".parquet"))
    for key in ("predictions", "outcomes", "inputs", "decisions")
]
cfg = json.loads(Path("configs/final_evaluation.yaml").read_bytes())


def table(k):
    return pd.read_csv(r / (k + ".csv"))


checks = []


def compare(name, observed, reference, units):
    checks.append(
        [
            name,
            observed,
            reference,
            units,
            abs(observed - reference),
            np.isclose(observed, reference, atol=1e-7, rtol=1e-9),
        ]
    )


zone = "Europe/Berlin"
hour = pd.Timedelta(hours=1)


def clock(df):
    local = df.index.tz_convert(zone)
    origin = (
        (local.tz_localize(None).normalize() - 13 * hour)
        .tz_localize(zone)
        .tz_convert("UTC")
    )
    assert (origin == df.forecast_origin).all() and df.index.is_unique
    for _, group in df.groupby("forecast_origin"):
        t = group.index.tz_convert(zone)
        midnight = t[0].normalize()
        assert t.equals(
            pd.date_range(
                midnight, midnight + pd.DateOffset(days=1), freq="h", inclusive="left"
            )
        )
    return origin


grid = pd.date_range(
    "2025-01-01", "2026-01-01", tz=zone, inclusive="left", freq="h"
).tz_convert("UTC")
assert all(z.index.equals(grid) for z in (p, x, y, d))
origin = clock(p)
assert (p.horizon == (grid - origin) / hour).all()
assert (x.train_end + 4 * hour <= origin).all()
oof = pd.read_parquet(g / "oof.parquet")
assert (oof.train_end + 4 * hour <= clock(oof)).all()
assert (oof.track == "A").all() and len(oof) == 43824 and oof.index.max() < grid.min()
assert (oof.index.tz_convert(zone).year == oof.fold).all()
assert np.allclose(oof.pred_residual, oof.pred_load - oof.pred_wind - oof.pred_solar)
h = pd.read_parquet(g / "hourly.parquet")
for k in ("load", "wind", "solar", "price"):
    np.testing.assert_allclose(h.loc[grid, k], y[k])
    for lag in [48, 72, 168, 336]:
        times = grid - lag * hour
        assert (times + 4 * hour <= origin).all()
        np.testing.assert_allclose(x[f"{k}_lag{lag}"], h.loc[times, k])
    last = origin - 4 * hour
    np.testing.assert_allclose(x[k + "_last"], h.loc[last, k])
    for n in (24, 168):
        np.testing.assert_allclose(x[f"{k}_mean{n}"], h[k].rolling(n).mean().loc[last])
for n in (1, 7):
    local = h.index.tz_convert(zone).tz_localize(None)
    mapping = dict(zip(local, h.index, strict=True))
    picks = []
    for t, o in zip(grid.tz_convert(zone).tz_localize(None), origin, strict=True):
        picks.append(
            next(
                u
                for j in range(n, n + 3)
                if (u := mapping.get(t - 24 * j * hour)) is not None
                and u + 4 * hour <= o
            )
        )
    np.testing.assert_allclose(p[f"price_day{n}"], h.loc[picks, "price"])
print("Clock, OOF, lag, rolling mean, persistence checks passed", flush=True)
leader = table("final_test_leaderboard").query("dimension=='all'")
for k in [
    "P03_36m",
    "P03_lgb",
    "P09_lgb",
    "price_day1",
    "price_day7",
    "A_load",
    "A_wind",
    "A_solar",
]:
    row = leader[leader.model == k].iloc[0]
    err = (p[k] - y[row.target]).to_numpy()
    unit = "EUR/MWh" if row.target == "price" else "MW"
    for metric, value in [
        ("mae", abs(err).mean()),
        ("rmse", np.linalg.norm(err) / np.sqrt(len(err))),
        ("bias", err.mean()),
    ]:
        compare(k + " " + metric, value, row[metric], unit)
price = y.price.to_numpy()
for n in (1, 7):
    baseline = abs(price - p[f"price_day{n}"]).sum()
    compare(
        f"skill day{n}",
        100 * (1 - abs(price - p.P03_36m).sum() / baseline),
        100
        * (
            1 - leader.iloc[0].mae / leader[leader.model == f"price_day{n}"].mae.iloc[0]
        ),
        "%",
    )
for rule in cfg["event_rules"]:
    k = rule["event"]
    row = table("final_test_classification").set_index("event").loc[k]
    truth = price < 0 if k == "negative" else price > rule["limit"]
    alert = p[k].to_numpy() >= rule["threshold"]
    for name, value in [
        ("auroc", roc_auc_score(truth, p[k])),
        ("ap", average_precision_score(truth, p[k])),
        ("recall", alert[truth].mean()),
        ("precision", truth[alert].mean()),
        ("brier", np.mean((p[k] - truth) ** 2)),
    ]:
        compare(k + " " + name, value, row[name], "fraction")
quant = table("final_quantiles")
raw = p[[f"q{round(q * 100)}_P09" for q in quant.q]].to_numpy()
ordered = np.sort(raw, axis=1)
compare(
    "crossing",
    (np.diff(raw, axis=1) < 0).any(axis=1).mean(),
    quant.crossing.iloc[0],
    "fraction",
)
for i, q in enumerate(quant.q):
    err = price - ordered[:, i]
    np.testing.assert_allclose(ordered[:, i], p[f"q{round(q * 100)}"])
    compare(
        f"pinball {q}",
        np.where(err >= 0, q * err, (q - 1) * err).mean(),
        quant.pinball.iloc[i],
        "EUR/MWh",
    )
loss = {}
l = u = ordered[:, 3]
cal = table("final_test_calibration")
for i, spec in enumerate(cfg["offsets"]):
    level = round(spec["level"] * 100)
    a, b = ordered[:, 2 - i], ordered[:, 4 + i]
    l = np.minimum(l, a - spec["offset"])
    u = np.maximum(u, b + spec["offset"])
    np.testing.assert_allclose(l, p[f"lo{level}"])
    np.testing.assert_allclose(u, p[f"hi{level}"])
    for adj, lo, hi in [(False, a, b), (True, l, u)]:
        row = cal[
            (cal.dimension == "all") & (cal.level == level) & (cal.calibrated == adj)
        ].iloc[0]
        cover = (price >= lo) & (price <= hi)
        score = hi - lo + 200 / (100 - level) * abs(price - np.clip(price, lo, hi))
        loss[level, adj] = score
        for key, value in [
            ("coverage", cover.mean()),
            ("width", (hi - lo).mean()),
            ("score", score.mean()),
        ]:
            compare(
                f"{level} calibrated={adj} {key}",
                value,
                row[key],
                "fraction" if key == "coverage" else "EUR/MWh",
            )
        if level == 90 and adj:
            compare(
                "negative 90 coverage",
                cover[price < 0].mean(),
                cal.query(
                    "dimension=='negative' and group=='True' and level==90 and calibrated"
                ).coverage.iloc[0],
                "fraction",
            )
for row in table("final_test_bootstrap").itertuples():
    if row.comparison.startswith("raw"):
        level = int(row.comparison[-2:])
        diff = loss[level, False] - loss[level, True]
    else:
        left, right = row.comparison.split(" minus ")
        diff = (abs(p[left] - price) - abs(p[right] - price)).to_numpy()
    n = len(diff)
    starts = np.random.default_rng(1729).integers(
        n, size=(1500, (n + row.block - 1) // row.block)
    )
    estimates = [
        diff[((start[:, None] + np.arange(row.block)) % n).ravel()[:n]].mean()
        for start in starts
    ]
    for label, value in zip(
        ["low", "high"], np.percentile(estimates, [2.5, 97.5]), strict=True
    ):
        compare(
            f"{row.comparison} {row.block} {label}",
            value,
            getattr(row, label),
            "EUR/MWh",
        )
s = pd.read_parquet("artifacts/phase4/hourly_utility.parquet")
assert s.index.equals(grid) and (s.forecast_origin == origin).all()
for row in table("decision_utility_results").itertuples():
    power = s[row.policy]
    if row.policy != "oracle_schedule":
        np.testing.assert_allclose(power, d[row.policy])
    assert power.between(0, 1).all() and np.allclose(power.groupby(origin).sum(), 6)
    compare(
        f"{row.policy} fee {row.fee}", np.dot(power, price + row.fee), row.total, "EUR"
    )
result = pd.DataFrame(
    checks,
    columns=[
        "metric",
        "recalculated",
        "stored",
        "unit",
        "absolute_difference",
        "passed",
    ],
)
dest = Path("reports/audit")
dest.mkdir(exist_ok=True)
result.to_csv(dest / "METRIC_VERIFICATION.csv", index=False)
print(len(result), result[~result.passed])
assert result.passed.all()
