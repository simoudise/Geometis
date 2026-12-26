"""City bucket survey: open-data coverage per city, overall and by stratum (build chat, December 26, 2026).

Design: docs/city-bucket-survey-design-2026-12-26.md (register v48-v49). Public data only; writes counts and shares.

Two steps, each a subcommand:

  overture <cities_dir> <ua_zip> <out_dir>
      For each city polygon (<city>.geojson, TIGER 2024 place): reads Overture (release REL) road segments, buildings
      and places that intersect the polygon (DuckDB httpfs, bounding-box pushdown, as overture_coverage.py does),
      keeps one compact row per feature (centroid in EPSG:5070, length, attributes, source datasets) in
      <out_dir>/overture/<city>-{seg,bld,plc}.parquet, then measures. It also fixes each city's center:
        - densest cell: the 1 km cell (EPSG:5070 grid, origin 0,0) holding the most Overture places;
        - city hall: the Overture place with basic_category or taxonomy.primary 'city_hall' nearest the densest
          cell (reported with its distance; not used for bands).
      Writes <out_dir>/centers.json and <out_dir>/overture.json.

  osm <cities_dir> <ua_zip> <out_dir>
      For each <city>.f.osm.pbf (job 600/601 filter, same as job 501): the job 503 measures, unchanged in definition,
      plus the same measures by stratum and the import evidence below. Writes <out_dir>/osm.json.

Strata (each feature is placed by its midpoint or point):
  cls     major (motorway, trunk, primary, secondary, tertiary and their links) | local (unclassified, residential,
          living_street); applies to road measures only
  band    distance from the densest cell's center: 0-2, 2-5, 5-10, >10 km
  sband   distance scaled by the city's equivalent radius r = sqrt(ALAND / pi): <0.25r, 0.25-0.5r, 0.5-1r, >1r
  ua      inside or outside a 2020 Census urban area
Overture road denominators use the OpenStreetMap-equivalent classes (no service roads; service km reported apart).

Import evidence (OpenStreetMap roads): road km carrying any key that starts with "tiger:" (the 2007 TIGER import),
"source:maxspeed", or a "source" value; the five most common source:maxspeed and source values with their km.
"""
import json
import math
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import os
REL = os.environ.get("OVERTURE_RELEASE", "2026-12-16.0")  # 2026-10-21.0, the GKG's release, left S3 by Dec 26 (job 602)
BASE = f"s3://overturemaps-us-west-2/release/{REL}"
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary"}
LOCAL = {"unclassified", "residential", "living_street"}
OSM_MAJOR = MAJOR | {c + "_link" for c in MAJOR}
OSM_ROAD = OSM_MAJOR | LOCAL
PED_CLASSES = {"footway", "path", "pedestrian", "steps", "cycleway", "bridleway"}
ROAD_TAGS = ["lanes", "maxspeed", "surface", "lit", "width", "oneway"]
BANDS = [(0, 2), (2, 5), (5, 10), (10, 1e9)]
SBANDS = [(0, .25), (.25, .5), (.5, 1), (1, 1e9)]


def band_of(d_km, bands):
    for a, b in bands:
        if a <= d_km < b:
            return f"{a:g}-{b:g}" if b < 1e8 else f">{a:g}"
    return "na"


class Geo:
    """City polygon, center, equivalent radius and urban-area test, all in EPSG:5070 meters."""

    def __init__(self, gj_path, ua_zip, center=None):
        import shapely
        from shapely.geometry import shape
        from shapely.ops import transform
        from pyproj import Transformer
        self.tr = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
        feat = json.loads(Path(gj_path).read_text())["features"][0]
        self.props = feat["properties"]
        self.poly4326 = shape(feat["geometry"])
        self.poly = transform(self.tr.transform, self.poly4326)
        self.aland_km2 = float(self.props.get("ALAND", 0)) / 1e6
        self.r_km = math.sqrt(self.aland_km2 / math.pi) if self.aland_km2 else float("nan")
        self.center = center
        self.ua = None
        if ua_zip:
            import geopandas as gpd
            x0, y0, x1, y1 = self.poly4326.bounds
            ua = gpd.read_file(f"zip://{ua_zip}", bbox=(x0, y0, x1, y1))
            if len(ua):
                ua = ua.to_crs("EPSG:5070")
                self.ua = shapely.union_all(ua.geometry.values)
                shapely.prepare(self.ua)

    def strata(self, x, y):
        out = {}
        if self.center is not None:
            d = math.hypot(x - self.center[0], y - self.center[1]) / 1000
            out["band"] = band_of(d, BANDS)
            out["sband"] = band_of(d / self.r_km, SBANDS) if self.r_km == self.r_km and self.r_km > 0 else "na"
        if self.ua is not None:
            import shapely
            out["ua"] = "in" if shapely.contains_xy(self.ua, x, y) else "out"
        return out


# ---------------------------------------------------------------- Overture

def overture_extract(con, geo, city, odir):
    from shapely import wkt as _wkt
    x0, y0, x1, y1 = geo.poly4326.bounds
    bb = f"bbox.xmin <= {x1} AND bbox.xmax >= {x0} AND bbox.ymin <= {y1} AND bbox.ymax >= {y0}"
    con.execute(f"CREATE OR REPLACE TEMP TABLE poly AS SELECT ST_GeomFromText('{geo.poly4326.wkt}') AS g")
    tf = "ST_Transform({}, 'EPSG:4326', 'EPSG:5070', always_xy := true)"
    out = {}
    q = {
        "seg": f"""SELECT class, len(speed_limits) > 0 AS sp, len(road_surface) > 0 AS su,
                          list_transform(sources, lambda s: s.dataset) AS ds,
                          ST_Length({tf.format('geometry')}) / 1000 AS km,
                          ST_X(ST_Centroid({tf.format('geometry')})) AS x, ST_Y(ST_Centroid({tf.format('geometry')})) AS y
                   FROM read_parquet('{BASE}/theme=transportation/type=segment/*', hive_partitioning=1), poly
                   WHERE {bb} AND subtype = 'road' AND ST_Intersects(geometry, poly.g)""",
        "bld": f"""SELECT height IS NOT NULL AS h, num_floors IS NOT NULL AS f,
                          list_transform(sources, lambda s: s.dataset) AS ds,
                          ST_X(ST_Centroid({tf.format('geometry')})) AS x, ST_Y(ST_Centroid({tf.format('geometry')})) AS y
                   FROM read_parquet('{BASE}/theme=buildings/type=building/*', hive_partitioning=1), poly
                   WHERE {bb} AND ST_Intersects(geometry, poly.g)""",
        "plc": f"""SELECT basic_category AS cat, taxonomy."primary" AS tax, brand IS NOT NULL AS br, confidence,
                          names."primary" AS name,
                          ST_X({tf.format('geometry')}) AS x, ST_Y({tf.format('geometry')}) AS y
                   FROM read_parquet('{BASE}/theme=places/type=place/*', hive_partitioning=1), poly
                   WHERE {bb} AND ST_Intersects(geometry, poly.g)""",
    }
    for k, sql in q.items():
        p = odir / f"{city}-{k}.parquet"
        if not p.exists():
            con.execute(f"COPY ({sql}) TO '{p}' (FORMAT parquet)")
        out[k] = p
    return out


def find_center(plc):
    import numpy as np
    x, y = plc["x"].to_numpy(), plc["y"].to_numpy()
    cx, cy = np.floor(x / 1000).astype(np.int64), np.floor(y / 1000).astype(np.int64)
    cells = Counter(zip(cx.tolist(), cy.tolist()))
    (gx, gy), n = cells.most_common(1)[0]
    center = ((gx + .5) * 1000, (gy + .5) * 1000)
    ch = plc[(plc["cat"] == "city_hall") | (plc["tax"] == "city_hall")]
    hall = None
    if len(ch):
        d = np.hypot(ch["x"] - center[0], ch["y"] - center[1])
        i = int(d.argmin())
        hall = {"name": ch["name"].iloc[i], "x": float(ch["x"].iloc[i]), "y": float(ch["y"].iloc[i]),
                "km_from_densest_cell": round(float(d.iloc[i]) / 1000, 2), "candidates": int(len(ch))}
    return {"densest_cell": center, "places_in_cell": int(n), "city_hall": hall}


def overture_measure(files, geo):
    import pandas as pd
    seg, bld, plc = (pd.read_parquet(files[k]) for k in ("seg", "bld", "plc"))
    r = {"aland_km2": geo.aland_km2, "r_eq_km": geo.r_km}
    seg["grp"] = seg["class"].map(lambda c: "major" if c in MAJOR else ("local" if c in LOCAL else "other"))
    road = seg[seg["grp"] != "other"].copy()
    r["service_km"] = float(seg.loc[seg["class"] == "service", "km"].sum())
    r["other_km"] = float(seg.loc[(seg["grp"] == "other") & (seg["class"] != "service"), "km"].sum())
    r["segment_class_km"] = {str(k): float(v) for k, v in seg.groupby("class")["km"].sum().items()}

    def shares(df):
        km = float(df["km"].sum())
        return {"road_km": km, "share_speed": float(df.loc[df.sp == True, "km"].sum()) / km if km else None,
                "share_surface": float(df.loc[df.su == True, "km"].sum()) / km if km else None}

    r.update(shares(road))
    st = [geo.strata(x, y) for x, y in zip(road["x"], road["y"])]
    for key in ("band", "sband", "ua"):
        if st and key in st[0]:
            road[key] = [s[key] for s in st]
            r[f"by_{key}"] = {str(k): shares(g) for k, g in road.groupby(key)}
    r["by_cls"] = {k: shares(g) for k, g in road.groupby("grp")}
    src = defaultdict(float)
    for ds, km in zip(road["ds"], road["km"]):
        for d in set(ds if ds is not None else []):
            src[str(d)] += km
    r["segment_sources_km"] = dict(src)
    nb = len(bld)
    r["buildings"] = nb
    r["share_height"] = float(bld.h.mean()) if nb else None
    r["share_floors"] = float(bld.f.mean()) if nb else None
    bsrc = Counter()
    for ds in bld["ds"]:
        for d in set(ds if ds is not None else []):
            bsrc[str(d)] += 1
    r["building_sources"] = dict(bsrc)
    r["places"] = len(plc)
    r["share_brand"] = float(plc.br.mean()) if len(plc) else None
    r["share_conf50"] = float((plc.confidence >= .5).mean()) if len(plc) else None
    return r


def run_overture(cities_dir, ua_zip, out_dir):
    import duckdb
    import pandas as pd
    out = Path(out_dir); odir = out / "overture"; odir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    tmp = out / "duckdb_tmp"; tmp.mkdir(exist_ok=True)
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
    con.execute(f"SET memory_limit='6GB'; SET threads=6; SET preserve_insertion_order=false; SET temp_directory='{tmp}'")
    centers, res = {}, {}
    cj, rj = out / "centers.json", out / "overture.json"
    if cj.exists():
        centers = json.loads(cj.read_text())
    if rj.exists():
        res = json.loads(rj.read_text())
    for gj in sorted(Path(cities_dir).glob("*.geojson")):
        c = gj.stem
        if c in res:
            continue
        geo = Geo(gj, ua_zip)
        files = overture_extract(con, geo, c, odir)
        centers[c] = find_center(pd.read_parquet(files["plc"]))
        geo.center = centers[c]["densest_cell"]
        res[c] = overture_measure(files, geo)
        print(json.dumps({"city": c, "road_km": round(res[c]["road_km"], 1), "share_speed": res[c]["share_speed"],
                          "places": res[c]["places"], "center": centers[c]}, default=str), flush=True)
        cj.write_text(json.dumps(centers, indent=1, default=str))
        rj.write_text(json.dumps(res, indent=1, default=str))


# ---------------------------------------------------------------- OpenStreetMap

def mid_lonlat(g):
    t = g.get("type")
    if t == "Point":
        return g["coordinates"]
    if t == "LineString":
        cs = g["coordinates"]
    elif t == "MultiLineString":
        cs = max(g["coordinates"], key=len)
    elif t in ("Polygon",):
        cs = g["coordinates"][0]
    elif t == "MultiPolygon":
        cs = g["coordinates"][0][0]
    else:
        return None
    return cs[len(cs) // 2]


def osm_measure(lines, geo):
    """Job 503 definitions (osm_coverage.measure_lines), computed overall and per stratum."""
    from pyproj import Geod
    geod = Geod(ellps="WGS84")
    seen = set()
    M = defaultdict(lambda: defaultdict(float))   # stratum key -> counters; "all" holds the city
    src_maxspeed, src_any = Counter(), Counter()
    for line in lines:
        line = line.lstrip("\x1e").strip()
        if not line:
            continue
        f = json.loads(line)
        p = f.get("properties", {})
        key = (p.get("@type"), p.get("@id"))
        if key in seen:
            continue
        seen.add(key)
        g = f.get("geometry") or {}
        ll = mid_lonlat(g)
        keys = ["all"]
        if ll is not None:
            x, y = geo.tr.transform(ll[0], ll[1])
            for k, v in geo.strata(x, y).items():
                keys.append(f"{k}:{v}")
        hw = p.get("highway")
        is_point = g.get("type") == "Point"

        def add(name, v=1.0, ks=keys):
            for k in ks:
                M[k][name] += v
        if p.get("amenity") == "bench" or p.get("leisure") == "picnic_table":
            add("benches")
        if "entrance" in p:
            add("entrances")
        if is_point:
            if hw == "crossing":
                add("crossing_nodes")
            if "kerb" in p or p.get("barrier") == "kerb":
                add("kerbs")
            if hw == "traffic_signals":
                add("signal_nodes")
            continue
        km = 0.0
        t = g.get("type")
        parts = [g["coordinates"]] if t == "LineString" else (g["coordinates"] if t == "MultiLineString" else [])
        for cs in parts:
            km += geod.line_length([c[0] for c in cs], [c[1] for c in cs]) / 1000.0
        if km == 0:
            continue
        if hw in OSM_ROAD:
            ks = keys + [f"cls:{'major' if hw in OSM_MAJOR else 'local'}"]
            add("road_km", km, ks)
            for tg in ROAD_TAGS:
                if tg in p:
                    add(f"road_km_{tg}", km, ks)
            if any(k in p for k in ("sidewalk", "sidewalk:left", "sidewalk:right", "sidewalk:both")):
                add("road_km_sidewalk_tag", km, ks)
            if any(k.startswith("cycleway") for k in p):
                add("road_km_cycleway_tag", km, ks)
            if any(k.startswith("tiger:") for k in p):
                add("road_km_tiger", km, ["all"])
            if "source:maxspeed" in p:
                add("road_km_source_maxspeed", km, ["all"])
                src_maxspeed[str(p["source:maxspeed"])[:60]] += km
            if "source" in p:
                add("road_km_source", km, ["all"])
                src_any[str(p["source"])[:60]] += km
        elif hw == "service":
            add("service_km", km)
        elif hw in PED_CLASSES:
            add("ped_km", km)
            if hw == "footway" and p.get("footway") == "sidewalk":
                add("sidewalk_km", km)
            if hw == "footway" and p.get("footway") == "crossing":
                add("crossing_ways")
    res = {}
    for k, m in M.items():
        R = m["road_km"] or float("nan")
        r = dict(m)
        for tg in ROAD_TAGS + ["sidewalk_tag", "cycleway_tag"]:
            r[f"share_{tg}"] = m[f"road_km_{tg}"] / R
        r["sidewalk_km_per_road_km"] = m["sidewalk_km"] / R
        r["crossings_per_road_km"] = (m["crossing_ways"] + m["crossing_nodes"]) / R
        r["kerbs_per_road_km"] = m["kerbs"] / R
        res[k] = r
    a = res.setdefault("all", {})
    a["aland_km2"] = geo.aland_km2
    a["benches_per_km2"] = M["all"]["benches"] / geo.aland_km2 if geo.aland_km2 else None
    a["entrances_per_km2"] = M["all"]["entrances"] / geo.aland_km2 if geo.aland_km2 else None
    a["source_maxspeed_top"] = src_maxspeed.most_common(5)
    a["source_top"] = src_any.most_common(5)
    return res


def run_osm(cities_dir, ua_zip, out_dir):
    out = Path(out_dir)
    centers = json.loads((out / "centers.json").read_text())
    rj = out / "osm.json"
    res = json.loads(rj.read_text()) if rj.exists() else {}
    for gj in sorted(Path(cities_dir).glob("*.geojson")):
        c = gj.stem
        if c in res or c == "sf-sample":
            continue
        pbf = Path(cities_dir) / f"{c}.f.osm.pbf"
        if not pbf.exists():
            print(json.dumps({"city": c, "error": "no extract"}), flush=True)
            continue
        geo = Geo(gj, ua_zip, center=(centers.get(c) or {}).get("densest_cell"))
        proc = subprocess.Popen(["osmium", "export", "-f", "geojsonseq", "-a", "type,id", "-o", "-", "-O", str(pbf)],
                                stdout=subprocess.PIPE, text=True)
        res[c] = osm_measure(proc.stdout, geo)
        if proc.wait() != 0:
            raise RuntimeError(f"osmium export failed for {pbf}")
        a = res[c]["all"]
        print(json.dumps({"city": c, "road_km": round(a.get("road_km", 0), 1),
                          "share_maxspeed": a.get("share_maxspeed"), "share_sidewalk_tag": a.get("share_sidewalk_tag"),
                          "crossings_per_road_km": a.get("crossings_per_road_km")}), flush=True)
        rj.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    cmd, cities_dir, ua_zip, out_dir = sys.argv[1:5]
    {"overture": run_overture, "osm": run_osm}[cmd](cities_dir, ua_zip, out_dir)
