"""City survey, two added OpenStreetMap measures per city (build chat, December 27, 2026; proposed decisions R1 and R2).
Reads the extracts of jobs 600-601 and bucket_measures.Geo; public data; writes shares and counts only.

signal_sites   signalized places: highway=traffic_signals points joined into one place when within 30 m of each other,
               because mappers draw one point per intersection or one per approach.
other_walk_km  km of highway=footway not tagged footway=sidewalk or crossing, plus path, pedestrian and steps
               (cycleway and bridleway are left out).
surface, lit   share of all walking km (sidewalks and crossings included) that carries the tag.
Each measure is divided by road km (same road classes as the survey) and also given by scaled distance band.

  python -I bucket_signals_paths.py <dir with bucket_measures.py> <cities_dir> <centers.json> <out.json>
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, sys.argv[1])
import bucket_measures as B  # noqa: E402
from pyproj import Geod  # noqa: E402

cities, centers, out = Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4])
geod, res = Geod(ellps="WGS84"), {}
for gj in sorted(cities.glob("*.geojson")):
    c, pbf = gj.stem, cities / f"{gj.stem}.f.osm.pbf"
    if c not in centers or not pbf.exists():
        continue
    geo = B.Geo(gj, None, center=centers[c]["densest_cell"])
    M, sig, seen = defaultdict(lambda: defaultdict(float)), [], set()
    p = subprocess.Popen(["osmium", "export", "-f", "geojsonseq", "-a", "type,id", "-o", "-", "-O", str(pbf)], stdout=subprocess.PIPE, text=True)
    for line in p.stdout:
        line = line.lstrip("\x1e").strip()
        if not line:
            continue
        f = json.loads(line)
        t, g = f.get("properties", {}), f.get("geometry") or {}
        k = (t.get("@type"), t.get("@id"))
        if k in seen or "highway" not in t:
            continue
        seen.add(k)
        hw = t["highway"]
        if g.get("type") == "Point":
            if hw == "traffic_signals":
                sig.append(geo.tr.transform(*g["coordinates"][:2]))
            continue
        walk = hw in ("footway", "path", "pedestrian", "steps")
        if not (walk or hw in B.OSM_ROAD):
            continue
        parts = [g["coordinates"]] if g.get("type") == "LineString" else g["coordinates"] if g.get("type") == "MultiLineString" else []
        km = sum(geod.line_length([q[0] for q in x], [q[1] for q in x]) for x in parts) / 1000
        if not km:
            continue
        band = geo.strata(*geo.tr.transform(*B.mid_lonlat(g)[:2]))["sband"]
        for s in ("all", "sband:" + band):
            m = M[s]
            if walk:
                m["walk_km"] += km
                m["walk_surface_km"] += km * ("surface" in t)
                m["walk_lit_km"] += km * ("lit" in t)
                if hw != "footway" or t.get("footway") not in ("sidewalk", "crossing"):
                    m["other_walk_km"] += km
            else:
                m["road_km"] += km
    if p.wait():
        raise SystemExit(f"osmium failed for {c}")
    if sig:
        xy = np.array(sig)
        q = cKDTree(xy).query_pairs(30, output_type="ndarray")
        n, lab = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(len(xy),) * 2), directed=False)
        for i in range(n):
            x, y = xy[lab == i].mean(0)
            for s in ("all", "sband:" + geo.strata(x, y)["sband"]):
                M[s]["signal_sites"] += 1
        M["all"]["signal_points"] = len(sig)
    res[c] = {s: dict(m) for s, m in M.items()}
out.write_text(json.dumps(res, indent=1))
P = lambda f: [round(float(np.percentile([f(d["all"]) for d in res.values()], q)), 4) for q in (25, 50, 75)]
SF = res["san-francisco-ca"]["all"]
for name, f in {"signal places per road km": lambda d: d.get("signal_sites", 0) / d["road_km"], "other walking km per road km": lambda d: d.get("other_walk_km", 0) / d["road_km"],
                "surface share of walking km": lambda d: d.get("walk_surface_km", 0) / d["walk_km"], "lit share of walking km": lambda d: d.get("walk_lit_km", 0) / d["walk_km"]}.items():
    print(name, "p25/p50/p75", P(f), "San Francisco", round(f(SF), 4), "cities", len(res))
