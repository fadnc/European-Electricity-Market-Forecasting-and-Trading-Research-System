"""Read-only diagnostics of the locked outcome files."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve,ConfusionMatrixDisplay
from sklearn.calibration import calibration_curve
from energy_ml.evaluation.lock import FIG,R,OUT,KEYS
from energy_ml.evaluation.locked_scores import read


def draw():
    FIG.mkdir(exist_ok=True)
    x,p,y,d=read()
    native=pd.read_parquet(OUT/"native.parquet")
    daily=pd.read_parquet(OUT/"daily_costs.parquet")
    def table(name):
        return pd.read_csv(R/(name+".csv"))
    def canvas():
        fig,axes=plt.subplots(2,2,figsize=(12,7))
        return fig,axes.flatten()
    def finish(name,title):
        fig.suptitle(title,x=.07,ha="left",fontsize=15,fontweight="bold")
        fig.tight_layout(rect=(0,0,1,.95),pad=1.7)
        fig.savefig(FIG/(name+".png"),dpi=140)
        plt.close(fig)
    plt.rcParams.update({"axes.spines.right":False,"axes.spines.top":False,"font.size":9,
        "axes.prop_cycle":plt.cycler(color=["#143956","#068573","#bc512d","#76528b","#af9011","#7897b0"])})
    fig,a=canvas()
    for ax,k in zip(a,KEYS+["price"]):
        col="A_"+k if k!="price" else "P03_36m"
        ax.plot(y[k].values[:168],label="Observed")
        ax.plot(p[col].values[:168],label=col)
        ax.legend()
        ax.set(xlabel="Elapsed hours from local New Year",ylabel=k+" · "+("MW" if k!="price" else "EUR/MWh"))
    finish("forecasts","First seven delivery days of 2025 · frozen forecasts")
    fig,a=canvas()
    lead=table("final_test_leaderboard")
    for i,models in enumerate([["A_load","A_wind","A_solar"],["P03_36m","P03_lgb","P09_lgb"]]):
        l=lead[(lead.dimension=="all")&lead.model.isin(models)].set_index("model")
        l[["validation_mae","mae"]].rename(columns={"validation_mae":"2024","mae":"2025"}).plot.bar(rot=0,ax=a[i])
        a[i].set(xlabel="",ylabel="MAE · "+("MW" if i==0 else "EUR/MWh"))
    for ax,dim in zip(a[2:],["month","horizon"]):
        z=lead[(lead.dimension==dim)&lead.model.isin(["price_day1","P03_36m","P09_lgb"])].copy()
        z["group"]=z.group.astype(float)
        z.pivot(index="group",columns="model",values="mae").plot(ax=ax,marker=".")
        ax.set(xlabel=dim,ylabel="MAE · EUR/MWh")
    finish("errors","Development and locked errors · monthly and horizon profiles")
    fig,a=canvas()
    native.spread.plot.hist(bins=50,log=True,ax=a[0])
    a[0].set(xlabel="Quarter-price range per hour · EUR/MWh",ylabel="Hours · log scale")
    n=native.iloc[:96]
    a[1].fill_between(range(96),n["min"],n["max"],alpha=.25,label="Native range")
    a[1].plot(n["mean"].values,label="Hourly mean")
    a[1].legend()
    a[1].set(xlabel="First 96 hours of October",ylabel="EUR/MWh")
    native.groupby(native.index.tz_convert("Europe/Berlin").month)[["hidden_negative","hidden_extreme"]].sum().plot.bar(ax=a[2],rot=0)
    a[2].set(xlabel="Local month",ylabel="Hidden quarter-hours")
    a[3].bar(["Jan–Sep hourly","Oct–Dec hourly","Oct–Dec repeated"],list(lead[(lead.model=="P03_36m")&(lead.dimension=="period")].set_index("group").loc[["Jan-Sep","Oct-Dec"],"mae"])+[native.flat_absolute_error.mean()])
    a[3].set_ylabel("MAE · EUR/MWh")
    finish("resolution","Resolution mismatch · repeated hourly prediction, no native quarter model")
    fig,a=canvas()
    z=table("final_test_classification").iloc[0]
    ConfusionMatrixDisplay(np.array([[z.tn,z.fp],[z.fn,z.tp]])).plot(ax=a[0],cmap="Blues",colorbar=False)
    truth=y.price<0
    pr,re,_=precision_recall_curve(truth,p.negative)
    a[1].plot(re,pr)
    a[1].axhline(truth.mean(),ls=":",color="gray")
    a[1].set(xlabel="Recall",ylabel="Precision")
    frac,mean=calibration_curve(truth,p.negative,n_bins=12)
    a[2].plot(mean,frac,"o-")
    a[2].plot([0,1],[0,1],"k:")
    a[2].set(xlabel="Predicted risk",ylabel="Observed frequency")
    ci=table("final_test_bootstrap").query("block==168").iloc[:5]
    a[3].errorbar(ci.gain,range(len(ci)),xerr=[ci.gain-ci.low,ci.high-ci.gain],fmt="o")
    a[3].set_yticks(range(len(ci)),ci.comparison)
    a[3].axvline(0,ls=":",color="gray")
    a[3].set_xlabel("MAE difference · EUR/MWh · 95% block interval")
    finish("events","Negative-hour alerts and paired price-error uncertainty")
    fig,a=canvas()
    for level,alpha in [(90,.12),(80,.18),(50,.28)]:
        a[0].fill_between(range(168),p[f"lo{level}"][:168],p[f"hi{level}"][:168],alpha=alpha,color="#068573",label=f"{level}%")
    a[0].plot(y.price.values[:168],label="Observed",lw=1)
    a[0].plot(p.q50.values[:168],label="Median",lw=1)
    a[0].legend(ncol=3)
    a[0].set(xlabel="First 168 hours",ylabel="EUR/MWh")
    cal=table("final_test_calibration")
    for ax,dim in zip(a[1:3],["month","horizon"]):
        z=cal[(cal.dimension==dim)&cal.calibrated].copy()
        z["group"]=z.group.astype(float)
        z.pivot(index="group",columns="level",values="coverage").plot(ax=ax,marker=".")
        ax.set(xlabel=dim,ylabel="Coverage",ylim=(0,1.02))
    z=table("final_quantiles")
    a[3].plot(z.q,z.empirical,"o-")
    a[3].plot([0,1],[0,1],"k:")
    a[3].set(xlabel="Nominal quantile",ylabel="Empirical frequency")
    finish("uncertainty","P09 · marginal prediction intervals with frozen calibration")
    fig,a=canvas()
    for i,k in enumerate(["fixed","persistence","point","uncertainty"]):
        a[0].step(range(24),d[k].values[:24]+1.3*i,label=k,where="mid")
    a[0].set_yticks([0,1.3,2.6,3.9],["fixed","persistence","point","uncertainty"])
    a[0].set(xlabel="First local day · each step 1 MW",title="Hypothetical schedules")
    costs=daily[daily.fee==0].pivot(index="forecast_origin",columns="policy",values="cost")
    (costs.cumsum()/1000).plot(ax=a[1])
    a[1].set(xlabel="Origin",ylabel="Cumulative hypothetical cost · € thousands")
    table("final_alerts").pivot(index="fn_cost",columns="policy",values="loss").plot.bar(ax=a[2],rot=0)
    a[2].set(xlabel="Miss penalty · false alarm = 1",ylabel="Loss units")
    a[2].legend(ncol=2)
    table("final_monthly_costs").query("fee==0 and policy in ['point','uncertainty']").pivot(index="month",columns="policy",values="difference").plot.bar(ax=a[3],rot=0)
    a[3].set(xlabel="Delivery month",ylabel="Cost minus fixed · EUR")
    finish("utility","Hypothetical load flexibility · hindsight oracle is unattainable")


if __name__=="__main__":
    draw()
