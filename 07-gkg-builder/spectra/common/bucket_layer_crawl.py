"""City bucket survey: read the public layer descriptions of each city's ArcGIS map servers (build chat, Dec 26, 2026).

Evangelos approved moving the bulk reading of public map-layer descriptions to the Mac mini (register v51), so the
independent check works from files instead of opening each layer through the web tool. Public metadata only.

For every ArcGIS REST root found in the survey's records (roots.json: city -> list of .../rest/services URLs):
  - honors robots.txt for each host (a disallowed host is recorded and skipped, never read);
  - walks folders and services (MapServer, FeatureServer) and reads each layer's JSON (?f=json): name, type,
    geometry type, field names, description and copyright (first 500 characters), editing dates;
  - asks each layer for its feature count (query where 1=1, returnCountOnly); a refusal is recorded, not retried;
  - never sends a token: services that require one are recorded as "token required";
  - waits 0.25 s between requests to the same host; at most 8 hosts are read at once; at most 3,000 layers per root.
Writes <out_dir>/layers/<city>.jsonl (one row per layer or per refusal) and <out_dir>/crawl-summary.json.

Usage: python bucket_layer_crawl.py <roots.json> <out_dir>
"""
import json
import sys
import threading
import time
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import requests

UA = "geometis-layer-survey/1.0 (public metadata research)"
import os
MAX_LAYERS = int(os.environ.get("MAX_LAYERS", "3000"))
PAUSE = 0.25
_robots, _rlock = {}, threading.Lock()


def allowed(url):
    host = urlparse(url)
    base = f"{host.scheme}://{host.netloc}"
    with _rlock:
        rp = _robots.get(base)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=20)
                if r.status_code == 200:
                    rp.parse(r.text.splitlines())
                else:
                    rp.parse([])          # no robots file: everything allowed
            except Exception:
                rp.parse([])
            _robots[base] = rp
    return rp.can_fetch(UA, url)


def getj(s, url, params=None):
    time.sleep(PAUSE)
    p = {"f": "json", **(params or {})}
    try:
        r = s.get(url, params=p, timeout=60)
    except Exception as e:
        return None, f"error {type(e).__name__}"
    if r.status_code != 200:
        return None, f"http {r.status_code}"
    try:
        d = r.json()
    except Exception:
        return None, "not json"
    if isinstance(d, dict) and "error" in d:
        code = (d["error"] or {}).get("code")
        return None, "token required" if code in (498, 499, 401, 403) else f"arcgis error {code}"
    return d, None


def crawl_root(city, root, out):
    s = requests.Session(); s.headers["User-Agent"] = UA
    rows, n = [], 0
    if not allowed(root + "?f=json"):
        rows.append({"city": city, "root": root, "error": "robots.txt disallows"})
        return rows
    stack = [root]
    while stack and n < MAX_LAYERS:
        url = stack.pop()
        d, err = getj(s, url)
        if err:
            rows.append({"city": city, "root": root, "url": url, "error": err}); continue
        for f in d.get("folders", []) or []:
            stack.append(f"{root}/{f}")
        for sv in d.get("services", []) or []:
            if sv.get("type") not in ("MapServer", "FeatureServer"):
                continue
            surl = f"{root}/{sv['name']}/{sv['type']}"
            if not allowed(surl):
                rows.append({"city": city, "root": root, "url": surl, "error": "robots.txt disallows"}); continue
            sd, serr = getj(s, surl)
            if serr:
                rows.append({"city": city, "root": root, "url": surl, "error": serr}); continue
            for lay in (sd.get("layers") or []) + (sd.get("tables") or []):
                if n >= MAX_LAYERS:
                    break
                lurl = f"{surl}/{lay.get('id')}"
                ld, lerr = getj(s, lurl)
                n += 1
                if lerr:
                    rows.append({"city": city, "root": root, "url": lurl, "name": lay.get("name"), "error": lerr}); continue
                cnt, cerr = getj(s, lurl + "/query", {"where": "1=1", "returnCountOnly": "true"})
                ei = ld.get("editingInfo") or {}
                rows.append({
                    "city": city, "root": root, "service": sv["name"], "url": lurl, "name": ld.get("name"),
                    "type": ld.get("type"), "geometryType": ld.get("geometryType"),
                    "fields": [f.get("name") for f in (ld.get("fields") or [])],
                    "description": (ld.get("description") or "")[:500],
                    "copyright": (ld.get("copyrightText") or "")[:300],
                    "lastEditDate": ei.get("lastEditDate") or ei.get("dataLastEditDate"),
                    "count": (cnt or {}).get("count"), "count_error": cerr,
                    "service_description": (sd.get("serviceDescription") or sd.get("description") or "")[:300]})
    if n >= MAX_LAYERS:   # job 613 wrote this row only when folders were left, so San Francisco's cut went unrecorded
        rows.append({"city": city, "root": root, "error": f"stopped at {MAX_LAYERS} layers"})
    return rows


def main(roots_json, out_dir):
    roots = json.loads(Path(roots_json).read_text())
    out = Path(out_dir); (out / "layers").mkdir(parents=True, exist_ok=True)
    jobs = [(c, r) for c, rs in roots.items() for r in rs]
    done = {p.stem for p in (out / "layers").glob("*.jsonl")}
    lock = threading.Lock()
    summary = {}

    def run(job):
        c, r = job
        rows = crawl_root(c, r, out)
        with lock:
            with open(out / "layers" / f"{c}.jsonl", "a") as f:
                for row in rows:
                    f.write(json.dumps(row) + "\n")
            ok = sum(1 for x in rows if "error" not in x)
            summary.setdefault(c, {})[r] = {"layers": ok, "errors": len(rows) - ok}
            print(json.dumps({"city": c, "root": r, "layers": ok, "errors": len(rows) - ok}), flush=True)

    if not os.environ.get("KEEP_DONE_CITIES"):
        jobs = [j for j in jobs if j[0] not in done]
    # one worker per host at a time: group roots by host and run hosts in parallel
    by_host = {}
    for j in jobs:   # PARALLEL_BY_ROOT=1 reads different organizations on one shared Esri host at the same time
        key = j[1] if os.environ.get("PARALLEL_BY_ROOT") else urlparse(j[1]).netloc
        by_host.setdefault(key, []).append(j)
    with ThreadPoolExecutor(max_workers=int(os.environ.get("WORKERS", "8"))) as ex:
        list(ex.map(lambda js: [run(j) for j in js], by_host.values()))
    (out / "crawl-summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
