"""Public requests only. Each immutable payload has a matching request receipt."""
from datetime import datetime, timezone
from pathlib import Path
from hashlib import sha256
import json
import time
import threading
from email.utils import parsedate_to_datetime
import requests

ROOT = Path("data/bronze")
LOG = Path("reports/data_audit/acquisition.jsonl")
lock = threading.Lock()
local = threading.local()


def log(**row):
    with lock, LOG.open("a", encoding="utf8") as out:
        print(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(), **row)), file=out)


def fetch(name, url, params=None, body=None, check=None):
    ROOT.mkdir(parents=True, exist_ok=True)
    receipt = ROOT / (name + ".json")
    target = ROOT / (name + ".raw")
    spec = dict(url=url, params=params, body=body)
    if receipt.exists():
        info = json.loads(receipt.read_text())
        raw = target.read_bytes()
        if info["request"] != spec or sha256(raw).hexdigest() != info["sha256"]:
            raise ValueError(f"Request or checksum mismatch for {name}")
        return raw
    if not hasattr(local, "http"):
        local.http = requests.Session()
    for attempt in range(4):
        try:
            r = local.http.request("POST" if body else "GET", url, params=params,
                                   json=body, timeout=(12, 100))
            log(name=name, status=r.status_code, size=len(r.content), attempt=attempt+1)
            if r.status_code in (429, 408) or r.status_code >= 500:
                if attempt < 3:
                    wait = r.headers.get("Retry-After", "0")
                    delay = int(wait) if wait.isdigit() else (parsedate_to_datetime(wait)-datetime.now(timezone.utc)).total_seconds()
                    time.sleep(max(delay, 30 if r.status_code==429 else 3**attempt))
                    continue
            r.raise_for_status()
            raw = r.content
            if check:
                check(raw)
            info = dict(name=name, request=spec, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                        retrieved=datetime.now(timezone.utc).isoformat(),
                        last_modified=r.headers.get("Last-Modified"))
            if target.exists():
                if target.read_bytes() != raw:
                    raise ValueError("Unpaired raw file differs: " + name)
            else:
                with target.open("xb") as out:
                    out.write(raw)
            with receipt.open("x") as out:
                json.dump(info, out)
            return raw
        except (requests.Timeout, requests.ConnectionError) as e:
            log(name=name, error=type(e).__name__)
            if attempt == 3:
                raise
            time.sleep(2**attempt)

