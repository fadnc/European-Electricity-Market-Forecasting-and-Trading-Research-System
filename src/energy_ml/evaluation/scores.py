import numpy as np
import pandas as pd


def metrics(y, p, ref):
    y, p, ref = map(np.asarray, (y, p, ref))
    err = p - y
    mae = np.abs(err).mean()
    scale = np.abs(y).mean()
    baseline = np.abs(ref - y).mean()
    mse = (err**2).mean()
    variance = y.var()
    return {
        "n": len(y),
        "mae": mae,
        "rmse": np.sqrt(mse),
        "nmae": mae / scale if scale else np.nan,
        "bias": err.mean(),
        "r2": 1 - mse / variance if variance else np.nan,
        "skill": 1 - mae / baseline if baseline else np.nan,
    }


def segments(train, val):
    lo, hi = train.target.quantile([0.25, 0.75])

    def changes(d):
        return (
            d.target.diff()
            .abs()
            .where(d.index.to_series().diff() == pd.Timedelta(hours=1))
        )

    threshold = changes(train).quantile(0.9)
    ramps = changes(val)
    return {
        "hour": val.hour,
        "horizon": val.horizon,
        "season": val.season,
        "weekend": val.weekend,
        "level": np.select(
            [val.target <= lo, val.target >= hi], ["low", "high"], "middle"
        ),
        "ramp": np.select(
            [ramps.isna(), ramps >= threshold], ["unknown", "ramp"], "ordinary"
        ),
    }
