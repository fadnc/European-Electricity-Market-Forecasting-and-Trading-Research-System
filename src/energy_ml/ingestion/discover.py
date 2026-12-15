"""Public access checks. Never pass credentials through this module."""
from concurrent.futures import ThreadPoolExecutor
from .cache import fetch, log

DATES = dict(start_date="2024-01-01", end_date="2024-01-31")
WEATHER = dict(latitude="54.2,53.6,52.4,50.9,48.3,54.5",
               longitude="9.6,8.6,12.7,10.4,11.5,6.4",
               cell_selection="nearest",
               wind_speed_unit="ms", timezone="GMT")
FIELDS = "temperature_2m,wind_speed_10m,wind_speed_100m,wind_direction_100m,shortwave_radiation"
PREV = "https://previous-runs-api.open-meteo.com/v1/forecast"
ERA = "https://archive-api.open-meteo.com/v1/archive"
FLOW = "https://api.energy-charts.info/cbpf"
SOURCES = {
    "noaa": ("https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/gfs.t00z.pgrb2.0p25.f024.idx", {}),
    "ifs_run": ("https://single-runs-api.open-meteo.com/v1/forecast",
                dict(**WEATHER, models="ecmwf_ifs", hourly=FIELDS, run="2024-06-01T00:00")),
    "entsoe": ("https://web-api.tp.entsoe.eu/api", dict(documentType="A65", processType="A16",
              outBiddingZone_Domain="10Y1001A1001A82H", periodStart="202401010000", periodEnd="202402010000")),
    "cds": ("https://cds.climate.copernicus.eu/api/retrieve/v1/processes/reanalysis-era5-single-levels", {}),
    "opsd": ("https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json", {}),
    "dwd": ("https://opendata.dwd.de/weather/nwp/", {}),
    "stitched": ("https://historical-forecast-api.open-meteo.com/v1/forecast",
                 dict(**WEATHER, **DATES, hourly=FIELDS)),
    "previous": (PREV, dict(**WEATHER, **DATES, hourly=",".join(x+"_previous_day1" for x in FIELDS.split(",")), models="gfs_global")),
    "era5": (ERA, dict(**WEATHER, **DATES, hourly=FIELDS, models="era5")),
    "flow": (FLOW, dict(country="de", start="2024-01-01", end="2024-01-31")),
    "price": ("https://api.energy-charts.info/price", dict(bzn="DE-LU",start="2024-01-01",end="2024-01-31")),
}
for model in ("icon_eu","icon_global","ecmwf_ifs025"):
    SOURCES[model] = (PREV, dict(SOURCES["previous"][1], models=model))
for product in ("previous","stitched"):
    endpoint, request = SOURCES[product]
    SOURCES[product+"early"] = (endpoint, dict(request,start_date="2021-12-01",end_date="2021-12-31"))


def probe(item):
    name, (url, params) = item
    try:
        raw = fetch("probe_"+name, url, params)
        print(name, len(raw), raw[:145], flush=True)
    except Exception as e:
        log(name=name, error=type(e).__name__)
        print(name, str(e)[:130], getattr(e, "response", None) is not None and e.response.content[:155], flush=True)


if __name__ == "__main__":
    fetch("ec_schema","https://api.energy-charts.info/openapi.json")
    url, params = SOURCES["previous"]
    fetch("previous_2024-02-01",url,dict(params,start_date="2024-02-01",end_date="2024-02-29"))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(probe, SOURCES.items()))


