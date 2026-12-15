"""Chronological quantile calibration. Holdout residuals are never calibration inputs."""

import numpy as np
import pandas as pd

from energy_ml.datasets.price import A, R, data, fit, inner
from energy_ml.models.price import tree

Q = np.array([0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95])


def pinball(y, p, q):
    e = y - p
    return np.maximum(q * e, (q - 1) * e)


def rearrange(p):
    return np.sort(p, axis=1)


def offset(y, lo, hi, level):
    s = np.maximum(lo - y, y - hi)
    k = min(len(s), int(np.ceil(level * (len(s) + 1))))
    return float(np.partition(s, k - 1)[k - 1])


def stats(y, lo, hi, level):
    return dict(
        coverage=np.mean((lo <= y) & (y <= hi)),
        width=np.mean(hi - lo),
        interval_score=np.mean(
            hi - lo + 2 / (1 - level) * (np.maximum(lo - y, 0) + np.maximum(y - hi, 0))
        ),
    )


def quantiles():
    tr, v, c = data()
    t, b = inner(tr)
    y = v.target.to_numpy()
    forecasts = {}
    for code in ("P03", "P09"):
        z = pd.concat([b, v])[c[code]]
        forecasts[code] = np.column_stack(
            [
                fit(
                    f"q{int(q * 100)}_{code}",
                    tree(0, "quantile", alpha=q),
                    t[c[code]],
                    t.target,
                    z,
                )
                for q in Q
            ]
        )
    forecasts["average"] = (forecasts["P03"] + forecasts["P09"]) / 2
    board, calibration, by = [], [], []
    pred = {}
    for code, raw in forecasts.items():
        crossing = (np.diff(raw[len(b) :], axis=1) < 0).any(axis=1).mean()
        a = rearrange(raw)
        cb, p = a[: len(b)], a[len(b) :]
        losses = pinball(y[:, None], p, Q)
        for i, q in enumerate(Q):
            board.append(
                dict(
                    model=code,
                    quantile=q,
                    crossing=crossing,
                    loss=losses[:, i].mean(),
                    mean_pinball=losses.mean(),
                    empirical=(y <= p[:, i]).mean(),
                )
            )
            pred[f"{code}_q{int(100 * q)}"] = p[:, i]
        prev = (p[:, 3], p[:, 3])
        for i, level in [(2, 0.5), (1, 0.8), (0, 0.9)]:
            delta = offset(b.target.to_numpy(), cb[:, i], cb[:, -1 - i], level)
            for calibrated in [False, True]:
                lo, hi = p[:, i], p[:, -1 - i]
                if calibrated:
                    lo, hi = (
                        np.minimum(lo - delta, prev[0]),
                        np.maximum(hi + delta, prev[1]),
                    )
                    prev = lo, hi
                    pred[f"{code}_lo{int(level * 100)}"] = lo
                    pred[f"{code}_hi{int(level * 100)}"] = hi
                row = dict(
                    model=code,
                    level=level,
                    calibrated=calibrated,
                    offset=delta if calibrated else 0.0,
                )
                calibration.append(dict(row, **stats(y, lo, hi, level)))
                for key, s in dict(
                    horizon=v.horizon,
                    season=v.season,
                    negative=v.target < 0,
                    volatile=v.price_std24 > t.price_std24.quantile(0.75),
                ).items():
                    for val, idx in s.groupby(s).indices.items():
                        by.append(
                            dict(
                                row,
                                key=key,
                                group=val,
                                n=len(idx),
                                **stats(y[idx], lo[idx], hi[idx], level),
                            )
                        )
    pd.DataFrame(board).to_csv(R / "probabilistic_leaderboard.csv", index=False)
    pd.DataFrame(calibration).to_csv(R / "calibration_results.csv", index=False)
    pd.DataFrame(by).to_csv(R / "interval_segments.csv", index=False)
    pd.DataFrame(pred, index=v.index).to_parquet(A / "intervals.parquet")
    np.savez_compressed(A / "raw_quantiles.npz", **forecasts)


if __name__ == "__main__":
    quantiles()
