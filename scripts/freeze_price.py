"""Write once. Only uses development files."""

import hashlib
import json
from pathlib import Path

import pandas as pd

from energy_ml.datasets.price import MAN, SEED, A, R, data
from energy_ml.validation.silver import digest

CFG = Path("configs/final_evaluation.yaml")
DOC = Path("reports/research/final_evaluation_protocol.md")
RECEIPT = CFG.with_suffix(".sha256")


def fingerprint():
    return hashlib.sha256(
        b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in [CFG, DOC])
    ).hexdigest()


def freeze():
    if CFG.exists() or RECEIPT.exists():
        raise FileExistsError("v2 is immutable")
    t, _, c = data()
    events = pd.read_csv(
        R / "classification_leaderboard.csv", float_precision="round_trip"
    )
    best = events.loc[events.groupby("event").ap.idxmax()]
    cal = pd.read_csv(R / "calibration_results.csv", float_precision="round_trip")
    selected = (
        ["P03_36m", "P03_lgb", "P09_lgb"]
        + [r.event + "_" + r.model for r in best.itertuples()]
        + [f"q{i}_P09" for i in (5, 10, 25, 50, 75, 90, 95)]
    )
    settings = {}
    for name in selected:
        m = json.loads((A / (name + ".json")).read_text())
        settings[name] = {
            k: m[k] for k in ("parameters", "features", "train_n", "train_end")
        }
        settings[name]["artifact_sha256"] = digest(A / (name + ".pkl"))
    obj = dict(
        version="v2",
        seed=SEED,
        locked="2025 Europe/Berlin",
        test_results=None,
        schedule="11:00 Berlin D-1, observations after end + 3 hours",
        price_training="frozen, no price refit",
        point="P03_36m",
        window="2021-01-01 to 2023-12-30",
        baselines=["price_day1", "price_day7"],
        event_rules=best[["event", "model", "threshold", "limit"]].to_dict("records"),
        events="negative < 0, high > limit, probability >= threshold",
        intervals="P09 sorted quantiles, 2023 signed split conformal offsets, enforce nesting",
        offsets=cal[(cal.model == "P09") & cal.calibrated][["level", "offset"]].to_dict(
            "records"
        ),
        quantile_event_fit="2020-01-01 through 2022-12-30 with matched exclusions",
        regimes={
            k: (t[k].abs() if k.endswith("ramp") else t[k])
            .quantile([0.25, 0.75])
            .tolist()
            for k in [
                "actual_penetration",
                "actual_residual",
                "pred_residual_ramp",
                "price_std24",
            ]
        },
        high_price_slice=t.target.quantile(0.95),
        development_hash=json.loads(MAN.read_text())["sha256"],
        metrics=[
            "MAE",
            "RMSE",
            "median AE",
            "bias",
            "R2",
            "skill",
            "ROC AUC",
            "AP",
            "F1",
            "Brier",
            "log loss",
            "pinball",
            "coverage",
            "width",
            "interval score",
        ],
        native="October onward flat hour mean and duration-weighted separate quarter diagnostic",
        utility="later fixed alert loss 2 FN + 1 FP",
        changes="no test-driven changes",
        models=settings,
    )
    CFG.write_bytes((json.dumps(obj, indent=2, allow_nan=False) + "\n").encode())
    RECEIPT.write_bytes((fingerprint() + "\n").encode())
    print(fingerprint())


if __name__ == "__main__":
    freeze()
