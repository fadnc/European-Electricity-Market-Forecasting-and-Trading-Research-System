"""Attach measured coverage to the source registry."""
import csv
import json
from pathlib import Path
import pandas as pd

base = Path("reports/data_audit")
records = json.loads((base/"dataset_manifest.json").read_text())
urls = {i["name"]:i["request"]["url"] for i in records}
summary = pd.read_csv(base/"coverage.csv")
fields = ["source","endpoint","variable","zone","unit","minutes","coverage","authentication","license",
          "publication","issue","revisions","access","rows","nulls","gaps","duplicates"]


def external(name,key,variable,zone,unit,cadence,coverage,auth,license,access,issue="unknown"):
    writer.writerow([name,urls.get(key,key),variable,zone,unit,cadence,coverage,auth,license,
                     "unverified",issue,"unverified",access,"unknown","unknown","unknown","unknown"])


with (base/"source_inventory.csv").open("w",newline="",encoding="utf8") as out:
    writer = csv.writer(out)
    writer.writerow(fields)
    for r in summary.itertuples():
        if r.source=="SMARD":
            key,area = "smard_load_sample","DE"
        elif r.source=="Energy-Charts":
            key = "probe_"+({"day_ahead_price":"price","physical_flow":"flow"}.get(
                r.variable,r.variable[:-3] if r.variable.endswith("_da") else "power"))
            area = "DE-LU" if key=="probe_price" else "DE"
        else:
            key = "probe_"+{"GFS_day1":"previous","ERA5":"era5","stitched":"stitched"}[r.source]
            area = "Six points across Germany and North Sea"
        writer.writerow([r.source,urls[key],r.variable,area,r.unit,r.minutes,str(r.first)+" to "+str(r.last),
                         "public","CC BY 4.0 (see provider conditions)","unknown","unknown",
                         "snapshot only","downloaded",r.n,r.missing,r.gaps,r.duplicates])
    external("ENTSO-E","https://web-api.tp.entsoe.eu/api","load and forecasts; generation; prices; flows",
             "Europe by domain","MW or EUR/MWh","product dependent","not measured","token","reuse list by item","401 load query")
    external("OPSD","probe_opsd","load, generation, forecasts, prices","Europe","MW and EUR/MWh","15/30/60",
             "2014-12-27 to 2020-09-30 package","public","upstream rights vary","metadata only")
    external("CDS ERA5","probe_cds","temperature, wind, radiation","global","K, m/s, J/m²","60",
             "1940 onward","CDS token and licence","CC BY 4.0","process metadata only")
    external("DWD","probe_dwd","NWP directory","Germany and Europe","varies","varies","unverified",
             "public listing","verify product attribution","index only; legacy ICON-EU URL returned 404")
    external("NOAA GFS","probe_noaa","forecast file index","global","GRIB metadata","24h lead",
             "2024-01-01 00 UTC tested","public","NOAA open data, verify notices","index only","cycle known")
    external("Open-Meteo IFS","probe_ifs_run","temperature wind radiation","six points","C, m/s, degrees, W/m²",
             "60","2024-06-01 00 UTC tested","public","CC BY 4.0","single run probe; hindcast risk","initialization only")
    for model in ("icon_eu","icon_global","ecmwf_ifs025"):
        external("Open-Meteo "+model,"probe_"+model,"day-one weather","six points","C, m/s, degrees, W/m²",
                 "60","January 2024","public","CC BY 4.0","incomplete sample only")

