"""Unit tests of the loader on a made-up export (no city data). Run: python test_gkgload.py"""
import json
import tempfile
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import shapely

import gkgload as L

U = "urn:urban-kg:"
pt = lambda x=0: shapely.to_wkb(shapely.Point(-122.4 + x, 37.77), hex=True)


def export(extra_prop=False, extra_col=False):
    d = Path(tempfile.mkdtemp())
    for k in ("attributes", "edges", "values"):
        (d / k).mkdir()
    st = U + "StopTime:gtfs:" + str(uuid.uuid5(L.URN_NS, "|".join(["StopTime", "f", "t1", "3", "s1"])))
    n = [(1, "uko:Road", "road", "r1"), (2, "uko:Road", "road", "r2"), (3, "uko:Intersection", "node", "n1"), (4, "uko:Bar", "place", "p1"), (5, "uko:School", "place", "p2"),
         (6, "uko:Countermeasure", "aux:countermeasure", "c1"), (7, "uko:Countermeasure", "aux:countermeasure", "c2"), (8, "uko:Countermeasure", "aux:countermeasure", "c3"),
         (9, "uko:StopTime", "aux:stop_time", st), (10, "uko:ComfortObservation", "comfort", "o1"), (11, "uko:IntersectionControlType", "uko_individual", "sig"),
         (12, "uko:WorkZone", "aux:work_zone", "w1"), (13, "uko:WorkZone", "aux:work_zone", "w2"), (14, "uko:TransitStop", "stop", "s1"), (15, "uko:Building", "building", "b1"), (16, "uko:RailSegment", "rail", "q1"),
         (17, "uko:RailSegment", "rail", "q2")]
    pd.DataFrame(n, columns=["eid", "uko_class", "src", "urn"]).to_parquet(d / "nodes.parquet")
    A = lambda table, /, **c: pd.DataFrame(c).to_parquet(d / "attributes" / f"{table}.parquet")
    lts = json.dumps({"speed_mph": 40, "lanes_total": 4, "lanes_source": "OSM lanes tag", "oneway": True, "bikeway": ["IV"], "road_class": "primary", "note": "x"})
    acc = json.dumps([{"access_type": "denied", "when": {"mode": None, "heading": "backward"}, "between": None}])
    A("rail_segment", eid=[16, 17], rail_class=["light_rail", "light_rail"], from_connector=["c1", "c2"], to_connector=["c2", "c3"], geom_wkb_hex=[pt(), pt()])
    A("road_segment", eid=[1, 2], from_node=["n1", "zz"], to_node=["n1", None], level_of_traffic_stress=[1, None], lts_low=[1, None], lts_high=[1, None], road_classification=["primary", None], speed_limit_mph=[25.0, None], speed_limit_value=[25.0, None], speed_limit_unit=["mph", None], speed_limit_source=["posted", "none"], is_bridge=[True, False], lts_inputs=[lts, None], access_restrictions=[acc, None],
      name=["Secret St", None], in_core=[True, True], geom_wkb_hex=[pt(), pt(.01)], **({"new_column": [1, 2]} if extra_col else {}))
    A("intersection_node", eid=[3], degree=[4], geom_wkb_hex=[pt()])
    A("place", eid=[4, 5], brand=["Brand%d" % i for i in range(2)], basic_category=["bar", "school"], confidence=[.9, .5], name=["A", "B"], geom_wkb_hex=[pt(), pt(.02)])
    A("transit_stop", eid=[14], uko_class=["uko:TransitStop"], geom_wkb_hex=[pt()])
    A("building", eid=[15], height=[10.0], geom_wkb_hex=[pt()])
    A("segment_city_attr", seg_eid=[1], pci=[80], pci_date=["2024-06-01"], bikeway_install_date=["2019"], bikeway_classes=["II;III"], cnn=["123"], speed_limit_mtab_date=["2025-01-01"], city_speed_limit_mph=[None])
    A("node_city_attr", node_eid=[3], signal_type=["SIGNAL"])
    A("transit_stop_time", feed_id=["f", "f"], trip_id=["t1", "t9"], stop_urn=["s1", "s1"], stop_sequence=[3, 1], arrival_time=["25:30:36", "08:00:00"], route_urn=["x", "x"])
    A("osm_crosswalk", segment_urn=["r1", "r1", "zz"], seg_from_frac=[0, .4, 0], seg_to_frac=[.4, 1, 1], osm_way_id=[5, 6, 7], layer=["vehicular"] * 3)
    A("place_building", place_urn=["p1"], building_urn=["b1"])
    A("stop_road", segment_urn=["r2"], stop_urn=["s1"], distance_m=[12.0])
    P = lambda **k: json.dumps(k)
    aux = [(6, "countermeasure", P(installDate="2019-05-01", countermeasureStatus="Completed", countermeasureType="Bulb")), (7, "countermeasure", P(installDate="2024-05-01")),
           (8, "countermeasure", P(countermeasureStatus="Completed")), (9, "stop_time", P(trip="t1", stop="s1")),
           (12, "work_zone", P(workZoneEnd="2023-05-01", workZonePurpose="paving", **({"surprise": 1} if extra_prop else {}))), (13, "work_zone", P(workZoneEnd="2024-02-01"))]
    pd.DataFrame([(e, k, None, None, p, pt()) for e, k, p in aux], columns=["eid", "kind", "uko_class", "name", "props", "geom_wkb_hex"]).to_parquet(d / "aux_entities.parquet")
    pd.DataFrame({"eid": [10], "kind": ["comfort"], "feature_eid": [1], "variable": ["uko:VAR_LIT"], "value": [1.0], "unit": [None], "crash_derived": [False]}).to_parquet(d / "values" / "comfort.parquet")
    E = lambda name, s, o, pid, v=None: pd.DataFrame({"subj": s, "obj": o, "pid": pid, "value_m": v or [np.nan] * len(s)}).to_parquet(d / "edges" / f"{name}.parquet")
    E("rel_008_uko_near", [4, 5, 4], [3, 3, 5], [29, 29, 29], [5.0, 7.0, np.nan])
    E("rel_118_uko_countermeasureOn", [6, 7, 8], [1, 1, 2], [1, 1, 1])
    E("rel_119_uko_hasControlType", [3], [11], [254])
    E("rel_005_uko_within", [4, 5], [15, 15], [12, 13])
    pd.DataFrame({"subj": [4], "target": [5], "straight_m": [10.0], "walk_m": [np.nan], "measured_to": ["point"], "inside_target": [False], "pid": [1]}).to_parquet(d / "distances.parquet")
    return d


def G(d, drop_signals=(), **k):
    return L.GKG(d, drop_signals, **k)


def marks(speed=False, lane=False, iv=None, slow=False, way=None):
    p = Path(tempfile.mkdtemp()) / "m.parquet"
    d = pd.DataFrame({"urn": ["r1", "r2"], "speed20": [speed, False], "lane_out": [lane, False], "iv_out": [lane if iv is None else iv, True], "slow": [slow, False], "cycleway": False})
    if way:
        d = pd.concat([d, pd.DataFrame({"urn": [way], "speed20": False, "lane_out": False, "iv_out": False, "slow": False, "cycleway": True})])
    d.to_parquet(p)
    return p


def block(g, cls):
    n = [t for t in g.type_names if t.startswith(cls + " @")]
    assert len(n) == 1, n
    return g.block[n[0]], g.man["fields"][n[0]]


def raises(fn, text):
    try:
        fn()
    except ValueError as e:
        assert text in str(e), e
        return
    raise AssertionError("no error: " + text)


def test_a_field_without_an_entry_stops_the_load():
    raises(lambda: G(export(extra_prop=True)), "surprise")
    raises(lambda: G(export(extra_col=True)), "new_column")
    assert L.GKG(export(extra_prop=True), profile=True).unlisted == {"aux:work_zone": ["surprise"]}


def test_classes_and_categories_are_not_hashed():
    g = G(export())
    a, _ = block(g, "uko:Bar")
    b, _ = block(g, "uko:School")
    assert a.vocab["brand"] == [None, "Brand0"] and b.vocab["brand"] == [None, "Brand1"] and a.cat["brand"].tolist() == [1]


def test_road_inputs():
    b, f = block(G(export()), "uko:Road")
    x = lambda n: b.num[:, b.names.index(n)].astype(float).round(4).tolist()
    assert x("speed_limit_mph") == [3.2581, 0.0] and x("speed_limit_mph?") == [0, 1] and x("is_bridge") == [1, 0]
    assert x("lts_inputs.bikeway=II") == [1, 0] and x("lts_inputs.oneway") == [1, 0] and "access_restrictions.rules=denied|backward|any|whole|always" in b.names
    assert f["name"]["action"] == "text" and f["in_core"]["action"] == "place" and not any("Secret" in str(v) for v in b.vocab.values())
    assert x("osm_ways") == [round(float(np.log(3)), 4), 0] and x("osm_covered")[0] == round(float(np.log(2)), 4)


def test_dates():
    b, f = block(G(export()), "uko:Road")
    x = lambda n: b.num[:, b.names.index(n)].tolist()
    assert x("pci_date") == [0, 0] and x("pci_date?") == [1, 1] and f["pci_date"]["removed_inside_2024_2025"] == 1
    assert abs(x("bikeway_install_date")[0] - .5) < .01
    v, n, odd = L.ages(pd.Series(["2023-12-31", "2024-01-01", "2025-12-31T23:59:59", "2026-01-01", "", None, "1899-12-29", "2200-01-01"]), "d")
    assert n == 2 and odd == 2 and v[0] > 0 and np.isnan(v[1:3]).all() and v[3] < 0 and np.isnan(v[4:]).all()
    raises(lambda: L.ages(pd.Series(["soon"]), "d"), "not dates")


def test_entities_that_leave():
    g = G(export())
    assert g.lookup[6] >= 0 and g.lookup[[7, 8, 13]].tolist() == [-1, -1, -1] and g.lookup[12] >= 0
    e = g.man["edges"]["rel_118_uko_countermeasureOn"]
    assert (e["in_export"], e["read"]) == (3, 1)
    g = G(export(), crash_marks=marks())
    assert g.lookup[6] == -1 and "rel_118_uko_countermeasureOn:fwd" not in g.rel


def test_signals_leave_by_node():
    assert "rel_119_uko_hasControlType:fwd" in G(export()).rel
    g = L.GKG(export(), drop_signals=[3])
    assert "rel_119_uko_hasControlType:fwd" not in g.rel and g.lookup[3] >= 0
    b, _ = block(g, "uko:Intersection")
    assert "signal_type" not in b.cat or b.cat["signal_type"].tolist() == [0]          # no field shows the signal either


def test_edges_both_ways_with_all_numbers():
    g = G(export())
    f, r = g.rel["rel_008_uko_near:fwd"], g.rel["rel_008_uko_near:rev"]
    i = lambda e: int(g.lookup[e])
    assert dict(zip(f["dst"].tolist(), np.diff(f["indptr"]).tolist())) == {i(3): 2, i(5): 1} and len(r["src"]) == 3
    k = f["dst"].tolist().index(i(5))
    assert f["x"][f["indptr"][k]].tolist() == [0] and f["f"][f["indptr"][k]].tolist() == [1]      # missing length: zero with its mark
    assert g.man["edges"]["rel_005_uko_within"]["edge_inputs"] == ["pid=12", "pid=13"]
    d = g.man["edges"]["rel_074_uko_hasDistanceMeasurement"]["edge_inputs"]
    assert d == ["straight_m", "straight_m?"]                              # walk_m holds no value in this made-up file
    assert "table:place_building:fwd" in g.rel and g.rel["table:stop_road:rev"]["x"][0, 0] > 0


def test_timetable_and_values():
    g = G(export())
    b, _ = block(g, "uko:StopTime")
    assert abs(b.num[0, b.names.index("arrival_time")] - 25.51 / 24) < 1e-5 and g.man["stop_times"] == {"rows": 2, "matched_to_an_entity": 1}
    b, _ = block(g, "uko:ComfortObservation")
    assert b.vocab["variable"] == [None, "uko:VAR_LIT"] and np.isfinite(g.xy[g.lookup[10]]).all()


def test_every_field_is_in_the_manifest():
    g = G(export())
    m = g.manifest()
    assert "text" in m["left_out_by_rule"] and "road_segment.name" in m["left_out_by_rule"]["text"]
    for f in (g.dir / "attributes").glob("*.parquet"):
        seen = {k.split(".")[-1] for d in m["fields"].values() for k, r in d.items() if r.get("from") == f.stem}
        assert set(pd.read_parquet(f).columns) <= seen, (f.stem, set(pd.read_parquet(f).columns) - seen)


def test_stress_drops_changes_dated_2024_2025():
    """The stored inputs hold 40 mph and a class IV lane, both hidden by the time rule; the visible ones are 25 mph and II;III."""
    g = G(export())
    b, f = block(g, "uko:Road")
    x = lambda n: b.num[:, b.names.index(n)].tolist()
    assert "lts_inputs.bikeway=IV" not in b.names and np.isclose(x("lts_low")[0], np.log1p(3)) and g.man["traffic_stress"]["stress_changed"] == 1
    assert "speed_mph" in f["lts_inputs"]["parts_not_read"]


def test_both_ends_of_a_segment():
    g = G(export())
    i = lambda e: int(g.lookup[e])
    assert g.rel["table:road_segment.from_node:fwd"]["dst"].tolist() == [i(3)] and g.man["ends"]["road_segment.from_node"] == {"filled": 2, "matched": 1}
    assert g.rel["table:rail_segment.shared_connector:fwd"]["src"].tolist() == [i(16)]


def test_individuals_have_their_own_code():
    b, _ = block(G(export()), "uko:IntersectionControlType")
    assert b.vocab["individual"] == [None, "sig"] and b.cat["individual"].tolist() == [1]


def test_mixed_fields():
    a = L.aps(pd.Series(["PENDING", "APS ENAV 2WIRE WALKFIRST PCS (8)", None, "FUTURE"]))
    assert a["status"][1] == [None, "installed", None, None] and a["buttons"][1][1] == 8 and np.isnan(a["buttons"][1][0])
    d = L.direction(pd.Series(["n", "90", "23-101", "SW", None]))
    assert np.allclose(d["sin"][1][[0, 1, 3]], [0, 1, -2 ** -.5]) and np.isnan(d["cos"][1][[2, 4]]).all()
    p = L.policy_enacted(pd.Series(["MTA Board, 2017-06-06", "enacted 4/5/2016", None]))
    assert p["by"][1] == ["MTA Board", "enacted", None] and p["date"][1] == ["2017-06-06", "2016-04-05", None]
    assert L.not_in_uko(pd.Series([json.dumps({"vehicle_type": "residential permit s"})]))["vehicle_type"][1] == ["residential permit"]
    assert L.policy_sub_category(pd.Series(["Residential Permit Presidio", "Residential Permit S", "Street Cleaning", None]))["name"][1] == ["Residential Permit"] * 2 + ["Street Cleaning", None]
    r = json.dumps([{"access_type": "denied", "when": {"mode": ["hgv"], "vehicle": [{"dimension": "weight", "comparison": "greater_than", "value": 3, "unit": "st"}], "during": "Mo-Fr 07:00-09:00, 16:00-18:00"}}])
    assert L.access_restrictions(pd.Series([r]))["rules"][1] == ["denied|both|hgv|whole|during=Mo-Fr 07:00-09:00  16:00-18:00+vehicle=greater_than weight st 3"]
    u = L.not_in_uko(pd.Series([json.dumps({"rate": "0.0", "purpose": "NONE"}), json.dumps({"purpose": "loading"})]))
    assert u["rate"] == ("num", ["0.0", None]) and u["purpose"] == ("cat", [None, "loading"])


def deciding(city):
    """Full graph: a city limit of 20 mph and a protected lane of 2020; Low: the same streets with OpenStreetMap tags only."""
    d = export()
    r = pd.read_parquet(d / "attributes" / "road_segment.parquet")
    r["subclass"], r["speed_limit_value"], r["speed_limit_unit"], r["speed_limit_source"], r["length_m"] = None, [20.0, None], ["mph", None], ["posted", "class_median"], 100.0
    r["speed_limit_mph"], r["road_classification"], r["level_of_traffic_stress"], r["lts_low"], r["lts_high"] = [20.0, 30.0], "primary", [1, None], [1, None], [1, None]
    r.to_parquet(d / "attributes" / "road_segment.parquet")
    p = d / "attributes" / "segment_city_attr.parquet"
    if city:
        pd.DataFrame({"seg_eid": [1], "bikeway_install_date": ["2020"], "bikeway_classes": ["II;IV"], "speed_limit_mtab_date": ["2022-01-01"], "city_speed_limit_mph": [20.0]}).to_parquet(p)
        n = pd.read_parquet(d / "nodes.parquet")
        n = pd.concat([n, pd.DataFrame({"eid": [18, 19], "uko_class": "uko:BikewayClass", "src": "uko_individual", "urn": [U + "BIKEWAY_CLASS_IV", U + "BIKEWAY_CLASS_II"]})])
        n.to_parquet(d / "nodes.parquet")
        pd.DataFrame({"subj": [1, 1], "obj": [18, 19], "pid": [255, 255], "value_m": [np.nan, np.nan]}).to_parquet(d / "edges" / "rel_120_uko_bikewayClass.parquet")
        pd.DataFrame({"node_eid": [3], "signal_type": ["SIGNAL"], "rlcam": ["YES; FUTURE EXPANSION"], "ped_signal": ["PENDING"]}).to_parquet(d / "attributes" / "node_city_attr.parquet")
    else:
        p.unlink()
        (d / "attributes" / "node_city_attr.parquet").unlink()
    return d


def test_deciding_run_full_graph():
    x = lambda b, n: b.num[:, b.names.index(n)].tolist()
    g = G(deciding(True))
    b, _ = block(g, "uko:Road")
    n, _ = block(g, "uko:Intersection")
    assert np.isclose(x(b, "city_speed_limit_mph")[0], np.log1p(20)) and x(b, "bikeway_classes=IV")[0] == 1 and n.vocab["rlcam"] == [None, "YES"] and n.vocab["ped_signal"] == [None, "NONE"]
    g = G(deciding(True), crash_marks=marks(True, True))
    b, f = block(g, "uko:Road")
    n, _ = block(g, "uko:Intersection")
    assert "city_speed_limit_mph" not in b.names and "speed_limit_mtab_date" not in b.names and "bikeway_classes=IV" not in b.names and x(b, "bikeway_classes=II")[0] == 1
    assert "speed_limit_value" not in b.names and np.isclose(x(b, "speed_limit_mph")[0], np.log1p(30)) and b.vocab["speed_limit_source"] == [None, "class_median"]
    assert "rlcam" not in n.cat and "lts_inputs.bikeway=IV" not in b.names and np.isclose(x(b, "lts_low")[0], np.log1p(3))
    assert g.man["edges"]["rel_120_uko_bikewayClass"]["protected_lanes_left_out"] == 1 and len(g.rel["rel_120_uko_bikewayClass:fwd"]["src"]) == 1


def test_deciding_run_low():
    x = lambda b, n: b.num[:, b.names.index(n)].tolist()
    b, _ = block(G(deciding(False)), "uko:Road")
    assert x(b, "lts_inputs.bikeway=IV")[0] == 1 and np.isclose(x(b, "lts_low")[0], np.log1p(1)) and np.isclose(x(b, "speed_limit_mph")[0], np.log1p(20))
    b, _ = block(G(deciding(False), crash_marks=marks(True, True)), "uko:Road")
    assert "lts_inputs.bikeway=IV" not in b.names and np.isclose(x(b, "speed_limit_mph")[0], np.log1p(30)) and x(b, "lts_low")[0] > np.log1p(1)
    b, _ = block(G(deciding(False), crash_marks=marks()), "uko:Road")
    assert x(b, "lts_inputs.bikeway=IV")[0] == 1 and np.isclose(x(b, "speed_limit_mph")[0], np.log1p(30))          # every 20 mph tag leaves; a lane dated before 2019 stays
    b, _ = block(G(deciding(False), crash_marks=marks(iv=True)), "uko:Road")
    assert "lts_inputs.bikeway=IV" not in b.names                                                                  # a lane that only OpenStreetMap shows leaves


def test_deciding_run_slow_streets_and_cycleways():
    d = deciding(False)
    f = d / "attributes" / "road_segment.parquet"
    r = pd.read_parquet(f)
    one = {"access_type": "denied", "when": {"heading": "backward"}}
    r["access_restrictions"] = [json.dumps([one, {"access_type": "allowed", "when": {"using": ["at_destination"]}}, {"access_type": "denied", "when": None},
                                             {"access_type": "designated", "when": {"mode": ["bicycle"]}}, {"access_type": "designated", "when": {"mode": ["foot"]}}, {"access_type": "allowed", "when": {"mode": ["foot"]}},
                                             {"access_type": "denied", "when": {"vehicle": [{"dimension": "weight", "comparison": "greater_than", "value": 3, "unit": "t"}]}}])] * 2
    r["speed_limit_value"], r["speed_limit_unit"], r["speed_limit_mph"], r["speed_limit_source"] = 15.0, "mph", [15.0, 15.0], "posted"
    r.loc[2] = r.loc[1]
    r.loc[2, ["eid", "speed_limit_value", "speed_limit_unit", "speed_limit_mph", "speed_limit_source"]] = [20, None, None, 30.0, "class_median"]
    n = pd.read_parquet(d / "nodes.parquet")
    pd.concat([n, pd.DataFrame({"eid": [20], "uko_class": ["uko:Road"], "src": ["road"], "urn": ["r3"]})]).to_parquet(d / "nodes.parquet")
    r["eid"] = r.eid.astype(int)
    r.to_parquet(f)
    p = marks(slow=True, way="q2")
    pd.concat([pd.read_parquet(p), pd.DataFrame({"urn": ["r3"], "speed20": False, "lane_out": False, "iv_out": True, "slow": False, "cycleway": False})]).to_parquet(p)
    g = G(d, crash_marks=p)
    b, _ = block(g, "uko:Road")
    x = lambda k: b.num[:, b.names.index(k)].tolist()
    assert x("access_restrictions.rules=denied|backward|any|whole|always") == [1, 1, 1]                             # the one-way rule stays
    keep = {"denied|backward|any|whole|always", "denied|both|any|whole|vehicle=greater_than weight t 3"}
    rules = {k.split("=", 1)[1]: x(k) for k in b.names if k.startswith("access") and "=" in k}
    assert {k for k, v in rules.items() if v[0]} == keep                                                            # one-way rules and weight limits stay
    assert rules["designated|both|bicycle|whole|always"][1] == 1 and rules["designated|both|foot|whole|always"][1] == 1 and rules["allowed|both|foot|whole|always"][1] == 1   # other streets keep their designations
    assert np.allclose(x("speed_limit_mph"), np.log1p([30, 15, 30])) and sum(x("speed_limit_value")) > 0           # the 15 mph tag leaves on the Slow Street only
    assert g.lookup[17] == -1 and g.lookup[16] >= 0 and "table:rail_segment.shared_connector:fwd" not in g.rel     # a marked way leaves with its edges


def test_a_removed_cycleway_leaves_no_trace():
    """The way, its observation and its count at the node leave, and the last entity of the file keeps its own type."""
    d = export()
    n = pd.read_parquet(d / "nodes.parquet")
    pd.concat([n[n.eid != 11], pd.DataFrame({"eid": [20, 21, 22, 25, 26, 27, 23, 24], "uko_class": ["uko:Way", "uko:Way", "uko:WalkNode", "uko:WalkNode", "uko:AccessPoint", "uko:AccessPoint", "uko:ComfortObservation", "uko:IntersectionControlType"],
                                             "src": ["ped", "ped", "pnode", "pnode", "ap", "ap", "comfort", "uko_individual"], "urn": ["y1", "y2", "k1", "k2", "a1", "a2", "o2", "sig"]})]).to_parquet(d / "nodes.parquet")
    pd.DataFrame({"subj": [3], "obj": [24], "pid": [254], "value_m": [np.nan]}).to_parquet(d / "edges" / "rel_119_uko_hasControlType.parquet")
    pd.DataFrame({"eid": [20, 21], "from_node": ["k1", "k1"], "to_node": ["k2", None], "geom_wkb_hex": [pt(), pt()]}).to_parquet(d / "attributes" / "pedestrian_edge.parquet")
    pd.DataFrame({"eid": [22, 25], "urn": ["k1", "k2"], "degree": [2, 1], "geom_wkb_hex": [pt(), pt()]}).to_parquet(d / "attributes" / "pedestrian_node.parquet")
    pd.DataFrame({"eid": [26, 27], "intersection_node": ["n1", "n1"], "pedestrian_node": ["k1", "k2"], "geom_wkb_hex": [pt(), pt()]}).to_parquet(d / "attributes" / "access_point.parquet")
    c = pd.read_parquet(d / "values" / "comfort.parquet")
    pd.concat([c, c.assign(eid=23, feature_eid=20)]).to_parquet(d / "values" / "comfort.parquet")
    deg = lambda g: float(np.expm1(block(g, "uko:WalkNode")[0].num[0, 0]).round(3))
    g = G(d)
    assert deg(g) == 2 and g.lookup[23] >= 0 and g.lookup[25] >= 0
    g = G(d, crash_marks=marks(way="y1"))
    assert g.lookup[[20, 23, 25, 27]].tolist() == [-1] * 4 and g.lookup[26] >= 0 and g.lookup[21] >= 0 and g.lookup[10] >= 0 and deg(g) == 1
    assert g.kind[-1] == "uko_individual" and block(g, "uko:IntersectionControlType")[0].vocab["individual"] == [None, "sig"]
    assert g.man["deciding_run"]["walkway_nodes"] == {"lost a way": 2, "left with no way, removed": 1}


def test_crash_marks():
    import crash_marks as K
    line = lambda y, a=0, b=100: shapely.LineString([(a, y), (b, y)])
    r = pd.DataFrame({"eid": [1, 2, 3, 4], "urn": list("abcd"), "geom": [line(0), line(500), line(1000), line(1500)]})
    c = pd.DataFrame({"seg_eid": [1, 2, 3], "city_speed_limit_mph": [20, 25, None], "speed_limit_mtab_date": ["2022", None, "2024-05-01"], "bikeway_classes": ["II;IV", "IV", "IV"],
                      "bikeway_install_date": ["2020", "2010", None]})
    p = pd.DataFrame({"urn": ["w1", "w2", "w3"], "geom": [line(10), line(510), line(1010, 0, 300)]})
    d, moved, near = K.marks(r, c, {4}, p)
    d = d.set_index("urn")
    assert d.speed20.tolist() == [True, False, False, False, False] and d.lane_out[list("abcd")].tolist() == [True, False, True, False]
    assert d.iv_out[list("abcd")].tolist() == [True, False, True, True] and d.slow[list("abcd")].tolist() == [False, False, False, True]
    assert d.index[d.cycleway].tolist() == ["w1"] and near.tolist() == [True, False, False] and moved["speed limit"].tolist() == [False, False, True, False]


def test_signals_must_be_named_and_are_read_from_the_marks():
    raises(lambda: L.GKG(export()), "signals")
    p = Path(tempfile.mkdtemp()) / "s.parquet"
    pd.DataFrame({"graph": ["full"] * 3 + ["osm"], "node_eid": pd.array([3, 4, 5, 6], dtype="Int64"), "node_mark": ["before 2024", "no year", "2024 on", "no year"]}).to_parquet(p)
    assert L.signals_to_leave(p, export()) == {4, 5}


def test_placeholder_countermeasure_date_counts_as_unknown():
    d = export()
    a = pd.read_parquet(d / "aux_entities.parquet")
    a.loc[a.eid == 6, "props"] = json.dumps({"installDate": "1899-12-29"})
    a.to_parquet(d / "aux_entities.parquet")
    assert G(d).lookup[6] == -1


if __name__ == "__main__":
    for k, fn in list(globals().items()):
        if k.startswith("test_"):
            fn()
            print("PASS", k)
