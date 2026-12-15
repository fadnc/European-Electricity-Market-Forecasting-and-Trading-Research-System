"""One-shot inference. Persist development-only refits before accessing holdout labels."""
import json,pickle
import numpy as np
import pandas as pd
from energy_ml.datasets.price import KEYS,OR,LOCAL,enrich,A,G,OLD
from energy_ml.features.origins import Features,origins,eligible,persistence
from energy_ml.models.fundamentals import development,columns,model
from energy_ml.models.intervals import Q,rearrange
from energy_ml.backtesting.utility import decide
from energy_ml.evaluation.lock import plan,now,digest,GRID,START,OUT,V,C,R,BERLIN,EXPECTED,PLAN,sha


def fit_upstream():
    schema=columns("A","base")
    meta={}
    cutoff=origins(GRID).min()
    for key in KEYS:
        d=development("A",key)
        tr=d[d[LOCAL]<START-pd.DateOffset(days=1)]
        assert eligible(tr.index,cutoff).all() and tr[LOCAL].max().strftime("%Y-%m-%d")=="2024-12-30"
        m=model("lgb").fit(tr[schema],tr.target)
        path=OUT/f"upstream_{key}.pkl"
        path.write_bytes(pickle.dumps(m))
        meta[key]=dict(hash=digest(path),train_end=str(tr.index.max()),rows=len(tr),model="A_lgb_base_fixed")
    return meta


def calibrated(raw):
    q=rearrange(raw)
    values={f"q{int(x*100)}":q[:,i] for i,x in enumerate(Q)}
    lo=hi=q[:,3]
    for i,item in zip([2,1,0],C["offsets"]):
        suffix=str(int(item["level"]*100))
        lo=np.minimum(q[:,i]-item["offset"],lo)
        hi=np.maximum(q[:,-1-i]+item["offset"],hi)
        values["lo"+suffix]=lo
        values["hi"+suffix]=hi
    return values


def predict():
    spec=plan()
    if V.exists() or OUT.exists():
        raise FileExistsError("Preserve existing results. Use a separate recovery directory.")
    for name,h in spec["inputs"].items():
        assert digest(G/name)==h
    OUT.mkdir()
    V.mkdir()
    start=now()
    meta=fit_upstream()
    print("Development-only fits complete",flush=True)
    h=pd.read_parquet(G/"hourly.parquet")
    t=h.index[h.index>=GRID[0]]
    assert t.equals(GRID)
    f=Features(t)
    f.calendar()
    f.history(h)
    x=pd.DataFrame(f.data,index=t,dtype="float32")
    assert x.notna().all().all() and t.is_unique
    out=pd.DataFrame({OR:f.o,LOCAL:t.tz_convert(BERLIN)},index=t)
    out["horizon"]=x.horizon
    for track in "ABC":
        z=x.copy()
        if track!="A":
            wx=Features(t)
            vt=wx.weather("ERA5" if track=="B" else "GFS_day1")
            if track=="C":
                assert (vt<=f.o+pd.Timedelta(hours=21)).all()
            z=z.join(pd.DataFrame(wx.data,index=t,dtype="float32"))
        for k in KEYS:
            info=spec["standalone"][track+"_"+k]
            cs=columns(track,info["config"])
            existing=pd.read_parquet(G/f"{track}_{k}.parquet",columns=cs,filters=[("split","==","locked")])
            assert existing.index.equals(t)
            np.testing.assert_array_equal(z[cs].to_numpy(),existing.to_numpy())
            assert z[cs].notna().all().all()
            path=OLD/(info["id"]+".pkl")
            assert digest(path)==info["hash"]
            pred=pickle.loads(path.read_bytes()).predict(z[cs])
            out[track+"_"+k]=np.maximum(0,pred) if info["clip"] else pred
    x[OR]=f.o
    for k in KEYS:
        m=pickle.loads((OUT/f"upstream_{k}.pkl").read_bytes())
        p=m.predict(x[columns("A","base")])
        x["pred_"+k]=p if k=="load" else p.clip(min=0)
    enrich(x,"pred_")
    for n in (1,7):
        name="price_day"+str(n)
        out[name]=x[name]=persistence(h.price,t,f.o,n)
    x[LOCAL]=out[LOCAL]
    x["track"]="A"
    x["availability"]="assumed hour end + 3h"
    x["upstream"]="A_lgb_base_fixed"
    x["train_end"]=pd.Timestamp(meta["load"]["train_end"])
    assert x.notna().all().all()
    x.to_parquet(V/"inputs.parquet")
    for name,info in C["models"].items():
        path=A/(name+".pkl")
        assert digest(path)==info["artifact_sha256"]
        m=pickle.loads(path.read_bytes())
        z=x[info["features"]]
        assert not set(z)&{"target","price","actual_load","operator"}
        if hasattr(m,"predict_proba"):
            out[name.split("_")[0]]=m.predict_proba(z)[:,1]
        else:
            out[name]=m.predict(z)
    raw=out[[f"q{int(q*100)}_P09" for q in Q]].to_numpy()
    out=out.assign(**calibrated(raw))
    assert out.notna().all().all()
    out.to_parquet(V/"predictions.parquet")
    decisions=decide(out[[OR,"price_day1","P03_36m","lo80","hi80","negative"]],spec,C["event_rules"][0]["threshold"])
    decisions.to_parquet(V/"decisions.parquet")
    y=h.loc[t,KEYS+["price","penetration","residual"]+[k+"_da" for k in KEYS]]
    assert y[KEYS+["price"]].notna().all().all()
    for k in KEYS+["price"]:
        gold=pd.read_parquet(G/f"A_{k}.parquet",columns=["target"],filters=[("split","==","locked")])
        pd.testing.assert_series_equal(y[k],gold.target,check_names=False)
    y.to_parquet(V/"outcomes.parquet")
    receipt=dict(start=start,completed=now(),protocol=EXPECTED,addendum=sha(PLAN),upstream=meta,
        rows=len(t),origins=out[OR].nunique(),hours_per_day=out.groupby(OR).size().value_counts().to_dict(),
        missing=y.isna().sum().to_dict(),files={p.name:digest(p) for p in V.glob("*.parquet")})
    (R/"final_test_manifest.json").write_text(json.dumps(receipt,indent=2))
    print(receipt)


if __name__=="__main__":
    predict()
