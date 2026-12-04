"""Observed Muni running times between consecutive stops (design note 2026-12-04, item 6a; UKO 15.11.0).

python -m relations.transit_rt STEP [DIR]     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: stage map compute load edges check cleanup
DIR: the unzipped 511 historic Regional GTFS with stop observations (default: the October 2026 download).

Source: 511 SF Bay historic Regional GTFS with stop observations ("2026-10-so"), Metropolitan Transportation Commission.
Attribution required: "data provided by 511.org". The token is Evangelos's (~/.geometis-env); this loader never sees it.

Rules (set by this loader; recorded in the check output and in HANDOFF):
- Agency SF (SFMTA Muni) rows only. vehicle_id is not read.
- Running time of a row = its observed arrival at to_stop minus the observed departure (or arrival, where no departure is
  given) of the same trip and service date at from_stop, taken from the trip's previous observation; rows whose previous
  observation is not at from_stop are skipped. Kept: 1 to 1,800 seconds.
- Hour band by the departure time at from_stop (hours past 24 wrap): 0-6, 6-9, 9-15, 15-19, 19-24 (BANDS).
- Service-day type by service date: Monday-Friday 'weekday', Saturday-Sunday 'weekend'. October 2026 holidays are not
  treated apart.
- One value per stop segment, route, band and day type, for the median and the 90th percentile, when at least MIN_N runs
  are observed.
- A 511 stop maps to the nearest SFMTA stop of the graph (feed mdb-50) within STOP_M meters; name agreement is reported,
  not required. A 511 route 'SF:x' maps to the graph's SFMTA route whose route_id or short name is x.
- Segments with an unmapped stop are counted and left out.
"""
import csv, json, os, re, sys, time
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_rtwork"
U = "urn:urban-kg:"
DEFAULT_DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-04-511/2026-10-so")
PERIOD = ("2026-10-01", "2026-10-31")
BANDS = [(0, 6), (6, 9), (9, 15), (15, 19), (19, 24)]
MIN_N = 5
MAX_RT = 1800
STOP_M = 30.0
SRC_URN = f"{U}DataSource:511-historic-rg-2026-10-so"
EDGE_SRC = "511 SF Bay historic Regional GTFS with stop observations, October 2026 (data provided by 511.org)"
EDGE_METH = "observed Muni running times between consecutive stops (relations/transit_rt.py)"
KIND = "transit_running_time"
SRC = "uko:transit_running_time"
TODAY = date.today().isoformat()


def step_stage(d):
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.obs; create unlogged table {W}.obs (trip_id text, service_date text, seq int,
          arr text, dep text, route_id text, direction_id text, from_stop text, to_stop text)""")
    n = k = 0
    with open(os.path.join(d, "stop_observations.txt"), newline="") as f, \
            B.conn.cursor().copy(f"copy {W}.obs from stdin") as cp:
        r = csv.reader(f)
        h = next(r)
        ix = {c: h.index(c) for c in ["trip_id", "service_date", "stop_sequence", "observed_arrival_time", "observed_departure_time",
                                      "route_id", "agency_id", "direction_id", "from_stop_id", "to_stop_id"]}
        for row in r:
            n += 1
            if row[ix["agency_id"]] != "SF":
                continue
            k += 1
            cp.write_row([row[ix["trip_id"]], row[ix["service_date"]], int(row[ix["stop_sequence"]] or 0),
                          row[ix["observed_arrival_time"]] or None, row[ix["observed_departure_time"]] or None,
                          row[ix["route_id"]], row[ix["direction_id"]], row[ix["from_stop_id"]] or None, row[ix["to_stop_id"]] or None])
    X(f"drop table if exists {W}.stops; create table {W}.stops (stop_id text, name text, lat float8, lon float8)")
    with open(os.path.join(d, "stops.txt"), newline="") as f, B.conn.cursor().copy(f"copy {W}.stops from stdin") as cp:
        for row in csv.DictReader(f):
            if row.get("stop_lat") and row.get("stop_lon"):
                cp.write_row([row["stop_id"], row["stop_name"], float(row["stop_lat"]), float(row["stop_lon"])])
    X(f"drop table if exists {W}.routes; create table {W}.routes (route_id text, short_name text, long_name text)")
    with open(os.path.join(d, "routes.txt"), newline="") as f, B.conn.cursor().copy(f"copy {W}.routes from stdin") as cp:
        for row in csv.DictReader(f):
            if row["agency_id"] == "SF":
                cp.write_row([row["route_id"], row["route_short_name"], row["route_long_name"]])
    log(step="stage", rows_read=n, sf_rows=k, stops=Q(f"select count(*) from {W}.stops")[0][0],
        sf_routes=Q(f"select count(*) from {W}.routes")[0][0])


def norm(s):
    s = re.sub(r"[^A-Z0-9 ]", " ", (s or "").upper().replace("&", " AND "))
    return " ".join(s.split())


def step_map(d=None):
    X(f"""drop table if exists {W}.smap; create table {W}.smap as
          with used as (select from_stop s from {W}.obs where from_stop is not null union select to_stop from {W}.obs where to_stop is not null)
          select x.stop_id, x.name, k.eid, k.gname, k.gstop_id, k.dist from {W}.stops x join used u on u.s=x.stop_id
          left join lateral (select e.eid, t.name gname, t.stop_id gstop_id,
                 ST_Distance(ST_Transform(t.geom,3310), ST_Transform(ST_SetSRID(ST_MakePoint(x.lon,x.lat),4326),3310)) dist
                 from gkg.transit_stop t join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn
                 where t.geofence_id='{G}' and t.feed_id='mdb-50'
                   and ST_DWithin(ST_Transform(t.geom,3310), ST_Transform(ST_SetSRID(ST_MakePoint(x.lon,x.lat),4326),3310), {STOP_M})
                 order by ST_Transform(t.geom,3310) <-> ST_Transform(ST_SetSRID(ST_MakePoint(x.lon,x.lat),4326),3310) limit 1) k on true""")
    X(f"alter table {W}.smap add column name_match boolean, add column code_rule boolean")
    rows = Q(f"select stop_id, name, gname, gstop_id from {W}.smap where eid is not null")
    X("create temporary table _sm (stop_id text, nm boolean, cr boolean)")
    with B.conn.cursor().copy("copy _sm from stdin") as cp:
        for s, a, b, gs in rows:
            cp.write_row([s, norm(a) == norm(b), s == "1" + (gs or "")])
    X(f"update {W}.smap m set name_match=t.nm, code_rule=t.cr from _sm t where t.stop_id=m.stop_id")
    X(f"""drop table if exists {W}.rmap; create table {W}.rmap as
          select r.route_id, r.short_name, (select e.eid from gkg.transit_route t join gkg.entity e on e.geofence_id=t.geofence_id
                 and e.urn=t.urn where t.geofence_id='{G}' and t.feed_id='mdb-50'
                 and (t.route_id = substr(r.route_id, 4) or t.short_name = r.short_name) order by (t.route_id = substr(r.route_id, 4)) desc limit 1) eid
          from {W}.routes r""")
    log(step="map", stops_used=Q(f"select count(*) from {W}.smap")[0][0], stops_mapped=Q(f"select count(eid) from {W}.smap")[0][0],
        name_match=Q(f"select count(*) filter (where name_match) from {W}.smap")[0][0],
        code_rule_holds=Q(f"select count(*) filter (where code_rule) from {W}.smap")[0][0],
        median_dist_m=Q(f"select round(percentile_cont(0.5) within group (order by dist)::numeric,1) from {W}.smap where eid is not null")[0][0],
        routes=Q(f"select count(*) from {W}.rmap")[0][0], routes_mapped=Q(f"select count(eid) from {W}.rmap")[0][0],
        routes_unmapped=[r[0] for r in Q(f"select short_name from {W}.rmap where eid is null order by 1")])


def secs(c):
    return f"(split_part({c},':',1)::int*3600 + split_part({c},':',2)::int*60 + split_part({c},':',3)::int)"


def step_compute(d=None):
    band = " ".join(f"when h >= {a} and h < {b} then {a}" for a, b in BANDS)
    X(f"""drop table if exists {W}.rt; create unlogged table {W}.rt as
          with o as (select trip_id, service_date, seq, from_stop, to_stop, route_id, {secs('arr')} a,
                       {secs('coalesce(dep, arr)')} dp,
                       lag(to_stop) over w prev_to, lag({secs('coalesce(dep, arr)')}) over w prev_dep
                     from {W}.obs where arr ~ '^[0-9]+:[0-9]{{2}}:[0-9]{{2}}$' and coalesce(dep, arr) ~ '^[0-9]+:[0-9]{{2}}:[0-9]{{2}}$'
                     window w as (partition by trip_id, service_date order by seq))
          select from_stop, to_stop, route_id, a - prev_dep rt, mod(prev_dep / 3600, 24) h,
                 case when extract(isodow from to_date(service_date,'YYYYMMDD')) >= 6 then 'weekend' else 'weekday' end dt
          from o where from_stop is not null and prev_to = from_stop""")
    tot = Q(f"select count(*), count(*) filter (where rt between 1 and {MAX_RT}) from {W}.rt")[0]
    X(f"""drop table if exists {W}.agg; create table {W}.agg as
          select from_stop, to_stop, route_id, case {band} end hb, dt, count(*) n,
                 percentile_cont(0.5) within group (order by rt) p50, percentile_cont(0.9) within group (order by rt) p90
          from {W}.rt where rt between 1 and {MAX_RT} group by 1,2,3,4,5""")
    log(step="compute", runs=tot[0], runs_kept=tot[1], groups=Q(f"select count(*) from {W}.agg")[0][0],
        groups_n_ge_min=Q(f"select count(*) from {W}.agg where n >= {MIN_N}")[0][0])


def step_load(d=None):
    X(f"delete from gkg.measured_value where kind='{KIND}'")
    X(f"delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id='{G}' and src in ('{SRC}','uko:transit_stop_segment'))")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind in ('{KIND}','transit_stop_segment')")
    X(f"delete from gkg.entity where geofence_id='{G}' and src in ('{SRC}','uko:transit_stop_segment')")
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "511 SF Bay historic Regional GTFS with stop observations, October 2026",
       "p": json.dumps({"url": "https://api.511.org/transit/datafeeds?operator_id=RG&historic=2026-10-so", "downloaded": "2026-12-04",
                        "licence": "511 SF Bay open data terms; attribution 'data provided by 511.org' required",
                        "sourceQualityNote": "Observed arrivals come from operators' real-time feeds as archived by 511; gaps "
                                             "and errors in those feeds carry over."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    for v, cls in (("VAR_RUNNING_TIME_MEDIAN", "uko:TransitTimeVariable"), ("VAR_RUNNING_TIME_P90", "uko:TransitTimeVariable"),
                   ("PROC_OBSERVED_ARRIVALS", "uko:EstimationProcedure")):
        C.ent(U + v, cls, "uko_individual")
    X(f"""drop table if exists {W}.v; create table {W}.v as
          select a.*, f.eid f_eid, t.eid t_eid, r.eid r_eid,
                 '{U}TransitStopSegment:511-sf:'||a.from_stop||'-'||a.to_stop seg_urn
          from {W}.agg a join {W}.smap f on f.stop_id=a.from_stop join {W}.smap t on t.stop_id=a.to_stop
          left join {W}.rmap r on r.route_id=a.route_id
          where a.n >= {MIN_N} and f.eid is not null and t.eid is not null""")
    dropped = Q(f"""select count(*) from {W}.agg a where a.n >= {MIN_N} and not exists
                    (select 1 from {W}.v v where v.from_stop=a.from_stop and v.to_stop=a.to_stop and v.route_id=a.route_id
                     and v.hb=a.hb and v.dt=a.dt)""")[0][0]
    X(f"""insert into gkg.entity (urn, geofence_id, uko_class, src)
          select distinct seg_urn, '{G}', 'uko:TransitStopSegment', 'uko:transit_stop_segment' from {W}.v""")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select distinct on (seg_urn) '{G}', seg_urn, 'uko:TransitStopSegment', 'transit_stop_segment', from_stop||' -> '||to_stop,
                 jsonb_build_object('from_stop_511', from_stop, 'to_stop_511', to_stop), null from {W}.v""")
    ends = {a: b for a, b in BANDS}
    vals = []
    for var, col in (("uko:VAR_RUNNING_TIME_MEDIAN", "p50"), ("uko:VAR_RUNNING_TIME_P90", "p90")):
        vals.append(f"""select v.*, '{var}' var, {col} val, v.seg_urn||':'||coalesce(v.route_id,'')||':'||v.dt||':h'||v.hb||':{var[8:].lower()}' urn
                       from {W}.v v""")
    X(f"drop table if exists {W}.mv; create table {W}.mv as {' union all '.join(vals)}")
    X(f"""insert into gkg.entity (urn, geofence_id, uko_class, src)
          select replace(urn, 'TransitStopSegment:', 'TransitRunningTimeObservation:'), '{G}', 'uko:TransitRunningTimeObservation', '{SRC}'
          from {W}.mv""")
    band_end = "case " + " ".join(f"when m.hb={a} then {b}" for a, b in ends.items()) + " end"
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', replace(m.urn, 'TransitStopSegment:', 'TransitRunningTimeObservation:'), 'uko:TransitRunningTimeObservation', '{KIND}',
                 m.route_id, jsonb_build_object('hourBandStart', m.hb, 'hourBandEnd', {band_end}, 'serviceDayType', m.dt,
                 'observationCount', m.n, 'route_511', m.route_id, 'route_mapped', m.r_eid is not null), null from {W}.mv m""")
    X(f"""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end, procedure,
          source_table, source_eid, crash_derived, count_hour, component)
          select e.eid, '{KIND}', s.eid, m.var, round(m.val::numeric, 1), 'seconds', '{PERIOD[0]}', '{PERIOD[1]}', 'uko:PROC_OBSERVED_ARRIVALS',
                 'stop_observations.txt', d.eid, false, m.hb, m.dt||' '||lpad(m.hb::text,2,'0')||'-'||lpad(({band_end})::text,2,'0')
          from {W}.mv m join gkg.entity e on e.geofence_id='{G}' and e.urn=replace(m.urn, 'TransitStopSegment:', 'TransitRunningTimeObservation:')
          join gkg.entity s on s.geofence_id='{G}' and s.urn=m.seg_urn join gkg.entity d on d.geofence_id='{G}' and d.urn='{SRC_URN}'""")
    log(step="load", segments=Q(f"select count(distinct seg_urn) from {W}.v")[0][0],
        values=Q(f"select count(*) from gkg.measured_value where kind='{KIND}'")[0][0], groups_dropped_unmapped_stop=dropped)


RELS = ["uko:segmentFromStop", "uko:segmentToStop", "uko:segmentOfRoute", "uko:runningTimeOf", "uko:runningTimeRoute",
        "sosa:observedProperty", "sosa:usedProcedure", "uko:valueSource"]


def step_edges(d=None):
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    seg = f"join gkg.entity s on s.geofence_id='{G}' and s.urn=x.seg_urn"
    edges("uko:segmentFromStop", *sm, f"select distinct s.eid, x.f_eid, null::real from {W}.v x {seg}")
    edges("uko:segmentToStop", *sm, f"select distinct s.eid, x.t_eid, null::real from {W}.v x {seg}")
    edges("uko:segmentOfRoute", *sm, f"select distinct s.eid, x.r_eid, null::real from {W}.v x {seg} where x.r_eid is not null")
    mv = f"from gkg.measured_value v where v.kind='{KIND}'"
    edges("uko:runningTimeOf", *sm, f"select v.eid, v.feature_eid, null::real {mv}")
    edges("uko:runningTimeRoute", *sm, f"""select e.eid, m.r_eid, null::real from {W}.mv m join gkg.entity e on e.geofence_id='{G}'
          and e.urn=replace(m.urn, 'TransitStopSegment:', 'TransitRunningTimeObservation:') where m.r_eid is not null""")
    edges("sosa:observedProperty", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v join gkg.entity i
          on i.geofence_id='{G}' and i.urn='{U}'||substr(v.variable, 5) where v.kind='{KIND}'""")
    edges("sosa:usedProcedure", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v join gkg.entity i on i.geofence_id='{G}'
          and i.urn='{U}PROC_OBSERVED_ARRIVALS' where v.kind='{KIND}'""")
    edges("uko:valueSource", *sm, f"select v.eid, v.source_eid, null::real {mv}")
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


def step_check(d=None):
    o = {"rules": dict(bands=BANDS, min_n=MIN_N, max_rt_s=MAX_RT, stop_m=STOP_M, period=PERIOD)}
    o["values"] = dict(Q(f"select variable, count(*) from gkg.measured_value where kind='{KIND}' group by 1"))
    o["segments"] = Q(f"select count(*) from gkg.entity where geofence_id='{G}' and src='uko:transit_stop_segment'")[0][0]
    o["median_of_medians_s_by_band"] = dict(Q(f"""select component, round(percentile_cont(0.5) within group (order by value)::numeric,1)
        from gkg.measured_value where kind='{KIND}' and variable='uko:VAR_RUNNING_TIME_MEDIAN' group by 1 order by 1"""))
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    o["unmapped_stops"] = Q(f"select stop_id, name from {W}.smap where eid is null order by 1 limit 40")
    o["name_mismatch_examples"] = Q(f"select stop_id, name, gname, round(dist::numeric,1) from {W}.smap where eid is not null and not name_match limit 20")
    json.dump(o, open(f"transit-rt-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **{k: v for k, v in o.items() if k not in ("unmapped_stops", "name_mismatch_examples")})


def step_cleanup(d=None):
    X(f"drop table if exists {W}.obs; drop table if exists {W}.rt")
    log(step="cleanup", dropped=["obs", "rt"])


STEPS = {"stage": step_stage, "map": step_map, "compute": step_compute, "load": step_load, "edges": step_edges,
         "check": step_check, "cleanup": step_cleanup}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DIR)
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
