"""Crashes of automated vehicles in San Francisco from California DMV autonomous-vehicle collision reports (form OL 316).

python -m relations.dmvreports STEP CSV      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: load edges check

Source: the DMV OL 316 reports from AV Testing and AV Driverless Testing permit holders, as tabulated by UC Berkeley
SafeTREC's California Autonomous Vehicle Crash Dashboard (ArcGIS Experience 1b9086155cda48d697bf40ec67962196, funded by
the California DMV). Evangelos downloaded the table (983 reports, October 2014 to April 2026) and approved loading it on
2026-12-04 12:32. The input CSV holds the 679 San Francisco rows only and was prepared outside the Mac mini:
- the column "Summary of Collision" (the company's written account) is removed (Evangelos, 12:32);
- nothing else is changed. The one year typo in the table (20255, corrected to 2025 at Evangelos's request) sits on a
  Daly City row, which is not in the San Francisco CSV.

Rules:
- One reo:HistoricalIncidentRecord per row (src 'reo:av_crash_report_dmv'; kind 'av_crash_report_dmv'), kept apart from
  the NHTSA records (src 'reo:av_crash_report') so that rerunning either loader leaves the other intact. Records that
  describe the same crash in both sources are NOT linked yet (decision pending with Evangelos).
- Place: when the form marks "Occurred @ Intersection" and names two streets, and the two names meet at exactly one
  city street-centerline (CNN) intersection, the record attaches to the graph intersection node mapped to that CNN node
  (gkg.cnn_node_map) through reo:atIntersectionNode.
- When the form does not mark an intersection but names a street and a cross street that meet at exactly one mapped
  CNN intersection, the record attaches to that node through reo:reportedInPlace (not reo:atIntersectionNode), with
  locationPrecision 'near intersection': the crash happened on the first street near the cross street, on a block the
  form does not identify. Rule chosen by Claude at Evangelos's request ("where ever you suggest", 2026-12-04 14:56).
- Every other record attaches to the City through reo:reportedInPlace, with the street names kept as properties. Names are compared after normalization (case,
  punctuation, suffix words, leading zeros of numbered streets).
- Operators are the existing av-operator organizations where the name matches (Waymo LLC, Cruise LLC incl. "GM Cruise"
  and "Cruise Automation", Zoox, Inc.), otherwise a new organization.
- Every edge is crash-derived (catalogue flags); these records never enter crash-prediction inputs.
- Not stored: the written account.
"""
import csv, json, re, sys, time
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_dmvwork"
U, R = "urn:urban-kg:", "urn:route-event-kg:"
SRC = "reo:av_crash_report_dmv"
KIND = "av_crash_report_dmv"
SRC_URN = f"{U}DataSource:ca-dmv-ol316-safetrec"
TODAY = date.today().isoformat()
EDGE_SRC = "California DMV OL 316 autonomous-vehicle collision reports (SafeTREC AV Crash Dashboard table)"
EDGE_METH = "automated-vehicle crash records for San Francisco (relations/dmvreports.py)"
SUFFIX = {"STREET": "ST", "AVENUE": "AVE", "AV": "AVE", "BOULEVARD": "BLVD", "DRIVE": "DR", "ROAD": "RD", "PLACE": "PL",
          "COURT": "CT", "TERRACE": "TER", "LANE": "LN", "WAY": "WY", "ALLEY": "AL", "HIGHWAY": "HWY", "PLAZA": "PLZ",
          "CIRCLE": "CIR", "EXPRESSWAY": "EXPY", "PARKWAY": "PKWY", "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W"}
SUFFIXES = set(SUFFIX.values()) | {"ST"}
FLAGS = ["Backing", "Broadside", "Head On", "Hit_Object", "Lane_Change", "Left_Turn_", "Right_Turn", "Merging", "Passing",
         "Parking_Maneuver", "Rear_End", "Side_Swipe", "Slowing_Stopping", "Overturned", "Traveling_Wrong_Way",
         "Entering_Traffic", "Parked", "Injury", "Property Damage", "Clear", "Cloudy", "Raining", "Fog_Visability", "Wind",
         "Daylight", "Dusk_Dawn", "Dark_Street Lights", "Dark_No Street Lights", "Dry", "Wet", "Construction",
         "Obstruction", "Potholes", "Reduced roadway", "Loose material", "No Unusual Conditions"]


def norm(name):
    w = re.sub(r"[^A-Z0-9 ]", " ", (name or "").upper()).split()
    w = [SUFFIX.get(x, x) for x in w]
    w = [re.sub(r"^0+(?=\d)", "", x) for x in w]
    return " ".join(w)


def base(n):
    w = n.split()
    return " ".join(w[:-1]) if len(w) > 1 and w[-1] in SUFFIXES else n


def opname(v):
    k = re.sub(r"[^a-z0-9 ]", "", (v or "").lower())
    k = re.sub(r"\b(llc|inc|corp|corporation|co|dba.*)\b", "", k).strip()
    if "cruise" in k:
        return "Cruise LLC"
    if "waymo" in k:
        return "Waymo LLC"
    if "zoox" in k:
        return "Zoox, Inc."
    for key, canon in (("weride", "WeRide"), ("apollo", "Apollo Autonomous Driving USA"), ("beep", "Beep, Inc."),
                       ("uatc", "UATC, LLC (Uber)")):
        if key in k:
            return canon   # names of the organizations the NHTSA loader created
    return (v or "").strip() or None


def street_index():
    """normalized CNN street name -> set of CNN node ids; plus base name (no suffix) -> set of full names."""
    nodes, bases = {}, {}
    for name, f, t in Q("select streetname, f_node, t_node from gkg_cnnwork.cnn_seg where streetname is not null"):
        n = norm(name)
        nodes.setdefault(n, set()).update(x for x in (f, t) if x)
        bases.setdefault(base(n), set()).add(n)
    return nodes, bases


def resolve(name, suffix, nodes, bases):
    n = norm(f"{name or ''} {suffix or ''}")
    if not n:
        return None, "no name"
    if n in nodes:
        return n, "exact"
    cand = bases.get(base(n), set())
    if len(cand) == 1:
        return next(iter(cand)), "base name"
    return None, "ambiguous name" if cand else "unknown name"


def step_load(path):
    rows = list(csv.DictReader(open(path, newline="")))
    X("delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id=%(g)s and src=%(s)s)", {"g": G, "s": SRC})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind=%(k)s", {"g": G, "k": KIND})
    X("delete from gkg.entity where geofence_id=%(g)s and src=%(s)s", {"g": G, "s": SRC})
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "California DMV OL 316 autonomous-vehicle collision reports, via UC Berkeley SafeTREC",
       "p": json.dumps({"url": "https://experience.arcgis.com/experience/1b9086155cda48d697bf40ec67962196/page/Help",
                        "received": TODAY, "rows_in_table": 983, "rows_san_francisco": len(rows),
                        "licence": "not stated on the dashboard page; public reports of a state agency",
                        "sourceQualityNote": "Manufacturer-filed reports; fields are as the manufacturer entered them. "
                                             "The written account of each crash is not stored. One year typo (20255, "
                                             "Daly City row) corrected to 2025 in the source table."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    X("""delete from gkg.entity where geofence_id=%(g)s and urn in (select urn from gkg.aux_entity where geofence_id=%(g)s
          and kind='organization' and props->>'role' like '%%DMV OL 316%%')""", {"g": G})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind='organization' and props->>'role' like '%%DMV OL 316%%'", {"g": G})
    nodes, bases = street_index()
    cnn2node = dict(Q("select cnn, node_eid from gkg.cnn_node_map"))
    X(f"create schema if not exists {W}; drop table if exists {W}.rec")
    X(f"create table {W}.rec (urn text, operator text, node bigint, near bigint)")
    tally, aux = {}, []
    for r in rows:
        u = f"{R}HistoricalIncidentRecord:ca-dmv-ol316:sf-{r['Year']}-{int(float(r['Month'] or 0)):02d}-{int(float(r['Day'] or 0)):02d}-row{r['row']}"
        a, ha = resolve(r["First Street Name"], r["First Street Suffix"], nodes, bases)
        b, hb = resolve(r["Second Street Name"], r["Second Street Suffix"], nodes, bases)
        at_int = (r["Occurred @ Intersection"] or "").strip().upper() == "X"
        node, near, how = None, None, None
        pre = "" if at_int else "not at an intersection: "
        if not (r["Second Street Name"] or "").strip():
            how = pre + ("intersection without a cross street" if at_int else "no cross street") + " (city level)"
        elif not a or not b:
            how = pre + f"street name not resolved: {ha if not a else hb} (city level)"
        else:
            common = nodes[a] & nodes[b]
            mapped = {cnn2node[c] for c in common if c in cnn2node}
            if len(common) == 0:
                how = pre + "streets do not meet (city level)"
            elif len(common) > 1:
                how = pre + "streets meet more than once (city level)"
            elif not mapped:
                how = pre + "CNN intersection not mapped to a graph node (city level)"
            elif at_int:
                node, how = next(iter(mapped)), "intersection node"
            else:
                near, how = next(iter(mapped)), "near intersection node (reportedInPlace)"
        tally[how] = tally.get(how, 0) + 1
        op = opname(r["V1_Manufacturer"])
        props = dict(source="ca_dmv_ol316", table_row=int(r["row"]), permit=r["Permit #"], operator=op,
                     involvesAutomatedVehicle=True, year=r["Year"], month=r["Month"], day=r["Day"],
                     time=r["Time of Collision"], first_street=f"{r['First Street Name']} {r['First Street Suffix']}".strip(),
                     second_street=f"{r['Second Street Name']} {r['Second Street Suffix']}".strip(), zip=r["Zip"],
                     at_intersection=at_int, place_rule=how,
                     locationPrecision="intersection" if node else ("near intersection" if near else "city"),
                     av_mode=r["V1_Mode_Reported_at_Time_of_Collision"], vehicles=r["# of Vehicles involved"],
                     moving=r["_Moving__V1_or_V2_or_Both_"], stopped=r["_Stopped__V1_or_V2_"], involved=r["Involved"],
                     v1=dict(make=r["V1_Vehicle Make"], model=r["V1_Vehicle Model"], year=r["V1_Vehicle Year"],
                             damage=r["V1 Damage _minor_ moderate_ severe_"]),
                     v2=dict(make=r["V2_OPV Make"], model=r["V2_OPV Model"], year=r["V2_OPV Year"],
                             damage=r["V2 Damage _minor_ moderate_ severe_"]),
                     other=dict(condition=r["OtherCondition"], road=r["OtherRoadCondition"]),
                     flags={k: r[k] for k in FLAGS if (r.get(k) or "").strip()})
        aux.append((u, props))
        X(f"insert into {W}.rec values (%(u)s, %(o)s, %(n)s, %(m)s)", {"u": u, "o": op, "n": node, "m": near})
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, _ in aux:
            cp.write_row((u, G, "reo:HistoricalIncidentRecord", SRC))
    with B.conn.cursor().copy("copy gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom) from stdin") as cp:
        for u, pr in aux:
            cp.write_row((G, u, "reo:HistoricalIncidentRecord", KIND, pr["operator"], json.dumps(pr), None))
    for (op,) in Q(f"select distinct operator from {W}.rec where operator is not null"):
        hit = Q("select urn from gkg.aux_entity where geofence_id=%(g)s and kind='organization' and lower(name)=lower(%(n)s) limit 1", {"g": G, "n": op})
        u = hit[0][0] if hit else f"{U}Organization:av-operator:{re.sub(r'[^a-z0-9]+', '-', op.lower()).strip('-')}"
        if not hit:
            X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:Organization', 'organization', %(n)s, %(p)s, null) on conflict do nothing",
              {"g": G, "u": u, "n": op, "p": json.dumps({"role": "automated-vehicle operator (DMV OL 316 manufacturer)"})})
            C.ent(u, "uko:Organization", "aux:organization")
        X(f"update {W}.rec set operator = %(u)s where operator = %(n)s", {"u": u, "n": op})
    log(step="load", records=len(aux), place_rule=tally,
        by_operator=Q(f"select operator, count(*) from {W}.rec group by 1 order by 2 desc"))


def step_edges(path=None):
    rels = ["reo:atIntersectionNode", "reo:reportedInPlace", "reo:recordOrigin", "reo:avOperator", "uko:valueSource"]
    for c in rels:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    e = f"join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn"
    edges("reo:atIntersectionNode", *sm, f"select s.eid, x.node, null::real from {W}.rec x {e} where x.node is not null")
    city = Q("select urn from gkg.entity where geofence_id=%(g)s and uko_class='uko:City' order by eid limit 1", {"g": G})[0][0]
    edges("reo:reportedInPlace", *sm, f"""select s.eid, c.eid, null::real from {W}.rec x {e} join gkg.entity c on c.geofence_id='{G}'
          and c.urn='{city}' where x.node is null and x.near is null
          union all select s.eid, x.near, null::real from {W}.rec x {e} where x.near is not null""")
    edges("reo:recordOrigin", *sm, f"""select s.eid, o.eid, null::real from {W}.rec x {e} join gkg.entity o on o.geofence_id='{G}'
          and o.urn='{R}ORIGIN_DMV_OL316'""")
    edges("reo:avOperator", *sm, f"""select s.eid, o.eid, null::real from {W}.rec x {e} join gkg.entity o on o.geofence_id='{G}'
          and o.urn=x.operator""")
    # O13 (release 2026-12-04e): reported incidents may name their data source.
    edges("uko:valueSource", *sm, f"""select s.eid, d.eid, null::real from {W}.rec x {e} join gkg.entity d on d.geofence_id='{G}'
          and d.urn='{SRC_URN}'""")
    removed = {}
    for c in rels:
        r = B.rid(c)
        dom, rng = Q("select domain_classes, range_classes from gkg.relation_type where rid=%(r)s", {"r": r})[0]
        for side, cls in (("subj", dom), ("obj", rng)):
            if not cls:
                continue
            bad = B.conn.execute(f"""delete from gkg.edge x where x.rid=%(r)s and x.pid in (select pid from gkg.provenance where source=%(s)s)
                     and not exists (select 1 from gkg.entity e join gkg.class_closure k on k.uko_class=e.uko_class
                     where e.eid=x.{side} and k.ancestor = any(%(c)s))""", {"r": r, "s": EDGE_SRC, "c": list(cls)}).rowcount
            if bad:
                removed[f"{c} {side}"] = bad
    log(step="edges", removed=removed)


def step_check(path=None):
    o = {}
    o["records"] = Q(f"select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}'")[0][0]
    o["by_operator"] = dict(Q(f"select name, count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1 order by 2 desc"))
    o["by_year"] = dict(Q(f"select props->>'year', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1 order by 1"))
    o["by_place_rule"] = dict(Q(f"select props->>'place_rule', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1 order by 2 desc"))
    o["by_mode"] = dict(Q(f"select props->>'av_mode', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1 order by 2 desc"))
    o["with_injury"] = Q(f"select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' and props->'flags' ? 'Injury'")[0][0]
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    o["distinct_nodes"] = Q(f"select count(distinct node) from {W}.rec where node is not null")[0][0]
    json.dump(o, open(f"dmvreports-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"load": step_load, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else None)
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
