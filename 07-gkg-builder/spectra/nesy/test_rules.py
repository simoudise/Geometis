"""Run every rule on a small made-up graph (planar coordinates in meters). Run: python test_rules.py"""
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.plugins.sparql.operators import custom_function
from rdflib.namespace import RDF, RDFS, XSD

U, M, G = Namespace("urn:urban-kg:"), Namespace("urn:mobility-label-kg:"), Namespace("http://www.opengis.net/ont/geosparql#")
R = Path(__file__).resolve().parent / "rules"


@custom_function(URIRef("http://www.opengis.net/def/function/geosparql/distance"), raw=False)
def dist(a, b, unit):
    p, q = ([float(x) for x in str(z)[6:-1].split()] for z in (a, b))
    return Literal(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5)


def graph():
    g = Graph()
    add = lambda s, p, o: g.add((U[s], p, o))
    def put(s, cls, x=None, **k):
        add(s, RDF.type, U[cls])
        if x is not None:
            add(s, G.hasGeometry, U[s + "_g"]); add(s + "_g", G.asWKT, Literal(f"POINT({x} 0)"))
        for p, v in k.items():
            add(s, U[p], v if isinstance(v, URIRef) else Literal(v))
    g.add((U.ElementarySchool, RDFS.subClassOf, U.School)); g.add((U.BusStop, RDFS.subClassOf, U.TransitStop))
    for n, x, legs, cls in (("n1", 0, 4, "primary"), ("n2", 5000, 4, "residential"), ("n3", 9000, 3, "primary"), ("n4", 20000, 4, "secondary"), ("n6", 30000, 4, "primary")):
        put(n, "IntersectionNode", x, hasControlType=U.CONTROL_SIGNAL)
        for i in range(legs):
            put(f"{n}s{i}", "RoadSegment", roadClassification=cls); add(n, U.adjacentSegment, U[f"{n}s{i}"])
        put(f"{n}v", "RoadSegment", roadClassification="service"); add(n, U.adjacentSegment, U[f"{n}v"])        # not a leg
    put("n5", "IntersectionNode", 0)                                                # no signal mapped: unknown, no rule may fire
    for i, x in enumerate((10, 300, 304, 306, 5001, 20010)):
        put(f"st{i}", "BusStop", x)
    g.add((U.StationEntrance, RDFS.subClassOf, U.TransitStop))
    put("en1", "StationEntrance", 20005); put("en2", "StationEntrance", 20006)      # not stops: n4 keeps one stop
    put("sch", "ElementarySchool", 200)
    g.add((U.Preschool, RDFS.subClassOf, U.School)); put("pre", "Preschool", 30100)      # n6 has only a preschool
    put("shut", "ElementarySchool", 20010, operatingStatus="permanently_closed"); put("shutbar", "Bar", 20010, placeCategory="bar", operatingStatus="permanently_closed")      # closed: no rule fires on n4
    put("both", "BusStop", 30010); g.add((U.both, RDF.type, U.StationEntrance))         # a stop that is also an entrance does not count
    add("n1s0", RDF.type, U.Street)                                                     # a second class of a leg does not count the leg twice
    for i in range(9):
        put(f"bar{i}", "Bar", 5 + i, placeCategory="cocktail_bar")
    put("barber", "BarberShop", 20001, placeCategory="barber"); put("juice", "Restaurant", 20001, placeCategory="smoothie_juice_bar")
    put("a", "RoadSegment", roadClassification="primary", numberOfLanes=4.0, speedLimit=30, lengthMeters=100.0, speedLimitSource="class_median")
    put("b", "RoadSegment", roadClassification="primary", numberOfLanes=2, speedLimit=35, lengthMeters=100.0, speedLimitSource="posted")
    put("c", "RoadSegment", roadClassification="primary", numberOfLanes=2, speedLimit=25, isOneWay=True, lengthMeters=100.0, speedLimitSource="class_median")
    return g


def views(g):
    """The same graph as the input tables of rules/sql/codified.sql."""
    import duckdb
    db, s = duckdb.connect(), lambda x: str(x).split(":")[-1]
    val = lambda e, p: (lambda v: None if v is None else v.toPython())(g.value(e, U[p]))
    xy = lambda e: [float(z) for z in str(g.value(g.value(e, G.hasGeometry), G.asWKT))[6:-1].split()]
    rows = {"signal_node(eid TEXT, x DOUBLE, y DOUBLE)": [(s(e), *xy(e)) for e in g.subjects(U.hasControlType, U.CONTROL_SIGNAL)],
            "leg(node TEXT, seg TEXT)": [(s(a), s(b)) for a, b in g.subject_objects(U.adjacentSegment)],
            "segment(eid TEXT, class TEXT, lanes DOUBLE, mph DOUBLE, oneway BOOLEAN, arterial_core BOOLEAN)":
                [(s(e), val(e, "roadClassification"), val(e, "numberOfLanes"), val(e, "speedLimit"), val(e, "isOneWay"), True) for e in g.subjects(RDF.type, U.RoadSegment) for _ in g.objects(e, RDF.type)],
            "thing(eid TEXT, uko_class TEXT, category TEXT, status TEXT, x DOUBLE, y DOUBLE)":
                [(s(e), s(c), val(e, "placeCategory"), val(e, "operatingStatus"), *xy(e)) for e, c in g.subject_objects(RDF.type) if g.value(e, G.hasGeometry) and not g.value(e, U.hasControlType)],
            "is_a(class TEXT, ancestor TEXT)": [(s(k), c) for c in ("School", "TransitStop", "TransitStation", "StationEntrance") for k in g.transitive_subjects(RDFS.subClassOf, U[c])]}
    for t, r in rows.items():
        db.execute(f"CREATE TABLE {t}"); db.executemany(f"INSERT INTO {t.split('(')[0]} VALUES ({', '.join('?' * len(r[0]))})", r)
    db.execute((R / "sql" / "codified.sql").read_text())
    return db


WANT = {"RC-01": {"n1": 4.15, "n4": 2.78}, "RC-02": {"n1": 1.35, "n6": 1.35}, "RC-03": {"n1": 1.56}, "RC-04": {"a": .022, "b": .005}, "RC-05": {"a": .011, "b": .004}}
if __name__ == "__main__":
    g, ids = graph(), [r["id"] for r in json.loads((R / "rules.json").read_text())]
    db = views(g)
    assert sorted(ids) == sorted(p.stem for p in R.glob("*.rq")) == sorted(WANT)
    for i in ids:
        f = g.query((R / f"{i}.rq").read_text()).graph
        got = {str(o).split(":")[-1]: float(f.value(s, M.labelNumericValue)) for s, o in f.subject_objects(M.attachedTo)}
        assert got == WANT[i], (i, got)
        view = [(e, float(v)) for e, v in db.execute(f"SELECT eid, value FROM {i.lower().replace('-', '_')}").fetchall()]
        assert dict(view) == got, (i, "view", view)
        assert all((s, M.producedByRule, M[i]) in f for s in f.subjects(RDF.type, M.LabelAssignment))
        print("PASS", i, got)
