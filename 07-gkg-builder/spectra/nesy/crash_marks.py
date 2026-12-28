"""Streets and ways whose inputs leave the deciding run because they may follow past crashes (register v61 N7, v65, v68).

  python -I crash_marks.py <teacher export> <common export> <out.parquet>

One row per road segment and per separately mapped cycleway of San Francisco, named by its urn, which the full graph, the
Common export and Low share (their entity numbers differ). The marks come from city data, so the file stays outside Low;
the loader uses it only to remove.
  speed20    the city's speed limit is 20 mph, whatever its year
  lane_out   the city lists a protected lane (class IV) installed in 2019 or later, or without a year
  iv_out     no protected lane may show: every segment except those where the city dates one before 2019
  slow       the city lists the segment as a Slow Street, whatever the date
  cycleway   a separately mapped cycleway with at least 80% of its length within 15 m of a lane_out segment
The program also counts the streets that the city changed in 2024-2025; the export hides their new values.
"""
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

BESIDE_M, BESIDE_SHARE = 15.0, 0.8


def marks(r, c, slow, p):
    """r: road segments (eid, urn, length_m, geom); c: the city's street fields; slow: eids of Slow Street segments;
    p: cycleways (urn, geom), geometry in meters. Returns the mark table and the segments changed in 2024-2025."""
    c = c.set_index("seg_eid").reindex(r.eid).reset_index(drop=True)
    year = pd.to_numeric(c.bikeway_install_date.astype("string").str[:4], errors="coerce").astype(float).to_numpy()
    iv = c.bikeway_classes.map(lambda x: isinstance(x, str) and "IV" in x.split(";")).to_numpy(bool)
    old = iv & (year < 2019)
    d = pd.DataFrame({"urn": r.urn.to_numpy(object), "speed20": (c.city_speed_limit_mph == 20).to_numpy(bool), "lane_out": iv & ~old, "iv_out": ~old,
                      "slow": r.eid.isin(slow).to_numpy(bool), "cycleway": False})
    near = np.zeros(len(p), bool)
    if d.lane_out.any() and len(p):
        g = p.geom.to_numpy(object)
        zone = shapely.union_all(shapely.buffer(r.geom.to_numpy(object)[d.lane_out.to_numpy()], BESIDE_M))
        near = shapely.length(shapely.intersection(g, zone)) >= BESIDE_SHARE * np.maximum(shapely.length(g), 1e-9)
    w = pd.DataFrame({"urn": p.urn.to_numpy(object)[near], "speed20": False, "lane_out": False, "iv_out": False, "slow": False, "cycleway": True})
    moved = lambda k: c[k].astype("string").str[:4].isin(["2024", "2025"]).fillna(False).to_numpy(bool)
    return pd.concat([d, w], ignore_index=True), {"speed limit": moved("speed_limit_mtab_date"), "bikeway": moved("bikeway_install_date")}, near


if __name__ == "__main__":
    teacher, common, out = sys.argv[1:4]
    T = Transformer.from_crs(4326, 3310, always_xy=True)
    read = lambda t, k: pd.read_parquet(f"{teacher}/attributes/{t}.parquet", columns=k)
    geom = lambda h: shapely.transform(shapely.from_wkb(h.to_numpy(object)), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
    r = read("road_segment", ["eid", "urn", "length_m", "geom_wkb_hex"])
    p = read("pedestrian_edge", ["eid", "urn", "edge_class", "length_m", "geom_wkb_hex"])
    p = p[p.edge_class == "cycleway"].reset_index(drop=True)
    r["geom"], p["geom"] = geom(r.geom_wkb_hex), geom(p.geom_wkb_hex)
    c = read("segment_city_attr", None)
    for t, d in (("road_segment", r), ("pedestrian_edge", p)):
        u = set(pd.read_parquet(f"{common}/attributes/{t}.parquet", columns=["urn"]).urn)
        if not set(d.urn) <= u or d.urn.duplicated().any():
            raise SystemExit(f"{t}: the two exports do not hold the same features once each")
    if c.seg_eid.duplicated().any():
        raise SystemExit("segment_city_attr repeats a segment")
    a = pd.read_parquet(f"{teacher}/aux_entities.parquet", columns=["eid", "kind", "props"])
    a = a[a.kind == "countermeasure"]
    ss = set(a.eid[a.props.map(lambda x: json.loads(x).get("city_measure") == "slow street")])
    on = pd.read_parquet(f"{teacher}/edges/rel_118_uko_countermeasureOn.parquet", columns=["subj", "obj"])
    d, moved, near = marks(r, c, set(on.obj[on.subj.isin(ss)]), p)
    if d.urn.duplicated().any():
        raise SystemExit("a street and a cycleway share an urn")
    s = d[:len(r)]
    for k in ("speed20", "lane_out", "slow"):
        print(k, int(s[k].sum()), round(float(r.length_m[s[k].to_numpy()].sum() / 1000), 2), "km")
    print("cycleway", int(near.sum()), round(float(p.length_m[near].sum() / 1000), 2), "km of", round(float(p.length_m.sum() / 1000), 2))
    for k, m in moved.items():
        print("changed in 2024-2025:", k, int(m.sum()), round(float(r.length_m[m].sum() / 1000), 2), "km")
    d.sort_values("urn").to_parquet(out, index=False)
    print("sha256", hashlib.sha256(open(out, "rb").read()).hexdigest())
