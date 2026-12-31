"""Step 0: the rule value F and the group of every T1 unit for the reasoned label R5 (docs/step0-specification-2026-12-31.md, section 3). Reads no crash label.

  python -I r5_units.py <rules dir> <uko.ttl> <low draw> <signal marks> <OUT.parquet> <FACTS.parquet>

Runs rules/sql/codified.sql and rules/sql/research.sql on the draw. OUT: urn, unit, ped_f, ped_group, bike_f, bike_group. FACTS: rule, eid, urn, value. Both stay on the Mac mini; the script prints counts.
"""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(w) for w in Path(__file__).resolve().parent.glob("*.whl")]
import duckdb
import numpy as np
import pandas as pd

CLASSES = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"]
RANK = {c: i for i, c in enumerate(["trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street"])}
# group -> the rules whose values multiply in it; one study model for each crash type and unit
GROUPS = {"ped": {"austin_full": ("RR-01", "RR-02", "RR-03", "RR-04"), "austin_part": ("RR-02", "RR-03"), "hsm": ("RC-01", "RC-02", "RC-03"), "austin_node": ("RR-05",), "none": ()},
          "bike": {"one_way": ("RR-09", "RR-11"), "two_lane": ("RR-10",), "none": ()}}


RULESET = []


def groups(street, node):
    """street: eid, lanes, oneway (True, False or missing). node: eid, legs, major_lanes (missing if no tag), hsm (four-leg arterial intersection with a signal)."""
    one, two, ln = street.oneway.eq(True).fillna(False).to_numpy(bool), street.oneway.eq(False).fillna(False).to_numpy(bool), street.lanes.to_numpy(float)
    tag = ~np.isnan(ln)
    s = pd.DataFrame({"eid": street.eid.to_numpy(), "unit": "segment", "ped_group": np.where(one | (two & tag), "austin_full", "austin_part"),
                      "bike_group": np.where(one & tag & (ln >= 1) & (ln <= 3), "one_way", np.where(two & (ln == 2), "two_lane", "none"))})
    n = pd.DataFrame({"eid": node.eid.to_numpy(), "unit": "intersection", "bike_group": "none",
                      "ped_group": np.where(node.hsm, "hsm", np.where((node.legs >= 3) & node.major_lanes.notna(), "austin_node", "none"))})
    return pd.concat([s, n], ignore_index=True)


def values(units, facts):
    """F of each unit: the product of the values of its group's rules that fire on it."""
    assert facts.rule.isin([x["id"] for x in RULESET]).all() if RULESET else True
    v = {r: d.set_index("eid").value for r, d in facts.groupby("rule")}
    out = units.copy()
    for t, gs in GROUPS.items():
        f = np.ones(len(out))
        for g, rules in gs.items():
            m = out[f"{t}_group"].eq(g).to_numpy()
            for r in rules:
                if r in v:
                    f[m] *= out.eid[m].map(v[r]).fillna(1.0).to_numpy(float)
        out[f"{t}_f"] = f
    return out


def main():
    import shapely
    from pyproj import Transformer
    from rdflib import Graph, URIRef
    from rdflib.namespace import RDFS
    rules, uko, low, marks = (Path(x) for x in sys.argv[1:5])
    T = Transformer.from_crs(4326, 3310, always_xy=True)
    A = lambda t: pd.read_parquet(low / "attributes" / f"{t}.parquet")
    geom = lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
    road, node, place, stop, tr = A("road_segment"), A("intersection_node"), A("place"), A("transit_stop"), A("census_tract")
    li = road.lts_inputs.map(lambda v: json.loads(v) if isinstance(v, str) else {})
    road["lanes"] = pd.to_numeric(pd.Series([v.get("lanes_total") if v.get("lanes_source") == "OSM lanes tag" else None for v in li], index=road.index)).astype(float)
    road["oneway"] = pd.array([v.get("oneway") for v in li], dtype="boolean")
    node = node[node.in_core & node.node_kind.eq("intersection")].reset_index(drop=True)
    node["g"] = geom(node)
    adj = pd.read_parquet(next((low / "edges").glob("*uko_adjacentSegment.parquet")))[["subj", "obj"]].drop_duplicates()
    leg = adj[adj.subj.isin(node.eid)].rename(columns={"subj": "node", "obj": "seg"}).reset_index(drop=True)
    r = road.set_index("eid"); leg["class"], leg["lanes"] = leg.seg.map(r.road_classification), leg.seg.map(r.lanes)
    z = pd.read_parquet(marks); z = z[(z.graph == "osm") & (z.node_eid >= 0)]
    sig = pd.read_parquet(next((low / "edges").glob("*uko_hasControlType.parquet")))
    lit = node[node.eid.isin(set(sig.subj) - set(z.node_eid[z.node_mark != "before 2024"].astype(int)))]
    t1 = road[road.in_core & road.road_classification.isin(CLASSES) & ~road.subclass.eq("link")]
    street = pd.DataFrame({"eid": t1.eid.to_numpy(), "class": t1.road_classification.to_numpy(object), "length": t1.length_m.to_numpy(float), "lanes": t1.lanes.to_numpy(float), "oneway": t1.oneway.array,
                           "mph": t1.speed_limit_mph.to_numpy(float), "mph_source": t1.speed_limit_source.to_numpy(object), "g": geom(t1)})
    thing = pd.concat([pd.DataFrame({"eid": d.eid.to_numpy(), "uko_class": d.uko_class.astype(str).str.removeprefix("uko:").to_numpy(), "category": d.taxonomy_primary.to_numpy(object) if "taxonomy_primary" in d else None,
                                     "status": d.operating_status.to_numpy(object) if "operating_status" in d else None, "g": geom(d)}) for d in (place, stop)], ignore_index=True)
    c = shapely.centroid(thing.g.to_numpy()); thing["x"], thing["y"] = shapely.get_x(c), shapely.get_y(c)
    tg = geom(tr)
    tract = pd.DataFrame({"eid": tr.eid.to_numpy(), "density": pd.to_numeric(tr.population).to_numpy(float) / (shapely.area(tg) / 1609.344 ** 2), "g": tg})
    c = shapely.centroid(lit.g.to_numpy()); signal_node = pd.DataFrame({"eid": lit.eid.to_numpy(), "x": shapely.get_x(c), "y": shapely.get_y(c)})
    art = road.in_core & road.road_classification.isin(["primary", "secondary", "tertiary"])
    segment = pd.DataFrame({"eid": road.eid, "class": road.road_classification, "lanes": road.lanes, "mph": road.speed_limit_mph, "oneway": road.oneway, "arterial_core": art})
    onto = Graph().parse(uko)
    is_a = pd.DataFrame([(str(k)[13:], a) for a in ("School", "TransitStop", "TransitStation", "StationEntrance") for k in onto.transitive_subjects(RDFS.subClassOf, URIRef("urn:urban-kg:" + a))], columns=["class", "ancestor"])
    db = duckdb.connect(); db.execute("LOAD spatial")
    for name, d in (("street", street), ("leg", leg), ("thing", thing), ("tract", tract), ("is_a", is_a), ("signal_node", signal_node), ("segment", segment)):
        d = d.assign(g=shapely.to_wkb(d.g.to_numpy())) if "g" in d else d
        db.register("in_" + name, d)
        db.execute(f"CREATE TABLE {name} AS SELECT * " + ("REPLACE (ST_GeomFromWKB(g) AS g) " if "g" in d else "") + f"FROM in_{name}")
    for f in ("codified", "research"):
        db.execute((rules / "sql" / f"{f}.sql").read_text())
    RULESET.extend(x for f in ("rules.json", "research/rules.json") for x in json.loads((rules / f).read_text()))
    ids = [x["id"] for f in ("rules.json", "research/rules.json") for x in json.loads((rules / f).read_text())]
    facts = pd.concat([db.execute(f"SELECT '{i}' AS rule, eid, value::DOUBLE AS value FROM {i.lower().replace('-', '_')}").df() for i in ids], ignore_index=True)
    assert not facts.duplicated(["rule", "eid"]).any()
    ways = leg[~leg["class"].isin(["service", "track", "unknown"]) & leg["class"].notna()].drop_duplicates(["node", "seg"])
    known = leg.assign(r=leg["class"].map(RANK)).dropna(subset=["r"])
    top = known[known.r == known.groupby("node").r.transform("min")].groupby("node").lanes.max()
    site = set(db.execute("SELECT eid FROM rc_site").df().eid)
    nodes = pd.DataFrame({"eid": node.eid, "legs": node.eid.map(ways.groupby("node").size()).fillna(0), "major_lanes": node.eid.map(top), "hsm": node.eid.isin(site)})
    u = values(groups(street, nodes), facts)
    urn = pd.read_parquet(low / "nodes.parquet", columns=["eid", "urn"]).drop_duplicates("eid").set_index("eid").urn
    u["urn"], facts["urn"] = u.eid.map(urn), facts.eid.map(urn)
    assert {r for gs in GROUPS.values() for rs in gs.values() for r in rs} <= set(facts.rule), "a rule of the label has no fact"
    assert u.urn.notna().all() and u.urn.is_unique and np.isfinite(u[["ped_f", "bike_f"]].to_numpy()).all() and (u[["ped_f", "bike_f"]] > 0).all().all()
    u[["urn", "unit", "ped_f", "ped_group", "bike_f", "bike_group"]].to_parquet(sys.argv[5], index=False); facts.to_parquet(sys.argv[6], index=False)
    print(low.name, "units", u.unit.value_counts().to_dict(), "facts", facts.rule.value_counts().sort_index().to_dict())
    for t in ("ped", "bike"):
        for (k, g), d in u.groupby(["unit", f"{t}_group"]):
            print(" ", t, k, g, "units", len(d), "with a value other than 1", int((d[f"{t}_f"] != 1).sum()), "range", round(d[f"{t}_f"].min(), 2), "to", round(d[f"{t}_f"].max(), 2))


if __name__ == "__main__":
    main()
