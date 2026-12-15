"""Figures derived only from audited native tables."""
import matplotlib.pyplot as plt
import numpy as np
from .silver import REPORT


def figures(monthly, overview, load, prices, overlap):
    dest = REPORT/"figures"
    dest.mkdir(exist_ok=True)
    paths = []
    plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.titleweight":"bold","axes.titlelocation":"left"})
    def save(name, title, ylabel=""):
        ax.set_title(title,pad=14)
        ax.set_ylabel(ylabel)
        fig.tight_layout()
        path = dest/(name+".png")
        fig.savefig(path,dpi=135)
        paths.append(path)
        plt.close(fig)

    fig,ax = plt.subplots(figsize=(11,8))
    matrix = monthly.pivot(index=["source","variable"],columns="month",values="fraction")
    im = ax.imshow(matrix,aspect="auto",vmin=0,vmax=1,cmap="viridis",interpolation="nearest")
    ax.set_yticks(range(len(matrix)),[" / ".join(x) for x in matrix.index],fontsize=8)
    ticks = [i for i,t in enumerate(matrix.columns) if t.month==1]
    ax.set_xticks(ticks,[matrix.columns[i].year for i in ticks])
    fig.colorbar(im,ax=ax,label="Share populated",shrink=.6)
    save("01_coverage","Monthly availability by provider and variable · UTC")
    fig,ax = plt.subplots(figsize=(10,8))
    ax.barh(range(len(overview)),100*overview.missing/overview.n,color="#b14532")
    ax.set_yticks(range(len(overview)),overview.source+" / "+overview.variable+" / "+overview.minutes.astype(str)+"m",fontsize=8)
    ax.set_xlim(0,100)
    save("02_missing","Null values as a percentage of returned slots")
    for key, name, title in [("load","03_load","German grid load"),("wind","04_wind","German wind generation")]:
        fig,ax = plt.subplots(figsize=(10,3))
        x = load[key].resample("D").mean()/1000
        ax.plot(x.index,x,color="#007a78",lw=.7)
        save(name,title+" · daily mean of available quarters","GW")
    fig,ax = plt.subplots(figsize=(10,3))
    ax.plot(prices.index,prices.value,color="#2a5786",lw=.3)
    ax.axhline(0,color="black",lw=.6)
    save("05_price","DE-LU day-ahead clearing prices · native intervals","EUR/MWh")
    fig,ax = plt.subplots(figsize=(9,3))
    ax.hist(prices.value,bins=130,weights=prices.hours,log=True,color="#2a5786")
    ax.axvline(0,color="#b14532")
    save("06_distribution","Delivery duration by price bin · EUR/MWh","Hours (log scale)")
    for index, name, title in [(load.index.hour,"07_daily","Local hour"),(load.index.month,"08_seasonal","Local month")]:
        fig,ax = plt.subplots(figsize=(8,3))
        (load[["load","wind","solar"]].groupby(index).mean()/1000).plot(ax=ax,marker=".",color=["#2a5786","#007a78","#d4820d"])
        ax.set_xlabel(title)
        save(name,"Mean German load and generation · Europe/Berlin","GW")
    fig,ax = plt.subplots(figsize=(9,3))
    ax.imshow(overlap,aspect="auto",cmap="Blues",vmin=0,vmax=8800)
    for i,j in np.ndindex(overlap.shape):
        x = int(overlap.iloc[i,j])
        ax.text(j,i,str(x),ha="center",va="center",color="white" if x>5000 else "black")
    ax.set_xticks(range(len(overlap.columns)),overlap.columns)
    ax.set_yticks(range(len(overlap)),overlap.index)
    save("09_overlap","UTC hour marks with any value · Energy-Charts uses price only")
    return paths

