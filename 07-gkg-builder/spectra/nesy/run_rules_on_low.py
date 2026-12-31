"""Run the codified rules (SPARQL, rdflib) on a real Low draw and compare each fact with separate pandas code.

  python -I run_rules_on_low.py <rules dir> <uko.ttl> <low draw> <signal marks>

rdflib and pyparsing wheels may lie beside this file. Prints counts only. It reads no outcome. The graph holds what the rules read: marked intersections that stay after the
signal-date rule (register v64, v65), their segments, and the stops, schools and places within 400 m.
"""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(w) for w in Path(__file__).resolve().parent.glob("*.whl")]      # rdflib is not installed on the Mac mini

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS
from rdflib.plugins.sparql.operators import custom_function
from scipy.spatial import cKDTree

rules, uko, low, marks = (Path(x) for x in sys.argv[1:5])
U, M, G = Namespace("urn:urban-kg:"), Namespace("urn:mobility-label-kg:"), Namespace("http://www.opengis.net/ont/geosparql#")


@custom_function(URIRef("http://www.opengis.net/def/function/geosparql/distance"), raw=False)
def dist(a, b, unit):
    p, q = ([float(x) for x in str(z)[6:-1].split()] for z in (a, b))
    return Literal(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5)


T = Transformer.from_crs(4326, 3310, always_xy=True)
A = lambda t: pd.read_parquet(low / "attributes" / f"{t}.parquet")
def xy(d):
    g = shapely.centroid(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)))
    return np.c_[T.transform(shapely.get_x(g), shapely.get_y(g))]


road, node, place, stop = A("road_segment"), A("intersection_node"), A("place"), A("transit_stop")
z = pd.read_parquet(marks)
z = z[(z.graph == "osm") & (z.node_eid >= 0)]
leave = set(z.node_eid[z.node_mark != "before 2024"].astype(int))
sig = pd.read_parquet(next((low / "edges").glob("*uko_hasControlType.parquet")))
node = node[node.eid.isin(set(sig.subj) - leave) & node.in_core].reset_index(drop=True)
adj = pd.read_parquet(next((low / "edges").glob("*uko_adjacentSegment.parquet")))
adj = adj[adj.subj.isin(node.eid)]
P = {"n": xy(node)}
tree = cKDTree(P["n"])
near = lambda d: d[tree.query(xy(d), distance_upper_bound=400)[0] < 400].reset_index(drop=True)
place, stop = near(place), near(stop)

g = Graph()
onto = Graph().parse(uko)
for c in ("School", "TransitStop"):
    for k in onto.transitive_subjects(RDFS.subClassOf, U[c]):
        for up in onto.objects(k, RDFS.subClassOf):
            if isinstance(up, URIRef):
                g.add((k, RDFS.subClassOf, up))
ent = lambda e: URIRef(f"urn:urban-kg:e{e}")
def put(e, cls, p=None):
    g.add((ent(e), RDF.type, U[cls.removeprefix("uko:")]))
    if p is not None:
        g.add((ent(e), G.hasGeometry, ent(f"{e}g")))
        g.add((ent(f"{e}g"), G.asWKT, Literal(f"POINT({p[0]} {p[1]})")))
for e, p in zip(node.eid, P["n"]):
    put(e, "uko:IntersectionNode", p)
    g.add((ent(e), U.hasControlType, U.CONTROL_SIGNAL))
for s, o in zip(adj.subj, adj.obj):
    g.add((ent(s), U.adjacentSegment, ent(o)))
li = road.lts_inputs.map(lambda v: json.loads(v) if isinstance(v, str) else {})
road["lanes"] = [v.get("lanes_total") if v.get("lanes_source") == "OSM lanes tag" else None for v in li]
road["oneway"] = [v.get("oneway") for v in li]
arterial = road.in_core & road.road_classification.isin(["primary", "secondary", "tertiary"])
for r in road[arterial | road.eid.isin(adj.obj)].itertuples():
    put(r.eid, "uko:RoadSegment")
    if isinstance(r.road_classification, str):
        g.add((ent(r.eid), U.roadClassification, Literal(r.road_classification)))
    if arterial[r.Index]:
        if pd.notna(r.lanes):
            g.add((ent(r.eid), U.numberOfLanes, Literal(int(r.lanes))))
        if pd.notna(r.speed_limit_mph):
            g.add((ent(r.eid), U.speedLimit, Literal(float(r.speed_limit_mph))))
        if r.oneway is not None:
            g.add((ent(r.eid), U.isOneWay, Literal(bool(r.oneway))))
for r, p in zip(stop.itertuples(), xy(stop)):
    put(r.eid, r.uko_class, p)
is_school = place.uko_class.astype(str).str.removeprefix("uko:").isin([str(k)[13:] for k in onto.transitive_subjects(RDFS.subClassOf, U.School)])      # Preschool included
keep = is_school | place.taxonomy_primary.notna()
cats = set((rules / "RC-03.rq").read_text().split('IN ("bar"')[1].split("))")[0].replace('"', "").replace(" ", "").split(",")) - {""} | {"bar"}
for r, p, k, sc in zip(place.itertuples(), xy(place), keep, is_school):
    if k and (sc or r.taxonomy_primary in cats):
        put(r.eid, r.uko_class, p)
        if isinstance(r.taxonomy_primary, str):
            g.add((ent(r.eid), U.placeCategory, Literal(r.taxonomy_primary)))
        if isinstance(r.operating_status, str):
            g.add((ent(r.eid), U.operatingStatus, Literal(r.operating_status)))
print(low.name, "triples", len(g), "marked core intersections that stay", len(node))

# the same rules in pandas
cls = road.set_index("eid").road_classification
a = adj.assign(c=adj.obj.map(cls)).drop_duplicates(["subj", "obj"])
a = a[~a.c.isin(["service", "track", "unknown"]) & a.c.notna()]
legs, art = a.groupby("subj").size(), set(a.subj[a.c.isin(["primary", "secondary", "tertiary"])])
print("  legs of the marked intersections, without service roads", node.eid.map(legs).fillna(0).astype(int).value_counts().sort_index().to_dict())
ok = ((node.eid.map(legs) == 4) & node.eid.isin(art)).to_numpy()
count = lambda q: np.array([len(x) for x in cKDTree(q).query_ball_point(P["n"], 304.8)]) if len(q) else np.zeros(len(node), int)
st = stop[~stop.uko_class.isin(["StationEntrance", "TransitStation"])]
k1 = count(xy(st))
opened = place[~place.operating_status.eq("permanently_closed")]
k2 = count(xy(opened[opened.uko_class.astype(str).str.removeprefix("uko:").isin(["School", "PrivateSchool", "HighSchool", "MiddleSchool", "ElementarySchool", "Preschool"])]))
k3 = count(xy(opened[opened.taxonomy_primary.isin(cats)]))
want = {}
for i, k, f in (("RC-01", k1, lambda n: 4.15 if n >= 3 else 2.78), ("RC-02", k2, lambda n: 1.35), ("RC-03", k3, lambda n: 1.56 if n >= 9 else 1.12)):
    want[i] = {int(e): f(n) for e, n, o in zip(node.eid, k, ok) if o and n >= 1}
seg = road[arterial & (road.oneway != True) & road.lanes.isin([2, 3, 4, 5]) & road.speed_limit_mph.notna()]      # noqa: E712
for i, v in (("RC-04", {2: (.036, .005), 3: (.041, .013), 4: (.022, .009), 5: (.030, .023)}), ("RC-05", {2: (.018, .004), 3: (.027, .007), 4: (.011, .002), 5: (.050, .012)})):
    want[i] = {int(e): v[int(n)][0 if s <= 30 else 1] for e, n, s in zip(seg.eid, seg.lanes, seg.speed_limit_mph)}
# the same rules as SQL views
import duckdb                                                                       # noqa: E402
db = duckdb.connect()
sn = pd.DataFrame({"eid": node.eid, "x": P["n"][:, 0], "y": P["n"][:, 1]})
lg = adj[["subj", "obj"]].rename(columns={"subj": "node", "obj": "seg"})
sg = pd.DataFrame({"eid": road.eid, "class": road.road_classification, "lanes": pd.to_numeric(road.lanes), "mph": road.speed_limit_mph, "oneway": road.oneway.astype("boolean"), "arterial_core": arterial})
th = pd.concat([d.assign(category=d.get("taxonomy_primary"), status=d.get("operating_status"), x=xy(d)[:, 0], y=xy(d)[:, 1])[["eid", "uko_class", "category", "status", "x", "y"]].astype({"uko_class": str, "category": object, "status": object}) for d in (stop, place)])
th["uko_class"] = th.uko_class.str.removeprefix("uko:")
ia = pd.DataFrame([(str(k)[13:], c) for c in ("School", "TransitStop", "TransitStation", "StationEntrance") for k in onto.transitive_subjects(RDFS.subClassOf, U[c])], columns=["class", "ancestor"])
for name, d in (("signal_node", sn), ("leg", lg), ("segment", sg), ("thing", th), ("is_a", ia)):
    db.register("in_" + name, d)
    db.execute(f"CREATE TABLE {name} AS SELECT * FROM in_{name}")
db.execute((rules / "sql" / "codified.sql").read_text())
bad = 0
for i in [r["id"] for r in json.loads((rules / "rules.json").read_text())]:
    f = g.query((rules / f"{i}.rq").read_text()).graph
    got = {int(str(o).split(":e")[-1]): float(f.value(s, M.labelNumericValue)) for s, o in f.subject_objects(M.attachedTo)}
    same = got == want[i]
    view = {int(e): float(v) for e, v in db.execute(f"SELECT eid, value FROM {i.lower().replace('-', '_')}").fetchall()}
    bad += not same or not got or view != got
    print(" ", i, "facts", len(got), "same as pandas", same, "same as SQL", view == got, "by value", pd.Series(got).value_counts().sort_index().to_dict() if got else {})
km = road.set_index("eid").length_m
s4 = pd.Index(want["RC-04"])
print("  RC-04 km", round(km[s4].sum() / 1000, 1), "with a one-way tag of 'no'", round(km[seg.eid[seg.oneway == False]].sum() / 1000, 1))      # noqa: E712
sys.exit(bool(bad))
