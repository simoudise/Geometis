"""Crashes of automated vehicles in San Francisco from NHTSA Standing General Order reports (REO 1.8.7).

python -m relations.avreports STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: download load edges check

Source: NHTSA Standing General Order 2021-01 incident report CSV files for automated driving systems (ADS), public on
static.nhtsa.gov (current file and the 2021-2025 archive). NHTSA warns that reports may be incomplete or unverified.
Approved as step 5 of the load order (Evangelos, 2026-12-04 10:41) under the design note approved at 10:51.

Rules:
- Keep reports whose City is San Francisco (state CA) or whose coordinates fall inside the city boundary (+50 m). NHTSA
  redacts coordinates and addresses in the files of 2026-12-04 ('[MAY CONTAIN PERSONALLY IDENTIFIABLE INFORMATION]'), so in
  practice every record attaches to the City.
- Keep the latest Report Version of each Report ID; one crash record per NHTSA Same Incident ID (reports from the
  manufacturer and the operator of the same crash merge), falling back to the Report ID.
- Location: when the report gives coordinates, the record attaches to the nearest intersection node within NODE_M, else to
  the nearest segment within SEG_M (reo:atIntersectionNode, reo:onRoadSegment); otherwise to the City (reo:reportedInPlace).
- Every edge is crash-derived (catalogue flags) and these records never enter crash-prediction inputs. Entities carry
  src 'reo:av_crash_report' so that queries about human-driven crashes (src of the TIMS records) can exclude them.
- Not stored: VIN, serial number, narrative text.
The California DMV OL 316 reports are not loaded here: the DMV collision-report page returned HTTP 404 to the Mac mini on
2026-12-04.
DEVIATION from the approved design note (step 5a): the note says NHTSA reports load as monthly counts on the City entity
by crash partner. This loader stores one record per crash instead (job 296). Raised with Evangelos on 2026-12-04; keep
or convert per his decision.
"""
import csv, io, json, re, sys, time, urllib.request
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_avwork"
U, R = "urn:urban-kg:", "urn:route-event-kg:"
FILES = {"current": "https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/SGO-2021-01_Incident_Reports_ADS.csv",
         "archive": "https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/Archive-2021-2025/SGO-2021-01_Incident_Reports_ADS.csv"}
NODE_M, SEG_M = 25.0, 30.0
SRC_URN = f"{U}DataSource:nhtsa-sgo-ads"
TODAY = date.today().isoformat()
EDGE_SRC = "NHTSA Standing General Order 2021-01 ADS incident reports (public CSV)"
EDGE_METH = "automated-vehicle crash records for San Francisco (relations/avreports.py)"
KEEP = ["Report ID", "Report Version", "Reporting Entity", "Report Type", "Report Month", "Report Year", "Operating Entity",
        "Make", "Model", "Model Year", "Driver / Operator Type", "Automation System Engaged?", "Engagement Status",
        "Incident Date", "Incident Time (24:00)", "Same Incident ID", "Latitude", "Longitude", "Address", "City", "State",
        "Roadway Type", "Roadway-Work Zone", "Crash With", "Highest Injury Severity Alleged", "CP Pre-Crash Movement",
        "SV Pre-Crash Movement", "SV Precrash Speed (MPH)", "Posted Speed Limit (MPH)", "Lighting", "Weather - Clear",
        "Weather - Rain", "Weather - Fog/Smoke/Haze", "Was Any Vehicle Towed?", "Any Air Bags Deployed?"]


def fetch(url):
    """NHTSA's static server refuses Python's default client (HTTP 403 on 2026-12-04) but serves curl."""
    import subprocess
    for i in range(5):
        r = subprocess.run(["curl", "-sSL", "--max-time", "300", "-f", url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout.decode("utf-8", errors="replace")
        log(step="fetch_retry", url=url, attempt=i + 1, error=r.stderr.decode()[:200])
        time.sleep(10 * (i + 1))
    raise SystemExit(f"download failed: {url}")


def step_download():
    X(f"create schema if not exists {W}")
    X(f"drop table if exists {W}.rep")
    X(f"create table {W}.rep (file text, {', '.join(f'c{i} text' for i in range(len(KEEP)))})")
    n = {}
    with B.conn.cursor().copy(f"copy {W}.rep from stdin") as cp:
        for k, url in FILES.items():
            rows = list(csv.DictReader(io.StringIO(fetch(url))))
            n[k] = len(rows)
            for r in rows:
                cp.write_row([k] + [r.get(c) for c in KEEP])
    log(step="download", rows=n, missing_columns=[c for c in KEEP if c not in rows[0]])


def opname(v):
    """One name per company: 'Cruise', 'Cruise ', 'Cruise LLC' -> 'Cruise LLC'; 'Zoox', 'Zoox, Inc.' -> 'Zoox, Inc.'."""
    k = re.sub(r"[^a-z0-9 ]", "", (v or "").lower())
    k = re.sub(r"\b(llc|inc|corp|corporation|co)\b", "", k).strip()
    canon = {"waymo": "Waymo LLC", "cruise": "Cruise LLC", "zoox": "Zoox, Inc."}
    return canon.get(k, (v or "").strip() or None)


def col(name):
    return f"c{KEEP.index(name)}"


def step_load():
    X("delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id=%(g)s and src='reo:av_crash_report')", {"g": G})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind='av_crash_report'", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and src='reo:av_crash_report'", {"g": G})
    X("delete from gkg.edge where obj in (select eid from gkg.entity where geofence_id=%(g)s and urn like 'urn:urban-kg:Organization:av-operator:%%')", {"g": G})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and urn like 'urn:urban-kg:Organization:av-operator:%%'", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and urn like 'urn:urban-kg:Organization:av-operator:%%'", {"g": G})
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "NHTSA Standing General Order 2021-01 incident reports, ADS (public CSV)",
       "p": json.dumps({"files": FILES, "downloaded": TODAY, "licence": "U.S. government public data",
                        "sourceQualityNote": "NHTSA: incident report data may be incomplete or unverified; the same crash may "
                                             "have several reports; dates are month and year in older files."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    lat, lon = col("Latitude"), col("Longitude")
    X(f"""drop table if exists {W}.sf; create table {W}.sf as
          with city as (select ST_Buffer(ST_Transform(core, 3310), 50) c from gkg.geofence where geofence_id='{G}'),
          latest as (select distinct on ({col('Report ID')}) * from {W}.rep
                     order by {col('Report ID')}, nullif({col('Report Version')},'')::int desc nulls last, file)
          select l.*, case when nullif({lat},'') ~ '^-?[0-9.]+$' and nullif({lon},'') ~ '^-?[0-9.]+$'
                 then ST_Transform(ST_SetSRID(ST_MakePoint({lon}::float8, {lat}::float8), 4326), 3310) end p
          from latest l""")
    # City and state are trimmed (the archive file pads the state, 'CA '); 'Sann Francisco' occurs once; South San
    # Francisco is a different city and stays out.
    X(f"""delete from {W}.sf s where not (upper(trim(coalesce({col('City')},''))) ~ '^SANN? FRANCISCO' and upper(trim(coalesce({col('State')},''))) in ('CA','CALIFORNIA'))
          and not exists (select 1 from gkg.geofence g where g.geofence_id='{G}' and s.p is not null
                          and ST_Intersects(ST_Buffer(ST_Transform(g.core, 3310), 50), s.p))""")
    X(f"""alter table {W}.sf add column inc text; update {W}.sf set inc = coalesce(nullif({col('Same Incident ID')},''), 'R'||{col('Report ID')})""")
    recs = {}
    for row in Q(f"select inc, {', '.join(col(c) for c in KEEP)}, ST_X(ST_Transform(p,4326)), ST_Y(ST_Transform(p,4326)) from {W}.sf order by inc"):
        inc, vals, x, y = row[0], dict(zip(KEEP, row[1:1 + len(KEEP)])), row[-2], row[-1]
        r = recs.setdefault(inc, dict(reports=[], entities=set(), operators=set(), p=None, v=vals))
        r["reports"].append(vals["Report ID"])
        r["entities"].add(opname(vals["Reporting Entity"]))
        if vals["Operating Entity"] and opname(vals["Operating Entity"]):
            r["operators"].add(opname(vals["Operating Entity"]))
        if x is not None and r["p"] is None:
            r["p"] = (x, y)
    X(f"drop table if exists {W}.rec; create table {W}.rec (urn text, inc text, lon float8, lat float8, operator text)")
    aux = []
    for inc, r in recs.items():
        v = r["v"]
        u = f"{R}HistoricalIncidentRecord:nhtsa-sgo:{inc}"
        op = sorted(r["operators"] or r["entities"])[0] if (r["operators"] or r["entities"]) else None
        props = dict(source="nhtsa_sgo", same_incident_id=inc, report_ids=r["reports"], reporting_entities=sorted(r["entities"]),
                     operator=op, involvesAutomatedVehicle=True, incident_date=v["Incident Date"], incident_time=v["Incident Time (24:00)"],
                     report_month=v["Report Month"], report_year=v["Report Year"], roadway_type=v["Roadway Type"],
                     crash_with=v["Crash With"], highest_injury=v["Highest Injury Severity Alleged"],
                     sv_precrash_movement=v["SV Pre-Crash Movement"], cp_precrash_movement=v["CP Pre-Crash Movement"],
                     sv_precrash_speed_mph=v["SV Precrash Speed (MPH)"], posted_speed_limit_mph=v.get("Posted Speed Limit (MPH)"),
                     engagement=v["Engagement Status"] or v["Automation System Engaged?"], work_zone=v["Roadway-Work Zone"],
                     locationPrecision="reported coordinates" if r["p"] else "city", address=v["Address"])
        aux.append((u, props))
        X(f"insert into {W}.rec values (%(u)s, %(i)s, %(x)s, %(y)s, %(o)s)",
          {"u": u, "i": inc, "x": r["p"][0] if r["p"] else None, "y": r["p"][1] if r["p"] else None, "o": op})
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, _ in aux:
            cp.write_row((u, G, "reo:HistoricalIncidentRecord", "reo:av_crash_report"))
    with B.conn.cursor().copy("copy gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom) from stdin") as cp:
        for u, pr in aux:
            cp.write_row((G, u, "reo:HistoricalIncidentRecord", "av_crash_report", pr["operator"], json.dumps(pr, default=str), None))
    # operators as organizations (reuse an existing organization entity with the same name, else create one)
    for (op,) in Q(f"select distinct operator from {W}.rec where operator is not null"):
        hit = Q("select urn from gkg.aux_entity where geofence_id=%(g)s and kind='organization' and lower(name)=lower(%(n)s) limit 1", {"g": G, "n": op})
        u = hit[0][0] if hit else f"{U}Organization:av-operator:{op.lower().replace(' ', '-').replace(',', '').replace('.', '')}"
        if not hit:
            X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:Organization', 'organization', %(n)s, %(p)s, null) on conflict do nothing",
              {"g": G, "u": u, "n": op, "p": json.dumps({"role": "automated-vehicle operator (NHTSA SGO reporting entity)"})})
            C.ent(u, "uko:Organization", "aux:organization")
        X(f"update {W}.rec set operator = %(u)s where operator = %(n)s", {"u": u, "n": op})
    # places
    X(f"""drop table if exists {W}.place; create table {W}.place as
          select r.urn, n.eid node, s.eid seg from (select urn, ST_Transform(ST_SetSRID(ST_MakePoint(lon, lat), 4326), 3310) p
                from {W}.rec where lon is not null) r
          left join lateral (select e.eid from gkg.intersection_node i join gkg.entity e on e.geofence_id=i.geofence_id and e.urn=i.urn
                where i.geofence_id='{G}' and i.node_kind='intersection' and ST_DWithin(ST_Transform(i.geom,3310), r.p, {NODE_M})
                order by ST_Transform(i.geom,3310) <-> r.p limit 1) n on true
          left join lateral (select e.eid from gkg.road_segment g join gkg.entity e on e.geofence_id=g.geofence_id and e.urn=g.urn
                where g.geofence_id='{G}' and ST_DWithin(ST_Transform(g.geom,3310), r.p, {SEG_M})
                order by ST_Transform(g.geom,3310) <-> r.p limit 1) s on true""")
    log(step="load", records=len(aux), reports=sum(len(r["reports"]) for r in recs.values()),
        with_coordinates=Q(f"select count(*) from {W}.rec where lon is not null")[0][0],
        at_node=Q(f"select count(node) from {W}.place")[0][0], on_segment_only=Q(f"select count(*) from {W}.place where node is null and seg is not null")[0][0],
        by_operator=Q(f"select operator, count(*) from {W}.rec group by 1"))


def step_edges():
    rels = ["reo:atIntersectionNode", "reo:onRoadSegment", "reo:reportedInPlace", "reo:recordOrigin", "reo:avOperator", "uko:valueSource"]
    for c in rels:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    e = f"join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn"
    edges("reo:atIntersectionNode", *sm, f"select s.eid, x.node, null::real from {W}.place x {e} where x.node is not null")
    edges("reo:onRoadSegment", *sm, f"select s.eid, x.seg, null::real from {W}.place x {e} where x.node is null and x.seg is not null")
    city = Q("select urn from gkg.entity where geofence_id=%(g)s and uko_class='uko:City' order by eid limit 1", {"g": G})[0][0]
    edges("reo:reportedInPlace", *sm, f"""select s.eid, c.eid, null::real from {W}.rec x {e} join gkg.entity c on c.geofence_id='{G}'
          and c.urn='{city}' where not exists (select 1 from {W}.place p where p.urn=x.urn and (p.node is not null or p.seg is not null))""")
    edges("reo:recordOrigin", *sm, f"""select s.eid, o.eid, null::real from {W}.rec x {e} join gkg.entity o on o.geofence_id='{G}'
          and o.urn='{R}ORIGIN_NHTSA_SGO'""")
    edges("reo:avOperator", *sm, f"""select s.eid, o.eid, null::real from {W}.rec x {e} join gkg.entity o on o.geofence_id='{G}'
          and o.urn=x.operator""")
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


def step_check():
    o = {}
    o["records"] = Q(f"select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='av_crash_report'")[0][0]
    o["by_operator"] = dict(Q(f"select name, count(*) from gkg.aux_entity where geofence_id='{G}' and kind='av_crash_report' group by 1"))
    o["by_crash_with"] = dict(Q(f"select props->>'crash_with', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='av_crash_report' group by 1 order by 2 desc"))
    o["by_injury"] = dict(Q(f"select props->>'highest_injury', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='av_crash_report' group by 1 order by 2 desc"))
    o["by_year"] = dict(Q(f"""select coalesce(nullif(right(props->>'incident_date',4),''), props->>'report_year'), count(*)
        from gkg.aux_entity where geofence_id='{G}' and kind='av_crash_report' group by 1 order by 1"""))
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    json.dump(o, open(f"avreports-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"download": step_download, "load": step_load, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
