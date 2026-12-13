"""Catalog sweep for the common-source inventory (build chat, step 2, December 12, 2026).

For each graded city (and San Francisco as the reference), search the public catalogs for the city datasets that feed
the San Francisco GKG's inputs. Writes the raw search responses only; the analysis happens elsewhere. Public metadata
only; nothing reads the database.

Catalogs searched:
  arcgis   ArcGIS Online item search (www.arcgis.com/sharing/rest/search), items whose extent meets the city bounding box
  socrata  Socrata Discovery API (api.us.socrata.com/api/catalog/v1), one call per keyword and city domain
  ckan     WPRDC CKAN package_search (Pittsburgh)
  dcat     ArcGIS Hub DCAT-US feeds and Socrata data.json of known city portals (whole catalog, one call each)

Usage: python catalog_sweep.py <cities_dir_with_geojson> <out_dir>
"""
import json
import re
import sys
import time
from pathlib import Path

import requests

KEYWORDS = {
    "speed_limit": ["speed limit"],
    "signals": ["traffic signal"],
    "bikeways": ["bike lane", "bikeway", "bicycle network"],
    "pavement": ["pavement condition", "PCI"],
    "calming": ["traffic calming", "speed hump"],
    "crosswalks": ["crosswalk"],
    "curb_ramps": ["curb ramp"],
    "sidewalks": ["sidewalk"],
    "meters": ["parking meter"],
    "curb_regs": ["parking regulation", "curb"],
    "permits": ["street use permit", "right of way permit", "street closure"],
    "service_requests": ["311", "service request"],
    "police_incidents": ["police incident", "crime"],
    "calls_for_service": ["calls for service"],
    "citations": ["parking citation"],
    "taxi_tnc": ["taxi", "transportation network company"],
    "neighborhoods": ["neighborhood boundaries", "council district"],
    "street_lights": ["streetlight", "street light"],
    "street_trees": ["street tree"],
}
SOCRATA = {"kansas-city-mo": "data.kcmo.org", "seattle-wa": "data.seattle.gov", "oakland-ca": "data.oaklandca.gov",
           "san-francisco-ca": "data.sfgov.org"}
DCAT = {
    "sacramento-ca": "https://data.cityofsacramento.org/api/feed/dcat-us/1.1.json",
    "portland-or": "https://gis-pdx.opendata.arcgis.com/api/feed/dcat-us/1.1.json",
    "seattle-wa": "https://data-seattlecitygis.opendata.arcgis.com/api/feed/dcat-us/1.1.json",
    "pittsburgh-pa": "https://pghgishub-pittsburghpa.opendata.arcgis.com/api/feed/dcat-us/1.1.json",
    "oakland-ca": "https://data.oaklandca.gov/data.json",
    "kansas-city-mo": "https://data.kcmo.org/data.json",
}
UA = {"User-Agent": "geometis-catalog-sweep/1.0 (public metadata research)"}


def bbox(geojson_path):
    g = json.loads(Path(geojson_path).read_text())
    xs, ys = [], []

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
    try:
        r = requests.get(url, params=params, headers=UA, timeout=60)
        status = r.status_code
        out.write_text(r.text if status == 200 else json.dumps({"status": status, "body": r.text[:2000]}))
    except Exception as e:  # record and continue; a missing catalog is a finding, not a failure
        status = f"error {type(e).__name__}"
        out.write_text(json.dumps({"status": status}))
    log.write(f"{out.name}\t{status}\n"); log.flush()
    time.sleep(0.4)


def main(cities_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    log = open(out / "sweep-log.tsv", "a")
    cities = sorted(p.stem for p in Path(cities_dir).glob("*.geojson") if p.stem != "sf-sample")
    for c in cities:
        x0, y0, x1, y1 = bbox(Path(cities_dir) / f"{c}.geojson")
        for key, words in KEYWORDS.items():
            for w in words:
                slug = re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-")
                q = f'"{w}" AND (type:"Feature Service" OR type:"Map Service" OR type:"CSV" OR type:"File Geodatabase")'
                get("https://www.arcgis.com/sharing/rest/search",
                    {"f": "json", "num": 100, "q": q, "bbox": f"{x0},{y0},{x1},{y1}", "sortField": "modified",
                     "sortOrder": "desc"}, out / f"arcgis--{c}--{key}--{slug}.json", log)
                if c in SOCRATA:
                    get("https://api.us.socrata.com/api/catalog/v1",
                        {"domains": SOCRATA[c], "q": w, "limit": 100}, out / f"socrata--{c}--{key}--{slug}.json", log)
                if c == "pittsburgh-pa":
                    get("https://data.wprdc.org/api/3/action/package_search", {"q": w, "rows": 100},
                        out / f"ckan--{c}--{key}--{slug}.json", log)
        if c in DCAT:
            get(DCAT[c], {}, out / f"dcat--{c}.json", log)
    get("https://api.us.socrata.com/api/catalog/v1/domains", {}, out / "socrata--domains.json", log)
    log.close()
    print("done", len(list(out.glob("*.json"))), "files")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
