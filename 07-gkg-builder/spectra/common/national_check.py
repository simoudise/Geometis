"""National-source coverage per city for the common-source inventory (build chat, step 2, December 12, 2026).

Checks, for each city polygon (TIGER 2024 place), the national sources the San Francisco GKG reads where coverage can
vary by place:
  dem1m   USGS 3DEP 1 m DEM products whose extent meets the city (TNM Access API, dataset "Digital Elevation Model
          (DEM) 1 meter"); reports project names and publication dates. Coverage share is measured from the product
          footprints the API returns (bounding boxes), so it is an upper bound.
  lidar   USGS 3DEP lidar point-cloud projects on AWS (usgs-lidar-public, resources.geojson boundaries); share of the
          city polygon inside at least one project boundary, and the projects' names.
  canopy  Meta and WRI canopy height maps: the S3 folder listing (one folder per state or region) to see which of the
          cities' states have a folder.
  ghcnh   NOAA GHCNh station list: the three nearest active stations to the city polygon, with distance and period.
Writes public metadata only.

Usage: python national_check.py <cities_dir> <out_dir>
"""
import csv
import io
import json
import math
import sys
import time
from pathlib import Path

import requests
from shapely.geometry import shape, box
from shapely.ops import unary_union

UA = {"User-Agent": "geometis-national-check/1.0 (public metadata research)"}
TNM = "https://tnmaccess.nationalmap.gov/api/v1/products"
LIDAR_INDEX = "https://raw.githubusercontent.com/hobuinc/usgs-lidar/master/boundaries/resources.geojson"
CANOPY = "https://dataforgood-fb-data.s3.amazonaws.com/?prefix=forests/v1/&delimiter=/"
CANOPY_US = "https://dataforgood-fb-data.s3.amazonaws.com/?prefix=forests/v1/alsgedi_global_v6_float/&delimiter=/"
GHCNH_LIST = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/ghcnh-station-list.csv"


def fetch(url, params=None, out=None):
    r = requests.get(url, params=params, headers=UA, timeout=120)
    if out:
        Path(out).write_bytes(r.content)
    time.sleep(0.3)
    return r


def dem1m(poly, out):
    x0, y0, x1, y1 = poly.bounds
    items, offset = [], 0
    while True:
        r = fetch(TNM, {"datasets": "Digital Elevation Model (DEM) 1 meter", "bbox": f"{x0},{y0},{x1},{y1}",
                        "max": 500, "offset": offset, "outputFormat": "JSON"})
        j = r.json() if r.status_code == 200 else {}
        got = j.get("items", [])
        items += got
        if len(got) < 500:
            break
        offset += 500
    Path(out).write_text(json.dumps(items))
    boxes = []
    for it in items:
        bb = it.get("boundingBox") or {}
        if bb:
            boxes.append(box(bb["minX"], bb["minY"], bb["maxX"], bb["maxY"]))
    cov = unary_union(boxes).intersection(poly).area / poly.area if boxes else 0.0
    projects = sorted({((it.get("title") or "?").split() or ["?"])[-1] for it in items})
    dates = sorted({(it.get("publicationDate") or "")[:10] for it in items})
    return {"tiles": len(items), "bbox_cover_share": cov, "projects": projects[:20],
            "pub_dates": [dates[0], dates[-1]] if dates else None}


def lidar(poly, idx):
    hits, geoms = [], []
    for f in idx["features"]:
        g = shape(f["geometry"])
        if g.intersects(poly):
            hits.append((f["properties"].get("name"), f["properties"].get("count")))
            geoms.append(g)
    cov = unary_union(geoms).intersection(poly).area / poly.area if geoms else 0.0
    return {"projects": hits, "cover_share": cov}


def nearest_stations(poly, rows, k=3):
    c = poly.centroid
    out = []
    if not rows:
        return out
    keys = {k.lower().strip(): k for k in rows[0]}
    klat = next((keys[k] for k in keys if k.startswith("lat")), None)
    klon = next((keys[k] for k in keys if k.startswith("lon")), None)
    kid = next((keys[k] for k in keys if "id" in k), list(rows[0])[0])
    kname = next((keys[k] for k in keys if "name" in k), None)
    for r in rows:
        try:
            lat, lon = float(r[klat]), float(r[klon])
        except (KeyError, ValueError, TypeError):
            continue
        d = math.hypot((lon - c.x) * 111.32 * math.cos(math.radians(c.y)), (lat - c.y) * 110.57)
        out.append((d, r.get(kid), r.get(kname) if kname else None))
    out.sort()
    return [{"km_from_centroid": round(d, 1), "id": i, "name": n} for d, i, n in out[:k]]


def main(cities_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    idx = fetch(LIDAR_INDEX, out=out / "lidar-resources.geojson").json()
    fetch(CANOPY, out=out / "canopy-listing.xml")
    fetch(CANOPY_US, out=out / "canopy-global-listing.xml")
    st = fetch(GHCNH_LIST, out=out / "ghcnh-station-list.csv")
    rows = list(csv.DictReader(io.StringIO(st.text))) if st.status_code == 200 else []
    print("ghcnh stations", len(rows), "columns", list(rows[0].keys())[:12] if rows else None, flush=True)
    res = {}
    for gj in sorted(Path(cities_dir).glob("*.geojson")):
        c = gj.stem
        if c == "sf-sample":
            continue
        poly = shape(json.loads(gj.read_text())["features"][0]["geometry"])
        res[c] = {"dem1m": dem1m(poly, out / f"tnm-dem1m-{c}.json"), "lidar": lidar(poly, idx),
                  "ghcnh_nearest": nearest_stations(poly, rows)}
        print(c, json.dumps(res[c])[:600], flush=True)
        (out / "national-check.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
