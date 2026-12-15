"""Explicit, single-request archival probe. Never writes to the historical store."""

import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import requests


def archive(
    body: bytes,
    source: str,
    *,
    publication=None,
    issue=None,
    revision=None,
    root=Path("data/shadow"),
):
    now = datetime.now(UTC)
    digest = sha256(body).hexdigest()
    folder = root / (now.strftime("%Y%m%dT%H%M%S%fZ") + "-" + digest[:12])
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "response.raw").open("xb") as f:
        f.write(body)
    meta = {
        "source": source,
        "retrieved_at": now.isoformat(),
        "published_at": publication,
        "forecast_issue": issue,
        "revision": revision,
        "sha256": digest,
    }
    with (folder / "receipt.json").open("x") as f:
        json.dump(meta, f, indent=2)
    return folder


if __name__ == "__main__":
    day = datetime.now(UTC).date().isoformat()
    res = requests.get(
        "https://api.energy-charts.info/price",
        params={"bzn": "DE-LU", "start": day, "end": day},
        timeout=20,
    )
    res.raise_for_status()
    folder = archive(res.content, res.url, revision=res.headers.get("ETag"))
    print("Archived", folder, "price rows", len(res.json().get("price") or []))
    print(
        "Forecast blocked. No verified publication vintages for the complete input set."
    )
