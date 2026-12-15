"""Run from repository root. Validate January separately for each feed."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
import sys
from .cache import fetch, log
from .discover import SOURCES

EC = "https://api.energy-charts.info/"
POWER = ["load", "wind_onshore", "wind_offshore", "solar"]
WX = ("era5", "previous", "stitched")
SOURCES["power"] = (EC+"public_power", dict(country="de", start="2024-01-01", end="2024-01-31"))
for k in POWER:
    SOURCES[k] = (EC+"public_power_forecast", dict(country="de", start="2024-01-01",
                  end="2024-01-31", production_type=k, forecast_type="day-ahead"))


def unpack(kind, data):
    if kind in WX:
        if len(data) != 6:
            raise ValueError("weather locations")
        for i, point in enumerate(data):
            if point["utc_offset_seconds"] != 0:
                raise ValueError("expected UTC")
            for key, values in point["hourly"].items():
                if key != "time":
                    yield key, str(i), point["hourly"]["time"], values, point["hourly_units"][key]
        return
    t = data["unix_seconds"]
    if kind == "price":
        if data["unit"].replace(" ", "") != "EUR/MWh":
            raise ValueError("price unit")
        yield "day_ahead_price", "", t, data["price"], "EUR/MWh"
    elif kind == "flow":
        for c in data["countries"]:
            yield "physical_flow", c["name"], t, c["data"], "GW"
    elif kind == "power":
        for c in data["production_types"]:
            key = c["name"].lower().replace(" ", "_")
            if key in POWER:
                yield key, "", t, c["data"], "MW"
    else:
        if data["forecast_type"] != "day-ahead" or data["production_type"] != kind:
            raise ValueError(data["forecast_type"])
        yield kind+"_da", "", t, data["forecast_values"], "MW"


def validate(kind, raw, sample=False):
    rows = list(unpack(kind, json.loads(raw)))
    if not rows or (kind == "power" and len(rows) != 4):
        raise ValueError("unexpected fields")
    for key, site, times, values, unit in rows:
        if len(times) != len(values) or len(set(times)) != len(times) or times != sorted(times):
            raise ValueError(key+" malformed grid")
        if sample and (len(times) not in (744,2976) or (kind != "previous" and not any(x is not None for x in values))):
            raise ValueError((key, site, len(times), values[:3]))
    if sample and kind == "previous" and not any(v is not None for v in rows[0][3]):
        raise ValueError("empty temperature")
    return len(rows), len(rows[0][2])


def get(kind, start=None, end=None):
    url, params = SOURCES[kind]
    name = "probe_"+kind
    if start:
        name = kind+"_"+str(start)
        dates = ("start_date","end_date") if kind in WX else ("start","end")
        params = {**params, dates[0]: str(start), dates[1]: str(end)}
    raw = fetch(name, url, params)
    print(name, validate(kind, raw, not start), flush=True)


def run(kind):
    try:
        get(kind)
    except Exception as e:
        print("sample error", kind, repr(e), flush=True)
        return False
    if "--full" not in sys.argv:
        return True
    ok = True
    first = {"previous":2021}.get(kind, 2019)
    for year in range(first, 2026):
        months = [1, 7] if kind in WX else [1]
        if year == 2025 and kind == "price":
            months.append(10)
        starts = [date(year, m, 1) for m in months] + [date(year+1, 1, 1)]
        for a,b in zip(starts, starts[1:]):
            try:
                get(kind, a, b-timedelta(days=1))
            except Exception as e:
                ok = False
                log(name=kind, start=str(a), error=repr(e)[:250])
                print(kind, a, repr(e)[:200], flush=True)
    return ok


if __name__ == "__main__":
    kinds = [x for x in sys.argv[1:] if not x.startswith("-")] or ["price","power",*POWER,"flow",*WX]
    with ThreadPoolExecutor(1) as pool:
        if not all(list(pool.map(run,kinds))):
            raise SystemExit("Incomplete acquisition. Retry to resume.")




