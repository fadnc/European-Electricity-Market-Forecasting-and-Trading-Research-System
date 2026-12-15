"""Immutable execution supplement. Development-only checks before opening labels."""
import json,hashlib,pickle
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from energy_ml.datasets.price import A,OLD,G,R,FILE,KEYS,data,inner,OR,LOCAL
from energy_ml.models.fundamentals import development,columns,MANIFEST
from energy_ml.validation.silver import digest,BERLIN
from energy_ml.models.intervals import offset,rearrange
from energy_ml.models.events import thresholds

ROOT=Path("reports/research")
PLAN=Path("configs/locked_v3.json")
HASH=PLAN.with_suffix(".sha256")
EXPECTED="55d57a812a81cc557f410d000e9d493b3578101a451050c8c624d206939fd4a0"
CFG=Path("configs/final_evaluation.yaml")
C=json.loads(CFG.read_bytes())
V=G.parent/"v3"
OUT=A.parent/"phase4"
FIG=R/"final_figures"
START=pd.Timestamp("2025-01-01",tz=BERLIN)
GRID=pd.date_range("2025-01-01","2026-01-01",tz=BERLIN,inclusive="left",freq="h").tz_convert("UTC")


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def protocol():
    value=hashlib.sha256(b"".join(p.read_bytes().replace(b"\r\n",b"\n") for p in [CFG,ROOT/"final_evaluation_protocol.md"])).hexdigest()
    assert value==EXPECTED==CFG.with_suffix(".sha256").read_text().strip()
    return value


def verify():
    assert protocol() and C["test_results"] is None and C["baselines"]==["price_day1","price_day7"]
    assert C["development_hash"]==digest(FILE)
    tr,val,features=data()
    fit,b=inner(tr)
    for name,m in C["models"].items():
        path=A/(name+".pkl")
        assert digest(path)==m["artifact_sha256"]
        saved=json.loads(path.with_suffix(".json").read_bytes())
        assert all(saved[k]==v for k,v in m.items() if k!="artifact_sha256")
        assert m["features"]==features["P09" if "P09" in name else "P03"]
        history=fit if not name.startswith("P0") else tr
        if name=="P03_36m":
            history=tr[tr[LOCAL].dt.year>=2021]
        assert str(history.index.max())==m["train_end"] and len(history)==m["train_n"]
    board=pd.read_csv(R/"classification_leaderboard.csv")
    for rule in C["event_rules"]:
        z=board[(board.event==rule["event"])&(board.model==rule["model"])].iloc[0]
        assert np.isclose(rule["threshold"],z.threshold) and rule["limit"]==thresholds(fit.target)[rule["event"]]
    q=rearrange(np.load(A/"raw_quantiles.npz")["P09"][:len(b)])
    for i,row in zip([2,1,0],C["offsets"]):
        assert np.isclose(offset(b.target.to_numpy(),q[:,i],q[:,-1-i],row["level"]),row["offset"])
    inputs={}
    for trk in "ABC":
        for k in KEYS+["price"]:
            p=G/f"{trk}_{k}.parquet"
            inputs[p.name]=digest(p)
            assert inputs[p.name]==MANIFEST[trk]["files"][k]["sha256"]
    for f in ["hourly","price_quarters","oof","ERA5","GFS_day1"]:
        inputs[f+".parquet"]=digest(G/(f+".parquet"))
    assert inputs["hourly.parquet"]==json.loads((R/"split_manifest.json").read_bytes())["hourly"]
    chosen={}
    for row in pd.read_csv(R/"best_models.csv").itertuples():
        path=OLD/(row.id+".pkl")
        x=development(row.track,row.target)
        valid=x[x.split=="validation"]
        te=x[x.split=="train"].index.max()
        cols=columns(row.track,row.config)
        p=pickle.loads(path.read_bytes()).predict(valid[cols])
        np.testing.assert_allclose(p,pd.read_parquet(OLD/f"pred_{row.track}_{row.target}.parquet")[row.id],atol=.01)
        chosen[row.track+"_"+row.target]=dict(id=row.id,clip=row.clip,config=row.config,hash=digest(path),train_end=str(te),validation_mae=row.mae)
    return inputs,chosen


def freeze():
    assert not PLAN.exists() and not HASH.exists()
    inputs,chosen=verify()
    tr,_v,_c=data()
    fit,_b=inner(tr)
    spec=dict(timestamp=now(),protocol=EXPECTED,phase3="ca06488",inputs=inputs,standalone=chosen,
        price_models={k:m["artifact_sha256"] for k,m in C["models"].items()},
        forecast="Use all frozen v2 binaries and Phase 2 standalone binaries unchanged. A assumed history, B oracle, C capped GFS proxy. Price uses A only. Rebuild history with origin 11 Berlin D-1, end+3h, complete local dates, no imputation. Abort on grid mismatch. Operator comparisons pair nonmissing observations.",
        upstream="Per target fixed A base lgb 31 leaves, 100 rounds, learning rate .08, max_bin 63, seed 1729. Refit through Dec 30 2024 with prior exclusions. Floor generation at zero and reject nonpositive load. Same P09 daily summaries and ramps.",
        metrics="All v2 settings and signed calibration offsets, sorted then nested. Fundamental skill against weekly, price against eligible day. Absolute error p50/90/95/99/max. Ramps above or equal training p90 absolute change. Regime boundaries in v2. Native hidden high above 355 EUR/MWh. Episode is contiguous positive UTC hours.",
        bootstrap="Paired circular 1500 draws, seed 1729, blocks 168/336 hours. Price MAE champion vs day1, weekly, P03 and P09 expanding, P03 vs P09. Interval score before minus after calibration. Exploratory only.",
        negative_frequency=float((fit.target<0).mean()),alert="Costs FP 1, FN 2 primary, sensitivity 1 and 4. Correct decisions zero. Fixed threshold for model and fit-period frequency. Oracle alerts exactly on negative hours.",
        fn_costs=[1,2,4],energy_mwh=6,max_mw=1,fees_per_mwh=[0,2,5],risk=.25,
        fixed_hour_scores=tr.groupby("hour").target.mean().sort_index().tolist(),
        scheduling="6 MWh per Berlin day at 0-1 MW. Uniform or six cheapest elapsed hours with UTC-stable ties by training mean local hour, day1, champion, champion plus 0.25 times calibrated 80% marginal width, or isolated hindsight. Flat fees on every MWh. Positive difference means costlier than fixed. Risk statistic is mean daily cost plus 0.25 times population daily cost SD. Marginals are not joint scenarios. No trading.",
        locked="Full local 2025. Fixed v2 first. No selection or recalibration. Native quarters from October as mismatch only.")
    PLAN.write_bytes((json.dumps(spec,indent=2)+"\n").encode())
    HASH.write_text(sha(PLAN)+"\n")
    print(spec["timestamp"],sha(PLAN))


def plan():
    assert protocol() and sha(PLAN)==HASH.read_text().strip()
    return json.loads(PLAN.read_bytes())


if __name__=="__main__":
    freeze()
