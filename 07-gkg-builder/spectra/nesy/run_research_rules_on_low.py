"""Run the research rules on a Low draw: SQL views against separate numpy and shapely code on the whole core, and the SPARQL text against both inside small windows.

  python -I run_research_rules_on_low.py <rules dir> <uko.ttl> <low draw> <signal marks> [<output parquet>]

A window keeps only the streets, intersections, places, stops and tracts inside or around it, and all three versions must give the same facts and values there.
Prints counts only and reads no outcome. The output (rule, unit, value) stays on the Mac mini.
"""
import functools
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

sys.path[:0] = [str(w) for w in Path(__file__).resolve().parent.glob("*.whl")]

import duckdb
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS
from rdflib.plugins.sparql.operators import custom_function
from scipy.spatial import cKDTree

print = functools.partial(print, flush=True)
rules, uko, low = (Path(x) for x in sys.argv[1:4])
U, M, G = Namespace("urn:urban-kg:"), Namespace("urn:mobility-label-kg:"), Namespace("http://www.opengis.net/ont/geosparql#")
F = "http://www.opengis.net/def/function/geosparql/"
wkt = lru_cache(None)(shapely.from_wkt)
text = lambda g: shapely.to_wkt(g, rounding_precision=-1)


@custom_function(URIRef(F + "distance"), raw=False)
def dist(a, b, unit):
    return Literal(float(shapely.distance(wkt(str(a)), wkt(str(b)))))


@custom_function(URIRef(F + "sfContains"), raw=False)
def contains(a, b):
    return Literal(bool(shapely.contains(wkt(str(a)), wkt(str(b)))))


@custom_function(URIRef(F + "centroid"), raw=False)
def centroid(a):
    return Literal(text(shapely.centroid(wkt(str(a)))))


T = Transformer.from_crs(4326, 3310, always_xy=True)
A = lambda t: pd.read_parquet(low / "attributes" / f"{t}.parquet")
geom = lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
CL = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"]
road, node, place, stop, tract = A("road_segment"), A("intersection_node"), A("place"), A("transit_stop"), A("census_tract")
li = road.lts_inputs.map(lambda v: json.loads(v) if isinstance(v, str) else {})
road["lanes"] = pd.to_numeric(pd.Series([v.get("lanes_total") if v.get("lanes_source") == "OSM lanes tag" else None for v in li], index=road.index))
road["oneway"] = pd.array([v.get("oneway") for v in li], dtype="boolean")
node = node[node.in_core & node.node_kind.eq("intersection")].reset_index(drop=True)
adj = pd.read_parquet(next((low / "edges").glob("*uko_adjacentSegment.parquet")))[["subj", "obj"]].drop_duplicates()
r = road.set_index("eid")
leg = adj[adj.subj.isin(node.eid)].rename(columns={"subj": "node", "obj": "seg"}).reset_index(drop=True)
leg["class"], leg["lanes"] = leg.seg.map(r.road_classification), leg.seg.map(r.lanes)
urn = dict(zip(node.urn, node.eid))
ends = pd.concat([pd.DataFrame({"node": road[c].map(urn), "seg": road.eid}) for c in ("from_node", "to_node")]).dropna().astype(int).drop_duplicates()
road = road[road.in_core & road.road_classification.isin(CL) & ~road.subclass.eq("link")]
street = pd.DataFrame({"eid": road.eid.to_numpy(), "class": road.road_classification.to_numpy(object), "length": road.length_m.to_numpy(float), "lanes": road.lanes.to_numpy(float), "oneway": road.oneway.array,
                       "mph": road.speed_limit_mph.to_numpy(float), "mph_source": road.speed_limit_source.to_numpy(object), "g": geom(road)})
thing = pd.concat([pd.DataFrame({"eid": d.eid.to_numpy(), "uko_class": d.uko_class.astype(str).str.removeprefix("uko:").to_numpy(), "category": d.taxonomy_primary.to_numpy(object) if "taxonomy_primary" in d else None,
                                 "status": d.operating_status.to_numpy(object) if "operating_status" in d else None, "g": geom(d)}) for d in (place, stop)], ignore_index=True)
g = geom(tract)
tract = pd.DataFrame({"eid": tract.eid.to_numpy(), "density": pd.to_numeric(tract.population).to_numpy(float) / (shapely.area(g) / 1609.344 ** 2), "g": g})
z = pd.read_parquet(sys.argv[4]); z = z[(z.graph == "osm") & (z.node_eid >= 0)]      # a signal that is not known to stand before 2024 leaves the graph (register v64, v65)
sig = pd.read_parquet(next((low / "edges").glob("*uko_hasControlType.parquet")))
signal = pd.DataFrame({"node": sorted((set(sig.subj) - set(z.node_eid[z.node_mark != "before 2024"].astype(int))) & set(node.eid))})
onto = Graph().parse(uko)
SUB = {c: {str(k)[13:] for k in onto.transitive_subjects(RDFS.subClassOf, U[c])} for c in ("School", "TransitStop", "TransitStation", "StationEntrance")}
is_a = pd.DataFrame([(k, c) for c, ks in SUB.items() for k in ks], columns=["class", "ancestor"])
IDS = [x["id"] for x in json.loads((rules / "research" / "rules.json").read_text())]


def by_sql(st, lg, th, tr, si):
    db = duckdb.connect(); db.execute("LOAD spatial")
    for name, d in (("street", st), ("leg", lg), ("thing", th), ("tract", tr), ("signal", si), ("is_a", is_a)):
        d = d.assign(g=shapely.to_wkb(d.g.to_numpy())) if "g" in d else d
        db.register("in_" + name, d)
        db.execute(f"CREATE TABLE {name} AS SELECT * " + ("REPLACE (ST_GeomFromWKB(g) AS g) " if "g" in d else "") + f"FROM in_{name}")
    db.execute((rules / "sql" / "research.sql").read_text())
    out = {}
    for i in IDS:
        f = db.execute(f"SELECT eid, value FROM {i.lower().replace('-', '_')}").fetchall()
        assert len(f) == len({e for e, _ in f}), (i, "a unit has two facts")
        out[i] = {int(e): float(v) for e, v in f}
    return out


def by_numpy(st, lg, th, tr, si):
    """Written apart from the SQL and the generator: the values come from the coefficients again."""
    e, pw = st.eid.to_numpy(), lambda b, n, top: round(math.exp(b * min(int(n), top)), 2)
    xy = lambda g: np.c_[shapely.get_x(g), shapely.get_y(g)].reshape(-1, 2)
    mid = shapely.centroid(st.g.to_numpy())
    opened = th[th.status.ne("permanently_closed") | th.status.isna()]
    stops = th[th.uko_class.isin(SUB["TransitStop"] - SUB["TransitStation"] - SUB["StationEntrance"]) & th.category.isna()].drop_duplicates("eid")
    schools = opened[opened.uko_class.isin(SUB["School"] - {"Preschool"})].drop_duplicates("eid")
    sell = "bar beer_bar beer_garden beer_wine_spirits_store brewery cigar_bar cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub liquor_store lounge pub sake_bar sports_bar tapas_bar tiki_bar whiskey_bar wine_bar winery bar_and_grill_restaurant".split()
    sellers = opened[opened.category.isin(sell)].drop_duplicates("eid")
    near = lambda d: np.array([len(x) for x in cKDTree(xy(d.g.to_numpy())).query_ball_point(xy(mid), 1000 * .3048)]) if len(d) and len(st) else np.zeros(len(st), int)
    ln, ow = st.lanes.to_numpy(), st.oneway.fillna(False).to_numpy(bool)
    out = {i: {} for i in IDS}
    put = lambda i, m, f: out[i].update({int(e[k]): f(k) for k in np.flatnonzero(m)})
    known, two = st.oneway.notna().to_numpy(), st.oneway.notna().to_numpy() & ~ow
    for t, m in (("", two), ("m", ~known)): put("RR-01" + t, (ln >= 2) & m, lambda k: pw(.411, ln[k] - 1, 5))
    hit = np.zeros(len(st), bool)
    if len(stops):
        hit[shapely.STRtree(stops.g.to_numpy()).query(mid, predicate="dwithin", distance=.25 * 1609.344)[0]] = True
    put("RR-02", hit, lambda k: 1.91)
    dense = np.zeros(len(st), bool)
    for d, a in zip(tr.density, tr.g):
        if d >= 1e4: dense |= shapely.contains(a, mid)
    put("RR-03", dense, lambda k: 1.70)
    put("RR-04", ow, lambda k: round(math.exp(-1.437), 2)); put("RR-08", ow, lambda k: round(math.exp(-.5942), 2))
    n = near(schools)
    for t, m in (("", two), ("m", ~known)): put("RR-06" + t, (ln == 4) & m & (n > 0), lambda k: pw(.160, n[k], 2))
    mph = st.mph.to_numpy(); real = st.mph_source.eq("posted").to_numpy()
    put("RR-07", np.isin(mph, [30, 35]) & real, lambda k: round(math.exp(1.2872 if mph[k] == 30 else 1.6719), 2))
    put("RR-09", ow & (ln == 2), lambda k: round(math.exp(-.913), 2))
    q = near(stops)
    for t, m in (("", two), ("m", ~known)): put("RR-10" + t, (ln == 2) & m & (q > 0), lambda k: pw(.028, q[k], 11))
    b = near(sellers); put("RR-11", ow & (ln <= 3) & (b > 0), lambda k: pw(.023, b[k], 10))
    lit = set(si.node); order = {c: i for i, c in enumerate(CL[:4] + ["unclassified", "residential", "living_street"])}
    for nd, x in lg.groupby("node"):
        c = x["class"].to_numpy(object); ranked = [z for z in c if z in order]; k = sum(isinstance(z, str) and z not in ("service", "track", "unknown") for z in c)
        if ranked and k >= 3:
            top = min(ranked, key=order.get); m = x["lanes"].to_numpy(float)[c == top]
            if (~np.isnan(m)).any() and np.nanmax(m) >= 2: out["RR-05"][int(nd)] = pw(.375, np.nanmax(m) - 1, 5)
        if "motorway" in c: continue
        if k == 4 and nd not in lit: out["RR-12"][int(nd)] = 2.41
        if k in (3, 4) and any(z in CL[:4] for z in c): out["RR-13"][int(nd)] = 1.32
    return out


def by_sparql(st, lg, th, tr, si):
    g, ent = Graph(), lambda e: URIRef(f"urn:urban-kg:e{e}")
    for c in SUB:
        for k in onto.transitive_subjects(RDFS.subClassOf, U[c]):
            for up in onto.objects(k, RDFS.subClassOf):
                if isinstance(up, URIRef): g.add((k, RDFS.subClassOf, up))
    def put(e, c, x):
        g.add((ent(e), RDF.type, U[c])); g.add((ent(e), G.hasGeometry, ent(f"{e}g"))); g.add((ent(f"{e}g"), G.asWKT, Literal(text(x))))
    for x in st.itertuples(index=False):
        put(x.eid, "RoadSegment", x.g); g.add((ent(x.eid), U.roadClassification, Literal(x[1])))
        if x.lanes == x.lanes: g.add((ent(x.eid), U.numberOfLanes, Literal(int(x.lanes))))
        if not pd.isna(x.oneway): g.add((ent(x.eid), U.isOneWay, Literal(bool(x.oneway))))
        if x.mph == x.mph: g.add((ent(x.eid), U.speedLimit, Literal(x.mph)))
        if isinstance(x.mph_source, str): g.add((ent(x.eid), U.speedLimitSource, Literal(x.mph_source)))
    for x in lg.itertuples(index=False):
        g.add((ent(x.node), RDF.type, U.IntersectionNode)); g.add((ent(x.node), U.adjacentSegment, ent(x.seg)))
        if isinstance(x[2], str): g.add((ent(x.seg), U.roadClassification, Literal(x[2])))
        if x.lanes == x.lanes: g.add((ent(x.seg), U.numberOfLanes, Literal(int(x.lanes))))
    for n in si.node: g.add((ent(n), U.hasControlType, U.CONTROL_SIGNAL))
    for x in th.itertuples():
        put(x.eid, x.uko_class, x.g)
        if isinstance(x.category, str): g.add((ent(x.eid), U.placeCategory, Literal(x.category)))
        if isinstance(x.status, str): g.add((ent(x.eid), U.operatingStatus, Literal(x.status)))
    for x in tr.itertuples(): put(x.eid, "CensusTract", x.g); g.add((ent(x.eid), U.residentsPerSquareMile, Literal(float(x.density))))
    out = {}
    for i in IDS:
        f = g.query((rules / "research" / f"{i}.rq").read_text()).graph
        got = [(int(str(o).split(":e")[-1]), float(f.value(s, M.labelNumericValue))) for s, o in f.subject_objects(M.attachedTo)]
        assert len(got) == len(dict(got)) and all(len(set(f.objects(s, M.labelNumericValue))) == 1 for s in f.subjects(M.attachedTo)), i
        out[i] = dict(got)
    return out


bad, full = 0, (street, leg, thing, tract, signal)
sql, py = by_sql(*full), by_numpy(*full)
seg, km = set(street.eid), dict(zip(street.eid, street.length / 1000))
print(low.name, "streets", len(street), "intersections", len(node), "legs", len(leg), "mapped signals that stay", len(signal), "classes of legs", leg["class"].value_counts(dropna=False).to_dict())
k1, k2 = set(map(tuple, leg[["node", "seg"]].to_numpy().tolist())), set(map(tuple, ends.to_numpy().tolist()))
print("  legs that only the segments' own ends show", len(k2 - k1), "at", len({a for a, _ in k2 - k1}), "intersections; legs that only adjacentSegment shows", len(k1 - k2))
print("  tracts", len(tract), "without a population", int(tract.density.isna().sum()), "with 10,000 or more residents per square mile", int((tract.density >= 1e4).sum()))
for i in IDS:
    ok = sql[i] == py[i]; bad += not ok; on = sum(e in seg for e in sql[i])
    print(" ", i, "streets", on, "intersections", len(sql[i]) - on, "share", round(len(sql[i]) / (len(street) if on else len(node)), 3), "SQL same as numpy", ok, "by value", pd.Series(sql[i]).value_counts().sort_index().to_dict())
k = leg[~leg["class"].isin(["service", "track", "unknown"]) & leg["class"].notna()].groupby("node").size(); print("  intersections with three or more legs", int((k >= 3).sum()), "three", int((k == 3).sum()), "four", int((k == 4).sum()))
main = {i: v for i, v in sql.items() if not i.endswith("m") and i != "RR-12"}
print("  without the rules that fire on missing data: streets with a fact", len(set().union(*main.values()) & seg), "intersections", len(set().union(*main.values()) - seg))
print("  speed limits of 30 or 35 mph by source", street[street.mph.isin([30, 35])].groupby(["mph", "mph_source"]).size().to_dict())
used = (rules / "research" / "RR-11.rq").read_text()
fired = {i: 0 for i in IDS}
around = lambda i: (lambda e: shapely.centroid(street.g[street.eid.eq(e)].iloc[0]))(sorted(sql[i])[len(sql[i]) // 2])      # rare rules get a window of their own
for name, lon, lat in (*((f"around a street of {i}", around(i).x, around(i).y) for i in ("RR-07", "RR-10", "RR-06")), ("Civic Center", -122.4209, 37.7786), ("Union Square", -122.4098, 37.7880), ("16th and Mission", -122.4194, 37.7650), ("Sunset", -122.4800, 37.7560), ("North Beach", -122.4100, 37.8010), ("Hunters Point", -122.3850, 37.7330)):
    x, y = (lon, lat) if lon < -1000 else T.transform(lon, lat); box = shapely.box(x - 200, y - 200, x + 200, y + 200)
    st, th = street[shapely.within(street.g.to_numpy(), box)], thing[shapely.within(thing.g.to_numpy(), shapely.box(x - 350, y - 350, x + 350, y + 350))]
    th = th[th.category.map(lambda c: f'"{c}"' in used) | th.uko_class.isin(set().union(*SUB.values())) | (np.arange(len(th)) % 20 == 0)]
    n = set(ends.node[ends.seg.isin(st.eid)]); w = (st, leg[leg.node.isin(n)], th, tract[shapely.intersects(tract.g.to_numpy(), box)], signal[signal.node.isin(n)])
    a, b, c = by_sparql(*w), by_sql(*w), by_numpy(*w)
    ok = a == b == c; bad += not ok
    for i in IDS: fired[i] += len(a[i])
    print("  window", name, "streets", len(st), "intersections", len(n), "places and stops", len(th), "SPARQL, SQL and numpy agree", ok, {i: len(a[i]) for i in IDS}, "" if ok else {i: (len(set(a[i].items()) ^ set(b[i].items())), len(set(a[i].items()) ^ set(c[i].items()))) for i in IDS})
print("  rules that never fired in a window", [i for i in IDS if not fired[i]]); bad += any(v == 0 for v in fired.values())
print("  streets with a fact", len(set().union(*sql.values()) & seg), "intersections with a fact", len(set().union(*sql.values()) - seg))
if len(sys.argv) > 5:
    pd.DataFrame([(i, e, v) for i in IDS for e, v in sorted(sql[i].items())], columns=["rule", "eid", "value"]).to_parquet(sys.argv[5])
sys.exit(bool(bad))
