"""Which category values exist in all eight graded cities (R-CS condition "categories present in all eight";
docs/common-source-inventory-2026-12-13.md section 6). Build chat, plan step 1, December 16, 2026.

For San Francisco and the eight graded cities (Kansas City, Pittsburgh, Seattle, Portland, Sacramento, Oakland,
Fresno, Riverside), inside each city's TIGER 2024 place polygon (the files job 501 wrote), the script counts the
category values of the sources the common-source graph reads:
  Overture 2026-10-21.0  places basic_category and taxonomy.primary (the fields gkg/stage3_places.py reads); buildings subtype and class; road segments class, subclass and
                         road_surface values
  OpenStreetMap          the filtered city extracts of job 501 (norcal or the state extract of 2026-12-12): values of
                         highway, crossing, footway, kerb, entrance, lit and the cycleway keys
  NOAA GHCNh             for each city, the nearest station whose id starts with USW (an airport weather station)
                         to the polygon's centroid; which of the variables the San Francisco build reads carry at
                         least one value in the year 2025 file (report type FM15 where the file gives the variable a report type)
It writes counts only, and for each attribute the San Francisco values that are missing in at least one graded city,
with San Francisco's count of each. It changes no database.

Usage: python -I category_presence.py <cities_dir> <osm_dir> <ghcnh_station_list> <ghcnh_dir> <out_json>
"""
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
from shapely.geometry import shape

REL = "2026-10-21.0"
BASE = f"s3://overturemaps-us-west-2/release/{REL}"
GRADED = ["kansas-city-mo", "pittsburgh-pa", "seattle-wa", "portland-or", "sacramento-ca", "oakland-ca", "fresno-ca",
          "riverside-ca"]
SF = "san-francisco-ca"
OSM_KEYS = ["highway", "crossing", "footway", "kerb", "entrance", "lit", "cycleway", "cycleway:left", "cycleway:right",
            "cycleway:both"]
# Variables relations/weather.py reads from GHCNh (columns of the year files).
GHCNH_VARS = ["temperature", "dew_point_temperature", "wind_speed", "precipitation", "visibility", "sky_cover_summation_1",
              "pres_wx_MW1", "pres_wx_AU1"]
GHCNH_URL = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/2025/parquet"


def overture(con, poly):
    x0, y0, x1, y1 = poly.bounds
    bb = f"bbox.xmin <= {x1} AND bbox.xmax >= {x0} AND bbox.ymin <= {y1} AND bbox.ymax >= {y0}"
    con.execute(f"CREATE OR REPLACE TEMP TABLE poly AS SELECT ST_GeomFromText('{poly.wkt}') AS g")
    q = lambda sql: {str(k): int(v) for k, v in con.execute(sql).fetchall()}
    r = {}
    # The builder (gkg/stage3_places.py) reads basic_category and taxonomy."primary"; this release has no categories column.
    for col, expr in (("place_basic_category", "basic_category"), ("place_taxonomy_primary", 'taxonomy."primary"')):
        r[col] = q(f"""SELECT {expr}, count(*) FROM read_parquet('{BASE}/theme=places/type=place/*', hive_partitioning=1) p, poly
                     WHERE {bb} AND ST_Intersects(p.geometry, poly.g) GROUP BY 1""")
    for col in ("subtype", "class"):
        r[f"building_{col}"] = q(f"""SELECT {col}, count(*) FROM read_parquet('{BASE}/theme=buildings/type=building/*', hive_partitioning=1) b, poly
                                   WHERE {bb} AND ST_Intersects(b.geometry, poly.g) GROUP BY 1""")
    seg = f"""(SELECT * FROM read_parquet('{BASE}/theme=transportation/type=segment/*', hive_partitioning=1) s, poly
              WHERE {bb} AND s.subtype = 'road' AND ST_Intersects(s.geometry, poly.g))"""
    r["segment_class"] = q(f"SELECT class, count(*) FROM {seg} GROUP BY 1")
    r["segment_subclass"] = q(f"SELECT subclass, count(*) FROM {seg} GROUP BY 1")
    r["road_surface"] = q(f"SELECT x.value, count(*) FROM {seg}, unnest(road_surface) AS t(x) GROUP BY 1")
    return r


def osm(pbf):
    c = defaultdict(Counter)
    seen = set()
    p = subprocess.Popen(["osmium", "export", "-f", "geojsonseq", "-a", "type,id", "-o", "-", "-O", str(pbf)],
                         stdout=subprocess.PIPE, text=True)
    for line in p.stdout:
        f = json.loads(line.lstrip("\x1e"))
        pr = f["properties"]
        k = (pr.get("@type"), pr.get("@id"))
        if k in seen:
            continue
        seen.add(k)
        for key in OSM_KEYS:
            if key in pr:
                c["osm_" + key][str(pr[key])] += 1
    if p.wait() != 0:
        raise RuntimeError(f"osmium export failed for {pbf}")
    return {k: dict(v) for k, v in c.items()}


def usw_by_distance(stations, lon, lat, max_km=40.0):
    """USW stations within max_km of the point, nearest first, as (km, id, name)."""
    out = []
    for s in stations:
        if not s["GHCN_ID"].startswith("USW"):
            continue
        d = math.hypot((float(s["LONGITUDE"]) - lon) * math.cos(math.radians(lat)), float(s["LATITUDE"]) - lat) * 111.2
        if d <= max_km:
            out.append((d, s["GHCN_ID"], s["NAME"].strip()))
    return sorted(out)


def nearest_usw(stations, lon, lat):
    return usw_by_distance(stations, lon, lat)[0]


def nearest_reporting_usw(con, stations, lon, lat, ghcnh_dir):
    """Job 522 rule: the nearest USW station within 40 km that has a 2025 GHCNh file. Job 521 took the nearest USW
    station whatever its record, and six of the eight had no 2025 file (closed or non-hourly city stations)."""
    tried = []
    for d, sid, name in usw_by_distance(stations, lon, lat):
        r = ghcnh(con, sid, ghcnh_dir)
        if "error" not in r:
            return {"id": sid, "name": name, "km_from_centroid": round(d, 1), "skipped_without_2025_file": tried}, r
        tried.append(sid)
    return {"id": None, "skipped_without_2025_file": tried}, {"error": "no USW station within 40 km has a 2025 file"}


def ghcnh(con, sid, ghcnh_dir):
    f = Path(ghcnh_dir) / f"GHCNh_{sid}_2025.parquet"
    if not f.exists():
        r = subprocess.run(["curl", "-sSfL", "--retry", "5", "--retry-delay", "20", "-m", "600", "-o", f"{f}.part",
                            f"{GHCNH_URL}/GHCNh_{sid}_2025.parquet"])
        if r.returncode != 0:
            return {"error": "download failed"}
        Path(f"{f}.part").replace(f)
    cols = {d[0] for d in con.execute(f"SELECT * FROM read_parquet('{f}') LIMIT 0").description}
    out = {}
    for v in GHCNH_VARS:
        if v not in cols:
            out[v] = 0
            continue
        rt = f"{v}_Report_Type" if f"{v}_Report_Type" in cols else None
        cond2 = f"AND trim(CAST({rt} AS VARCHAR)) = 'FM15'" if rt else ""   # weather.py compares with "FM15"
        out[v] = con.execute(f"""SELECT count(*) FROM read_parquet('{f}') WHERE {v} IS NOT NULL
                                 AND trim(CAST({v} AS VARCHAR)) <> '' {cond2}""").fetchone()[0]
    return out


def weather_only(cities_dir, station_list, ghcnh_dir, out_json):
    """Rerun the GHCNh part only (job 522) on the result file of job 521, then rewrite the weather summary."""
    import csv
    con = duckdb.connect()
    stations = list(csv.DictReader(open(station_list, encoding="utf-8", errors="replace")))
    doc = json.loads(Path(out_json).read_text())
    res = doc["cities"]
    for c in GRADED:
        ct = shape(json.loads((Path(cities_dir) / f"{c}.geojson").read_text())["features"][0]["geometry"]).centroid
        res[c]["ghcnh_station"], res[c]["ghcnh_rows_with_value_2025"] = nearest_reporting_usw(con, stations, ct.x, ct.y, ghcnh_dir)
        print(c, res[c]["ghcnh_station"], res[c]["ghcnh_rows_with_value_2025"], flush=True)
    w = {}
    for v in GHCNH_VARS:
        w[v] = {"sf_rows": res[SF]["ghcnh_rows_with_value_2025"].get(v),
                "absent_in": [g for g in GRADED if not res[g]["ghcnh_rows_with_value_2025"].get(v)]}
    doc["sf_values_missing_in_a_graded_city"]["ghcnh_variables"] = w
    Path(out_json).write_text(json.dumps(doc, indent=1, default=str))
    print("ghcnh_variables", {v: x["absent_in"] for v, x in w.items()})


def main(cities_dir, osm_dir, station_list, ghcnh_dir, out_json):
    import csv
    con = duckdb.connect()
    tmp = Path(out_json).parent / "duckdb_tmp"; tmp.mkdir(parents=True, exist_ok=True)
    Path(ghcnh_dir).mkdir(parents=True, exist_ok=True)
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
    con.execute(f"SET memory_limit='6GB'; SET threads=4; SET preserve_insertion_order=false; SET temp_directory='{tmp}'")
    stations = list(csv.DictReader(open(station_list, encoding="utf-8", errors="replace")))
    res = {}
    for c in [SF] + GRADED:
        poly = shape(json.loads((Path(cities_dir) / f"{c}.geojson").read_text())["features"][0]["geometry"])
        r = overture(con, poly)
        r.update(osm(Path(osm_dir) / f"{c}.f.osm.pbf"))
        ct = poly.centroid
        d, sid, name = nearest_usw(stations, ct.x, ct.y)
        if c == SF:   # the San Francisco build reads SFO; the city polygon includes the Farallon Islands, which moves its centroid
            d, sid, name = 0.0, "USW00023234", "SAN FRANCISCO INTL AP (station of the San Francisco build)"
        r["ghcnh_station"] = {"id": sid, "name": name, "km_from_centroid": round(d, 1)}
        r["ghcnh_rows_with_value_2025"] = ghcnh(con, sid, ghcnh_dir)
        res[c] = r
        print(c, {k: len(v) for k, v in r.items() if isinstance(v, dict)}, flush=True)
        Path(out_json).write_text(json.dumps({"cities": res}, indent=1, default=str))
    # San Francisco values missing in at least one graded city
    gaps = {}
    for attr, sfv in res[SF].items():
        if attr.startswith("ghcnh"):
            continue
        miss = {}
        for v, n in sfv.items():
            absent = [g for g in GRADED if res[g].get(attr, {}).get(v, 0) == 0]
            if absent:
                miss[v] = {"sf_count": n, "absent_in": absent}
        gaps[attr] = {"sf_values": len(sfv), "sf_values_in_all_eight": len(sfv) - len(miss),
                      "sf_count_total": sum(sfv.values()), "sf_count_in_values_missing_somewhere": sum(m["sf_count"] for m in miss.values()),
                      "missing": dict(sorted(miss.items(), key=lambda kv: -kv[1]["sf_count"]))}
    w = {}
    for v in GHCNH_VARS:
        absent = [g for g in GRADED if not res[g]["ghcnh_rows_with_value_2025"].get(v)]
        w[v] = {"sf_rows": res[SF]["ghcnh_rows_with_value_2025"].get(v), "absent_in": absent}
    gaps["ghcnh_variables"] = w
    Path(out_json).write_text(json.dumps({"cities": res, "sf_values_missing_in_a_graded_city": gaps}, indent=1, default=str))
    for attr, g in gaps.items():
        if attr == "ghcnh_variables":
            print(attr, {v: x["absent_in"] for v, x in g.items()})
        else:
            print(attr, "SF values", g["sf_values"], "in all eight", g["sf_values_in_all_eight"], "SF items in values missing somewhere",
                  g["sf_count_in_values_missing_somewhere"], "of", g["sf_count_total"])


if __name__ == "__main__":
    if sys.argv[1] == "--weather-only":
        weather_only(*sys.argv[2:6])
    else:
        main(*sys.argv[1:6])
