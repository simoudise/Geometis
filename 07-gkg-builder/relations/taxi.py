"""San Francisco taxi trip flows, June 2023 to May 2024 (design note 2026-12-04 item 6b; TKO 8.6.0 tko:TripFlow).

python -m relations.taxi STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: download map load edges check cleanup

Source: DataSF Taxi Trips (m8hk-2ipk; SFMTA; Open Data Commons PDDL 1.0), December 2022 to May 2024, not updated since
April 2025. Approved as step 6 of the load order (Evangelos, 2026-12-04 10:41) under the design note: aggregates only.

Rules (set by this loader):
- The download requests only start_time_local and the pickup and drop-off coordinates ($select). The driver id and the
  vehicle placard number are never requested, so they never reach the Mac mini. SFMTA truncates coordinates to three
  decimal places (about 100 m), so tract assignment near a tract edge can be wrong.
- Period: the last twelve complete months of the table, 2023-06-01 to 2024-05-31 (one full year, so no season weighs
  more than another).
- A trip counts when both its pickup and its drop-off fall in a San Francisco 2020 census tract (GEOID 06075...); trips
  to or from the airport or elsewhere outside the city are counted and left out.
- Tract-to-tract flows by hour band of the start time (BANDS, the same as the transit and bike-share flows) and day type
  (weekday, weekend). The trip table stays in the working schema gkg_taxiwork and the cleanup step drops it.
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_taxiwork"
U, T = "urn:urban-kg:", "urn:trip-kg:"
PERIOD = ("2023-06-01", "2024-05-31")
API = "https://data.sf.gov/resource/m8hk-2ipk.json"
BANDS = [(0, 6), (6, 9), (9, 15), (15, 19), (19, 24)]
PAGE = 50000
SRC_URN = f"{U}DataSource:datasf-m8hk-2ipk"
EDGE_SRC = "DataSF Taxi Trips m8hk-2ipk (SFMTA; PDDL 1.0), June 2023 to May 2024"
EDGE_METH = "tract-to-tract taxi trip flows (relations/taxi.py)"
KIND = "trip_flow_taxi"
TODAY = date.today().isoformat()


def get(params, tries=5):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return json.load(r)
        except Exception as e:
            log(step="soda_retry", attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit("DataSF request failed")


def step_download():
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.trips; create unlogged table {W}.trips (started timestamp, s_lat float8, s_lng float8,
          e_lat float8, e_lng float8)""")
    where = f"start_time_local >= '{PERIOD[0]}T00:00:00' and start_time_local < '2024-06-01T00:00:00'"
    sel = "start_time_local,pickup_location_latitude,pickup_location_longitude,dropoff_location_latitude,dropoff_location_longitude"
    n, off = 0, 0
    fl = lambda v: float(v) if v not in ("", None) else None
    while True:
        rows = get({"$select": sel, "$where": where, "$order": ":id", "$limit": PAGE, "$offset": off})
        if not rows:
            break
        with B.conn.cursor().copy(f"copy {W}.trips from stdin") as cp:
            for r in rows:
                cp.write_row([r["start_time_local"][:19], fl(r.get("pickup_location_latitude")), fl(r.get("pickup_location_longitude")),
                              fl(r.get("dropoff_location_latitude")), fl(r.get("dropoff_location_longitude"))])
        n += len(rows)
        off += PAGE
    log(step="download", trips=n)


def step_map():
    X(f"""drop table if exists {W}.tr; create table {W}.tr as select t.geoid, e.eid, ST_Transform(t.geom, 4326) geom from gkg.census_tract t
          join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn where t.geofence_id='{G}' and t.geoid like '06075%%';
          create index on {W}.tr using gist (geom)""")
    band = " ".join(f"when extract(hour from started) >= {a} and extract(hour from started) < {b} then {a}" for a, b in BANDS)
    X(f"""drop table if exists {W}.tm; create unlogged table {W}.tm as
          select case {band} end hb, case when extract(isodow from started) >= 6 then 'weekend' else 'weekday' end dt,
                 (select r.eid from {W}.tr r where s_lat is not null and ST_Intersects(r.geom, ST_SetSRID(ST_MakePoint(s_lng, s_lat), 4326)) limit 1) s_tr,
                 (select r.eid from {W}.tr r where e_lat is not null and ST_Intersects(r.geom, ST_SetSRID(ST_MakePoint(e_lng, e_lat), 4326)) limit 1) e_tr
          from {W}.trips""")
    log(step="map", trips=Q(f"select count(*) from {W}.tm")[0][0],
        both_in_sf=Q(f"select count(*) from {W}.tm where s_tr is not null and e_tr is not null")[0][0],
        pickup_outside_or_missing=Q(f"select count(*) from {W}.tm where s_tr is null")[0][0],
        dropoff_outside_or_missing=Q(f"select count(*) from {W}.tm where e_tr is null")[0][0])


def step_load():
    X(f"delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id='{G}' and src='tko:trip_flow_taxi')")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}'")
    X(f"delete from gkg.entity where geofence_id='{G}' and src='tko:trip_flow_taxi'")
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "DataSF Taxi Trips (m8hk-2ipk)",
       "p": json.dumps({"url": "https://data.sf.gov/d/m8hk-2ipk", "downloaded": TODAY, "licence": "Open Data Commons PDDL 1.0",
                        "fields_requested": "start time, pickup and drop-off coordinates only",
                        "sourceQualityNote": "SFMTA truncates coordinates to three decimal places; the table covers Dec 2022 "
                                             "to May 2024 and was last updated in April 2025."})})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    C.ent(U + "MODE_TAXI", "uko:TravelMode", "uko_individual")
    be = "case " + " ".join(f"when hb={a} then {b}" for a, b in BANDS) + " end"
    X(f"""drop table if exists {W}.flow; create table {W}.flow as
          select s_tr o, e_tr d, hb, dt, count(*) n from {W}.tm where s_tr is not null and e_tr is not null group by 1,2,3,4""")
    X(f"alter table {W}.flow add column urn text; update {W}.flow set urn = '{T}TripFlow:taxi:2023-06_2024-05:tract:'||o||'-'||d||':'||dt||':h'||hb")
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, '{G}', 'tko:TripFlow', 'tko:trip_flow_taxi' from {W}.flow")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', urn, 'tko:TripFlow', '{KIND}', 'tract flow', jsonb_build_object('tripCount', n,
                 'flowPeriodStart', '{PERIOD[0]}', 'flowPeriodEnd', '{PERIOD[1]}', 'flowHourStart', hb, 'flowHourEnd', {be},
                 'flowDayType', dt, 'level', 'tract', 'mode', 'uko:MODE_TAXI'), null from {W}.flow""")
    log(step="load", flows=Q(f"select count(*) from {W}.flow")[0][0], trips=Q(f"select sum(n)::bigint from {W}.flow")[0][0])


RELS = ["tko:flowOrigin", "tko:flowDestination", "tko:flowMode", "tko:flowSource"]


def step_edges():
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    f = f"from {W}.flow x join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn"
    edges("tko:flowOrigin", *sm, f"select s.eid, x.o, null::real {f}")
    edges("tko:flowDestination", *sm, f"select s.eid, x.d, null::real {f}")
    edges("tko:flowMode", *sm, f"select s.eid, m.eid, null::real {f} join gkg.entity m on m.geofence_id='{G}' and m.urn='{U}MODE_TAXI'")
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
    o = {"rules": dict(bands=BANDS, period=PERIOD)}
    o["flows"] = dict(Q(f"select props->>'level', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1"))
    o["trips"] = dict(Q(f"select props->>'level', sum((props->>'tripCount')::int) from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1"))
    o["trips_by_band"] = dict(Q(f"""select props->>'flowDayType'||' '||lpad(props->>'flowHourStart',2,'0'), sum((props->>'tripCount')::int)
        from gkg.aux_entity where geofence_id='{G}' and kind='{KIND}' group by 1 order by 1"""))
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    json.dump(o, open(f"taxi-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


def step_cleanup():
    X(f"drop table if exists {W}.trips; drop table if exists {W}.tm")
    log(step="cleanup", dropped=["trips", "tm"])


STEPS = {"download": step_download, "map": step_map, "load": step_load, "edges": step_edges,
         "check": step_check, "cleanup": step_cleanup}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
