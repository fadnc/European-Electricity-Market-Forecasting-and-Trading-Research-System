"""Archive grouped trials in the same local SQLite store as Phase 2."""

import json
from zipfile import ZIP_DEFLATED, ZipFile

import mlflow
import pandas as pd

from energy_ml.datasets.price import MAN, OLD, SEED, A, F, R

mlflow.set_tracking_uri("sqlite:///" + (OLD / "tracking.db").resolve().as_posix())
name = "price_v2"
if not mlflow.get_experiment_by_name(name):
    mlflow.create_experiment(name, artifact_location=(A / "mlruns").resolve().as_uri())
mlflow.set_experiment(name)
manifest = json.loads(MAN.read_text())
ids = []
for group in ["points", "events", "intervals"]:

    def family(n):
        if n.startswith(("negative_", "p95_", "p99_")):
            return "events"
        if n.startswith("q"):
            return "intervals"
        return "points"

    paths = [p for p in A.glob("*.pkl") if family(p.stem) == group]
    meta = [json.loads(p.with_suffix(".json").read_text()) for p in paths]
    zip_path = A / (group + "_models.zip")
    with ZipFile(zip_path, "w", ZIP_DEFLATED) as z:
        for path in paths:
            for p in (path, path.with_suffix(".json")):
                z.write(p, p.name)
    with mlflow.start_run(run_name=group) as run:
        ids.append(run.info.run_id)
        mlflow.log_params(
            dict(
                seed=SEED,
                version="v2",
                dataset=manifest["sha256"],
                oof=manifest["oof_hash"],
                training="2020-2023 with purge"
                if group == "points"
                else "2020-2022 fit, 2023 calibration",
                validation="2024",
                models=len(paths),
                track="A plus labelled P10 and P11 diagnostics"
                if group == "points"
                else "A",
            )
        )
        measures = {key: sum(m[key] for m in meta) for key in ["fit_s", "infer_s"]}
        measures["peak_mb"] = max(m["peak_mb"] for m in meta)
        if group == "points":
            table = pd.read_csv(R / "price_leaderboard.csv")
            for r in table.itertuples():
                measures[r.name + ".mae"] = r.mae
            mlflow.log_artifact(str(A / "point_settings.json"))
            extra = [
                "price_search",
                "price_bootstrap",
                "price_regimes",
                "price_sensitivity",
                "propagation",
                "price_ablation_results",
                "price_leaderboard",
            ]
        elif group == "events":
            table = pd.read_csv(R / "classification_leaderboard.csv")
            for r in table.itertuples():
                for k in ["ap", "brier", "f1", "threshold"]:
                    measures[f"{r.event}.{r.model}.{k}"] = getattr(r, k)
            extra = ["classification_leaderboard", "failed_single_class_threshold"]
        else:
            table = pd.read_csv(R / "calibration_results.csv")
            for r in table.itertuples():
                measures[f"{r.model}.{r.level}.{r.calibrated}.coverage"] = r.coverage
            for r in pd.read_csv(R / "probabilistic_leaderboard.csv").itertuples():
                measures[f"{r.model}.{r.quantile}.pinball"] = r.loss
            extra = [
                "probabilistic_leaderboard",
                "calibration_results",
                "interval_segments",
            ]
        mlflow.log_metrics(measures)
        for path in [
            zip_path,
            MAN,
            A / (group + ".parquet"),
            *[R / (k + ".csv") for k in extra],
        ]:
            mlflow.log_artifact(str(path))
        mlflow.log_artifacts(str(F), artifact_path="figures")
        print(group, len(paths), run.info.run_id, flush=True)
assert all(mlflow.get_run(i).info.status == "FINISHED" for i in ids)
(A / "runs.json").write_text(json.dumps(ids))
