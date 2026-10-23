"""Submit an IFC file to the bSI Validation Service and save outcomes.

Usage: python validate-ifc.py path/to/file.ifc [--out-dir outputs] [--interval 15]
Token is read from BSI_VALIDATE_API_TOKEN in sandbox/.env.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
TOKEN = os.getenv("BSI_VALIDATE_API_TOKEN")

BASE_URL = os.getenv("BSI_VALIDATE_BASE_URL", "https://dev.validate.buildingsmart.org/api/v1")
HEADERS = {"Authorization": f"Token {TOKEN}"}
TIMEOUT = 60          # seconds per ordinary request
UPLOAD_TIMEOUT = 600  # seconds for the file upload
MAX_RETRIES_429 = 10


class RateLimited(Exception):
    pass


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def request(method, url, **kw):
    """requests wrapper: timeout, 429 + Retry-After handling, transient network retries."""
    kw.setdefault("timeout", TIMEOUT)
    kw.setdefault("headers", HEADERS)
    attempts = 0
    while True:
        attempts += 1
        for _, (_, fh) in (kw.get("files") or {}).items():
            fh.seek(0)  # a retried upload needs the stream rewound
        try:
            r = requests.request(method, url, **kw)
        except (requests.Timeout, requests.ConnectionError) as e:
            if attempts > 5:
                raise
            log(f"Network error ({type(e).__name__}), retry {attempts}/5 in 10s")
            time.sleep(10)
            continue
        if r.status_code == 429:
            if attempts > MAX_RETRIES_429:
                raise RateLimited("Too many 429 responses")
            wait = r.headers.get("Retry-After")
            log(f"429 received. Retry-After={wait!r}. Body: {r.text[:200]!r}")
            try:
                wait = float(wait)
            except (TypeError, ValueError):
                wait = 60
            time.sleep(wait)
            continue
        return r


def submit(ifc_path):
    name = os.path.basename(ifc_path)
    with open(ifc_path, "rb") as f:
        r = request("POST", f"{BASE_URL}/validationrequest/",
                    files={"file": (name, f)}, data={"file_name": name},
                    timeout=UPLOAD_TIMEOUT)
    if not r.ok:
        raise RuntimeError(f"Submit failed: {r.status_code} {r.text[:500]}")
    data = r.json()
    log(f"Submitted {name}. public_id: {data['public_id']}")
    return data["public_id"]


def poll(public_id, interval=15):
    """Poll until COMPLETED or FAILED. No poll cap. Returns (final_data, elapsed_s, status_history)."""
    start = time.time()
    history = []
    while True:
        r = request("GET", f"{BASE_URL}/validationrequest/{public_id}")
        if not r.ok:
            log(f"Poll HTTP {r.status_code}: {r.text[:200]}")
            time.sleep(interval)
            continue
        data = r.json()
        status, progress = data.get("status"), data.get("progress")
        elapsed = time.time() - start
        if not history or history[-1][1:] != (status, progress):
            history.append((round(elapsed, 1), status, progress))
        log(f"Status: {status} | Progress: {progress}% | elapsed {elapsed:.0f}s")
        if status in ("COMPLETED", "FAILED"):
            return data, elapsed, history
        time.sleep(interval)


def get_all_outcomes(public_id):
    results, offset, total = [], 0, None
    while True:
        r = request("GET", f"{BASE_URL}/validationoutcome/",
                    params={"request_public_id": public_id, "offset": offset})
        r.raise_for_status()
        body = r.json()
        page = body["results"]
        total = body["metadata"]["result_set"]["total"]
        results.extend(page)
        offset += len(page)
        if not page or offset >= total:
            break
    if len(results) != total:
        log(f"WARNING: collected {len(results)} outcomes but total reports {total}")
    return results, total


def summarize(outcomes):
    codes = Counter(o["outcome_code"] for o in outcomes)
    sev = Counter(o["severity_in_db"] for o in outcomes)
    code_sev = Counter((o["outcome_code"], o["severity_in_db"]) for o in outcomes)
    non_pass = [o for o in outcomes if not o["outcome_code"].startswith(("P", "N"))]
    populated = {k: sum(1 for o in outcomes if o.get(k) not in (None, ""))
                 for k in ("instance_public_id", "observed", "expected", "feature")}
    return {
        "total": len(outcomes),
        "by_outcome_code": dict(codes),
        "by_severity": {str(k): v for k, v in sev.items()},
        "by_code_and_severity": {f"{c}|{s}": v for (c, s), v in code_sev.items()},
        "populated_field_counts": populated,
        "non_pass_outcomes": [
            {k: o.get(k) for k in ("public_id", "outcome_code", "severity_in_db", "feature",
                                   "instance_public_id", "observed", "expected")}
            for o in non_pass],
    }


def run(ifc_path, out_dir, interval=15):
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(ifc_path).stem
    t0 = time.time()
    public_id = submit(ifc_path)
    req, poll_s, history = poll(public_id, interval)
    outcomes, total = get_all_outcomes(public_id)
    summary = summarize(outcomes)
    summary.update({
        "file": str(ifc_path), "file_size_bytes": os.path.getsize(ifc_path),
        "request_public_id": public_id, "final_status": req.get("status"),
        "poll_elapsed_s": round(poll_s, 1), "total_elapsed_s": round(time.time() - t0, 1),
        "status_history": history, "reported_total": total,
        "request": {k: v for k, v in req.items()},
    })
    (out_dir / f"{stem}.raw.json").write_text(
        json.dumps({"request": req, "outcomes": outcomes}, indent=2), encoding="utf-8")
    (out_dir / f"{stem}.summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"{stem}: status={req.get('status')} outcomes={len(outcomes)}/{total} "
        f"poll={poll_s:.0f}s codes={summary['by_outcome_code']}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ifc_path")
    ap.add_argument("--out-dir", default=str(HERE / "outputs"))
    ap.add_argument("--interval", type=int, default=15)
    args = ap.parse_args()
    if not TOKEN:
        sys.exit("BSI_VALIDATE_API_TOKEN missing in sandbox/.env")
    run(args.ifc_path, Path(args.out_dir), args.interval)
