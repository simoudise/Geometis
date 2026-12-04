"""San Francisco non-collision incident counts (REO 1.8.5), from three DataSF sources.

python -m relations.incidents STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps, in order: schema individuals download snap load edges check cleanup

Source: the ontology audit chat's relay of November 30, 2026 (docs/relay-reo-incident-categories.md and
docs/incident-category-mapping-sf.md on branch ontology-audit, commit 2986ce6), approved by Evangelos the same day.

Rules taken from the relay:
- Window: January 1, 2018 through the last complete month before the run date. Local time throughout (DataSF
  publishes floating local timestamps).
- Counts only: one reo:IncidentCount per category, origin, place, month, hour of day and day of week. The three
  origins stay separate. reo:locationPrecision on every count; uko:valueCrashDerived false on every count.
- One uko:DataSource per dataset, with its DataSF identifier and the PDDL 1.0 licence.
- Rows dropped, and reported per source and year: rows with no date or an impossible date, rows with no location,
  rows whose code is not in the mapping. One more rule follows from "San Francisco only": rows whose point lies
  outside the city boundary (gkg.geofence core, widened by 50 m) are dropped and reported too.
- Individual rows live only in the working schema gkg_incwork on the Mac mini; 'cleanup' drops it after 'check'
  passes. Nothing at record level leaves the Mac mini; the log holds aggregates only.
- Parking citations: only citation_issued_datetime, violation, latitude and longitude are requested ($select), so
  plate numbers, plate states and citation numbers never reach the Mac mini. Classification uses the violation code.
  The description field is not requested, so description-code mismatches cannot be reported.

Places: police reports and calls snap to the nearest intersection node (node_kind 'intersection') of the San
Francisco geofence; citations snap to the nearest road segment. Distances in EPSG:3310.
"""
import json, sys, time, urllib.parse, urllib.request
from datetime import date, datetime

from relations import build as B
from relations.build import X, Q, log, edges

G = "us-ca-san-francisco"
API = "https://data.sf.gov/resource/"
W = "gkg_incwork"
START = date(2018, 1, 1)
_t = date.today()
END = date(_t.year, _t.month, 1)          # exclusive: first day of the current month
NOW = datetime.now()
PAGE = 50000

POLICE = {  # incident_description -> category
    "Driving While Under The Influence Of Alcohol": "NC_DUI",
    "Driving While Under The Influence Of Drugs": "NC_DUI",
    "Driving, Reckless": "NC_RECKLESS_DRIVING",
    "Driving, Speeding": "NC_SPEEDING",
    "Driving, Drag Racing": "NC_SIDESHOW",
    "Driving, Stunt Vehicle/Street Racing": "NC_SIDESHOW",
    "Driving, Reckless, Motorcycle Takeover (Dirt Bike, ATV, OHV)": "NC_SIDESHOW",
    "Evading a Police Officer Recklessly": "NC_EVADING_POLICE",
    "Evading a Police Vehicle or Bicycle": "NC_EVADING_POLICE",
    "Driving, Failure To Heed Red Light And Siren": "NC_EVADING_POLICE",
    "Vehicle, Disabled Placard Violation": "NC_ACCESSIBILITY_BLOCKING",
}
CALLS = {"152": "NC_DUI", "TP": "NC_EVADING_POLICE"}  # call_type_final -> category
CITES = {}
for cat, codes in {
    "NC_DOUBLE_PARKING": ["V22500H"], "NC_BLOCKING_BIKE_LANE": ["V21211"], "NC_BLOCKING_BUS_ZONE": ["V22500I"],
    "NC_RED_ZONE": ["TRC7.2.25"], "NC_LOADING_ZONE_MISUSE": ["TRC7.2.26", "TRC7.2.27", "TRC7.2.83", "TRC7.2.38", "TRC7.2.28"],
    "NC_TRANSIT_LANE_BLOCKING": ["TRC7.2.39"], "NC_INTERSECTION_BLOCKING": ["V22526A", "V22526B", "V22500A"],
    "NC_OBSTRUCTING_TRAFFIC": ["TRC7.2.70", "V22521"], "NC_SIDEWALK_PARKING": ["V22500F"],
    "NC_CROSSWALK_BLOCKING": ["V22500B", "V22500N"],
    "NC_ACCESSIBILITY_BLOCKING": ["V22500L", "V22522", "V22507.8A", "V22507.8B", "V22507.8C"],
    "NC_DRIVEWAY_BLOCKING": ["V22500E"], "NC_FIRE_ACCESS_BLOCKING": ["V22514", "V22500.1", "V22500D"],
    "NC_POSTED_NO_PARKING": ["TRC7.2.40", "TRC7.2.41"]}.items():
    for c in codes:
        CITES[c] = cat
CURB = {"NC_DOUBLE_PARKING", "NC_BLOCKING_BIKE_LANE", "NC_BLOCKING_BUS_ZONE", "NC_RED_ZONE", "NC_LOADING_ZONE_MISUSE",
        "NC_TRANSIT_LANE_BLOCKING", "NC_INTERSECTION_BLOCKING", "NC_OBSTRUCTING_TRAFFIC", "NC_SIDEWALK_PARKING",
        "NC_CROSSWALK_BLOCKING", "NC_ACCESSIBILITY_BLOCKING", "NC_DRIVEWAY_BLOCKING", "NC_FIRE_ACCESS_BLOCKING",
        "NC_POSTED_NO_PARKING"}
DANGER = {"NC_DUI", "NC_RECKLESS_DRIVING", "NC_SPEEDING", "NC_SIDESHOW", "NC_EVADING_POLICE"}

SOURCES = {
    "police": dict(ds="wg3w-h783", key="datasf-wg3w-h783", origin="ORIGIN_INCIDENT_REPORT", precision="nearest intersection",
                   place="node", dt="incident_datetime", code="incident_description", table=POLICE,
                   name="DataSF Police Department Incident Reports: 2018 to Present (wg3w-h783), Open Data Commons PDDL 1.0"),
    "calls": dict(ds="2zdj-bwza", key="datasf-2zdj-bwza", origin="ORIGIN_CALL_FOR_SERVICE", precision="nearest intersection",
                  place="node", dt="received_datetime", code="call_type_final", table=CALLS,
                  name="DataSF Law Enforcement Dispatched Calls for Service: Closed (2zdj-bwza), Open Data Commons PDDL 1.0"),
    "cites": dict(ds="ab4h-6ztd", key="datasf-ab4h-6ztd", origin="ORIGIN_CITATION_OR_ARREST",
                  precision="point at issuance, snapped to the nearest segment", place="segment",
                  dt="citation_issued_datetime", code="violation", table=CITES,
                  name="DataSF SFMTA Parking Citations and Fines (ab4h-6ztd), Open Data Commons PDDL 1.0"),
}
REO = "urn:route-event-kg:"


def soda(ds, params, tries=6):
    url = API + ds + ".json?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=300) as r:
                return json.load(r)
        except Exception as e:  # DataSF drops long queries now and then
            log(step="soda_retry", ds=ds, attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit(f"DataSF request failed after {tries} tries: {ds} {params}")


def q(s):
    return "'" + s.replace("'", "''") + "'"


def inlist(field, vals):
    return f"{field} in (" + ",".join(q(v) for v in vals) + ")"


def ts(d):
    return d.isoformat() + "T00:00:00"


def months():
    y, m = START.year, START.month
    while date(y, m, 1) < END:
        n = date(y + (m == 12), m % 12 + 1, 1)
        yield date(y, m, 1), n
        y, m = n.year, n.month


# --------------------------------------------------------------------------- steps

def step_schema():
    X(f"create schema if not exists {W}")
    X("""alter table gkg.measured_value add column if not exists count_hour smallint,
         add column if not exists count_dow smallint, add column if not exists category text,
         add column if not exists origin text, add column if not exists location_precision text""")
    X(f"""create table if not exists {W}.raw (src text, dt timestamp, code text, lon double precision, lat double precision)""")
    X(f"""create table if not exists {W}.tally (src text, year integer, rule text, n bigint)""")


def step_individuals():
    for c in sorted(CURB):
        B_ent(REO + c, "reo:CurbRightOfWayViolation", "reo_individual")
    for c in sorted(DANGER):
        B_ent(REO + c, "reo:DangerousDrivingCategory", "reo_individual")
    for o in ["ORIGIN_INCIDENT_REPORT", "ORIGIN_CALL_FOR_SERVICE", "ORIGIN_CITATION_OR_ARREST"]:
        B_ent(REO + o, "reo:RecordOrigin", "reo_individual")
    for d in ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]:
        B_ent(REO + "DOW_" + d, "reo:DayOfWeek", "reo_individual")
    B_ent(REO + "PROC_MONTHLY_INCIDENT_COUNT", "uko:EstimationProcedure", "reo_individual")
    for s in SOURCES.values():
        u = f"urn:urban-kg:DataSource:{s['key']}"
        X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, null, null) "
          "on conflict (geofence_id, urn) do update set name=excluded.name", {"g": G, "u": u, "n": s["name"]})
        B_ent(u, "uko:DataSource", "aux:data_source")
    log(step="individuals", categories=len(CURB) + len(DANGER), sources=len(SOURCES))


def B_ent(urn_, cls, src):
    X("insert into gkg.entity (urn, geofence_id, uko_class, src) values (%(u)s,%(g)s,%(c)s,%(s)s) "
      "on conflict (geofence_id, urn) do update set uko_class=excluded.uko_class", {"u": urn_, "g": G, "c": cls, "s": src})


def _insert_raw(src, rows):
    if rows:
        with B.conn.cursor().copy(f"copy {W}.raw (src, dt, code, lon, lat) from stdin") as cp:
            for r in rows:
                cp.write_row(r)


def _tally(src, year, rule, n):
    X(f"insert into {W}.tally values (%(s)s,%(y)s,%(r)s,%(n)s)", {"s": src, "y": year, "r": rule, "n": int(n)})


def _year_counts(ds, dt, where):
    rows = soda(ds, {"$select": f"date_extract_y({dt}) as y, count(*) as n",
                     "$where": f"{dt} >= {q(ts(START))} and {dt} < {q(ts(END))}" + (f" and ({where})" if where else ""),
                     "$group": "y", "$limit": 100})
    return {int(r["y"]): int(r["n"]) for r in rows}


def _outside_window_bad(name, ds, dt):
    """Rows with no date, or a date after the run (impossible), counted once; they have no usable year."""
    nul = soda(ds, {"$select": "count(*) as n", "$where": f"{dt} is null"})[0]["n"]
    fut = soda(ds, {"$select": "count(*) as n", "$where": f"{dt} > {q(NOW.isoformat(timespec='seconds'))}"})[0]["n"]
    _tally(name, None, "no date", nul)
    _tally(name, None, "impossible date (after the download)", fut)


def download_police():
    s = SOURCES["police"]
    X(f"delete from {W}.raw where src='police'"); X(f"delete from {W}.tally where src='police'")
    _outside_window_bad("police", s["ds"], s["dt"])
    tot = _year_counts(s["ds"], s["dt"], None)
    noloc = _year_counts(s["ds"], s["dt"], "latitude is null or longitude is null")
    where = (f"{s['dt']} >= {q(ts(START))} and {s['dt']} < {q(ts(END))} and latitude is not null and longitude is not null "
             f"and {inlist('incident_description', POLICE)}")
    rows, off = [], 0
    while True:
        page = soda(s["ds"], {"$select": "incident_datetime,incident_category,incident_subcategory,incident_description,latitude,longitude",
                              "$where": where, "$order": ":id", "$limit": PAGE, "$offset": off})
        rows += [(  "police", p["incident_datetime"], p["incident_description"], float(p["longitude"]), float(p["latitude"]))
                 for p in page]
        if len(page) < PAGE:
            break
        off += PAGE
    _insert_raw("police", rows)
    mapped = {}
    for r in rows:
        mapped[int(r[1][:4])] = mapped.get(int(r[1][:4]), 0) + 1
    for y in sorted(tot):
        _tally("police", y, "rows in window", tot[y])
        _tally("police", y, "no location", noloc.get(y, 0))
        _tally("police", y, "description not in the mapping", tot[y] - noloc.get(y, 0) - mapped.get(y, 0))
    log(step="download", src="police", rows=len(rows))


def download_calls():
    s = SOURCES["calls"]
    X(f"delete from {W}.raw where src='calls'"); X(f"delete from {W}.tally where src='calls'")
    _outside_window_bad("calls", s["ds"], s["dt"])
    tot = _year_counts(s["ds"], s["dt"], None)
    noloc = _year_counts(s["ds"], s["dt"], "intersection_point is null")
    where = (f"{s['dt']} >= {q(ts(START))} and {s['dt']} < {q(ts(END))} and intersection_point is not null "
             f"and {inlist('call_type_final', CALLS)}")
    rows, agency, off = [], {}, 0
    while True:
        page = soda(s["ds"], {"$select": "received_datetime,call_type_final,agency,intersection_point",
                              "$where": where, "$order": ":id", "$limit": PAGE, "$offset": off})
        for p in page:
            lon, lat = p["intersection_point"]["coordinates"]
            rows.append(("calls", p["received_datetime"], p["call_type_final"], float(lon), float(lat)))
            agency[p.get("agency")] = agency.get(p.get("agency"), 0) + 1
        if len(page) < PAGE:
            break
        off += PAGE
    _insert_raw("calls", rows)
    mapped = {}
    for r in rows:
        mapped[int(r[1][:4])] = mapped.get(int(r[1][:4]), 0) + 1
    for y in sorted(tot):
        _tally("calls", y, "rows in window", tot[y])
        _tally("calls", y, "no location", noloc.get(y, 0))
        _tally("calls", y, "call type not in the mapping", tot[y] - noloc.get(y, 0) - mapped.get(y, 0))
    log(step="download", src="calls", rows=len(rows), by_agency=agency)


def download_cites():
    """Month by month: DataSF drops long aggregate queries on this 24-million-row table."""
    s = SOURCES["cites"]
    X(f"delete from {W}.raw where src='cites'"); X(f"delete from {W}.tally where src='cites'")
    _outside_window_bad("cites", s["ds"], s["dt"])
    dt = s["dt"]
    per_year = {}
    for m0, m1 in months():
        win = f"{dt} >= {q(ts(m0))} and {dt} < {q(ts(m1))}"
        tot = int(soda(s["ds"], {"$select": "count(*) as n", "$where": win})[0]["n"])
        noloc = int(soda(s["ds"], {"$select": "count(*) as n", "$where": win + " and (latitude is null or longitude is null)"})[0]["n"])
        rows, off = [], 0
        while True:
            page = soda(s["ds"], {"$select": "citation_issued_datetime,violation,latitude,longitude",
                                  "$where": win + " and latitude is not null and longitude is not null and " + inlist("violation", CITES),
                                  "$order": ":id", "$limit": PAGE, "$offset": off})
            for p in page:
                lon, lat = float(p["longitude"]), float(p["latitude"])
                if lon == 0 or lat == 0:      # a zero coordinate is no location
                    noloc += 1
                    continue
                rows.append(("cites", p["citation_issued_datetime"], p["violation"], lon, lat))
            if len(page) < PAGE:
                break
            off += PAGE
        _insert_raw("cites", rows)
        t = per_year.setdefault(m0.year, [0, 0, 0])
        t[0] += tot; t[1] += noloc; t[2] += len(rows)
        log(step="download", src="cites", month=m0.isoformat()[:7], total=tot, no_location=noloc, mapped=len(rows))
    for y, (tot, noloc, mapped) in sorted(per_year.items()):
        _tally("cites", y, "rows in window", tot)
        _tally("cites", y, "no location", noloc)
        _tally("cites", y, "violation code not in the mapping", tot - noloc - mapped)


def step_download():
    for which in (sys.argv[2:] or ["police", "calls", "cites"]):
        {"police": download_police, "calls": download_calls, "cites": download_cites}[which]()


def step_snap():
    """Snap each kept row to its place; drop and tally rows outside the city."""
    X(f"drop table if exists {W}.nodes; drop table if exists {W}.segs; drop table if exists {W}.snapped")
    X(f"""create table {W}.nodes as select e.eid, ST_Transform(n.geom, 3310) g from gkg.intersection_node n
          join gkg.entity e on e.geofence_id=n.geofence_id and e.urn=n.urn
          where n.geofence_id=%(g)s and n.node_kind='intersection'""", {"g": G})
    X(f"""create table {W}.segs as select e.eid, ST_Transform(s.geom, 3310) g from gkg.road_segment s
          join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn where s.geofence_id=%(g)s""", {"g": G})
    X(f"create index on {W}.nodes using gist (g); create index on {W}.segs using gist (g)")
    X(f"analyze {W}.nodes; analyze {W}.segs")
    X(f"""alter table {W}.raw add column if not exists id bigserial""")
    X(f"""create table {W}.snapped as
          with city as (select ST_Buffer(ST_Transform(core, 3310), 50) c from gkg.geofence where geofence_id=%(g)s),
          pts as (select r.id, r.src, r.dt, r.code, ST_Transform(ST_SetSRID(ST_MakePoint(r.lon, r.lat), 4326), 3310) p
                  from {W}.raw r),
          inside as (select pts.* from pts, city where ST_Intersects(pts.p, city.c))
          select i.id, i.src, i.dt, i.code, k.eid place, k.d
          from inside i cross join lateral (
              select x.eid, ST_Distance(x.g, i.p) d from (
                  (select n.eid, n.g from {W}.nodes n where i.src in ('police','calls') order by n.g <-> i.p limit 1)
                  union all
                  (select s.eid, s.g from {W}.segs s where i.src = 'cites' order by s.g <-> i.p limit 1)) x) k""",
      {"g": G})
    X(f"""insert into {W}.tally select r.src, extract(year from r.dt)::int, 'outside San Francisco', count(*)
          from {W}.raw r where not exists (select 1 from {W}.snapped s where s.id=r.id) group by 1, 2""")
    r = Q(f"""select src, count(*), round(percentile_cont(0.5) within group (order by d)::numeric,1),
              round(percentile_cont(0.95) within group (order by d)::numeric,1), round(max(d)::numeric,1)
              from {W}.snapped group by 1 order by 1""")
    log(step="snap", by_source=[dict(src=a, rows=b, d50_m=float(c), d95_m=float(d), dmax_m=float(e)) for a, b, c, d, e in r])


def step_load():
    """One reo:IncidentCount entity and one gkg.measured_value row per (origin, category, place, month, hour, weekday)."""
    X(f"drop table if exists {W}.agg")
    cases = []
    for name, s in SOURCES.items():
        for code, cat in s["table"].items():
            cases.append(f"when src={q(name)} and code={q(code)} then {q(cat)}")
    X(f"""create table {W}.agg as select src, case {' '.join(cases)} end category, place,
          date_trunc('month', dt)::date m, extract(hour from dt)::smallint h, extract(isodow from dt)::smallint dow, count(*) n
          from {W}.snapped group by 1,2,3,4,5,6""")
    bad = Q(f"select count(*) from {W}.agg where category is null")[0][0]
    if bad:
        raise SystemExit(f"{bad} aggregate rows have no category")
    X("delete from gkg.measured_value where kind='incident_count'")
    X("delete from gkg.entity where src='reo:incident_count'")
    vals = []
    for name, s in SOURCES.items():
        vals.append(f"({q(name)}, {q(s['origin'])}, {q(s['precision'])}, {q(s['ds'])}, {q('urn:urban-kg:DataSource:' + s['key'])})")
    X(f"""create temporary table _src (src text, origin text, precision text, ds text, srcurn text);
          insert into _src values {','.join(vals)}""")
    X(f"""create temporary table _u as select a.*, s.origin, s.precision, s.ds, s.srcurn, p.urn place_urn,
          'urn:route-event-kg:IncidentCount:'||s.origin||':'||a.category||':'||to_char(a.m,'YYYY-MM')||':h'||a.h||':d'||a.dow||':'||p.urn urn
          from {W}.agg a join _src s on s.src=a.src join gkg.entity p on p.eid=a.place""")
    n = B.conn.execute("""insert into gkg.entity (urn, geofence_id, uko_class, src)
          select urn, %(g)s, 'reo:IncidentCount', 'reo:incident_count' from _u""", {"g": G}).rowcount
    B.conn.execute("""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end,
          procedure, source_table, source_eid, crash_derived, count_hour, count_dow, category, origin, location_precision)
          select e.eid, 'incident_count', u.place, 'reo:'||u.category, u.n, 'incidents', u.m, (u.m + interval '1 month - 1 day')::date,
                 'reo:PROC_MONTHLY_INCIDENT_COUNT', u.ds, d.eid, false, u.h, u.dow, 'reo:'||u.category, 'reo:'||u.origin, u.precision
          from _u u join gkg.entity e on e.geofence_id=%(g)s and e.urn=u.urn
          join gkg.entity d on d.geofence_id=%(g)s and d.urn=u.srcurn""", {"g": G})
    log(step="load", incident_count_entities=n,
        rows=Q("select origin, count(*), sum(value)::bigint from gkg.measured_value where kind='incident_count' group by 1 order by 1"))


def step_edges():
    """reo:countCategory, reo:countPlace, reo:recordOrigin, reo:countDayOfWeek, uko:valueSource and sosa:usedProcedure."""
    sub = "(select eid from gkg.measured_value where kind='incident_count')"
    src, meth = "DataSF wg3w-h783, 2zdj-bwza, ab4h-6ztd (PDDL 1.0)", "monthly incident counts (relations/incidents.py)"
    # Dec 4: the count relations are shared with relations/citydata.py (camera and 311 counts), so remove only this
    # loader's edges (by provenance) instead of resetting the relations.
    from relations import curbs as C
    for c in ["reo:countCategory", "reo:countPlace", "reo:recordOrigin", "reo:countDayOfWeek", "uko:valueSource", "sosa:usedProcedure"]:
        C.reset_source(c, src, meth)
    j = f"join gkg.entity i on i.geofence_id='{G}' and i.urn="
    edges("reo:countCategory", src, meth, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          {j}'urn:route-event-kg:'||substr(v.category, 5) where v.kind='incident_count'""")
    edges("reo:countPlace", src, meth, "select eid, feature_eid, null::real from gkg.measured_value where kind='incident_count'")
    edges("reo:recordOrigin", src, meth, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          {j}'urn:route-event-kg:'||substr(v.origin, 5) where v.kind='incident_count'""")
    dows = "array['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY']"
    edges("reo:countDayOfWeek", src, meth, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          {j}'urn:route-event-kg:DOW_'||({dows})[v.count_dow] where v.kind='incident_count'""")
    edges("uko:valueSource", src, meth, "select eid, source_eid, null::real from gkg.measured_value where kind='incident_count'")
    edges("sosa:usedProcedure", src, meth, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          {j}'urn:route-event-kg:PROC_MONTHLY_INCIDENT_COUNT' where v.kind='incident_count'""")
    for c in ["reo:countCategory", "reo:countPlace", "reo:recordOrigin", "reo:countDayOfWeek", "uko:valueSource", "sosa:usedProcedure"]:
        r = B.rid(c)
        dom, rng = Q("select domain_classes, range_classes from gkg.relation_type where rid=%(r)s", {"r": r})[0]
        for side, cls in (("subj", dom), ("obj", rng)):
            if not cls:
                continue
            bad = B.conn.execute(f"""delete from gkg.edge x where x.rid=%(r)s and x.subj in {sub} and not exists (
                     select 1 from gkg.entity e join gkg.class_closure k on k.uko_class=e.uko_class
                     where e.eid=x.{side} and k.ancestor = any(%(c)s))""", {"r": r, "c": list(cls)}).rowcount
            if bad:
                X("insert into gkg.edge_rejected (rid, reason, n) values (%(r)s, %(w)s, %(n)s)",
                  {"r": r, "w": ("domain" if side == "subj" else "range") + " (incident counts)", "n": bad})
            log(step="edges_check", relation=c, side=side, removed=bad)


def step_check():
    """Counts per category and source, drops per rule, source and year; the sum of counts equals the snapped rows."""
    out = {"window": [START.isoformat(), END.isoformat()]}
    out["counts"] = [dict(origin=o, category=c, entities=n, incidents=int(s)) for o, c, n, s in Q(
        """select origin, category, count(*), sum(value) from gkg.measured_value where kind='incident_count'
           group by 1,2 order by 1,2""")]
    out["drops"] = [dict(src=a, year=b, rule=c, n=int(d)) for a, b, c, d in Q(
        f"select src, year, rule, sum(n) from {W}.tally group by 1,2,3 order by 1,3,2")]
    snapped = dict(Q(f"select src, count(*) from {W}.snapped group by 1"))
    loaded = {}
    for name, s in SOURCES.items():
        loaded[name] = int(Q("select coalesce(sum(value),0) from gkg.measured_value where kind='incident_count' and origin=%(o)s",
                             {"o": "reo:" + s["origin"]})[0][0])
    out["snapped_rows"], out["loaded_incidents"] = snapped, loaded
    out["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid)
                             where x.subj in (select eid from gkg.measured_value where kind='incident_count') group by 1"""))
    n = Q("select count(*) from gkg.measured_value where kind='incident_count'")[0][0]
    ok = all(snapped.get(k, 0) == loaded[k] for k in SOURCES) and all(
        out["edges"].get(c) == n for c in ["reo:countCategory", "reo:countPlace", "reo:recordOrigin", "reo:countDayOfWeek",
                                           "uko:valueSource", "sosa:usedProcedure"])
    out["ok"] = ok
    path = f"incident-counts-{date.today().isoformat()}.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=1, default=str)
    log(step="check", ok=ok, file=path, snapped=snapped, loaded=loaded, edges=out["edges"], count_rows=n)
    if not ok:
        raise SystemExit("check failed; working tables kept")


def step_cleanup():
    if not Q("select 1 from gkg.measured_value where kind='incident_count' limit 1"):
        raise SystemExit("no counts loaded; working tables kept")
    X(f"drop schema {W} cascade")
    log(step="cleanup", dropped=W)


STEPS = {"schema": step_schema, "individuals": step_individuals, "download": step_download, "snap": step_snap,
         "load": step_load, "edges": step_edges, "check": step_check, "cleanup": step_cleanup}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1), window=[START.isoformat(), END.isoformat()])
