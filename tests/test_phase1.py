import json
from types import SimpleNamespace
from pathlib import Path

import pytest
import pandas as pd

from energy_ml.ingestion import cache
from energy_ml.ingestion.acquire import validate, unpack
from energy_ml.validation.silver import normalized, BERLIN, smard_rows


def test_cache_retry_and_corruption(monkeypatch,tmp_path):
    monkeypatch.setattr(cache,"ROOT",tmp_path)
    monkeypatch.setattr(cache,"LOG",tmp_path/"log")
    waits = []
    monkeypatch.setattr(cache.time,"sleep",waits.append)
    responses = iter([SimpleNamespace(status_code=s,headers={"Retry-After":"60"},content=b"abc",
                                      raise_for_status=lambda:None) for s in [429,200]])
    monkeypatch.setattr(cache.local,"http",SimpleNamespace(request=lambda *a,**kw:next(responses)),raising=False)
    assert cache.fetch("test","https://example.org")==b"abc"
    assert waits==[60]
    assert cache.fetch("test","https://example.org")==b"abc"
    (tmp_path/"test.raw").write_bytes(b"bad")
    with pytest.raises(ValueError):
        cache.fetch("test","https://example.org")


@pytest.mark.parametrize("times",[[0,0],[900,0],[0]])
def test_bad_grid(times):
    with pytest.raises(ValueError):
        validate("price",json.dumps(dict(unix_seconds=times,unit="EUR/MWh",price=[0,1])))


def test_keep_negative_and_null():
    times = pd.date_range("2025-10-01",periods=2,freq="15min",tz="UTC")
    d = normalized("price_2025-10-01",("day_ahead_price","",times,["a","b"],[-10,None],"EUR/MWh"))
    assert d.value[0]==-10 and d.quality_flag[1]=="missing"
    assert d[["available_at_utc","forecast_issue_time_utc","revision_id"]].isna().all().all()
    assert set(d.zone)=={"DE-LU"}


def test_wrong_vintage():
    with pytest.raises(ValueError):
        list(unpack("solar",dict(forecast_type="intraday",unix_seconds=[])))


@pytest.mark.parametrize("day,n",[("2024-03-31",92),("2024-10-27",100)])
def test_berlin_folds(day,n):
    t = pd.date_range(day,periods=n,freq="15min",tz=BERLIN)
    raw = "Start;End;grid load [MWh]\n"+"".join(x.strftime("%b %d, %Y %I:%M %p")+";;1\n" for x in t)
    parsed = next(smard_rows("load",raw.encode()))[2]
    assert (parsed==t.tz_convert("UTC")).all()


@pytest.mark.skipif(not Path("data/bronze/probe_price.raw").exists(),reason="requires acquired data")
def test_acquired_grids():
    from energy_ml.ingestion.acquire import POWER,WX
    for kind in ("price","power","flow",*POWER,*WX):
        validate(kind,Path(f"data/bronze/probe_{kind}.raw").read_bytes(),True)
    for year in range(2019,2026):
        for kind in ("load","load_da","generation","generation_da"):
            assert Path(f"data/bronze/smard_{kind}_{year}.raw").exists()


@pytest.mark.skipif(not Path("data/silver/price_2019-01-01.parquet").exists(),reason="requires local audit")
def test_audit_reconciles():
    import csv
    from energy_ml.validation.silver import REPORT, OUT, digest
    records = json.loads((REPORT/"dataset_manifest.json").read_text())
    paths = set()
    for record in records:
        assert digest(Path("data/bronze")/(record["name"]+".raw"))==record["sha256"]
        if "silver" in record:
            path = Path(record["silver"]["path"])
            assert digest(path)==record["silver"]["sha256"]
            paths.add(path)
    assert paths==set(OUT.glob("*.parquet"))
    total = sum(r.get("silver",{}).get("rows",0) for r in records)
    with (REPORT/"source_inventory.csv").open(encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f) if r["access"]=="downloaded"]
    assert sum(int(r["rows"]) for r in rows)==total
    assert all(int(r["duplicates"])==int(r["gaps"])==0 for r in rows)
    nb = json.loads(Path("notebooks/01_data_audit.ipynb").read_text(encoding="utf8"))
    outputs = [o for c in nb["cells"] for o in c.get("outputs",[])]
    assert all(o["output_type"]!="error" for o in outputs)
    assert str(total) in json.dumps(outputs)
    assert sum("image/png" in o.get("data",{}) for o in outputs)==9

