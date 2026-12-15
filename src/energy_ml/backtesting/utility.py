"""Nonfinancial alert loss and hypothetical flat-hour demand. No execution."""
import numpy as np
import pandas as pd
from energy_ml.features.origins import origins,BERLIN

def allocate(score,energy,cap):
    if energy<=0 or cap<=0 or len(score)*cap<energy or not np.isfinite(score).all():
        raise ValueError("infeasible schedule")
    power=np.empty(len(score))
    power[np.argsort(score,kind="stable")]=np.clip(energy-cap*np.arange(len(score)),0,cap)
    return power


def decide(frame,spec,threshold):
    """Accept forecasts only. Each day is solved independently with no prices realized."""
    required={"forecast_origin","price_day1","P03_36m","lo80","hi80","negative"}
    if set(frame)!=required or not frame.index.is_unique or not frame.index.is_monotonic_increasing or not (origins(frame.index)==frame.forecast_origin).all():
        raise ValueError("forecast contract")
    if frame.isna().any().any() or (frame.hi80<frame.lo80).any():
        raise ValueError("missing or crossed")
    e,cap=spec["energy_mwh"],spec["max_mw"]
    schedules=[]
    for origin,g in frame.groupby("forecast_origin"):
        t=g.index.tz_convert(BERLIN)
        start=t[0].normalize()
        if not t.equals(pd.date_range(start,start+pd.DateOffset(days=1),freq="h",inclusive="left")):
            raise ValueError("incomplete delivery day")
        scores={"fixed":np.take(spec["fixed_hour_scores"],t.hour),"persistence":g.price_day1,
                "point":g.P03_36m,"uncertainty":g.P03_36m+spec["risk"]*(g.hi80-g.lo80)}
        day=pd.DataFrame({k:allocate(np.asarray(s),e,cap) for k,s in scores.items()},index=g.index)
        day["uniform"]=e/len(day)
        day["forecast_origin"]=origin
        day["classifier"]=g.negative>=threshold
        day["always"]=True
        day["never"]=False
        day["frequency"]=spec["negative_frequency"]>=threshold
        schedules.append(day)
    return pd.concat(schedules)


def cost(power,price,fee):
    if fee<0 or not np.isfinite(price).all():
        raise ValueError("invalid settlement inputs")
    return power*(price+fee)


def settle(decisions,y,spec):
    if not decisions.index.equals(y.index) or y.isna().any():
        raise ValueError("misaligned outcomes")
    d=decisions.copy()
    d["oracle_schedule"]=y.groupby(d.forecast_origin).transform(
        lambda x:allocate(x.to_numpy(),spec["energy_mwh"],spec["max_mw"]))
    d["oracle_alert"]=y<0
    daily=[]
    for name in ["uniform","fixed","persistence","point","uncertainty","oracle_schedule"]:
        assert d[name].between(0,spec["max_mw"]).all()
        for fee in spec["fees_per_mwh"]:
            part=pd.DataFrame(dict(energy=d[name],cost=cost(d[name],y,fee))).groupby(d.forecast_origin).sum()
            assert np.allclose(part.energy,spec["energy_mwh"])
            daily.append(part.assign(policy=name,fee=fee).reset_index())
    a=pd.concat(daily,ignore_index=True)
    a["month"]=(a.forecast_origin.dt.tz_convert(BERLIN)+pd.DateOffset(days=1)).dt.month
    a["difference"]=a.cost-a.groupby(["fee","forecast_origin"]).cost.transform("first")
    fixed=a[a.policy=="fixed"].set_index(["fee","forecast_origin"]).cost
    a["difference"]=a.cost-fixed.reindex(pd.MultiIndex.from_frame(a[["fee","forecast_origin"]])).to_numpy()
    assert (a[a.policy=="oracle_schedule"].difference<=1e-6).all()
    summaries=[]
    for (name,fee),g in a.groupby(["policy","fee"]):
        summaries.append(dict(policy=name,fee=fee,mwh=g.energy.sum(),total=g.cost.sum(),
            per_mwh=g.cost.sum()/g.energy.sum(),difference=g.difference.sum(),
            worst_day_difference=g.difference.max(),daily_sd=g.cost.std(ddof=0),
            risk_score=g.cost.mean()+spec["risk"]*g.cost.std(ddof=0)))
    alerts=[]
    for name in ["always","never","frequency","classifier","oracle_alert"]:
        fp=(d[name]&(y>=0)).sum()
        fn=(~d[name]&(y<0)).sum()
        for penalty in spec["fn_costs"]:
            alerts.append(dict(policy=name,fn_cost=penalty,fp=fp,fn=fn,loss=fp+fn*penalty))
    return d.assign(actual_price=y),a,pd.DataFrame(summaries),pd.DataFrame(alerts)
