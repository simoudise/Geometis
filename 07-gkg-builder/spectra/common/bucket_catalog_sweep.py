"""City bucket survey: catalog sweep for city-published data kinds (build chat, December 26, 2026).

Second pass for measure (b) of docs/city-bucket-survey-design-2026-12-26.md. The research agents' web fetches were
rate-limited on several portals, so this job asks the public catalog APIs directly from the Mac mini:
  arcgis   ArcGIS Online item search, items whose extent meets the city's bounding box (as catalog_sweep.py, Dec 12)
  socrata  Socrata Discovery API for the city portals known to run on Socrata
Official search APIs only; no page scraping, nothing a site's robots rules exclude. Writes the raw responses and one
candidates.json (title, owner, type, url, modified per city and kind). Candidates are leads for the agents and the
independent check; a candidate alone does not make a cell "yes".

Usage: python bucket_catalog_sweep.py <cities_dir_with_geojson> <out_dir>
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

KINDS = {
    "curb_regulations": ["parking regulation", "curb regulation", "parking sign"],
    "curb_zone_inventory": ["curb zone", "curb space"],
    "parking_meters": ["parking meter"],
    "traffic_signals": ["traffic signal", "signalized intersection"],
    "posted_speed_limits": ["speed limit"],
    "pavement_condition": ["pavement condition", "PCI"],
    "bikeway_network": ["bike lane", "bikeway", "bicycle facilities"],
    "work_zones_or_street_permits": ["street permit", "right of way permit", "street closure", "lane closure"],
    "safety_countermeasures_or_traffic_calming": ["traffic calming", "speed hump"],
    "curb_ramps": ["curb ramp"],
    "seating": ["bench"],
    "sidewalk_widths_or_inventory": ["sidewalk"],
    "truck_routes": ["truck route"],
    "school_zones": ["school zone"],
    "accessible_pedestrian_signals": ["accessible pedestrian signal"],
    "red_light_or_speed_cameras": ["red light camera", "speed camera"],
    "neighborhood_boundaries": ["neighborhood boundaries", "neighborhoods"],
}
SOCRATA = {
    "san-francisco-ca": "data.sfgov.org", "kansas-city-mo": "data.kcmo.org", "seattle-wa": "data.seattle.gov",
    "oakland-ca": "data.oaklandca.gov", "new-york-ny": "data.cityofnewyork.us", "chicago-il": "data.cityofchicago.org",
    "austin-tx": "data.austintexas.gov", "los-angeles-ca": "data.lacity.org", "dallas-tx": "www.dallasopendata.com",
    "new-orleans-la": "data.nola.gov", "orlando-fl": "data.cityoforlando.net", "providence-ri": "data.providenceri.gov",
}
UA = {"User-Agent": "geometis-catalog-sweep/1.1 (public metadata research)"}


def bbox(p):
    g = json.loads(Path(p).read_text()); xs, ys = [], []

    def walk(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for x in c:
                walk(x)
    for f in g["features"]:
        walk(f["geometry"]["coordinates"])
    return min(xs), min(ys), max(xs), max(ys)


def get(url, params, out, log):
    if out.exists():
        return
    try:
        r = requests.get(url, params=params, headers=UA, timeout=60)
        out.write_text(r.text if r.status_code == 200 else json.dumps({"status": r.status_code, "body": r.text[:1000]}))
        status = r.status_code
    except Exception as e:
        status = f"error {type(e).__name__}"; out.write_text(json.dumps({"status": status}))
    log.write(f"{out.name}\t{status}\n"); log.flush()
    time.sleep(0.4)


def candidates(raw):
    res = {}
    for f in sorted(raw.glob("*.json")):
        try:
            src, city, kind, _ = f.stem.split("--")
        except ValueError:
            continue
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        rows = []
        if src == "arcgis":
            for it in d.get("results", []) or []:
                rows.append({"src": "arcgis", "title": it.get("title"), "owner": it.get("owner"), "type": it.get("type"),
                             "url": it.get("url") or f"https://www.arcgis.com/home/item.html?id={it.get('id')}",
                             "modified_ms": it.get("modified"), "access": it.get("access")})
        elif src == "socrata":
            for it in d.get("results", []) or []:
                r = it.get("resource", {})
                rows.append({"src": "socrata", "title": r.get("name"), "owner": (it.get("metadata") or {}).get("domain"),
                             "type": r.get("type"), "url": it.get("permalink") or it.get("link"),
                             "modified": r.get("data_updated_at") or r.get("updatedAt")})
        res.setdefault(city, {}).setdefault(kind, []).extend(rows)
    return res


def main(cities_dir, out_dir):
    out = Path(out_dir); raw = out / "raw"; raw.mkdir(parents=True, exist_ok=True)
    log = open(out / "sweep-log.tsv", "a")
    cities = sorted(p.stem for p in Path(cities_dir).glob("*.geojson") if p.stem != "sf-sample")
    for c in cities:
        if not json.loads((Path(cities_dir) / f"{c}.geojson").read_text()).get("features"):
            print("skip, empty polygon file:", c, flush=True)
            continue
        x0, y0, x1, y1 = bbox(Path(cities_dir) / f"{c}.geojson")
        for kind, words in KINDS.items():
            for w in words:
                slug = re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-")
                q = f'"{w}" AND (type:"Feature Service" OR type:"Map Service" OR type:"CSV" OR type:"File Geodatabase")'
                get("https://www.arcgis.com/sharing/rest/search",
                    {"f": "json", "num": 100, "q": q, "bbox": f"{x0},{y0},{x1},{y1}", "sortField": "modified",
                     "sortOrder": "desc"}, raw / f"arcgis--{c}--{kind}--{slug}.json", log)
                if c in SOCRATA:
                    get("https://api.us.socrata.com/api/catalog/v1", {"domains": SOCRATA[c], "q": w, "limit": 100},
                        raw / f"socrata--{c}--{kind}--{slug}.json", log)
    log.close()
    cand = candidates(raw)
    (out / "candidates.json").write_text(json.dumps(cand, indent=1))
    print("cities", len(cand), "candidate rows", sum(len(v) for k in cand.values() for v in k.values()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
