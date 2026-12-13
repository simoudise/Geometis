"""Overture coverage per city for the common-source inventory (build chat, step 2, December 12, 2026).

Uses the Overture release the San Francisco GKG uses (gkg/config.py OVERTURE_RELEASE) and reads it from S3 the way the
builder does (DuckDB httpfs, bounding-box pushdown). Keeps features that intersect the TIGER 2024 place polygon.
Writes counts and shares only.

Definitions (fixed before any city result was read):
  road segments  subtype 'road'; km in EPSG:5070 (CONUS Albers); share_speed = km with any speed_limits entry;
                 share_surface = km with any road_surface entry
  buildings      count; share_height = height not null; share_floors = num_floors not null
  places         count; share_brand = brand not null; share_conf50 = confidence >= 0.5; places per 1,000 residents
                 is computed later from ACS, not here

Usage: python overture_coverage.py <cities_dir> <out_json> [city ...]
"""
import json
import sys
from pathlib import Path

import duckdb
from shapely.geometry import shape

REL = "2026-10-21.0"
BASE = f"s3://overturemaps-us-west-2/release/{REL}"


def city(con, poly):
    x0, y0, x1, y1 = poly.bounds
    bb = f"bbox.xmin <= {x1} AND bbox.xmax >= {x0} AND bbox.ymin <= {y1} AND bbox.ymax >= {y0}"
    con.execute(f"CREATE OR REPLACE TEMP TABLE poly AS SELECT ST_GeomFromText('{poly.wkt}') AS g")
    r = {}
    r["segments"] = con.execute(f"""
        WITH s AS (SELECT class, speed_limits, road_surface, geometry FROM read_parquet('{BASE}/theme=transportation/type=segment/*', hive_partitioning=1)
                   WHERE {bb} AND subtype = 'road'),
             k AS (SELECT class, speed_limits IS NOT NULL AND len(speed_limits) > 0 AS sp,
                          road_surface IS NOT NULL AND len(road_surface) > 0 AS su,
                          ST_Length(ST_Transform(geometry, 'EPSG:4326', 'EPSG:5070', always_xy := true)) / 1000 AS km
                   FROM s, poly WHERE ST_Intersects(s.geometry, poly.g))
        SELECT sum(km), sum(km) FILTER (WHERE sp), sum(km) FILTER (WHERE su), count(*) FROM k""").fetchone()
    r["segment_classes"] = dict(con.execute(f"""
        WITH s AS (SELECT class, geometry FROM read_parquet('{BASE}/theme=transportation/type=segment/*', hive_partitioning=1)
                   WHERE {bb} AND subtype = 'road')
        SELECT class, sum(ST_Length(ST_Transform(geometry, 'EPSG:4326', 'EPSG:5070', always_xy := true)) / 1000)
        FROM s, poly WHERE ST_Intersects(s.geometry, poly.g) GROUP BY 1""").fetchall())
    r["buildings"] = con.execute(f"""
        WITH b AS (SELECT height, num_floors, geometry FROM read_parquet('{BASE}/theme=buildings/type=building/*', hive_partitioning=1)
                   WHERE {bb})
        SELECT count(*), count(height), count(num_floors) FROM b, poly WHERE ST_Intersects(b.geometry, poly.g)""").fetchone()
    r["places"] = con.execute(f"""
        WITH p AS (SELECT brand, confidence, geometry FROM read_parquet('{BASE}/theme=places/type=place/*', hive_partitioning=1)
                   WHERE {bb})
        SELECT count(*), count(brand), count(*) FILTER (WHERE confidence >= 0.5)
        FROM p, poly WHERE ST_Intersects(p.geometry, poly.g)""").fetchone()
    km, km_sp, km_su, n = r["segments"]
    nb, nh, nf = r["buildings"]
    npl, nbr, nc = r["places"]
    return {"road_km": km, "road_segments": n, "share_speed": (km_sp or 0) / km if km else None,
            "share_surface": (km_su or 0) / km if km else None, "segment_class_km": r["segment_classes"],
            "buildings": nb, "share_height": nh / nb if nb else None, "share_floors": nf / nb if nb else None,
            "places": npl, "share_brand": nbr / npl if npl else None, "share_conf50": nc / npl if npl else None}


def main(cities_dir, out_json, only=None):
    con = duckdb.connect()
    tmp = Path(out_json).parent / "duckdb_tmp"; tmp.mkdir(parents=True, exist_ok=True)
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
    con.execute(f"SET memory_limit='4GB'; SET threads=4; SET preserve_insertion_order=false; SET temp_directory='{tmp}'")
    res = {}
    for gj in sorted(Path(cities_dir).glob("*.geojson")):
        c = gj.stem
        if c == "sf-sample" or (only and c not in only):
            continue
        poly = shape(json.loads(gj.read_text())["features"][0]["geometry"])
        res[c] = city(con, poly)
        print(c, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in res[c].items() if k != "segment_class_km"},
              flush=True)
        Path(out_json).write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]) or None)
