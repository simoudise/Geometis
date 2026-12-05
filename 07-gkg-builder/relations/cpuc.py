"""Collisions of autonomous vehicles per San Francisco census tract and reporting period, from the CPUC AV program reports.

python -m relations.cpuc STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: stage load edges check

Source: California Public Utilities Commission, AV Passenger Service Deployment and Pilot program quarterly reports
(https://www.cpuc.ca.gov/regulatory-services/licensing/transportation-licensing-and-analysis-branch/autonomous-vehicle-programs/quarterly-reporting),
downloaded 2026-12-04 by job 405 into ~/geometis-data/gkg/public/2026-12-04-cpuc/zips (MANIFEST.tsv beside it). Evangelos,
2026-12-04 16:20: "Load per tract for all available quarters." REO 1.8.10 (release 2026-12-04d) holds the terms.

Rules (set by this loader):
- Files: every "Incidents Location" table in every archive, nested zips included. Columns TCPID, Year, Quarter, Tract,
  CollisionsAll, CollisionsPUDO, PUDOTravelLane. PUDOTravelLane is redacted in almost every public file and is not read.
- Period: the archive's reporting period as the CPUC page lists it (PERIODS), not the file's Year and Quarter columns,
  which in older files give the filing quarter (and "NA" in the December 2024 file).
- Carrier from TCPID (PSG0038152 and PSG0032513 Waymo LLC; PSG0039080 Cruise LLC); program (deployment, pilot) from the
  archive; operation (driverless, drivered) from the folder name.
- Tract: digits of the Tract field padded to 11; San Francisco only (06075...). A tract that matches a 2020 tract of the
  graph is the count's place; any other San Francisco tract (older files use 2010 tracts) puts the count on the City with
  location_precision 'city', and the reported tract kept as a property. Rows whose tract is redacted (all Zoox rows) are
  counted and left out.
- One reo:IncidentCount per carrier, program, operation, period, place and category (reo:CC_AV_COLLISION from
  CollisionsAll, reo:CC_AV_COLLISION_PUDO from CollisionsPUDO), zero counts included (a zero row means the carrier
  reported the tract and had no collision there). Blank or redacted counts are counted and left out.
- Waymo's deployment file for September-November 2024 reports 0 collisions in total but 17 during pickup or drop-off;
  the counts keep the reported values, carry quality_note and exclude_from_rates true (audit chat recommendation,
  applied at Evangelos's request on 2026-12-04 17:09) until the CPUC or Waymo explains them.
- Every count is crash-derived (measured_value.crash_derived true); gkg.edge_for_crash_prediction leaves every
  reo:IncidentCount out by class.
"""
import csv, io, json, os, re, sys, time, zipfile
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_cpucwork"
U, R = "urn:urban-kg:", "urn:route-event-kg:"
DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-04-cpuc/zips")
KIND = "cpuc_collision_count"
SRC = "reo:cpuc_collision_count"
SRC_URN = f"{U}DataSource:cpuc-av-program-quarterly-reports"
EDGE_SRC = "CPUC AV program quarterly reports, Incidents Location tables (public versions), 2022-2026"
EDGE_METH = "carrier-reported collision counts per tract and period (relations/cpuc.py)"
CARRIER = {"PSG0038152": "Waymo LLC", "PSG0032513": "Waymo LLC", "PSG0039080": "Cruise LLC"}
PAT = re.compile(r"incident.{0,3}location", re.I)
TODAY = date.today().isoformat()


def period(label):
    """'2026Q2' -> ('2026-04-01','2026-06-30'); '2024-12' -> month; '2024-09_11' and '2023-12_2024-02' -> month span."""
    import calendar
    m = re.fullmatch(r"(\d{4})Q([1-4])", label)
    if m:
        y, q = int(m.group(1)), int(m.group(2))
        a, b = 3 * q - 2, 3 * q
        return f"{y}-{a:02d}-01", f"{y}-{b:02d}-{calendar.monthrange(y, b)[1]}"
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:_(?:(\d{4})-)?(\d{2}))?", label)
    y1, m1 = int(m.group(1)), int(m.group(2))
    y2 = int(m.group(3) or y1)
    m2 = int(m.group(4) or m1)
    return f"{y1}-{m1:02d}-01", f"{y2}-{m2:02d}-{calendar.monthrange(y2, m2)[1]}"


def num(v):
    v = (v or "").strip()
    try:
        f = float(v)
        return int(f) if f == int(f) else None
    except ValueError:
        return None


def files(zf, label):
    for n in zf.namelist():
        if n.lower().endswith(".zip"):
            yield from files(zipfile.ZipFile(io.BytesIO(zf.read(n))), label + " > " + n)
        elif PAT.search(n) and n.lower().endswith(".csv"):
            yield label + " | " + n, zf.read(n)


def step_stage():
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.rows; create table {W}.rows (archive text, file text, program text, operation text,
          period_start date, period_end date, tcpid text, carrier text, tract text, all_n int, pudo_n int, all_raw text, pudo_raw text)""")
    tally = {"files": 0, "rows": 0, "sf_rows": 0, "redacted_tract": 0}
    with B.conn.cursor().copy(f"copy {W}.rows from stdin") as cp:
        for z in sorted(os.listdir(DIR)):
            if not z.endswith(".zip"):
                continue
            program, label = z[:-4].split("_", 1)
            ps, pe = period(label)
            for name, raw in files(zipfile.ZipFile(os.path.join(DIR, z)), z):
                tally["files"] += 1
                text = raw.decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
                rd = csv.reader(io.StringIO(text))
                h = [c.strip() for c in next(rd, [])]
                if "Tract" not in h:
                    continue
                ix = {c: h.index(c) for c in ("Tract", "CollisionsAll", "CollisionsPUDO") if c in h}
                op = "drivered" if re.search(r"drivered", name, re.I) else "driverless"
                for r in rd:
                    if len(r) <= ix["Tract"] or not any(r):
                        continue
                    tally["rows"] += 1
                    tr = re.sub(r"\D", "", r[ix["Tract"]])
                    if not tr:
                        tally["redacted_tract"] += 1
                        continue
                    tr = tr.zfill(11)
                    if not tr.startswith("06075"):
                        continue
                    tally["sf_rows"] += 1
                    tcp = (r[0] or "").strip()
                    carrier = CARRIER.get(tcp) or ("Waymo LLC" if "waymo" in name.lower() else "Cruise LLC" if "cruise" in name.lower() else tcp)
                    a = r[ix["CollisionsAll"]] if "CollisionsAll" in ix else ""
                    p = r[ix["CollisionsPUDO"]] if "CollisionsPUDO" in ix else ""
                    cp.write_row([z, name, program, op, ps, pe, tcp, carrier, tr, num(a), num(p), a, p])
    log(step="stage", **tally, by_archive=Q(f"select archive, count(*) from {W}.rows group by 1 order by 1"))


def step_load():
    X(f"delete from gkg.edge where subj in (select eid from gkg.measured_value where kind='{KIND}')")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}'")
    X(f"delete from gkg.entity where eid in (select eid from gkg.measured_value where kind='{KIND}')")
    X(f"delete from gkg.measured_value where kind='{KIND}'")
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "CPUC AV program quarterly reports (public versions)",
       "p": json.dumps({"url": "https://www.cpuc.ca.gov/regulatory-services/licensing/transportation-licensing-and-analysis-branch/autonomous-vehicle-programs/quarterly-reporting",
                        "downloaded": TODAY, "archives": sorted(f for f in os.listdir(DIR) if f.endswith('.zip')),
                        "licence": "public records of the California Public Utilities Commission",
                        "sourceQualityNote": "Counts as the carriers report them; carriers redact fields they claim as "
                                             "confidential; older files use 2010 census tracts; file Year/Quarter columns "
                                             "give the filing quarter in older files. Waymo deployment Sep-Nov 2024: "
                                             "0 collisions in total but 17 during pickup or drop-off (source inconsistency; "
                                             "counts flagged exclude_from_rates)."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    for i, cls in (("CC_AV_COLLISION", "reo:CollisionCountCategory"), ("CC_AV_COLLISION_PUDO", "reo:CollisionCountCategory"),
                   ("ORIGIN_CPUC_AV_REPORT", "reo:RecordOrigin"), ("PROC_CARRIER_REPORTED_COUNT", "uko:EstimationProcedure")):
        C.ent(R + i, cls, "reo_individual")
    city = Q("select eid from gkg.entity where geofence_id=%(g)s and uko_class='uko:City' order by eid limit 1", {"g": G})[0][0]
    X(f"""drop table if exists {W}.v; create table {W}.v as
          with tr as (select t.geoid, e.eid from gkg.census_tract t join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn
                      where t.geofence_id='{G}'),
          long as (select r.*, 'CC_AV_COLLISION' cat, all_n n from {W}.rows r
                   union all select r.*, 'CC_AV_COLLISION_PUDO', pudo_n from {W}.rows r)
          select l.*, coalesce(t.eid, {city}) place, case when t.eid is null then 'city' else 'tract' end prec
          from long l left join tr t on t.geoid = l.tract where l.n is not null""")
    X(f"""alter table {W}.v add column urn text; update {W}.v set urn = '{R}IncidentCount:cpuc:'||lower(split_part(carrier,' ',1))||':'||program||':'
          ||operation||':'||period_start||'_'||period_end||':'||tract||':'||cat""")
    dup = Q(f"select count(*) - count(distinct urn) from {W}.v")[0][0]
    if dup:
        X(f"""delete from {W}.v a using {W}.v b where a.urn=b.urn and a.ctid > b.ctid""")
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, '{G}', 'reo:IncidentCount', '{SRC}' from {W}.v")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', urn, 'reo:IncidentCount', '{KIND}', carrier, jsonb_build_object('carrier', carrier, 'tcpid', tcpid,
                 'program', program, 'operation', operation, 'tract_reported', tract, 'archive', archive, 'file', file)
                 || case when carrier='Waymo LLC' and program='deployment' and period_start='2024-09-01' then jsonb_build_object(
                    'quality_note', 'Source inconsistency: this file reports 0 collisions in total but 17 during pickup or drop-off '
                    'in San Francisco; values kept as reported; leave this period out of rate calculations until the CPUC or '
                    'Waymo explains it.', 'exclude_from_rates', true) else '{{}}'::jsonb end, null from {W}.v""")
    X(f"""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end, procedure,
          source_table, source_eid, crash_derived, category, origin, location_precision)
          select e.eid, '{KIND}', v.place, 'reo:'||v.cat, v.n, 'collisions', v.period_start, v.period_end, 'reo:PROC_CARRIER_REPORTED_COUNT',
                 'Incidents Location', d.eid, true, 'reo:'||v.cat, 'reo:ORIGIN_CPUC_AV_REPORT', v.prec
          from {W}.v v join gkg.entity e on e.geofence_id='{G}' and e.urn=v.urn join gkg.entity d on d.geofence_id='{G}' and d.urn='{SRC_URN}'""")
    log(step="load", counts=Q(f"select count(*) from gkg.measured_value where kind='{KIND}'")[0][0], duplicate_urns_dropped=dup,
        blank_or_redacted=Q(f"select count(*) filter (where all_n is null), count(*) filter (where pudo_n is null) from {W}.rows")[0],
        city_level=Q(f"select count(*), coalesce(sum(n),0) from {W}.v where prec='city'")[0])


RELS = ["reo:countCategory", "reo:countPlace", "reo:recordOrigin", "uko:valueSource", "sosa:usedProcedure"]


def step_edges():
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    mv = f"from gkg.measured_value v where v.kind='{KIND}'"
    j = f"join gkg.entity i on i.geofence_id='{G}' and i.urn="
    edges("reo:countCategory", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'{R}'||substr(v.category, 5) where v.kind='{KIND}'")
    edges("reo:countPlace", *sm, f"select v.eid, v.feature_eid, null::real {mv}")
    edges("reo:recordOrigin", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'{R}ORIGIN_CPUC_AV_REPORT' where v.kind='{KIND}'")
    edges("uko:valueSource", *sm, f"select v.eid, v.source_eid, null::real {mv}")
    edges("sosa:usedProcedure", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'{R}PROC_CARRIER_REPORTED_COUNT' where v.kind='{KIND}'")
    removed = {}
    for c in RELS:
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
    o["by_period_carrier"] = Q(f"""select v.period_start, v.period_end, a.props->>'carrier', a.props->>'program', a.props->>'operation',
        count(*) filter (where v.variable='reo:CC_AV_COLLISION') tracts, sum(v.value) filter (where v.variable='reo:CC_AV_COLLISION') coll,
        sum(v.value) filter (where v.variable='reo:CC_AV_COLLISION_PUDO') pudo
        from gkg.measured_value v join gkg.entity e on e.eid=v.eid join gkg.aux_entity a on a.geofence_id=e.geofence_id and a.urn=e.urn
        where v.kind='{KIND}' group by 1,2,3,4,5 order by 1,3,4,5""")
    o["by_precision"] = dict(Q(f"select location_precision, count(*) from gkg.measured_value where kind='{KIND}' group by 1"))
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    o["in_crash_prediction_view"] = Q(f"""select count(*) from gkg.edge_for_crash_prediction x
        where x.subj in (select eid from gkg.measured_value where kind='{KIND}')""")[0][0]
    json.dump(o, open(f"cpuc-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"stage": step_stage, "load": step_load, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
