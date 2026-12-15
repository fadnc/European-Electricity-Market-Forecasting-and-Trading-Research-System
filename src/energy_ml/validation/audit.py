"""Deterministic audit, run via scripts/audit.py or the notebook."""
import json
import duckdb
import pandas as pd
from .silver import REPORT, OUT, BERLIN, digest


def audit():
    records = json.loads((REPORT/"dataset_manifest.json").read_text())
    files = [r["silver"] for r in records if "silver" in r]
    paths = sorted(OUT.glob("*.parquet"))
    assert {f["path"] for f in files} == {p.as_posix() for p in paths}
    for f in files:
        assert digest(OUT / f["path"].split("/")[-1]) == f["sha256"]
    db = duckdb.connect(config={"threads":2,"memory_limit":"2GB"})
    db.execute("set timezone='UTC'")
    db.execute("set enable_progress_bar=false")
    db.execute("create view v as select *, delivery_time_utc as t from read_parquet('data/silver/*.parquet')")
    def q(sql):
        return db.sql(sql).df()
    schema = q("describe select * exclude(t) from v")[["column_name","column_type"]]
    mismatches = q("""select count(*) filter(where t != event_time_utc or t != delivery_local or t is null) as clock_errors,
        count(available_at_utc) as available, count(forecast_issue_time_utc) as issued,
        count(revision_id) as revisions from v""")
    detail = q("""select source,variable,zone,site,unit,minutes,
        min(t) as first_slot,max(t) as last_slot,min(t) filter(where value is not null) as first_value,
        max(t) filter(where value is not null) as last_value,
        count(*) as n,count(*)-count(value) as missing,
        count(*)-count(distinct t) as duplicates,
        (epoch(max(t))-epoch(min(t)))::bigint//(minutes*60)+1-count(distinct t) as gaps,
        min(value) as low,avg(value) as mean,max(value) as high,
        count(*) filter(where not isfinite(value) or (unit in ('MWh','MW','m/s','W/m²') and value<0)
          or (unit='°' and value not between 0 and 360)
          or (unit='°C' and value not between -60 and 60)
          or (unit='m/s' and value>100) or (unit='W/m²' and value>1600)
          or (variable like 'load%' and value<=0)) as flagged
        from v group by source,variable,zone,site,unit,minutes order by 1,2,4,first_slot""")
    detail.to_csv(REPORT/"series_quality.csv",index=False)
    assert detail.n.sum()==sum(f["rows"] for f in files)
    overview = detail.groupby(["source","variable","unit","minutes"],as_index=False).agg(
        n=("n","sum"),missing=("missing","sum"),duplicates=("duplicates","sum"),
        gaps=("gaps","sum"),flagged=("flagged","sum"),low=("low","min"),high=("high","max"),
        first=("first_value","min"),last=("last_value","max"))
    overview.to_csv(REPORT/"coverage.csv",index=False)
    prices = q("select t, minutes, value from v where variable='day_ahead_price' order by t")
    prices.index = pd.DatetimeIndex(prices.t).tz_convert(BERLIN)
    prices["hours"] = prices.minutes/60
    prices["negative_hours"] = prices.hours.where(prices.value<0,0)
    annual = prices.groupby([prices.index.year,"minutes"]).agg(
        slots=("value","size"),minimum=("value","min"),maximum=("value","max"),
        negative_hours=("negative_hours","sum"),hours=("hours","sum"))
    extremes = pd.concat([prices.nsmallest(5,"value"),prices.nlargest(5,"value")])[["t","value"]]
    daily = prices.groupby(prices.index.date).hours.sum()
    dst = daily[daily!=24]
    load = q("""select t,variable,value*4 as mw from v where source='SMARD'
       and variable in ('load','wind_onshore','wind_offshore','solar')""").pivot(index="t",columns="variable",values="mw")
    load.index = load.index.tz_convert(BERLIN)
    load["wind"] = load.wind_onshore+load.wind_offshore
    dist = load.describe(percentiles=[.01,.5,.99]).round(2)
    comparison = q("""select a.variable,count(*) as matched,count(a.value-b.value) as paired,
        round(avg(abs(4*a.value-b.value)),3) as mean_abs_difference_mw
        from v a join v b using (t,variable) where a.source='SMARD' and b.source='Energy-Charts'
        group by 1 order by 1""")
    overlap = q("""select source,year(t) as utc_year,count(distinct t) as hours_present
        from v where minute(t)=0 and value is not null and year(t) between 2019 and 2025
        and (source!='Energy-Charts' or variable='day_ahead_price')
        group by all""").pivot(index="source",columns="utc_year",values="hours_present").fillna(0)
    monthly = q("""select source,variable,date_trunc('month',t) as month,
        count(value)/count(*) as fraction from v group by all order by month""")
    monthly.to_csv(REPORT/"monthly.csv",index=False)
    weather = q("""select year(t) as utc_year,
        count(*) as hourly_grid,
        count(*) filter(where populated=30) as complete_weather_hours
        from (select t,count(value) as populated from v where source='GFS_day1' group by t)
        group by 1 order by 1""")
    db.close()
    totals = dict(rows=int(detail.n.sum()),missing=int(detail.missing.sum()),
                  duplicates=int(detail.duplicates.sum()),gaps=int(detail.gaps.sum()),
                  flagged=int(detail.flagged.sum()),files=len(files),responses=len(records),
                  bronze_bytes=sum(p.stat().st_size for p in OUT.with_name("bronze").glob("*") if p.is_file()),
                  silver_bytes=sum(f["bytes"] for f in files),
                  negative_slots=int((prices.value<0).sum()),negative_hours=float(prices.negative_hours.sum()),
                  price_only_instants=len(prices.index.difference(load.index)),
                  load_days_by_quarters=load.groupby(load.index.date).size().value_counts().to_dict())
    sections = {"Dimensions and storage":json.dumps(totals,indent=2),"Schema":schema,
        "Time checks and populated provenance fields":mismatches,"Series summary":overview,
        "DE-LU prices by local year and interval length":annual,"Lowest and highest prices in EUR/MWh":extremes,
        "Local days with nonstandard duration in hours":dst,"SMARD distributions in average MW":dist,
        "Coincident German quarter-hours across providers":comparison,"UTC hour marks with a non-null series":overlap,
        "GFS day-one hours with all five fields at all six points":weather}
    with (REPORT/"02_data_quality_report.md").open("w",encoding="utf8") as out:
        print("# Phase 1 data quality\n",file=out)
        print("Use SMARD as the German reference. Onshore wind and solar differ across providers even after unit alignment. Keep provider series separate. Check [source feasibility](01_source_feasibility.md) before any join. The stitched archive lacks run identifiers and can contain historical backfills. No silver series has proven historical release times.\n",file=out)
        print("Counts include parallel providers and explicit null slots. Samples and metadata probes are excluded. See [series_quality.csv](series_quality.csv) for site-level limits and [monthly.csv](monthly.csv) for coverage. Gaps count absent timestamps between endpoints per source, variable, site and cadence. Missing counts refer to null cells on returned grids. A complete grid can contain no usable values.\n",file=out)
        print("Screening flags nonfinite values, negative production, wind speed or radiation, nonpositive load, direction outside 0–360 degrees, temperature outside ±60 C, wind above 100 m/s or radiation above 1600 W/m². These are review thresholds. No rows were clipped. Delivery-local is a Berlin-aware Parquet timestamp. UTC is used for equality. German quarter-hour MWh are multiplied by four only for comparison with average MW. Differences can reflect scope or revisions. Energy-Charts overlap uses price only. UTC year counts reflect local market boundaries.\n",file=out)
        for title,table in sections.items():
            print("## "+title+"\n\n```text",file=out)
            print(table if isinstance(table,str) else table.to_string(),file=out)
            print("```\n",file=out)
    return sections, (monthly, overview, load, prices, overlap)

