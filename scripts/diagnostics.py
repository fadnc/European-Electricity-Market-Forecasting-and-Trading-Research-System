"""Compare stored local estimators with their original development inputs."""

import pickle

import numpy as np
import pandas as pd

from energy_ml.datasets.hourly import A, R
from energy_ml.evaluation.scores import metrics
from energy_ml.models.fundamentals import columns, development

scores = pd.read_csv(R / "experiment_leaderboard.csv")
records = []
for (tr, k), group in scores[scores.config != "benchmark"].groupby(["track", "target"]):
    d = development(tr, k)
    train = d[d.split == "train"]
    val = d[d.split == "validation"]
    stored = pd.read_parquet(A / f"pred_{tr}_{k}.parquet")
    for ident, s in group.groupby("id"):
        # Only load trusted pickles just written by this project's training command.
        model = pickle.loads((A / (ident + ".pkl")).read_bytes())
        cols = columns(tr, s.config.iloc[0])
        np.testing.assert_allclose(model.predict(val[cols]), stored[ident], atol=0.01)
        p = model.predict(train[cols])
        records.append(dict(id=ident, **metrics(train.target, p, train[k + "_day7"])))
pd.DataFrame(records).to_csv(R / "training_diagnostics.csv", index=False)
print("Verified", len(records), "estimators")
