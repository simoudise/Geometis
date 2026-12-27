"""Low Common Data Model for San Francisco: thin a copy of the Common export, then recompute what depends on it.

Decisions: register v52-v56; targets: docs/sf-common-levels-definition-2026-12-26.md section 2, Low column (the
25th-percentile city of the 46-city survey). Neither database is read or written: input is the Common export r2 of
December 17, output is a new folder with the same layout and a manifest with the SHA-256 of every file.

  (all runs also take --survey-overture V and --survey-paths P, the 46-city measures of job 619)
  python -I thin_low.py --export E --osm O --survey S --centers C --out OUT --draw N     build one draw
  python -I thin_low.py --export E --osm O --survey S --centers C --out OUT --validate   remove nothing, recompute
                                    every derived value and compare it with the export (test of this program)

Rules
- Strata: road class (major, local) x distance from downtown in bands of the city's equivalent radius (0.25, 0.5, 1).
  Downtown is the densest 1 km cell of places (centers.json). Stratum target = city target x median over the surveyed
  cities of (class share / city share) x the same for the band. ASSUMPTION: the two effects multiply. A stratum whose
  target exceeds San Francisco's own value is capped there, and the others are rescaled to keep the city-wide target.
- Pedestrian features, seats and entrances have no road class in the survey, so they use the band alone. Building
  heights have no stratum in the survey, so they are removed evenly.
- Feature = the OpenStreetMap way behind the edge (the unit a mapper edits), or the point. Each feature has one random
  rank per draw, the same for all its tags; features leave in rank order, so a level with higher targets contains Low.
- Tags are read from the ways through the export's own crosswalk, because the survey defines its targets on tags; a
  stored value survives only if its tag does. Sidewalks and crossings are recognized by the way's footway tag as well as
  by the graph's subclass, because the graph stores part of them without a subclass.
- Targets and starting values are measured on the city core; each stratum's cut-off then applies to the buffer too.
- Where San Francisco is already below a target nothing is removed.
- Other walking ways (register v64, R3): footways not tagged sidewalk or crossing, paths, pedestrian streets and steps are
  thinned like sidewalks. Then the surface and lighting tags of all walking ways that remain are thinned to the target
  share of walking km. Cycleways and bridleways keep their edges and tags (no target).
- Traffic signals (register v64, R1): the Common export holds none, so this program loads OpenStreetMap's signals from the
  same extract. Signal points within 30 m of each other are one signalized place, as in the survey; whole places leave,
  never single points. Each place that remains marks one intersection: the nearest graph node with three or more legs
  within 50 m. The mark has the full graph's form, uko:hasControlType to CONTROL_SIGNAL. attributes/signal_place.parquet
  lists the places that remain, including those with no such node. A node without the mark is unknown, not unsignalized.
  No city data enters: installation years are in a separate file (signal_marks.py).
- Speed: the class-median fallback is recomputed from the posted speeds that remain; the statutory rule is unchanged
  (register v9, v10). Level of traffic stress follows from the thinned speed, lanes, one-way and cycleway values (v56).
- Walking routes: a pedestrian fragment that thinning cuts off the walking network joins the street centerlines at the
  nearest street node, once, from its nearest point (v56). A place that attached to the main network before thinning
  attaches to it afterward. A walk that the Common export lacks stays blank if its place or landmark was off the main
  network before thinning (register v65). The network rule itself is the builder's (relations/build.py, gkg/stage3_transit.py).
"""
import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

SEED = 20261227
MAJOR = {"motorway", "trunk", "primary", "secondary", "tertiary"}
LOCAL = {"unclassified", "residential", "living_street"}
SBANDS = [0.25, 0.5, 1.0]
BAND = ["sband:0-0.25", "sband:0.25-0.5", "sband:0.5-1", "sband:>1"]
CYCLEWAY_KEYS = ("cycleway", "cycleway:both", "cycleway:left", "cycleway:right")
# road tag -> survey measure
TAGS = {"speed": "share_maxspeed", "lanes": "share_lanes", "surface": "share_surface", "lit": "share_lit",
        "oneway": "share_oneway", "cycleway": "share_cycleway_tag"}
LANDMARK = ["Museum", "Theater", "ConcertHall", "OperaHouse", "CityHall", "Courthouse", "Library",
            "GovernmentBuilding", "Stadium", "Arena"]
SIGNAL_JOIN_M, SIGNAL_NODE_M, SIGNAL_PID = 30.0, 50.0, 9001     # provenance code 9001: OpenStreetMap signals, this program
SHED_M, SHED_BETA, SHED_SNAP = 800.0, 0.002, 150.0
MIN_POSTED = 30
KMH = 1.609344


def log(**k):
    print(json.dumps({"t": time.strftime("%H:%M:%S"), **k}, default=float), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ ranks and targets

def ranks(kind, ids, draw):
    """One uniform number per feature id, fixed by (seed, draw, kind, id) and independent of row order."""
    u, inv = np.unique(np.asarray(ids).astype(str), return_inverse=True)
    r = np.array([int.from_bytes(hashlib.sha256(f"{SEED}|{draw}|{kind}|{x}".encode()).digest()[:7], "big") for x in u],
                 dtype=np.float64) / float(1 << 56)
    return r[inv]


def capped_targets(want, have, weight, total):
    """Stratum levels min(k * want, have) whose weighted sum equals total; k by bisection. If total is at or above
    what the city has, every stratum keeps what it has."""
    want, have, weight = (np.asarray(x, float) for x in (want, have, weight))
    if total >= (have * weight).sum() - 1e-12:
        return have.copy()
    f = lambda k: (np.minimum(k * want, have) * weight).sum()
    lo, hi = 0.0, 1.0
    while f(hi) < total:
        hi *= 2
        if hi > 1e9:                       # strata with a zero ratio cannot absorb the rest
            return have * total / (have * weight).sum()
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < total else (lo, mid)
    return np.minimum(hi * want, have)


def cutoff(rank, size, target):
    """Largest rank kept: features in rank order until their summed size is as close as possible to target."""
    if target <= 0 or not len(rank):
        return -1.0
    o = np.argsort(rank, kind="stable")
    r, c = rank[o], np.cumsum(size[o])
    last = np.r_[r[1:] != r[:-1], True]    # all pieces of one feature stay or leave together
    r, c = r[last], c[last]
    if c[-1] <= target * (1 + 1e-9):
        return 1.0
    i = int(np.searchsorted(c, target))
    if i > 0 and target - c[i - 1] <= c[i] - target:
        i -= 1
    return -1.0 if i == 0 and c[0] - target > target else float(r[i])


class Survey:
    def __init__(self, path, city="san-francisco-ca"):
        self.o = json.loads(Path(path).read_text())
        self.city = city

    def p25(self, f):
        return float(np.percentile([f(d["all"]) for d in self.o.values()], 25))

    def ratio(self, f, stratum):
        if stratum == "all":
            return 1.0
        x = [f(d[stratum]) / f(d["all"]) for d in self.o.values() if stratum in d and d[stratum].get("road_km") and f(d["all"])]
        x = [v for v in x if v == v]
        return float(np.median(x))


# ------------------------------------------------------------------------------------------------------- geometry

T3310 = Transformer.from_crs(4326, 3310, always_xy=True)
T5070 = Transformer.from_crs(4326, 5070, always_xy=True)
T5070I = Transformer.from_crs(5070, 4326, always_xy=True)


def geoms(col, tf=None):
    g = shapely.from_wkb(col.to_numpy(object))
    if tf is None:
        return g
    return shapely.transform(g, lambda a: np.c_[tf.transform(a[:, 0], a[:, 1])])


# ------------------------------------------------------------------------------------------------------- the build

def signal_places(xy):
    """Place number of each signal point: points within SIGNAL_JOIN_M of one another, directly or in a chain, are one place."""
    q = cKDTree(xy).query_pairs(SIGNAL_JOIN_M, output_type="ndarray").reshape(-1, 2)
    return connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(len(xy),) * 2), directed=False)[1]


def read_signals(path):
    """One row per signalized place of the extract: id (smallest OpenStreetMap point id), points, x, y (EPSG:5070)."""
    pts = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if '"traffic_signals"' not in line:
                continue
            f = json.loads(line.lstrip("\x1e"))
            p, g = f["properties"], f.get("geometry") or {}
            if p.get("highway") == "traffic_signals" and p.get("@type") == "node" and g.get("type") == "Point":
                pts[p["@id"]] = g["coordinates"][:2]
    ids = np.array(sorted(pts))
    ll = np.array([pts[i] for i in ids])
    d = pd.DataFrame(np.c_[T5070.transform(ll[:, 0], ll[:, 1])], columns=["x", "y"]).assign(id=ids)
    d["place"] = signal_places(d[["x", "y"]].to_numpy())
    return d.groupby("place").agg(id=("id", "min"), points=("id", "size"), x=("x", "mean"), y=("y", "mean")).reset_index(drop=True)


def signal_nodes(sites, n):
    """Row of the nearest graph node with three or more legs within SIGNAL_NODE_M (-1: none), its distance, and
    whether the nearest node of any kind lies in the city core."""
    g = shapely.from_wkb(n.geom_wkb_hex.to_numpy(object))
    xy = np.c_[T5070.transform(shapely.get_x(g), shapely.get_y(g))]
    c = sites[["x", "y"]].to_numpy()
    legs = np.flatnonzero(n.degree.to_numpy() >= 3)
    d, i = cKDTree(xy[legs]).query(c)
    return np.where(d <= SIGNAL_NODE_M, legs[i], -1), d, n.in_core.to_numpy()[cKDTree(xy).query(c)[1]]


class Low:
    def __init__(self, a):
        self.a, self.E, self.O = a, Path(a.export), Path(a.out)
        self.draw = 0 if a.validate else a.draw
        if self.O.exists():
            raise SystemExit(f"{self.O} exists; refusing to overwrite")
        (self.O / "edges").mkdir(parents=True)
        for d in ("attributes", "values"):
            (self.O / d).mkdir()
        self.man = {"program": "thin_low.py", "code_sha256": sha(__file__), "seed": SEED, "draw": self.draw,
                    "validate": bool(a.validate), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "input_manifest_sha256": sha(self.E / "manifest.json"), "survey_sha256": sha(a.survey), "survey_paths_sha256": sha(a.survey_paths), "osm_sha256": sha(a.osm), "thinning": {}, "files": {}}
        self.S, self.P = Survey(a.survey), Survey(a.survey_paths)
        self.nodes = pq.read_table(self.E / "nodes.parquet")
        self.signal_eid = int(self.nodes["eid"].to_numpy().max()) + 1
        self.nodes = pa.concat_tables([self.nodes, pa.table({"eid": [self.signal_eid], "uko_class": ["uko:IntersectionControlType"], "src": ["uko_individual"],
                                                             "urn": ["urn:urban-kg:CONTROL_SIGNAL"]}).select(self.nodes.column_names).cast(self.nodes.schema)])
        self.n = self.signal_eid + 1
        self.gone = np.zeros(self.n, bool)
        self.t = {k: self.read(k) for k in ("road_segment", "intersection_node", "pedestrian_edge", "pedestrian_node", "access_point",
                                            "osm_crosswalk", "building", "place", "transit_stop", "walkshed_area", "census_tract")}
        self.done = set()

    def read(self, k):
        return pq.read_table(self.E / "attributes" / f"{k}.parquet").to_pandas()

    def rel(self, curie):
        return next(p for p in (self.E / "edges").glob("rel_*.parquet") if p.name[8:-8] == curie.replace(":", "_"))

    # ------------------------------------------------------------------ tags behind each edge
    def osm(self):
        seen, rows = set(), []
        with open(self.a.osm, encoding="utf-8") as fh:
            for line in fh:
                if '"highway"' not in line:
                    continue
                p = json.loads(line.lstrip("\x1e"))["properties"]
                if p.get("@type") != "way" or "highway" not in p or p["@id"] in seen:
                    continue
                seen.add(p["@id"])
                rows.append((p["@id"], p.get("footway"), "maxspeed" in p, "lanes" in p, "surface" in p, "lit" in p, "oneway" in p,
                             any(k.startswith("cycleway") for k in p)))
        w = pd.DataFrame(rows, columns=["way", "footway", *TAGS]).set_index("way")
        x = self.t["osm_crosswalk"]
        x = x.assign(fr=(x.seg_to_frac - x.seg_from_frac).clip(lower=0)).join(w, on="osm_way_id")
        main = x.sort_values(["segment_urn", "fr", "osm_way_id"], ascending=[True, False, True]).drop_duplicates("segment_urn").set_index("segment_urn")
        for k in TAGS:
            x[k] = np.where(x[k].fillna(False).astype(bool), x.fr, 0.0)
        share = x.groupby("segment_urn")[list(TAGS)].sum().div(x.groupby("segment_urn").fr.sum().clip(lower=1e-9), axis=0)
        for name in ("road_segment", "pedestrian_edge"):
            d = self.t[name]
            d["way"] = d.urn.map(main.osm_way_id)
            d["feature"] = np.where(d.way.notna(), "w" + d.way.fillna(0).astype("int64").astype(str), "g" + d.gers_id)
            d["footway"] = d.urn.map(main.footway)
        p = self.t["pedestrian_edge"]
        for k in ("surface", "lit"):
            p["tag_" + k] = (p.urn.map(share[k]).fillna(0) >= 0.5)
        r = self.t["road_segment"]
        for k in TAGS:
            r["tag_" + k] = (r.urn.map(share[k]).fillna(0) >= 0.5)
        li = r.lts_inputs.map(lambda s: json.loads(s) if isinstance(s, str) else {})
        self.lts_in = li
        c = pq.read_table(self.E / "values" / "comfort.parquet", columns=["feature_eid", "variable"]).to_pandas()
        lit = set(c.feature_eid[c.variable == "uko:VAR_LIT"])
        p["tag_surface"] |= p.surface_type.notna() | p.eid.isin(set(c.feature_eid[c.variable == "uko:VAR_SURFACE"]))
        p["tag_lit"] |= p.eid.isin(lit)
        r["tag_speed"] |= r.speed_limit_value.notna()
        r["tag_surface"] |= r.surface_type.notna()
        r["tag_lit"] |= r.eid.isin(lit)
        r["tag_lanes"] |= li.map(lambda d: d.get("lanes_source") == "OSM lanes tag")
        r["tag_oneway"] |= li.map(lambda d: d.get("oneway") is not None) | r.access_restrictions.map(lambda s: any(map(is_oneway, rules(s))))
        r["tag_cycleway"] |= li.map(lambda d: bool(d.get("bikeway")))
        log(step="osm", ways=len(w), roads_without_way=int(r.way.isna().sum()), ped_without_way=int(self.t["pedestrian_edge"].way.isna().sum()))

    def strata(self):
        c = json.loads(Path(self.a.centers).read_text())["san-francisco-ca"]["densest_cell"]
        rkm = np.sqrt(self.S.o["san-francisco-ca"]["all"]["aland_km2"] / np.pi)
        self.man["downtown_epsg5070"], self.man["radius_km"] = c, rkm

        def band(col, line):
            g = geoms(col, T5070)
            p = shapely.line_interpolate_point(shapely.line_merge(g), 0.5, normalized=True) if line else shapely.centroid(g)
            miss = shapely.is_missing(p) | shapely.is_empty(p)
            p[miss] = shapely.centroid(g[miss])
            d = np.hypot(shapely.get_x(p) - c[0], shapely.get_y(p) - c[1]) / 1000 / rkm
            return np.searchsorted(SBANDS, d, side="right")
        for k in ("road_segment", "pedestrian_edge"):
            self.t[k]["band"] = band(self.t[k].geom_wkb_hex, True)
        r = self.t["road_segment"]
        r["cls"] = np.where(r.road_classification.isin(MAJOR), 0, np.where(r.road_classification.isin(LOCAL), 1, -1))
        self.auxt = pq.read_table(self.E / "aux_entities.parquet")
        a = self.auxt.to_pandas()
        self.aux = a
        self.pts = a[a.kind.isin(["comfort_seating", "comfort_entrance"])].copy()
        self.pts["band"] = band(self.pts.geom_wkb_hex, False)
        core = r[r.in_core & (r.cls >= 0)]
        self.road_km = core.length_m.sum() / 1000
        self.band_km = np.array([core.length_m[core.band == b].sum() / 1000 for b in range(4)])
        self.man["core_road_km"] = self.road_km
        self.man["core_road_km_by_band"] = self.band_km.tolist()

    # ------------------------------------------------------------------ thinning
    def note(self, name, **k):
        self.man["thinning"][name] = k
        log(step="thin", what=name, **{a: b for a, b in k.items() if a != "strata"})

    def thin_road_tags(self):
        r = self.t["road_segment"]
        u = ranks("road", r.feature, self.draw)
        ok = (r.in_core & (r.cls >= 0)).to_numpy()
        km = r.length_m.to_numpy() / 1000
        cell = np.where(r.cls >= 0, r.cls * 4 + r.band, 4 + r.band).astype(int)    # other classes follow the local cut-off
        w = np.array([km[ok & (cell == s)].sum() for s in range(8)]) / self.road_km
        for tag, m in TAGS.items():
            has = r["tag_" + tag].to_numpy()
            f = lambda d: d.get(m)
            T = self.S.p25(f)
            have = np.array([km[ok & has & (cell == s)].sum() for s in range(8)]) / self.road_km / np.maximum(w, 1e-12)
            want = np.array([T * self.S.ratio(f, c) * self.S.ratio(f, b) for c in ("cls:major", "cls:local") for b in BAND])
            lev = have if self.a.validate else capped_targets(want, have, w, T)
            keep = np.zeros(len(r), bool)
            for s in range(8):
                i = ok & has & (cell == s)
                cut = 1.0 if self.a.validate else cutoff(u[i], km[i], lev[s] * w[s] * self.road_km)
                keep |= has & (cell == s) & (u <= cut)
            r["keep_" + tag] = keep
            got = lambda z: float(km[ok & z].sum() / self.road_km)
            self.note("road " + tag, survey_measure=m, target=T, before=got(has), after=got(keep),
                      strata=[{"cls": ["major", "local"][s // 4], "band": BAND[s % 4], "wanted": want[s], "san_francisco": have[s], "level": lev[s],
                               "after": float(km[ok & keep & (cell == s)].sum() / max(w[s] * self.road_km, 1e-9))} for s in range(8)])

    def thin_by_band(self, name, key, ids, band, core, size, T, f, denom, unit, survey=None):
        """Remove whole features until each band holds its target amount; returns the keep mask."""
        u = ranks(key, ids, self.draw)
        w = self.band_km / self.road_km
        have = np.array([size[core & (band == b)].sum() for b in range(4)]) / np.maximum(self.band_km, 1e-9)
        Tkm = T * denom / self.road_km                                # target per road km, whatever the survey's denominator
        want = np.array([Tkm * (survey or self.S).ratio(f, b) for b in BAND])
        lev = have if self.a.validate else capped_targets(want, have, w, Tkm)
        keep = np.zeros(len(u), bool)
        for b in range(4):
            i = core & (band == b)
            cut = 1.0 if self.a.validate else cutoff(u[i], size[i], lev[b] * self.band_km[b])
            keep |= (band == b) & (u <= cut)
        self.note(name, unit=unit, target=T, before=float(size[core].sum() / denom), after=float(size[core & keep].sum() / denom),
                  features_before=int(len(set(np.asarray(ids)))), features_after=int(len(set(np.asarray(ids)[keep]))),
                  strata=[{"band": BAND[b], "wanted_per_road_km": want[b], "san_francisco": have[b], "level": lev[b],
                           "after": float(size[core & keep & (band == b)].sum() / max(self.band_km[b], 1e-9))} for b in range(4)])
        return keep

    def thin_points_and_paths(self):
        p = self.t["pedestrian_edge"]
        foot = p.edge_class == "footway"
        walk = (foot & ((p.subclass == "sidewalk") | ((p.footway == "sidewalk") & (p.subclass != "crosswalk")))).to_numpy()
        cross = (foot & ((p.subclass == "crosswalk") | ((p.footway == "crossing") & (p.subclass != "sidewalk")))).to_numpy()
        self.is_walk = walk
        out = np.zeros(len(p), bool)
        s = p[walk]
        k = self.thin_by_band("sidewalks", "sidewalk", s.feature.to_numpy(), s.band.to_numpy(), s.in_core.to_numpy(), s.length_m.to_numpy() / 1000,
                              self.S.p25(lambda d: d["sidewalk_km_per_road_km"]), lambda d: d["sidewalk_km_per_road_km"], self.road_km, "km per road km")
        out[np.flatnonzero(walk)[~k]] = True
        # Crossings: the survey counts crossing lines and crossing points; the graph stores the lines, so the target is the
        # 25th percentile of the lines alone (one count per OpenStreetMap way, split over its pieces).
        s = p[cross]
        size = 1.0 / s.groupby("feature").eid.transform("size").to_numpy()
        fway = lambda d: d.get("crossing_ways", 0) / d["road_km"]
        k = self.thin_by_band("crossings", "crossing", s.feature.to_numpy(), s.band.to_numpy(), s.in_core.to_numpy(), size,
                              self.S.p25(fway), fway, self.road_km, "crossing lines per road km")
        out[np.flatnonzero(cross)[~k]] = True
        other = ((foot.to_numpy() & ~walk & ~cross) | p.edge_class.isin(["path", "pedestrian", "steps"]).to_numpy())
        s = p[other]
        foth = lambda d: d.get("other_walk_km", 0) / d["road_km"]
        k = self.thin_by_band("other walking ways", "other_walk", s.feature.to_numpy(), s.band.to_numpy(), s.in_core.to_numpy(), s.length_m.to_numpy() / 1000,
                              self.P.p25(foth), foth, self.road_km, "km per road km", survey=self.P)
        out[np.flatnonzero(other)[~k]] = True
        self.gone[p.eid.to_numpy()[out]] = True
        self.thin_walk_tags((walk | cross | other) & ~out)
        km2 = self.S.o["san-francisco-ca"]["all"]["aland_km2"]
        for kind, m in (("comfort_seating", "benches"), ("comfort_entrance", "entrances")):
            s = self.pts[self.pts.kind == kind]
            f = lambda d, m=m: d.get(m, 0) / d["road_km"]
            core = np.ones(len(s), bool)          # the graph's points come from the city cut of the extract
            k = self.thin_by_band(m, m, s.eid.to_numpy(), s.band.to_numpy(), core, np.ones(len(s)),
                                  self.S.p25(lambda d: d[f"{m}_per_km2"]), f, km2, "per km2")
            self.gone[s.eid.to_numpy()[~k]] = True
        b = self.t["building"]
        T = float(np.percentile([d["share_height"] for d in json.loads(Path(self.a.survey_overture).read_text()).values()], 25))
        u, has, core = ranks("building", b.gers_id, self.draw), b.height.notna().to_numpy(), b.in_core.to_numpy()
        cut = 1.0 if self.a.validate else cutoff(u[has & core], np.ones(int((has & core).sum())), T * core.sum())
        keep = has & (u <= cut)
        self.note("building heights", target=T, before=float(has[core].mean()), after=float(keep[core].mean()), buildings=len(b))
        b.loc[~keep, "height"] = np.nan

    def thin_walk_tags(self, live):
        """Surface and lighting tags of the walking ways that remain, to the target share of walking km. Each way has one
        rank for both tags, drawn apart from the rank that decided whether the way itself stayed."""
        p = self.t["pedestrian_edge"]
        u, km, band = ranks("walk_tag", p.feature, self.draw), p.length_m.to_numpy() / 1000, p.band.to_numpy()
        ok = live & p.in_core.to_numpy()
        tot = np.array([km[ok & (band == b)].sum() for b in range(4)])
        for tag, m in (("surface", "walk_surface_km"), ("lit", "walk_lit_km")):
            has = p["tag_" + tag].to_numpy()
            f = lambda d, m=m: d.get(m, 0) / d["walk_km"] if d.get("walk_km") else float("nan")
            T = self.P.p25(f)
            have = np.array([km[ok & has & (band == b)].sum() for b in range(4)]) / np.maximum(tot, 1e-9)
            want = np.array([T * self.P.ratio(f, b) for b in BAND])
            lev = have if self.a.validate else capped_targets(want, have, tot / tot.sum(), T)
            keep = has & ~live                                  # cycleways and bridleways: no target, unchanged
            for b in range(4):
                i = ok & has & (band == b)
                cut = 1.0 if self.a.validate else cutoff(u[i], km[i], lev[b] * tot[b])
                keep |= live & has & (band == b) & (u <= cut)
            p["keep_" + tag] = keep
            self.note("walking " + tag, survey_measure=m, target=T, walking_km=float(tot.sum()), before=float(km[ok & has].sum() / tot.sum()), after=float(km[ok & keep].sum() / tot.sum()),
                      strata=[{"band": BAND[b], "wanted": want[b], "san_francisco": have[b], "level": lev[b],
                               "after": float(km[ok & keep & (band == b)].sum() / max(tot[b], 1e-9))} for b in range(4)])
        p.loc[~p.keep_surface, "surface_type"] = None

    def signals(self):
        n = self.t["intersection_node"]
        s = read_signals(self.a.osm)
        c = self.man["downtown_epsg5070"]
        s["band"] = np.searchsorted(SBANDS, np.hypot(s.x - c[0], s.y - c[1]) / 1000 / self.man["radius_km"], side="right")
        row, d, core = signal_nodes(s, n)
        f = lambda d: d.get("signal_sites", 0) / d["road_km"]
        keep = self.thin_by_band("signalized places", "signal", s.id.to_numpy(), s.band.to_numpy(), core, np.ones(len(s)), self.P.p25(f), f, self.road_km,
                                 "per road km", survey=self.P)
        eid = n.eid.to_numpy()
        s["node_eid"] = pd.array(np.where(row >= 0, eid[row], -1), dtype="Int64")
        s.loc[row < 0, "node_eid"] = pd.NA
        s["node_m"], s["in_core"] = np.where(row >= 0, d, np.nan), core
        s = s[keep]
        pq.write_table(pa.Table.from_pandas(s[["id", "points", "node_eid", "node_m", "in_core", "band"]].rename(columns={"id": "osm_place_id"}), preserve_index=False),
                       self.O / "attributes" / "signal_place.parquet", compression="zstd")
        e = np.unique(s.node_eid.dropna().to_numpy(np.int64))
        sch = pq.read_schema(self.rel("uko:touches"))
        if "hasControlType" in " ".join(f.name for f in (self.E / "edges").glob("*")):
            raise SystemExit("the export already holds traffic control; the Common graph should hold none")
        t = pa.table({"subj": e, "obj": np.full(len(e), self.signal_eid), "pid": np.full(len(e), SIGNAL_PID), "value_m": pa.nulls(len(e), pa.float64())})
        pq.write_table(t.select(sch.names).cast(sch), self.O / "edges" / "rel_119_uko_hasControlType.parquet", compression="zstd")
        self.man["signals"] = {"provenance_code": SIGNAL_PID, "provenance": "OpenStreetMap highway=traffic_signals points, same extract as every other Low tag (register v64, R1)",
                               "places_before": len(keep), "places_after": len(s), "core_places_after": int(s.in_core.sum()), "places_without_node": int(s.node_eid.isna().sum()),
                               "nodes_marked": len(e), "core_nodes_marked": int(n.in_core[n.eid.isin(e)].sum())}
        log(step="signals", **self.man["signals"])

    # ------------------------------------------------------------------ road attributes
    def road_attributes(self):
        r = self.t["road_segment"]
        old = r[["speed_limit_mph", "speed_limit_source", "level_of_traffic_stress", "lts_low", "lts_high", "lts_inputs", "surface_type", "access_restrictions"]].copy()
        r.loc[~r.keep_speed, ["speed_limit_value", "speed_limit_unit"]] = None
        r.loc[~r.keep_surface, "surface_type"] = None
        ow = ~r.keep_oneway
        r.loc[ow, "access_restrictions"] = r.access_restrictions[ow].map(drop_oneway)
        # stage 5 speed (gkg/stage5_speed.py): posted, statutory, class median
        v = r.speed_limit_value.astype(float)
        mph = np.where(r.speed_limit_unit == "km/h", np.round(v / KMH, 1), v)
        src = np.where(v.notna(), "posted", None).astype(object)
        stat = v.isna() & (r.road_classification.isin(["residential", "living_street"]) | (r.subclass == "alley"))
        mph = np.where(stat, np.where(r.subclass == "alley", 15.0, 25.0), mph)
        src[stat.to_numpy()] = "statutory"
        posted = pd.DataFrame({"c": r.road_classification, "m": mph})[(src == "posted") & (r.road_classification != "service")]
        med = {c: np.sort(g.m.to_numpy())[int(np.ceil(len(g) * 0.5)) - 1] for c, g in posted.groupby("c") if len(g) >= MIN_POSTED}
        none = np.array([s is None for s in src])
        fill = none & r.road_classification.isin(med).to_numpy()
        mph = np.where(fill, r.road_classification.map(med).astype(float), mph)
        src[fill] = "class_median"
        src[none & ~fill] = "none"
        r["speed_limit_mph"], r["speed_limit_source"] = mph, src
        # level of traffic stress (relations/comfort.py step_lts)
        res = []
        for inp, sub, m, kl, ko, kc in zip(self.lts_in, r.road_classification, mph, r.keep_lanes, r.keep_oneway, r.keep_cycleway):
            res.append(lts_row(inp, sub, m, kl, ko, kc) if inp else (None, None, None, None))
        for i, c in enumerate(("level_of_traffic_stress", "lts_low", "lts_high", "lts_inputs")):
            r[c] = pd.Series([x[i] for x in res], index=r.index, dtype="Int16" if i < 3 else object)
        self.man["speed"] = {"class_medians_mph": med, "core_km_by_source": {k: float(g.length_m.sum() / 1000) for k, g in r[r.in_core & (r.cls >= 0)].groupby("speed_limit_source")}}
        self.man["traffic_stress"] = {"fixed": int(r.level_of_traffic_stress.notna().sum()), "bounded": int((r.level_of_traffic_stress.isna() & r.lts_low.notna()).sum()),
                                      "fixed_before": int(old.level_of_traffic_stress.notna().sum())}
        if self.a.validate:
            same = lambda a, b: int(((a == b) | (a.isna() & b.isna())).sum())
            cmpj = [(json.loads(a) if isinstance(a, str) else None) == (json.loads(b) if isinstance(b, str) else None) for a, b in zip(old.lts_inputs, r.lts_inputs)]
            self.man["check_road"] = {"rows": len(r), "speed_mph_equal": int(np.isclose(old.speed_limit_mph.astype(float), r.speed_limit_mph.astype(float), atol=.051, equal_nan=True).sum()),
                                      "speed_source_equal": same(old.speed_limit_source, r.speed_limit_source), "surface_equal": same(old.surface_type, r.surface_type),
                                      "access_equal": same(old.access_restrictions, r.access_restrictions), "lts_inputs_equal": int(sum(cmpj)),
                                      **{c + "_equal": same(old[c].astype("Int16"), r[c]) for c in ("level_of_traffic_stress", "lts_low", "lts_high")}}
            log(step="check_road", **self.man["check_road"])

    # ------------------------------------------------------------------ pedestrian nodes and comfort values
    def cascade(self):
        p, pn, ap = self.t["pedestrian_edge"], self.t["pedestrian_node"], self.t["access_point"]
        live = p[~self.gone[p.eid]]
        deg = pd.concat([live.from_node, live.to_node]).value_counts()
        new = pn.urn.map(deg).fillna(0).astype(int)
        if self.a.validate:
            self.man["check_degree_equal"] = [int((new == pn.degree).sum()), len(pn)]
        pn["degree"] = new
        orphan = new == 0
        self.gone[pn.eid[orphan]] = True
        dead = set(pn.urn[orphan])
        self.gone[ap.eid[ap.pedestrian_node.isin(dead)]] = True
        r = self.t["road_segment"]
        nolit, nosurf = (set(r.eid[~r[k]]) | set(p.eid[~p[k]]) for k in ("keep_lit", "keep_surface"))
        c = pq.read_table(self.E / "values" / "comfort.parquet", columns=["eid", "feature_eid", "variable"]).to_pandas()
        out = self.gone[c.feature_eid] | ((c.variable == "uko:VAR_LIT") & c.feature_eid.isin(nolit)) | ((c.variable == "uko:VAR_SURFACE") & c.feature_eid.isin(nosurf))
        self.gone[c.eid[out]] = True
        self.man["removed"] = {"pedestrian_edges": int(self.gone[p.eid].sum()), "pedestrian_nodes": int(orphan.sum()), "access_points": int(self.gone[ap.eid].sum()),
                               "comfort_values": int(out.sum())}
        log(step="cascade", **self.man["removed"])

    # ------------------------------------------------------------------ walking network
    def network(self):
        r, n, p, pn, ap = (self.t[k] for k in ("road_segment", "intersection_node", "pedestrian_edge", "pedestrian_node", "access_point"))
        urns = np.r_[n.urn.to_numpy(object), pn.urn.to_numpy(object)]
        self.net_eid = np.r_[n.eid.to_numpy(), np.full(len(pn), -1)]
        g = np.r_[shapely.from_wkb(n.geom_wkb_hex.to_numpy(object)), shapely.from_wkb(pn.geom_wkb_hex.to_numpy(object))]
        lon, lat = shapely.get_x(g), shapely.get_y(g)
        self.xy3310, self.xy5070 = np.c_[T3310.transform(lon, lat)], np.c_[T5070.transform(lon, lat)]
        idx = pd.Series(np.arange(len(urns)), index=urns)
        rd = r[r.road_classification.fillna("") != "motorway"]

        def graph(pe, a, extra=None):
            f = pd.concat([rd.from_node, pe.from_node, a.intersection_node]).map(idx).to_numpy(float)
            t = pd.concat([rd.to_node, pe.to_node, a.pedestrian_node]).map(idx).to_numpy(float)
            w = np.maximum(np.r_[rd.length_m, pe.length_m, np.zeros(len(a))].astype(float), 0.01)
            ok = ~np.isnan(f) & ~np.isnan(t)
            f, t, w = f[ok].astype(int), t[ok].astype(int), w[ok]
            if extra is not None:
                f, t, w = np.r_[f, extra[0]], np.r_[t, extra[1]], np.r_[w, np.maximum(extra[2], 0.01)]
            m = len(urns)
            # Parallel edges between two nodes are summed here, as the builder does (inherited; same rule in every graph).
            return coo_matrix((np.r_[w, w], (np.r_[f, t], np.r_[t, f])), shape=(m, m)).tocsr()
        keepn = np.r_[np.ones(len(n), bool), ~self.gone[pn.eid.to_numpy()]]
        m = graph(p[~self.gone[p.eid]], ap[~self.gone[ap.eid]])
        info = {}
        self.main0 = None
        self.deg0 = np.diff(graph(p, ap).indptr)
        if not self.a.validate:
            _, c0 = connected_components(graph(p, ap), directed=False)
            _, c1 = connected_components(m, directed=False)
            main0 = np.bincount(c0).argmax()
            main1 = np.bincount(c1).argmax()
            n0 = len(n)
            cut = np.flatnonzero(keepn & (c0 == main0) & (c1 != main1) & (np.arange(len(urns)) >= n0))
            street = np.flatnonzero((c1[:n0] == main1) & (np.diff(m.indptr)[:n0] > 0))
            d, j = cKDTree(self.xy3310[street]).query(self.xy3310[cut])
            # One join per cut-off fragment, at its point nearest to a street node.
            best = pd.DataFrame({"f": c1[cut], "i": np.arange(len(cut)), "d": d}).sort_values(["d", "i"]).drop_duplicates("f").i.to_numpy()
            cut, j, d = cut[best], j[best], d[best]
            m = graph(p[~self.gone[p.eid]], ap[~self.gone[ap.eid]], (cut, street[j], d))
            _, c2 = connected_components(m, directed=False)
            self.main0, self.main1 = c0 == main0, c2 == np.bincount(c2).argmax()
            info = {"fragments_joined_to_streets": len(cut), "join_m_median": float(np.median(d)), "join_m_max": float(d.max())}
        self.m, self.net_keep, self.net_deg = m, keepn, np.diff(m.indptr)
        self.man["network"] = {"nodes": int(keepn.sum()), "edges": int(m.nnz // 2), **info}
        log(step="network", **self.man["network"])

    def attach(self, pts, xy, linked):
        """(distance, node) of the network node each point attaches to. Without thinning this is the nearest node, as the
        builder does. After thinning, a point that attached to the main network in the full graph attaches to its nearest
        main-network node, so it cannot fall onto an isolated path only because the main one was removed."""
        d, i = np.empty(len(pts)), np.empty(len(pts), int)

        def near(sel, mask):
            c = np.flatnonzero(mask)
            if sel.any():
                d[sel], k = cKDTree(xy[c]).query(pts[sel])
                i[sel] = c[k]
        every = np.ones(len(pts), bool)
        near(every, (self.deg0 > 0) if linked else np.ones(len(xy), bool))
        self.was_main = every if self.main0 is None else self.main0[i]
        if self.main0 is not None:
            was = self.was_main
            near(was, self.main1)
            near(~was, self.net_keep & ((self.net_deg > 0) if linked else True))
        return d, i

    def walksheds(self):
        w, s = self.t["walkshed_area"], self.t["transit_stop"]
        sx = s.set_index("urn")
        g = shapely.from_wkb(w.origin_urn.map(sx.geom_wkb_hex).to_numpy(object))
        pts = np.c_[T5070.transform(shapely.get_x(g), shapely.get_y(g))]
        d0, src = self.attach(pts, self.xy5070, linked=True)
        old = w[["snap_m", "nodes_reached", "decay_weighted_nodes", "area_m2"]].copy()
        none = np.zeros(len(w), bool)
        res = np.full((len(w), 4), np.nan)
        hulls = np.empty(len(w), object)
        for k in range(0, len(src), 200):
            D = dijkstra(self.m, directed=False, indices=src[k:k + 200], limit=SHED_M)
            for j in range(D.shape[0]):
                d = D[j] + d0[k + j]
                reach = np.flatnonzero(d <= SHED_M)
                if d0[k + j] > SHED_SNAP or len(reach) < 2:
                    none[k + j] = True
                    continue
                h = shapely.concave_hull(shapely.multipoints(self.xy5070[reach]), ratio=0.3)
                res[k + j] = d0[k + j], len(reach), np.exp(-SHED_BETA * d[reach]).sum(), h.area
                hulls[k + j] = h
        if self.a.validate:
            self.man["check_walkshed"] = {"rows": len(w), "vanished": int(none.sum()), "nodes_equal": int((res[:, 1] == old.nodes_reached).sum()),
                                          "area_within_0.1pct": int((np.abs(res[:, 3] / old.area_m2 - 1) < 1e-3).sum()),
                                          "decay_within_0.1pct": int((np.abs(res[:, 2] / old.decay_weighted_nodes - 1) < 1e-3).sum())}
            log(step="check_walkshed", **self.man["check_walkshed"])
        w["snap_m"], w["decay_weighted_nodes"], w["area_m2"] = res[:, 0], res[:, 2], res[:, 3]
        w["nodes_reached"] = pd.Series(res[:, 1], index=w.index).round().astype("Int32")
        back = [shapely.transform(h, lambda a: np.c_[T5070I.transform(a[:, 0], a[:, 1])]) if h is not None else None for h in hulls]
        w["geom_wkb_hex"] = [shapely.to_wkb(h, hex=True).lower() if h is not None else None for h in back]
        self.gone[w.eid[none]] = True
        self.man["walksheds"] = {"kept": int((~none).sum()), "vanished": int(none.sum()), "median_nodes_before": float(old.nodes_reached.median()),
                                 "median_nodes_after": float(np.nanmedian(res[:, 1])), "median_km2_before": float(old.area_m2.median() / 1e6), "median_km2_after": float(np.nanmedian(res[:, 3]) / 1e6)}
        log(step="walksheds", **self.man["walksheds"])
        # building point on surface inside the shed (uko:hasTransitAccess)
        b = self.t["building"]
        bp = shapely.point_on_surface(geoms(b.geom_wkb_hex, T3310))
        eid = b.eid.to_numpy()
        stop = w.origin_urn.map(sx.eid)
        ok = np.flatnonzero(~none & stop.notna().to_numpy())
        sheds = shapely.transform(np.array([back[i] for i in ok], object), lambda a: np.c_[T3310.transform(a[:, 0], a[:, 1])])
        q = shapely.STRtree(bp).query(sheds, predicate="contains")
        self.write_rel("uko:hasTransitAccess", eid[q[1]], stop.to_numpy()[ok[q[0]]].astype(np.int64))

    def write_rel(self, curie, s, o, v=None):
        f = self.rel(curie)
        t = pq.read_table(f)
        d = pd.DataFrame({"subj": np.asarray(s, np.int64), "obj": np.asarray(o, np.int64)})
        if v is not None:
            d["v"] = np.asarray(v, float)
        d = d.drop_duplicates(["subj", "obj"])
        k = ~self.gone[d.subj] & ~self.gone[d.obj]
        d = d[k]
        pid = t["pid"].to_pylist()[:1]
        if pq.read_table(f, columns=["pid"])["pid"].unique().__len__() != 1:
            raise SystemExit(f"{curie}: more than one provenance code; the recomputed edges need one")
        new = pa.table({"subj": pa.array(d.subj), "obj": pa.array(d.obj), "pid": pa.array(np.full(len(d), pid[0])),
                        "value_m": pa.array(d.v.to_numpy() if v is not None else np.full(len(d), np.nan), from_pandas=True)}).select(
                            t.column_names).cast(t.schema)
        rec = {"before": t.num_rows, "after": len(d)}
        if self.a.validate:
            a = pd.MultiIndex.from_arrays([t["subj"].to_numpy(), t["obj"].to_numpy()])
            b = pd.MultiIndex.from_frame(d[["subj", "obj"]])
            rec["only_in_export"], rec["only_recomputed"] = int(len(a.difference(b))), int(len(b.difference(a)))
        self.man.setdefault("recomputed_relations", {})[curie] = rec
        log(step="relation", relation=curie, **rec)
        pq.write_table(new, self.O / "edges" / f.name, compression="zstd")
        self.done.add(f.name)

    def sidewalk_access(self):
        """uko:accessibleBySidewalk: nearest labeled sidewalk edge within 50 m of the building (step_access)."""
        p, b = self.t["pedestrian_edge"], self.t["building"]
        s = p[(p.subclass == "sidewalk") & ~self.gone[p.eid]]
        tr = shapely.STRtree(geoms(s.geom_wkb_hex, T3310))
        (i, j), d = tr.query_nearest(geoms(b.geom_wkb_hex, T3310), max_distance=50, return_distance=True, all_matches=False)
        self.write_rel("uko:accessibleBySidewalk", b.eid.to_numpy()[i], s.eid.to_numpy()[j], d)

    def recreation(self):
        """uko:providesRecreationFor (step_recreation)."""
        c = self.aux[(self.aux.kind == "common_space") & self.aux.geom_wkb_hex.notna()]
        g = geoms(c.geom_wkb_hex, T3310)
        live = np.flatnonzero(self.net_keep)
        near = shapely.STRtree(shapely.points(self.xy3310[live])).query(g, predicate="dwithin", distance=20)
        n = len(self.t["intersection_node"])
        t = self.t["census_tract"]
        q = shapely.STRtree(shapely.points(self.xy3310[:n])).query(geoms(t.geom_wkb_hex, T3310), predicate="contains")
        tract = np.full(len(self.xy3310), -1, np.int64)
        tract[q[1]] = t.eid.to_numpy()[q[0]]
        S, O = [], []
        for k in np.unique(near[0]):
            D = dijkstra(self.m, directed=False, indices=live[near[1][near[0] == k]], limit=800, min_only=True)
            hit = np.unique(tract[np.isfinite(D)])
            hit = hit[hit >= 0]
            S += [int(c.eid.iloc[k])] * len(hit)
            O += hit.tolist()
        self.write_rel("uko:providesRecreationFor", S, O)

    def distances(self):
        pl, st, n = self.t["place"], self.t["transit_stop"], self.t["intersection_node"]
        eid = np.r_[pl.eid, st.eid, n.eid]
        g = shapely.from_wkb(np.r_[pl.geom_wkb_hex.to_numpy(object), st.geom_wkb_hex.to_numpy(object), n.geom_wkb_hex.to_numpy(object)])
        xy = np.c_[T3310.transform(shapely.get_x(g), shapely.get_y(g))]
        off, node = self.attach(xy, self.xy3310, linked=False)
        pos = np.full(self.n, -1, np.int64)
        pos[eid] = np.arange(len(eid))
        t = pq.read_table(self.E / "distances.parquet")
        if set(t["measured_to"].unique().to_pylist()) != {"point"}:
            raise SystemExit("distances to something other than a landmark point; the Common graph should hold none")
        sp, tp = pos[t["subj"].to_numpy()], pos[t["target"].to_numpy()]
        if (sp < 0).any() or (tp < 0).any():
            raise SystemExit("a distance row names an entity that is not a place, stop or intersection")
        tg, inv = np.unique(tp, return_inverse=True)
        order = np.argsort(inv, kind="stable")
        bound = np.searchsorted(inv[order], np.arange(0, len(tg) + 128, 128))
        walk = np.full(len(sp), np.nan, np.float32)
        for k in range(len(bound) - 1):
            sel = order[bound[k]:bound[k + 1]]
            if not len(sel):
                continue
            D = dijkstra(self.m, directed=False, indices=node[tg[k * 128:(k + 1) * 128]], limit=2000).astype(np.float32)
            v = D[inv[sel] - k * 128, node[sp[sel]]] + off[sp[sel]] + off[tp[sel]]
            walk[sel] = np.where(np.isfinite(v), v, np.nan)
        old = t["walk_m"].to_numpy(zero_copy_only=False).astype(float)
        a = np.isfinite(old)
        blank = stays_blank(old, self.was_main[sp] & self.was_main[tp]) & np.isfinite(walk)
        walk[blank] = np.nan
        b = np.isfinite(walk)
        rec = {"rows": len(old), "with_walk_before": int(a.sum()), "with_walk_after": int(b.sum()), "kept_blank": int(blank.sum()), "gained": int((b & ~a).sum()),
               "median_ratio_after_to_before": float(np.median(walk[a & b] / np.maximum(old[a & b], 1)))}
        if self.a.validate:
            rec["within_1m"] = int((np.abs(old - walk) <= 1)[a & b].sum())
            rec["present_in_one_only"] = int((a != b).sum())
        self.man["distances"] = rec
        log(step="distances", **rec)
        k = t.column_names.index("walk_m")
        t = t.set_column(k, t.schema.field(k), pa.array(walk, from_pandas=True).cast(t.schema.field(k).type))
        self.save(t, "distances.parquet")

    # ------------------------------------------------------------------ output
    def save(self, t, name):
        pq.write_table(t, self.O / name, compression="zstd")
        self.done.add(name)

    def finish(self):
        keep = lambda t, *cols: t.filter(pa.array(np.logical_and.reduce([~self.gone[t[c].to_numpy()] for c in cols])))
        for f in sorted((self.E / "edges").glob("*.parquet")):
            if f.name in self.done:
                continue
            pq.write_table(keep(pq.read_table(f), "subj", "obj"), self.O / "edges" / f.name, compression="zstd")
        self.save(keep(self.nodes, "eid"), "nodes.parquet")
        self.save(keep(self.auxt, "eid"), "aux_entities.parquet")
        for f in sorted((self.E / "values").glob("*.parquet")):
            pq.write_table(keep(pq.read_table(f), "eid"), self.O / "values" / f.name, compression="zstd")
        changed = ("road_segment", "building", "pedestrian_node", "walkshed_area", "pedestrian_edge")
        dead = set(self.t["pedestrian_edge"].urn[self.gone[self.t["pedestrian_edge"].eid]])
        for f in sorted((self.E / "attributes").glob("*.parquet")):
            t = pq.read_table(f)
            if f.stem in changed:
                t = pa.Table.from_pandas(self.t[f.stem][t.column_names], preserve_index=False).select(t.column_names).cast(t.schema)
                if self.a.validate and f.stem == "pedestrian_edge":
                    self.man["check_pedestrian_edge_identical"] = t.equals(pq.read_table(f))
                    log(step="check_pedestrian_edge", identical=self.man["check_pedestrian_edge_identical"])
            if f.stem == "osm_crosswalk":
                t = t.filter(pa.array(~t.to_pandas().segment_urn.isin(dead).to_numpy()))
            if "eid" in t.column_names:
                t = keep(t, "eid")
            pq.write_table(t, self.O / "attributes" / f.name, compression="zstd")
        for f in sorted(self.O.rglob("*.parquet")):
            self.man["files"][str(f.relative_to(self.O))] = {"rows": pq.read_metadata(f).num_rows, "sha256": sha(f)}
        cls = pd.Series(self.nodes["uko_class"].to_pandas())
        g = self.gone[self.nodes["eid"].to_numpy()]
        self.man["entities_removed_by_class"] = cls[g].value_counts().to_dict()
        self.man["entities"] = {"before": len(cls), "after": int((~g).sum())}
        self.man["draw_sha256"] = hashlib.sha256("".join(f"{k}:{v['sha256']}\n" for k, v in sorted(self.man["files"].items())).encode()).hexdigest()
        self.man["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (self.O / "manifest.json").write_text(json.dumps(self.man, indent=1, default=float))
        log(step="done", draw_sha256=self.man["draw_sha256"], **self.man["entities"])

    def run(self):
        for f in (self.osm, self.strata, self.thin_road_tags, self.thin_points_and_paths, self.signals, self.road_attributes, self.cascade, self.network,
                  self.walksheds, self.sidewalk_access, self.recreation, self.distances, self.finish):
            f()


# ------------------------------------------------------------------------------------------------ small rules, testable

def stays_blank(old, both_on_main):
    """Walks that Low must not gain: blank in the Common export, with an end off the main network before thinning."""
    return ~np.isfinite(old) & ~both_on_main


def rules(s):
    return json.loads(s) if isinstance(s, str) and s else []


def is_oneway(x):
    """An Overture access rule that only says 'no travel in this direction' (what a one-way tag produces)."""
    w = x.get("when") or {}
    return x.get("access_type") == "denied" and w.get("heading") is not None and not any(v for k, v in w.items() if k != "heading")


def drop_oneway(s):
    x = rules(s)
    y = [i for i in x if not is_oneway(i)]
    return s if len(x) == len(y) else (json.dumps(y) if y else None)


def lts_row(inp, sub, mph, keep_lanes, keep_oneway, keep_cycleway):
    """Level of traffic stress as relations/comfort.py step_lts writes it (MTI Report 11-19, Tables 2-4), from the
    thinned inputs. Returns (value, low, high, inputs json)."""
    mph = None if mph is None or mph != mph else float(mph)
    oneway = inp.get("oneway") if keep_oneway else None
    bw = set(inp.get("bikeway") or []) if keep_cycleway else set()
    tagged = inp.get("lanes_source") == "OSM lanes tag" and keep_lanes
    lanes, lsrc = (inp.get("lanes_total"), "OSM lanes tag") if tagged else (None, None)
    if lanes is None and sub in ("residential", "living_street"):
        lanes, lsrc = (1 if oneway else 2), "default: residential or living street without lanes tag (approved 2026-12-07)"
    out = {"speed_mph": mph, "lanes_total": lanes, "lanes_source": lsrc, "oneway": oneway, "bikeway": sorted(bw), "road_class": sub}
    if bw & {"I", "IV"}:
        lo = hi = 1
    elif mph is None or lanes is None:
        lo = hi = None
    elif "II" in bw:
        per = lanes if oneway else max(1, lanes // 2)
        wl, wh = (1 if per == 1 else 2 if per == 2 else 3), (1 if per == 1 else 3)
        sl = 1 if mph <= 30 else 3 if mph <= 35 else 4
        sh = 1 if mph <= 25 else 2 if mph <= 30 else 3 if mph <= 35 else 4
        lo, hi = max(wl, sl), max(wh, sh)
        out["note"] = "bike lane width, parking adjacency and blockage unknown; values are floors"
    else:
        c = 0 if lanes <= 3 else 1 if lanes <= 5 else 2
        q = 0 if mph <= 25 else 1 if mph <= 30 else 2
        t = [[(1, 2), (3, 3), (4, 4)], [(2, 3), (4, 4), (4, 4)], [(4, 4), (4, 4), (4, 4)]][q][c]
        lo, hi = (t[0], t[0]) if t[0] != t[1] and sub == "residential" and lanes < 3 else t
    return (lo if lo == hi else None), lo, hi, json.dumps(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("export", "osm", "survey", "survey-overture", "survey-paths", "centers", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--draw", type=int, choices=(1, 2))
    ap.add_argument("--validate", action="store_true")
    a = ap.parse_args()
    if bool(a.draw) == a.validate:
        raise SystemExit("give --draw 1, --draw 2 or --validate")
    Low(a).run()
