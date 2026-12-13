"""OpenStreetMap coverage per city for the common-source inventory (build chat, step 2, December 12, 2026).

Reads the per-city filtered extracts that job 501 wrote (<city>.f.osm.pbf, cut to the TIGER 2024 place polygon with
osmium's "smart" strategy, so ways that cross the city limit are kept whole and lengths are slightly overstated at the
edge). Exports each to GeoJSON sequences with osmium and measures the tags the San Francisco GKG reads.

Definitions (fixed before any city result was read):
  road        highway in ROAD_CLASSES (motorway to living_street, with links); service roads counted separately
  share_<tag> road length carrying the tag (any value, "no" included), divided by road length
  sidewalk tag: any of sidewalk, sidewalk:left, sidewalk:right, sidewalk:both
  cycleway tag: any key that starts with "cycleway"
  sidewalk_km_per_road_km: length of highway=footway with footway=sidewalk, divided by road length (both sides
              mapped gives about 2)
  crossings_per_road_km: ways with footway=crossing plus nodes with highway=crossing, per road km
  kerbs: nodes tagged kerb=* or barrier=kerb; kerb_lowered_share = kerb in (lowered, flush) among nodes with kerb=*
  benches_per_km2: amenity=bench plus leisure=picnic_table (points, ways or areas), per land km2 (TIGER ALAND)
  entrances: features tagged entrance=*
A closed way can appear twice in osmium's export (line and area); each (type, id) is counted once.

Usage: python osm_coverage.py <cities_dir> <out_json> [city ...]
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from pyproj import Geod

GEOD = Geod(ellps="WGS84")
ROAD_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
                "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
PED_CLASSES = {"footway", "path", "pedestrian", "steps", "cycleway", "bridleway"}
ROAD_TAGS = ["lanes", "maxspeed", "surface", "lit", "width", "oneway"]


def line_km(coords):
    lons = [c[0] for c in coords]; lats = [c[1] for c in coords]
    return GEOD.line_length(lons, lats) / 1000.0


def lines_of(geom):
    t = geom["type"]
    if t == "LineString":
        return [geom["coordinates"]]
    if t == "MultiLineString":
        return geom["coordinates"]
    return []


def measure(pbf, aland_km2):
    proc = subprocess.Popen(["osmium", "export", "-f", "geojsonseq", "-a", "type,id", "-o", "-", "-O", str(pbf)],
                            stdout=subprocess.PIPE, text=True)
    r = measure_lines(proc.stdout, aland_km2)
    if proc.wait() != 0:
        raise RuntimeError(f"osmium export failed for {pbf}")
    return r


def measure_lines(lines, aland_km2):
    seen = set()
    m = defaultdict(float)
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
        hw = p.get("highway")
        is_point = g.get("type") == "Point"
        if p.get("amenity") == "bench" or p.get("leisure") == "picnic_table":
            m["benches"] += 1
        if "entrance" in p:
            m["entrances"] += 1
        if p.get("amenity") == "parking":
            m["parking"] += 1
        if p.get("leisure") in ("park", "garden", "playground", "dog_park"):
            m["parks"] += 1
        if is_point:
            if hw == "crossing":
                m["crossing_nodes"] += 1
            if "kerb" in p or p.get("barrier") == "kerb":
                m["kerbs"] += 1
                if p.get("kerb") in ("lowered", "flush"):
                    m["kerbs_lowered"] += 1
                if "kerb" in p:
                    m["kerbs_typed"] += 1
            if hw == "traffic_signals":
                m["signal_nodes"] += 1
            if hw == "street_lamp":
                m["street_lamps"] += 1
            continue
        km = sum(line_km(c) for c in lines_of(g))
        if km == 0:
            continue
        if hw in ROAD_CLASSES:
            m["road_km"] += km
            for t in ROAD_TAGS:
                if t in p:
                    m[f"road_km_{t}"] += km
            if any(k in p for k in ("sidewalk", "sidewalk:left", "sidewalk:right", "sidewalk:both")):
                m["road_km_sidewalk_tag"] += km
            if any(k.startswith("cycleway") for k in p):
                m["road_km_cycleway_tag"] += km
        elif hw == "service":
            m["service_km"] += km
        elif hw in PED_CLASSES:
            m["ped_km"] += km
            if hw == "footway" and p.get("footway") == "sidewalk":
                m["sidewalk_km"] += km
            if hw == "footway" and p.get("footway") == "crossing":
                m["crossing_ways"] += 1
            if hw == "cycleway":
                m["cycleway_km"] += km
            if "lit" in p:
                m["ped_km_lit"] += km
            if "surface" in p:
                m["ped_km_surface"] += km
    r = dict(m)
    R = m["road_km"] or float("nan")
    r["aland_km2"] = aland_km2
    for t in ROAD_TAGS + ["sidewalk_tag", "cycleway_tag"]:
        r[f"share_{t}"] = m[f"road_km_{t}"] / R
    r["sidewalk_km_per_road_km"] = m["sidewalk_km"] / R
    r["crossings_per_road_km"] = (m["crossing_ways"] + m["crossing_nodes"]) / R
    r["kerbs_per_road_km"] = m["kerbs"] / R
    r["kerb_lowered_share"] = m["kerbs_lowered"] / m["kerbs_typed"] if m["kerbs_typed"] else None
    r["benches_per_km2"] = m["benches"] / aland_km2 if aland_km2 else None
    r["entrances_per_km2"] = m["entrances"] / aland_km2 if aland_km2 else None
    r["ped_share_lit"] = m["ped_km_lit"] / m["ped_km"] if m["ped_km"] else None
    r["ped_share_surface"] = m["ped_km_surface"] / m["ped_km"] if m["ped_km"] else None
    return r


def main(cities_dir, out_json, only=None):
    d = Path(cities_dir)
    res = {}
    for gj in sorted(d.glob("*.geojson")):
        c = gj.stem
        if c == "sf-sample" or (only and c not in only):
            continue
        props = json.loads(gj.read_text())["features"][0]["properties"]
        aland = float(props.get("ALAND", 0)) / 1e6
        res[c] = measure(d / f"{c}.f.osm.pbf", aland)
        print(c, {k: round(v, 3) if isinstance(v, float) else v for k, v in res[c].items() if k.startswith("share_")},
              flush=True)
    Path(out_json).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], set(sys.argv[3:]) or None)
