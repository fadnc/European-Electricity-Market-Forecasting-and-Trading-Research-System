"""Persist one MLflow run per target and information set locally."""

import os

os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import json

import mlflow
import pandas as pd

from energy_ml.datasets.hourly import A, G, R
from energy_ml.validation.silver import digest

mlflow.set_tracking_uri("sqlite:///" + (A / "tracking.db").resolve().as_posix())
experiment = "fundamentals_v1"
if not mlflow.get_experiment_by_name(experiment):
    mlflow.create_experiment(
        experiment, artifact_location=(A / "mlruns").resolve().as_uri()
    )
mlflow.set_experiment(experiment)
scores = pd.read_csv(R / "experiment_leaderboard.csv")
ids = []
for (track, k), group in scores.groupby(["track", "target"]):
    with mlflow.start_run(run_name=track + "_" + k) as run:
        ids.append(run.info.run_id)
        mlflow.log_params(
            {
                "track": track,
                "target": k,
                "version": "v1",
                "sha256": group.dataset_hash.iloc[0],
                "split_hash": digest(R / "split_manifest.json"),
                "seed": 1729,
                "validation": "2024Q4" if track == "C" else "2024",
                "features": ",".join(group.config.unique()),
                "train_n": int(group.train_n.iloc[0]),
            }
        )
        mlflow.log_dict(
            {i: json.loads((A / (i + ".json")).read_text()) for i in group.id.unique()},
            "settings.json",
        )
        mlflow.log_metrics(
            {
                r.prediction + "." + key: float(getattr(r, key))
                for r in group.itertuples()
                for key in [
                    "mae",
                    "rmse",
                    "bias",
                    "r2",
                    "skill",
                    "nmae",
                    "fit_s",
                    "infer_s",
                    "peak_mb",
                    "bytes",
                ]
            }
        )
        mlflow.log_artifact(str(A / f"pred_{track}_{k}.parquet"))
        for fig in ["forecast_" + track, "benchmark", "ablation", "shap"]:
            mlflow.log_artifact(str(R / "figures" / (fig + ".png")))
        if track == "A" and k == "load":
            for path in [
                G / "oof.parquet",
                R / "experiment_leaderboard.csv",
                R / "feature_registry.csv",
                A / "segmented_metrics.csv",
            ]:
                mlflow.log_artifact(str(path))
        print(track, k, run.info.run_id, flush=True)
assert all(mlflow.get_run(i).info.status == "FINISHED" for i in ids)
(A / "runs.json").write_text(json.dumps(ids))
