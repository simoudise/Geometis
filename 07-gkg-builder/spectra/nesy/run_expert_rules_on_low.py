"""Run the expert rules on a Low draw: SQL views against separate shapely code on the whole core, and the SPARQL text against both inside small windows.

  python -I run_expert_rules_on_low.py <rules dir> <uko.ttl> <low draw> [<output parquet>]

SPARQL in rdflib is too slow for every street, so a window keeps only the streets, places and stops inside it, and all three versions must agree on that small graph.
Prints counts only and reads no outcome. The output (unit, rule) stays on the Mac mini.
"""
import functools
import json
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


@custom_function(URIRef(F + "distance"), raw=False)
def dist(a, b, unit):
    return Literal(float(shapely.distance(wkt(str(a)), wkt(str(b)))))


@custom_function(URIRef(F + "sfIntersects"), raw=False)
def hits(a, b):
    return Literal(bool(shapely.intersects(wkt(str(a)), wkt(str(b)))))


T = Transformer.from_crs(4326, 3310, always_xy=True)
A = lambda t: pd.read_parquet(low / "attributes" / f"{t}.parquet")
E = lambda t: pd.read_parquet(next((low / "edges").glob(f"*{t}.parquet")))[["subj", "obj"]]
geom = lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
CL = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"]
road, node, place, stop = A("road_segment"), A("intersection_node"), A("place"), A("transit_stop")
road = road[road.in_core & road.road_classification.isin(CL) & ~road.subclass.eq("link")]
street = pd.DataFrame({"eid": road.eid.to_numpy(), "class": road.road_classification.to_numpy(), "length": road.length_m.to_numpy(float), "g": geom(road)})
t1 = set(node.urn[node.in_core & node.node_kind.eq("intersection")]); urn = dict(zip(node.urn, node.eid))
end = pd.concat([pd.DataFrame({"seg": road.eid.to_numpy(), "node": road[c].map(urn).to_numpy(int), "t1": road[c].isin(t1).to_numpy()}) for c in ("from_node", "to_node")]).drop_duplicates()
building = A("building"); building = building[building["class"].notna()]
building = pd.DataFrame({"eid": building.eid.to_numpy(), "class": building["class"].astype(str).to_numpy(), "g": geom(building)})
thing = pd.concat([pd.DataFrame({"eid": d.eid.to_numpy(), "uko_class": d.uko_class.astype(str).str.removeprefix("uko:").to_numpy(), "category": d.taxonomy_primary.to_numpy(object) if "taxonomy_primary" in d else None,
                                 "status": d.operating_status.to_numpy(object) if "operating_status" in d else None, "g": geom(d)}) for d in (place, stop)], ignore_index=True)
transfer, serves = E("uko_hasTransferTo").set_axis(["a", "b"], axis=1), E("uko_servesStop").set_axis(["route", "stop"], axis=1)
onto = Graph().parse(uko)
SUB = {c: {str(k)[13:] for k in onto.transitive_subjects(RDFS.subClassOf, U[c])} for c in ("School", "Preschool", "TransitStop", "StationEntrance", "AssistedLivingFacility")}
is_a = pd.DataFrame([(k, c) for c, ks in SUB.items() for k in ks], columns=["class", "ancestor"])
IDS = [r["id"] for r in json.loads((rules / "expert" / "rules.json").read_text())]


def by_sql(st, en, th, tr, sv, bu):
    db = duckdb.connect(); db.execute("LOAD spatial")
    for name, d in (("street", st), ("street_end", en), ("thing", th), ("transfer", tr), ("serves", sv), ("building", bu), ("is_a", is_a)):
        d = d.assign(g=shapely.to_wkb(d.g.to_numpy())) if "g" in d else d
        db.register("in_" + name, d)
        db.execute(f"CREATE TABLE {name} AS SELECT * " + ("REPLACE (ST_GeomFromWKB(g) AS g) " if "g" in d else "") + f"FROM in_{name}")
    db.execute((rules / "sql" / "expert.sql").read_text())
    return {i: {int(e) for (e,) in db.execute(f"SELECT eid FROM {i.lower().replace('-', '_')}").fetchall()} for i in IDS}


def reach(st, en):
    """Street -> the intersections it reaches: at an end, or up to 20 m on while exactly one other street goes on."""
    ends, t, ln, at, out = en.groupby("seg").node.agg(list).to_dict(), set(en.node[en.t1]), dict(zip(st.eid, st.length)), {}, {}
    for s, ns in ends.items():
        for n in ns: at.setdefault(n, set()).add(s)
    for s0 in ends:
        for n in ends[s0]:
            s, d = s0, 0.
            while n not in t:
                nx = at[n] - {s}
                if len(nx) != 1: break
                s = next(iter(nx)); d += ln[s]; o = [x for x in ends[s] if x != n]
                if d > 20 or not o: break
                n = o[0]
            if n in t and d <= 20: out.setdefault(s0, set()).add(n)
    return out


def by_shapely(st, en, th, tr, sv, bu):
    """Written apart from the SQL: trees and loops, no joins."""
    tree, ids, xy = shapely.STRtree(st.g.to_numpy()), st.eid.to_numpy(), lambda g: np.c_[shapely.get_x(g), shapely.get_y(g)].reshape(-1, 2)
    th = th[~(th.status == "permanently_closed")]
    pick = lambda m: th.g[m].to_numpy()
    stage = "music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
    bars = "bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
    out = {i: set() for i in IDS}
    near = lambda g, d: set(ids[tree.query(g, predicate="dwithin", distance=d)[1]]) if len(g) else set()
    cross = lambda ls: set(ids[tree.query(np.array(ls, object), predicate="intersects")[1]]) if ls else set()
    v = th[th.category.isin(stage + bars)]
    if len(v):
        q, s = xy(v.g.to_numpy()), v.category.isin(stage).to_numpy()
        hit = [len(b) >= 10 and s[b].sum() >= 2 for b in cKDTree(q).query_ball_point(q, 200)]
        out["RE-01"] = near(v.g.to_numpy()[np.array(hit)], 50)
    def lines(a, b):
        r = []
        for p in a:
            d = shapely.distance(p, b)
            if len(b) and d.min() <= 400:
                r += [shapely.linestrings([p.coords[0], t.coords[0]]) for t in b[d == d.min()]]
        return r
    stops = pick(th.uko_class.isin(SUB["TransitStop"] - SUB["StationEntrance"]) & th.category.isna())
    hall = "music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium opera_and_ballet".split()
    out["RE-02"] = cross(lines(pick(th.category.isin(hall)), stops))
    out["RE-03"] = cross(lines(pick(th.uko_class.isin(SUB["School"] - {"Preschool"})), pick(th.category.isin(["park", "playground"]))))
    routes, g = sv.groupby("stop").route.agg(set).to_dict(), dict(zip(th.eid, th.g))
    out["RE-04"] = cross([shapely.linestrings([g[a].coords[0], g[b].coords[0]]) for a, b in zip(tr.a, tr.b)
                          if a in g and b in g and a in routes and b in routes and not routes[a] & routes[b] and 0 < g[a].distance(g[b]) <= 100])
    art = set(st.eid[st["class"].isin(CL[:4])])
    out["RE-05"] = (near(pick(th.uko_class.eq("AssistedLivingFacility") | th.category.isin(["senior_citizen_service", "retirement_home"])), 150) | near(bu.g[bu["class"] == "hospital"].to_numpy(), 150)) & art
    out["RE-07"] = out["RE-01"] & art
    nodes = reach(st, en)
    return {i: {int(e) for e in s} | {int(n) for e in s for n in nodes.get(e, ())} for i, s in out.items()}


def by_sparql(st, en, th, tr, sv, bu):
    g, ent = Graph(), lambda e: URIRef(f"urn:urban-kg:e{e}")
    for c in ("School", "TransitStop", "AssistedLivingFacility"):
        for k in onto.transitive_subjects(RDFS.subClassOf, U[c]):
            for up in onto.objects(k, RDFS.subClassOf):
                if isinstance(up, URIRef):
                    g.add((k, RDFS.subClassOf, up))
    def put(e, c, x):
        g.add((ent(e), RDF.type, U[c])); g.add((ent(e), G.hasGeometry, ent(f"{e}g"))); g.add((ent(f"{e}g"), G.asWKT, Literal(shapely.to_wkt(x, rounding_precision=-1).replace("POINT (", "POINT("))))
    for r in st.itertuples(index=False):
        put(r.eid, "RoadSegment", r.g); g.add((ent(r.eid), U.roadClassification, Literal(r[1])))
    for r in bu.itertuples(index=False):
        put(r.eid, "Building", r.g); g.add((ent(r.eid), U.buildingClass, Literal(r[1])))
    for r in th.itertuples():
        put(r.eid, r.uko_class, r.g)
        if isinstance(r.category, str): g.add((ent(r.eid), U.placeCategory, Literal(r.category)))
        if isinstance(r.status, str): g.add((ent(r.eid), U.operatingStatus, Literal(r.status)))
    for s, ns in reach(st, en).items():
        for n in ns: g.add((ent(n), RDF.type, U.IntersectionNode)); g.add((ent(s), U.reachesIntersection, ent(n)))
    for a, b in tr.itertuples(index=False): g.add((ent(a), U.hasTransferTo, ent(b)))
    for r, s in sv.itertuples(index=False): g.add((ent(r), U.servesStop, ent(s)))
    out = {}
    for i in IDS:
        f = g.query((rules / "expert" / f"{i}.rq").read_text()).graph
        out[i] = {int(str(o).split(":e")[-1]) for o in f.objects(None, M.attachedTo)}
        if i == "RE-01":
            for t in f: g.add(t)                                        # RE-07 reads these facts
    return out


bad = 0
full = (street, end, thing, transfer, serves, building)
sql, py = by_sql(*full), by_shapely(*full)
isseg = set(street.eid)
print(low.name, "streets", len(street), "intersections", len(t1), "hospital buildings", int((building["class"] == "hospital").sum()))
for i in IDS:
    s = sum(e in isseg for e in sql[i]); bad += sql[i] != py[i] or not sql[i]
    print(" ", i, "streets", s, "intersections", len(sql[i]) - s, "SQL same as shapely", sql[i] == py[i], "differences", len(sql[i] ^ py[i]))
text = "".join(f.read_text() for f in (rules / "expert").glob("*.rq"))
used = lambda th: th.category.map(lambda c: f'"{c}"' in text) | th.uko_class.isin(SUB["School"] | SUB["TransitStop"] | {"AssistedLivingFacility"})
fired = {i: 0 for i in IDS}
for name, lon, lat in (("Civic Center", -122.4209, 37.7786), ("Union Square", -122.4098, 37.7880), ("16th and Mission", -122.4194, 37.7650), ("Parnassus", -122.4580, 37.7631), ("North Beach", -122.4100, 37.8010), ("Potrero Avenue", -122.4065, 37.7560)):
    x, y = T.transform(lon, lat); box = shapely.box(x - 250, y - 250, x + 250, y + 250)
    st, th = street[shapely.within(street.g.to_numpy(), box)], thing[shapely.within(thing.g.to_numpy(), box)]
    th = th[used(th) | (np.arange(len(th)) % 10 == 0)]                  # every place that a rule could read, and a tenth of the others
    bu = building[shapely.within(building.g.to_numpy(), box)]; bu = bu[(bu["class"] == "hospital") | (np.arange(len(bu)) % 20 == 0)]
    w = (st, end[end.seg.isin(st.eid)], th, transfer[transfer.a.isin(th.eid) & transfer.b.isin(th.eid)], serves[serves.stop.isin(th.eid)], bu)
    a, b, c = by_sparql(*w), by_sql(*w), by_shapely(*w)
    ok = a == b == c; bad += not ok
    for i in IDS: fired[i] += len(a[i])
    print("  window", name, "streets", len(st), "places and stops", len(th), "SPARQL, SQL and shapely agree", ok, {i: len(a[i]) for i in IDS}, "" if ok else {i: (len(a[i] ^ b[i]), len(a[i] ^ c[i])) for i in IDS})
print("  rules that never fired in a window", [i for i in IDS if not fired[i]]); bad += any(v == 0 for v in fired.values())
print("  units marked by two or more rules that claim a direction", int((pd.Series([e for i in IDS if i != "RE-01" for e in sql[i]]).value_counts() > 1).sum()), "by any rule", len(set().union(*sql.values())))
if len(sys.argv) > 4:
    pd.DataFrame([(i, e) for i in IDS for e in sorted(sql[i])], columns=["rule", "eid"]).to_parquet(sys.argv[4])
sys.exit(bool(bad))
