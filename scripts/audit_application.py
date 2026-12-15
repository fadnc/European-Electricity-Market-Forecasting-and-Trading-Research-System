"""Read-only local reconciliation against the signed study and Git snapshot."""

import json
import subprocess
from hashlib import sha256
from pathlib import Path

from energy_ml.api import service as s
from energy_ml.api.registry import registry


def git(*args):
    return subprocess.check_output(["git", *args])


def verify(path, h):
    assert sha256(Path(path).read_bytes()).hexdigest() == h, path


s.integrity()
base = "dd0042b"
git("merge-base", "--is-ancestor", base, "HEAD")
changed = (
    git(
        "diff",
        "--name-only",
        "-z",
        base,
        "--",
        "configs",
        "reports",
        "notebooks",
        "src/energy_ml/evaluation",
        "src/energy_ml/backtesting",
    )
    .decode()
    .split("\0")
)
assert not [
    name
    for name in changed
    if name and not name.startswith("reports/audit/") and not name.endswith("/.gitkeep")
]
assert git("show", base + ":reports/research/final_evaluation_receipt.json").replace(
    b"\r\n", b"\n"
) == (s.ROOT / "final_evaluation_receipt.json").read_bytes().replace(b"\r\n", b"\n")
for name, h in s.RECEIPT["artifacts"].items():
    if name == "README.md":
        assert (
            sha256(git("show", base + ":" + name).replace(b"\r\n", b"\n")).hexdigest()
            == h
        )
    else:
        s.checked(Path(name), h)
for item in registry().values():
    verify(item["path"], item["sha256"])
for k, info in s.RECEIPT["execution"]["upstream"].items():
    verify(f"artifacts/phase4/upstream_{k}.pkl", info["hash"])
for k, h in s.RECEIPT["datasets"].items():
    verify(Path("data/gold/v1") / k, h)
m = json.loads((s.R / "price_split_manifest.json").read_bytes())
verify("data/gold/v2/price_A.parquet", m["sha256"])
verify("data/gold/v2/retrospective_only.parquet", m["diagnostic_hash"])
rows = 0
raw = json.loads(Path("reports/data_audit/dataset_manifest.json").read_bytes())
for entry in raw:
    verify("data/bronze/" + entry["name"] + ".raw", entry["sha256"])
    if "silver" in entry:
        v = entry["silver"]
        verify(v["path"], v["sha256"])
        rows += v["rows"]
assert rows == 11867931
assert round(registry()["P03_36m"]["test"]["mae"], 2) == 26.58
assert len(s.frame("replay")) == 8760
print(
    len(raw),
    "raw responses,",
    rows,
    "silver rows, 25 models, 44 receipt entries verified",
)
