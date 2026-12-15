import json

import numpy as np
import pandas as pd

from energy_ml.datasets.hourly import BERLIN, G, R
from energy_ml.features.origins import POLICY, Features, H, eligible
from energy_ml.validation.silver import digest

TARGETS = ["load", "wind", "solar"]


def split(track, local):
    val = "2024-10-01" if track == "C" else "2024-01-01"
    return np.select(
        [local.year >= 2025, local >= pd.Timestamp(val, tz=BERLIN)],
        ["locked", "validation"],
        "train",
    )


def purged(d, cutoff):
    return (
        d[eligible(d.index, cutoff)]
        .groupby("forecast_origin", group_keys=False)
        .filter(
            lambda group: (
                len(group)
                == (
                    group.delivery_local.iloc[0].normalize()
                    + pd.DateOffset(days=1)
                    - group.delivery_local.iloc[0].normalize()
                )
                / H
            )
        )
    )


def build():
    h = pd.read_parquet(G / "hourly.parquet")
    t = h.index
    base = Features(t)
    base.calendar()
    base.history(h)
    hist = pd.DataFrame(base.data, index=t, dtype="float32")
    registry = base.registry.copy()
    manifest = {
        "version": "v1",
        "upstream": digest(R.parent / "data_audit/dataset_manifest.json"),
        "hourly": digest(G / "hourly.parquet"),
        "tracks": {},
    }
    for track in "ABC":
        x = hist.copy()
        vt = None
        if track != "A":
            f = Features(t)
            vt = f.weather("ERA5" if track == "B" else "GFS_day1")
            registry.extend(f.registry)
            x = x.join(pd.DataFrame(f.data, index=t, dtype="float32"))
        good = x.notna().all(axis=1).groupby(base.o).transform("all")
        local = t.tz_convert(BERLIN)
        if track == "C":
            good &= local >= pd.Timestamp("2024-02-01", tz=BERLIN)
        d = x.loc[good].copy()
        d["forecast_origin"] = base.o[good]
        d["delivery_local"] = local[good]
        d["split"] = split(track, local[good])
        d["track"] = track
        d["quality"] = "complete_snapshot_unverified"
        d["availability"] = POLICY[track]
        if vt is not None:
            d["weather_valid_utc"] = vt[good]
        train = d[d.split == "train"]
        val = d[d.split == "validation"]
        # Drop the entire last training day if any of its labels are unavailable.
        kept = purged(train, val.forecast_origin.min())
        d = d[~d.index.isin(train.index.difference(kept.index))]
        schedule = (
            d.groupby(["split", "forecast_origin"])
            .apply(
                lambda g: pd.Series(
                    {
                        "first": str(g.index.min()),
                        "last": str(g.index.max()),
                        "n": len(g),
                    }
                )
            )
            .reset_index()
        )
        info = {
            "features": len(x.columns),
            "samples": d.split.value_counts().to_dict(),
            "origins": schedule.to_dict("records"),
            "files": {},
        }
        for k in TARGETS + ["price"]:
            table = d.assign(target=h[k].reindex(d.index))
            if k != "price":
                table["operator"] = h[k + "_da"].reindex(d.index)
            path = G / f"{track}_{k}.parquet"
            table.to_parquet(path, compression="zstd")
            info["files"][k] = {"sha256": digest(path), "shape": list(table.shape)}
        manifest["tracks"][track] = info
        print(track, info["features"], info["samples"], flush=True)
    pd.DataFrame(registry).to_csv(R / "feature_registry.csv", index=False)
    (R / "split_manifest.json").write_text(json.dumps(manifest, default=str, indent=1))


if __name__ == "__main__":
    build()
