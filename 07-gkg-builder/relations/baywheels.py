"""Bay Wheels (Lyft Bike) trip flows in San Francisco, October 2026 (design note 2026-12-04 item 6b; TKO 8.6.0 tko:TripFlow).

python -m relations.baywheels STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: download stage map load edges check cleanup

Source: Bay Wheels system data, monthly trip file 202610-baywheels-tripdata.zip from s3.amazonaws.com/baywheels-data,
under the Bay Wheels Data License Agreement of Lyft Bikes and Scooters, LLC
(https://s3.amazonaws.com/baywheels-assets/data-license-agreement.html). Evangelos decided to load it on 2026-12-04 at
14:56 after reading the licence summary (clauses 2(b) non-commercial publication, 2(e) data mining, 7 termination).

Rules (set by this loader):
- Only aggregates enter the graph. ride_id and member/casual are not read; trip rows and coordinates stay in the working
  schema gkg_bwwork on the Mac mini and the cleanup step drops them.
- A trip counts in a station flow when both its start and end station ids map to a graph bike-share station
  (uko:SharedMobilityStation from GBFS): a Bay Wheels station maps to the nearest graph station within STATION_M meters
  of the median start coordinates of the trips that start there (and likewise for end stations).
- Every other trip counts in a tract flow when both its start and end coordinates fall in San Francisco 2020 census
  tracts (GEOID 06075...). Trips outside San Francisco at either end are counted and left out.
- Flows by hour band of the start time (BANDS, the same bands as the transit running times) and day type (weekday,
  weekend). No small-count suppression: the source is public and anonymized, and the flows name no rider.
"""
import csv, io, json, os, subprocess, sys, time, zipfile
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_bwwork"
U, T = "urn:urban-kg:", "urn:trip-kg:"
MONTH = "202610"
PERIOD = ("2026-10-01", "2026-10-31")
URL = f"https://s3.amazonaws.com/baywheels-data/{MONTH}-baywheels-tripdata.zip"
DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-04-baywheels")
BANDS = [(0, 6), (6, 9), (9, 15), (15, 19), (19, 24)]
STATION_M = 40.0
SRC_URN = f"{U}DataSource:baywheels-tripdata-{MONTH}"
EDGE_SRC = f"Bay Wheels system data, trip file {MONTH} (Lyft Bikes and Scooters, LLC; Bay Wheels Data License Agreement)"
EDGE_METH = "station-to-station and tract-to-tract trip flows (relations/baywheels.py)"
TODAY = date.today().isoformat()


def step_download():
    os.makedirs(DIR, exist_ok=True)
    f = os.path.join(DIR, f"{MONTH}-baywheels-tripdata.zip")
    if not os.path.exists(f):
        subprocess.run(["curl", "-sS", "-f", "--max-time", "600", "-o", f, URL], check=True)
    with open(os.path.join(DIR, "MANIFEST.tsv"), "a") as m:
        m.write(f"{os.path.basename(f)}\t{URL}\t{TODAY}\t{os.path.getsize(f)}\tBay Wheels Data License Agreement\n")
    log(step="download", bytes=os.path.getsize(f))


def step_stage():
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.trips; create unlogged table {W}.trips (started timestamp, s_id text, e_id text,
          s_lat float8, s_lng float8, e_lat float8, e_lng float8, rideable text)""")
    z = zipfile.ZipFile(os.path.join(DIR, f"{MONTH}-baywheels-tripdata.zip"))
    name = [n for n in z.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX")][0]
    n = 0
    fl = lambda v: float(v) if v not in ("", None) else None
    with z.open(name) as raw, B.conn.cursor().copy(f"copy {W}.trips from stdin") as cp:
        for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8")):
            n += 1
            cp.write_row([r["started_at"][:19], r["start_station_id"] or None, r["end_station_id"] or None,
                          fl(r["start_lat"]), fl(r["start_lng"]), fl(r["end_lat"]), fl(r["end_lng"]), r["rideable_type"]])
    log(step="stage", trips=n, file=name)


def step_map():
    X(f"""drop table if exists {W}.st; create table {W}.st as
          with pts as (select s_id id, s_lat lat, s_lng lng from {W}.trips where s_id is not null and s_lat is not null
                       union all select e_id, e_lat, e_lng from {W}.trips where e_id is not null and e_lat is not null),
          med as (select id, count(*) n, percentile_cont(0.5) within group (order by lat) lat,
                         percentile_cont(0.5) within group (order by lng) lng from pts group by id)
          select m.id, m.n, k.eid, k.d from med m left join lateral (
              select e.eid, ST_Distance(ST_Transform(a.geom,3310), ST_Transform(ST_SetSRID(ST_MakePoint(m.lng,m.lat),4326),3310)) d
              from gkg.aux_entity a join gkg.entity e on e.geofence_id=a.geofence_id and e.urn=a.urn
              where a.geofence_id='{G}' and a.kind='gbfs_station'
                and ST_DWithin(ST_Transform(a.geom,3310), ST_Transform(ST_SetSRID(ST_MakePoint(m.lng,m.lat),4326),3310), {STATION_M})
              order by ST_Transform(a.geom,3310) <-> ST_Transform(ST_SetSRID(ST_MakePoint(m.lng,m.lat),4326),3310) limit 1) k on true""")
    X(f"""drop table if exists {W}.tr; create table {W}.tr as select t.geoid, e.eid, ST_Transform(t.geom, 4326) geom from gkg.census_tract t
          join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn where t.geofence_id='{G}' and t.geoid like '06075%%';
          create index on {W}.tr using gist (geom)""")
    band = " ".join(f"when extract(hour from started) >= {a} and extract(hour from started) < {b} then {a}" for a, b in BANDS)
    X(f"""drop table if exists {W}.tm; create unlogged table {W}.tm as
          select t.*, a.eid s_eid, b.eid e_eid, case {band} end hb,
                 case when extract(isodow from started) >= 6 then 'weekend' else 'weekday' end dt
          from {W}.trips t left join {W}.st a on a.id=t.s_id left join {W}.st b on b.id=t.e_id
          where t.started >= '{PERIOD[0]}' and t.started < '{PERIOD[1]}'::date + 1""")
    X(f"""alter table {W}.tm add column s_tr bigint, add column e_tr bigint;
          update {W}.tm t set s_tr = (select r.eid from {W}.tr r where ST_Intersects(r.geom, ST_SetSRID(ST_MakePoint(t.s_lng,t.s_lat),4326)) limit 1),
                              e_tr = (select r.eid from {W}.tr r where ST_Intersects(r.geom, ST_SetSRID(ST_MakePoint(t.e_lng,t.e_lat),4326)) limit 1)
          where not (t.s_eid is not null and t.e_eid is not null) and t.s_lat is not null and t.e_lat is not null""")
    log(step="map", stations=Q(f"select count(*), count(eid) from {W}.st")[0],
        station_dist_median_m=Q(f"select round(percentile_cont(0.5) within group (order by d)::numeric,1) from {W}.st where eid is not null")[0][0],
        unmapped_station_trips=Q(f"select count(*) from {W}.st where eid is null")[0][0],
        trips_in_month=Q(f"select count(*) from {W}.tm")[0][0],
        station_flow_trips=Q(f"select count(*) from {W}.tm where s_eid is not null and e_eid is not null")[0][0],
        tract_flow_trips=Q(f"select count(*) from {W}.tm where not (s_eid is not null and e_eid is not null) and s_tr is not null and e_tr is not null")[0][0],
        left_out=Q(f"select count(*) from {W}.tm where not (s_eid is not null and e_eid is not null) and (s_tr is null or e_tr is null)")[0][0])


def step_load():
    X(f"delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id='{G}' and src='tko:trip_flow_baywheels')")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind='trip_flow_baywheels'")
    X(f"delete from gkg.entity where geofence_id='{G}' and src='tko:trip_flow_baywheels'")
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": f"Bay Wheels system data, trip file {MONTH}",
       "p": json.dumps({"url": URL, "downloaded": TODAY, "licence": "Bay Wheels Data License Agreement (Lyft Bikes and Scooters, LLC); "
                        "publication in analyses only for non-commercial purposes (2(b)); may be terminated at any time (7)",
                        "sourceQualityNote": "Trips as published by the operator; the operator removes some trips (staff, very short)."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    C.ent(U + "MODE_BICYCLE", "uko:TravelMode", "uko_individual")
    ends = {a: b for a, b in BANDS}
    be = "case " + " ".join(f"when hb={a} then {b}" for a, b in ends.items()) + " end"
    X(f"""drop table if exists {W}.flow; create table {W}.flow as
          select 'station' lvl, s_eid o, e_eid d, hb, dt, count(*) n from {W}.tm where s_eid is not null and e_eid is not null group by 2,3,4,5
          union all
          select 'tract', s_tr, e_tr, hb, dt, count(*) from {W}.tm where not (s_eid is not null and e_eid is not null)
                 and s_tr is not null and e_tr is not null group by 2,3,4,5""")
    X(f"alter table {W}.flow add column urn text; update {W}.flow set urn = '{T}TripFlow:baywheels:{MONTH}:'||lvl||':'||o||'-'||d||':'||dt||':h'||hb")
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, '{G}', 'tko:TripFlow', 'tko:trip_flow_baywheels' from {W}.flow")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', urn, 'tko:TripFlow', 'trip_flow_baywheels', lvl||' flow', jsonb_build_object('tripCount', n,
                 'flowPeriodStart', '{PERIOD[0]}', 'flowPeriodEnd', '{PERIOD[1]}', 'flowHourStart', hb, 'flowHourEnd', {be},
                 'flowDayType', dt, 'level', lvl, 'mode', 'uko:MODE_BICYCLE'), null from {W}.flow""")
    log(step="load", flows=dict(Q(f"select lvl, count(*) from {W}.flow group by 1")), trips=dict(Q(f"select lvl, sum(n)::bigint from {W}.flow group by 1")))


RELS = ["tko:flowOrigin", "tko:flowDestination", "tko:flowMode", "tko:flowSource"]


def step_edges():
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    f = f"from {W}.flow x join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn"
    edges("tko:flowOrigin", *sm, f"select s.eid, x.o, null::real {f}")
    edges("tko:flowDestination", *sm, f"select s.eid, x.d, null::real {f}")
    edges("tko:flowMode", *sm, f"select s.eid, m.eid, null::real {f} join gkg.entity m on m.geofence_id='{G}' and m.urn='{U}MODE_BICYCLE'")
    edges("tko:flowSource", *sm, f"select s.eid, m.eid, null::real {f} join gkg.entity m on m.geofence_id='{G}' and m.urn='{SRC_URN}'")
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
    o = {"rules": dict(bands=BANDS, station_m=STATION_M, period=PERIOD)}
    o["flows"] = dict(Q(f"select props->>'level', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='trip_flow_baywheels' group by 1"))
    o["trips"] = dict(Q(f"select props->>'level', sum((props->>'tripCount')::int) from gkg.aux_entity where geofence_id='{G}' and kind='trip_flow_baywheels' group by 1"))
    o["trips_by_band"] = dict(Q(f"""select props->>'flowDayType'||' '||lpad(props->>'flowHourStart',2,'0'), sum((props->>'tripCount')::int)
        from gkg.aux_entity where geofence_id='{G}' and kind='trip_flow_baywheels' group by 1 order by 1"""))
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    json.dump(o, open(f"baywheels-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


def step_cleanup():
    X(f"drop table if exists {W}.trips; drop table if exists {W}.tm")
    log(step="cleanup", dropped=["trips", "tm"])


STEPS = {"download": step_download, "stage": step_stage, "map": step_map, "load": step_load, "edges": step_edges,
         "check": step_check, "cleanup": step_cleanup}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
