"""Archive existing results only. Never call inference or scoring."""
import json
import mlflow
import pandas as pd
from energy_ml.evaluation.lock import OLD, OUT, FIG, R, PLAN, CFG, V, protocol, sha, plan

ids = OUT/"runs.json"
if ids.exists():
    raise FileExistsError(ids)
plan()
mlflow.set_tracking_uri("sqlite:///" + (OLD/"tracking.db").resolve().as_posix())
name = "locked_v3"
if not mlflow.get_experiment_by_name(name):
    mlflow.create_experiment(name, artifact_location=(OUT/"mlruns").resolve().as_uri())
mlflow.set_experiment(name)
runs = {}
for group, tables, figures, files in [
    ("points", ["final_test_leaderboard","final_test_bootstrap"], ["errors","resolution","forecasts"],
     [V/"predictions.parquet",OUT/"native.parquet"]),
    ("probability", ["final_test_classification","final_test_calibration","final_quantiles"],
     ["events","uncertainty"],[V/"predictions.parquet"]),
    ("utility", ["decision_utility_results","final_alerts","final_monthly_costs"],
     ["utility"],[V/"decisions.parquet",OUT/"daily_costs.parquet",OUT/"hourly_utility.parquet"])
]:
    with mlflow.start_run(run_name=group) as run:
        runs[group]=run.info.run_id
        mlflow.log_params(dict(protocol=protocol(), supplement=sha(PLAN), hours=8760, partition="2025", freeze="e561cad"))
        for path in files+[CFG,PLAN,R/"final_test_manifest.json"]+[FIG/(f+".png") for f in figures]:
            mlflow.log_artifact(str(path))
        for table in tables:
            path=R/(table+".csv")
            mlflow.log_artifact(str(path))
            df=pd.read_csv(path)
            if "dimension" in df:
                df=df.query("dimension=='all'")
            if table in ("final_test_bootstrap","final_monthly_costs"):
                continue
            for i,row in df.iterrows():
                key="_".join(str(row[k]) for k in ("model","event","level","calibrated","q","policy","fee","fn_cost") if k in row)
                mlflow.log_metrics({key+"_"+k:float(row[k]) for k in df.select_dtypes("number") if pd.notna(row[k])})
    assert mlflow.get_run(runs[group]).info.status=="FINISHED"
ids.write_text(json.dumps(runs,indent=2))
print(runs)
