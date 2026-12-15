"""Score only sealed artifacts. Never fit or select against the results."""
import json
import numpy as np
import pandas as pd
from sklearn import metrics as sk
from energy_ml.datasets.price import G,KEYS,LOCAL,OR
from energy_ml.evaluation.lock import R,OUT,V,C,GRID,plan,digest
from energy_ml.evaluation.price import bootstrap
from energy_ml.evaluation.scores import metrics,segments
from energy_ml.models.events import label
from energy_ml.models.intervals import Q,pinball
from energy_ml.models.fundamentals import development
from energy_ml.backtesting.utility import settle


def read():
    m=json.loads((R/"final_test_manifest.json").read_text())
    for name,h in m["files"].items():
        assert digest(V/name)==h
    files=[pd.read_parquet(V/(k+".parquet")) for k in ["inputs","predictions","outcomes","decisions"]]
    assert all(f.index.equals(GRID) for f in files)
    return files


def summary(y,p,ref):
    errors=np.abs(np.asarray(y)-np.asarray(p))
    return dict(**metrics(y,p,ref),median_ae=np.median(errors),p90=np.quantile(errors,.9),
                p95=np.quantile(errors,.95),p99=np.quantile(errors,.99),maximum=errors.max())


def events(y,p,cut):
    positive=np.asarray(p)>=cut
    tn,fp,fn,tp=sk.confusion_matrix(y,positive,labels=[0,1]).ravel()
    both=y.nunique()==2
    ids=y.ne(y.shift()).cumsum()
    hits=pd.Series(positive,index=y.index)[y==1].groupby(ids).agg(["size","max"])
    return dict(n=len(y),count=int(y.sum()),rate=y.mean(),threshold=cut,
        auroc=sk.roc_auc_score(y,p) if both else np.nan,ap=sk.average_precision_score(y,p) if y.sum() else np.nan,
        precision=tp/(tp+fp) if tp+fp else np.nan,recall=tp/(tp+fn) if tp+fn else np.nan,
        f1=2*tp/(2*tp+fn+fp) if 2*tp+fn+fp else np.nan,
        balanced=sk.balanced_accuracy_score(y,positive) if both else np.nan,
        brier=sk.brier_score_loss(y,p),log_loss=sk.log_loss(y,p,labels=[0,1]),tn=tn,fp=fp,fn=fn,tp=tp,
        fpr=fp/(fp+tn) if fp+tn else np.nan,episodes=len(hits),event_recall=hits["max"].mean(),
        isolated=(hits["size"]==1).sum(),isolated_recall=hits.loc[hits["size"]==1,"max"].mean(),
        consecutive=(hits["size"]>1).sum(),consecutive_recall=hits.loc[hits["size"]>1,"max"].mean())


def interval_loss(y,l,u,level):
    return u-l+2/(1-level)*(np.maximum(l-y,0)+np.maximum(y-u,0))


def transition(y,p,quarters):
    t=quarters.index.floor("h")
    g=quarters.groupby(t)
    f=g.agg(["mean","min","max","std","size"])
    assert f["size"].eq(4).all() and quarters.index.is_unique
    np.testing.assert_allclose(f["mean"],y.loc[f.index])
    f["spread"]=f["max"]-f["min"]
    f["hidden_negative"]=((quarters<0)&(g.transform("mean")>0)).groupby(t).sum()
    f["hidden_extreme"]=((quarters>C["high_price_slice"])&(g.transform("mean")<=C["high_price_slice"])).groupby(t).sum()
    e=quarters.to_numpy()-p.reindex(t).to_numpy()
    f["flat_absolute_error"]=pd.Series(np.abs(e),index=t).groupby(level=0).mean()
    f["flat_squared_error"]=pd.Series(e**2,index=t).groupby(level=0).mean()
    return f


def score():
    spec=plan()
    x,p,y,d=read()
    local=p[LOCAL].dt
    groups=dict(month=local.month,season=x.season,hour=x.hour,horizon=x.horizon,
        period=pd.Series(np.where(local.month<10,"Jan-Sep","Oct-Dec"),index=y.index),
        negative=y.price<0,extreme=y.price>C["high_price_slice"])
    for name,edges in C["regimes"].items():
        s=y[name[7:]] if name.startswith("actual_") else x[name]
        groups[name]=pd.cut(s.abs() if "ramp" in name else s,[-np.inf,*edges,np.inf],labels=["low","middle","high"])
    def subsets(g):
        yield "all","all",np.arange(len(x))
        for k,s in g.items():
            for value,idx in s.groupby(s,observed=True).indices.items():
                yield k,value,idx
    lead=[]
    validation=pd.read_csv(R/"price_leaderboard.csv").set_index("name").mae
    for name in ["P03_36m","P03_lgb","P09_lgb","price_day1","price_day7"]:
        for key,value,i in subsets(groups):
            lead.append(dict(target="price",model=name,dimension=key,group=value,
                validation_mae=validation[name] if key=="all" else np.nan,
                **summary(y.price.iloc[i],p[name].iloc[i],p.price_day1.iloc[i])))
    for k in KEYS:
        for tr in "ABC":
            name=tr+"_"+k
            dev=development(tr,k)
            ram=segments(dev[dev.split=="train"],y[[k]].rename(columns={k:"target"}).join(x[["hour","horizon","season","weekend"]]))["ramp"]
            g={a:groups[a] for a in ["hour","season","horizon","month"]}
            g["ramp"]=pd.Series(ram,index=x.index)
            ref=x[k+"_day7"]
            for key,value,i in subsets(g):
                lead.append(dict(target=k,model=name,dimension=key,group=value,
                    validation_mae=spec["standalone"][name]["validation_mae"] if key=="all" else np.nan,
                    **summary(y[k].iloc[i],p[name].iloc[i],ref.iloc[i])))
        mask=y[k+"_da"].notna()
        for name,v in dict(day1=x[k+"_day1"],day7=ref,operator=y[k+"_da"],A_matched=p["A_"+k]).items():
            ok=mask if name in ["operator","A_matched"] else y[k].notna()
            lead.append(dict(target=k,model=name,dimension="all",group="all",**summary(y.loc[ok,k],v[ok],ref[ok])))
    tests=[]
    def compare(name,diff):
        for block in (168,336):
            low,high=bootstrap(diff,block)
            tests.append(dict(comparison=name,block=block,draws=1500,seed=1729,gain=np.mean(diff),low=low,high=high))
    for candidate,base in [("P03_36m",s) for s in ("price_day1","price_day7","P03_lgb","P09_lgb")]+[("P09_lgb","P03_lgb")]:
        compare(base+" minus "+candidate,(p[base]-y.price).abs()-(p[candidate]-y.price).abs())
    cls=[]
    for rule in C["event_rules"]:
        k=rule["event"]
        truth=label(y.price,k,rule["limit"])
        cls.append(dict(event=k,limit=rule["limit"],**events(truth,p[k],rule["threshold"])))
        if k=="negative":
            cls.append(dict(event="frequency",limit=0,**events(truth,np.full(len(x),spec["negative_frequency"]),rule["threshold"])))
    q=p[[f"q{int(a*100)}" for a in Q]].to_numpy()
    raw=p[[f"q{int(a*100)}_P09" for a in Q]].to_numpy()
    assert (np.diff(q,axis=1)>=0).all()
    quant=pd.DataFrame(dict(q=Q,pinball=pinball(y.price.to_numpy()[:,None],q,Q).mean(axis=0),
        empirical=(y.price.to_numpy()[:,None]<=q).mean(axis=0),
        crossing=(np.diff(raw,axis=1)<0).any(axis=1).mean(),corrected_crossing=0))
    intervals=[]
    for j,level in enumerate([90,80,50]):
        pair=[]
        for calibrated in (False,True):
            l,u=(p[f"lo{level}"].values,p[f"hi{level}"].values) if calibrated else (q[:,j],q[:,-j-1])
            loss=interval_loss(y.price.values,l,u,level/100)
            pair.append(loss)
            cover=(y.price.values>=l)&(y.price.values<=u)
            for key,value,i in subsets(groups):
                intervals.append(dict(level=level,calibrated=calibrated,dimension=key,group=value,n=len(i),
                    coverage=cover[i].mean(),width=(u[i]-l[i]).mean(),score=loss[i].mean()))
        compare(f"raw minus calibrated IS{level}",pair[0]-pair[1])
    native=transition(y.price,p.P03_36m,pd.read_parquet(G/"price_quarters.parquet").value)
    outcomes,daily,schedules,alerts=settle(d,y.price,spec)
    tables=dict(final_test_leaderboard=pd.DataFrame(lead),final_test_classification=pd.DataFrame(cls),
        final_test_bootstrap=pd.DataFrame(tests),final_test_calibration=pd.DataFrame(intervals),
        final_quantiles=quant,decision_utility_results=schedules,final_alerts=alerts,
        final_monthly_costs=daily.groupby(["month","fee","policy"],as_index=False)[["energy","cost","difference"]].sum())
    for name,table in tables.items():
        table.to_csv(R/(name+".csv"),index=False,mode="x")
    for name,table in {"native":native,"hourly_utility":outcomes,"daily_costs":daily}.items():
        table.to_parquet(OUT/(name+".parquet"))
    print("Saved",len(tables),"tables")


if __name__=="__main__":
    score()
