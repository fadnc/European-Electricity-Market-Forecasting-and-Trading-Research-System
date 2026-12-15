"""German TSO aggregates, original interval energy. Jan 1 midnight is CET."""
import csv
import io
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from .cache import fetch, log

URL = "https://www.smard.de/nip-download-manager/nip/download/market-data"
GROUPS = {
    "load": {5000410:"load"},
    "load_da": {6000411:"load_da"},
    "generation": {1004067:"wind_onshore",1001225:"wind_offshore",1004068:"solar"},
    "generation_da": {2000123:"wind_onshore_da",2003791:"wind_offshore_da",2000125:"solar_da"}
}
HEADERS = {"wind_onshore":"wind onshore", "wind_offshore":"wind offshore",
           "solar":"photovoltaics", "load":"load"}


def parse(kind, raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    fields = next(reader)
    names = []
    for field in fields[2:]:
        match = [k for k in GROUPS[kind].values() if HEADERS[k.removesuffix("_da")] in field.lower()]
        if len(match)!=1 or "[MWh]" not in field:
            raise ValueError(fields)
        names.extend(match)
    if set(names)!=set(GROUPS[kind].values()):
        raise ValueError(fields)
    return names, list(reader)


def download(kind, year, sample=False):
    def stamp(y, m):
        return int(datetime(y,m,1,tzinfo=timezone(timedelta(hours=1))).timestamp()*1000)
    form = dict(format="CSV",moduleIds=list(GROUPS[kind]),region="DE",
                timestamp_from=stamp(year,1),timestamp_to=stamp(year,2) if sample else stamp(year+1,1),
                type="discrete",language="en")
    name = "smard_"+kind+("_sample" if sample else "_"+str(year))
    raw = fetch(name, URL, body={"request_form":[form]})
    names, rows = parse(kind,raw)
    print(name,names,len(rows),rows[0],rows[-1],flush=True)
    if sample and (len(rows) not in (2976,2977) or len(set(r[0] for r in rows))!=len(rows)):
        raise ValueError("sample grid")


def run(kind):
    download(kind,2024,True)
    ok = True
    for year in range(2019,2026):
        try:
            download(kind,year)
        except Exception as e:
            ok = False
            log(name=kind,year=year,error=repr(e)[:250])
    return ok


if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        if not all(list(pool.map(run,GROUPS))):
            raise SystemExit("Incomplete SMARD exports. Retry to resume.")

