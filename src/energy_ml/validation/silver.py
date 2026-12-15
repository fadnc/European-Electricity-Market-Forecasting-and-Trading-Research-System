"""Normalize immutable receipts in bounded batches. No imputation or vintage inference."""
from hashlib import sha256
from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from energy_ml.ingestion.acquire import unpack, WX, validate
from energy_ml.ingestion.cache import ROOT
from energy_ml.ingestion.smard import parse

OUT = Path("data/silver")
REPORT = Path("reports/data_audit")
BERLIN = "Europe/Berlin"
SITES = ["north","coast","east","central","south","offshore"]
SOURCES = {"previous":"GFS_day1","era5":"ERA5","stitched":"stitched"}


def smard_rows(kind, raw):
    names, rows = parse(kind, raw)
    frame = pd.DataFrame(rows,columns=["start","end",*names])
    times = pd.DatetimeIndex(pd.to_datetime(frame.start,format="%b %d, %Y %I:%M %p"))
    t = times.tz_localize(BERLIN, ambiguous="infer").tz_convert("UTC")
    for key in names:
        v = frame[key].str.replace(",","",regex=False).replace({"-":None,"":None})
        yield key, "", t, frame.start, v, "MWh"


def batches(name, raw):
    if name.startswith("smard_"):
        yield from smard_rows(name[6:-5], raw)
        return
    kind = name[:-11]
    validate(kind,raw)
    for key, site, times, values, unit in unpack(kind,json.loads(raw)):
        if kind in WX:
            t = pd.to_datetime(times,utc=True)
            site = SITES[int(site)]
        else:
            t = pd.to_datetime(times,unit="s",utc=True)
        yield key, site, t, times, values, unit


def normalized(name, row):
    key,site,t,native,values,unit = row
    source = "SMARD" if name.startswith("smard_") else SOURCES.get(name[:-11],"Energy-Charts")
    if not t.is_unique or not t.is_monotonic_increasing:
        raise ValueError(name+" repeated or unordered instants")
    minutes = int((t[1:]-t[:-1]).min().total_seconds()/60)
    if minutes not in (15,60):
        raise ValueError((name,minutes))
    zone = "DE-LU" if key=="day_ahead_price" else ("DE-grid" if source in SOURCES.values() else "DE")
    df = pd.DataFrame(dict(event_time_utc=t,delivery_time_utc=t,delivery_local=t.tz_convert(BERLIN),
                           native_time=pd.Series(native,dtype="string"),zone=zone,variable=key,
                           value=pd.Series(values,dtype="float64"),unit=unit,source=source,site=site,
                           revision_id=pd.Series(pd.NA,index=range(len(t)),dtype="string"),
                           minutes=minutes,raw_id=name))
    for col in ("available_at_utc","forecast_issue_time_utc"):
        df[col] = pd.Series(pd.NaT,index=df.index,dtype="datetime64[us, UTC]")
    df["quality_flag"] = np.where(df.value.isna(),"missing","vintage_unknown")
    return df


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build(resume=False):
    OUT.with_name("gold").mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    records = []
    manifest = REPORT/"dataset_manifest.json"
    previous = {r["name"]:r for r in json.loads(manifest.read_text())} if resume and manifest.exists() else {}
    for receipt in sorted(ROOT.glob("*.json")):
        info = json.loads(receipt.read_text())
        name = info["name"]
        raw = receipt.with_suffix(".raw").read_bytes()
        if sha256(raw).hexdigest()!=info["sha256"]:
            raise ValueError("checksum "+name)
        records.append(info)
        if not re.search(r"^smard_.*_20\d\d$|_20\d\d-(01|07|10)-01$",name):
            continue
        path = OUT/(name+".parquet")
        old = previous.get(name, {})
        if old.get("sha256")==info["sha256"] and path.exists() and old.get("silver",{}).get("sha256")==digest(path):
            info["silver"] = old["silver"]
            continue
        tmp = path.with_suffix(".partial")
        writer = None
        try:
            for row in batches(name,raw):
                table = pa.Table.from_pandas(normalized(name,row),preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(tmp,table.schema,compression="zstd")
                writer.write_table(table)
        finally:
            if writer:
                writer.close()
        tmp.replace(path)
        info["silver"] = dict(path=path.as_posix(),rows=pq.read_metadata(path).num_rows,
                              bytes=path.stat().st_size,sha256=digest(path))
    (REPORT/"dataset_manifest.json").write_text(json.dumps(records,indent=2))
    print(sum(r.get("silver",{}).get("rows",0) for r in records),"rows")


if __name__=="__main__":
    import sys
    build("--resume" in sys.argv)

