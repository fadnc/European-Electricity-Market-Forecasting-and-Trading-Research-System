import json
import numpy as np
import pandas as pd
import pytest
from energy_ml.evaluation.lock import (C, A, OLD, OUT, R, GRID, V, plan, protocol, digest)
from energy_ml.evaluation.locked_scores import read
from energy_ml.evaluation.predict_locked import calibrated
from energy_ml.backtesting.utility import decide, cost, allocate
from energy_ml.features.origins import origins


@pytest.fixture(scope="module")
def sealed():
    if not V.exists():
        pytest.skip("local locked artifacts required")
    return read()


def test_frozen():
    assert plan()["protocol"] == protocol()
    assert C["test_results"] is None


def test_models(sealed):
    m = json.loads((R/"final_test_manifest.json").read_bytes())
    for name, meta in C["models"].items():
        assert digest(A/(name+".pkl")) == meta["artifact_sha256"]
    for meta in plan()["standalone"].values():
        assert digest(OLD/(meta["id"]+".pkl")) == meta["hash"]
    for name, meta in m["upstream"].items():
        assert digest(OUT/f"upstream_{name}.pkl") == meta["hash"]
        assert pd.Timestamp(meta["train_end"]) + pd.Timedelta(hours=4) <= origins(GRID).min()


def test_grid(sealed):
    x,p,y,d = sealed
    assert all(f.index.equals(GRID) for f in sealed)
    assert (origins(GRID)==p.forecast_origin).all()
    assert (x.train_end + pd.Timedelta(hours=4) <= p.forecast_origin).all()
    np.testing.assert_allclose(x.pred_residual,x.pred_load-x.pred_wind-x.pred_solar)
    row = pd.read_csv(R/"final_test_leaderboard.csv").iloc[0]
    e = p.P03_36m-y.price
    assert np.allclose([row.mae,row.rmse,row.bias],[e.abs().mean(),np.sqrt((e**2).mean()),e.mean()])


def test_intervals(sealed):
    p=sealed[1]
    q=[5,10,25,50,75,90,95]
    raw=p[[f"q{i}_P09" for i in q]].to_numpy()
    for k,v in calibrated(raw).items():
        np.testing.assert_allclose(p[k],v)
    for cols in [[f"q{i}" for i in q],"lo90 lo80 lo50 q50 hi50 hi80 hi90".split()]:
        assert (np.diff(p[cols],axis=1)>=0).all()


def test_schedule(sealed):
    x,p,y,d=sealed
    f=p["forecast_origin price_day1 P03_36m lo80 hi80 negative".split()]
    args=plan(),C["event_rules"][0]["threshold"]
    pd.testing.assert_frame_equal(decide(f,*args),d)
    for bad in [f.assign(actual=y.price), f.iloc[1:]]:
        with pytest.raises(ValueError):
            decide(bad,*args)
    s=d["point persistence uniform uncertainty fixed".split()]
    assert s.min().min()>=0 and s.max().max()<=1
    assert np.allclose(s.groupby(d.forecast_origin).sum(),6)
    assert set(d.groupby("forecast_origin").size())=={23,24,25}


def test_settlement():
    assert cost(1,np.array([-20]),5)[0]==-15
    assert allocate(np.ones(3),2,1).tolist()==[1,1,0]
    with pytest.raises(ValueError):
        allocate(np.ones(3),4,1)
