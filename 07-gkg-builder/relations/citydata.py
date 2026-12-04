"""San Francisco city datasets: countermeasures, speed limits, bikeways, signals, pavement, camera enforcement, work zones,
311 street requests (UKO 15.10.0, REO 1.8.7).

python -m relations.citydata STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: individuals download countermeasures segattrs signals cameras workzones requests edges check

Source of the rules: docs/design-note-sf-city-datasets-2026-12-04.md, approved by Evangelos on 2026-12-04 at 10:51, and the
load order of docs/sf-source-check-2026-12-04.md (approved 10:41). All datasets come from data.sf.gov under Open Data
Commons PDDL 1.0 (the closures feed 8x25-yybr has the same licence; its WZDx form is CC0). Rows attach to the graph through
the CNN crosswalk (gkg.cnn_segment_map, gkg.cnn_node_map; relations/cnn.py) or, for point data without a CNN, by snapping to
the nearest segment or intersection node (EPSG:3310).

Rules this loader sets, each recorded in the check output:
- Countermeasures: one uko:InstalledCountermeasure per source row (traffic calming, traffic circles, continental crosswalks,
  painted safety zones, slow streets, green-wave signals); the city's measure name maps to an intervention type by MEASURE;
  rows without a measure name are skipped and counted; the city's status is kept, not filtered; an install year of 0 or
  blank gives no date; a year and month give the first of the month (precision "month"), a year alone 1 January (precision
  "year").
- Speed limits: values 15 to 45 mph only (the file uses 0 for "not posted" and 99 for an unknown code); the school-zone limit
  is set where schoolzone = YES. Stored in gkg.segment_city_attr, never over the network limit in gkg.road_segment.
- Bikeways: CLASS I to IV per CNN segment; the install date is the latest install year and month the city gives for the
  segment.
- Signals: type SIGNAL, SIGNAL (CONTRACTOR MAINTAINED) and CALTRANS make uko:CONTROL_SIGNAL on the mapped node; beacons,
  flashers, radar signs and pending or future signals do not.
- Pavement: latest PCI score and date per CNN segment.
- Cameras: speed-camera daily rows (citations plus warnings) and red-light monthly rows become monthly counts by origin
  reo:ORIGIN_AUTOMATED_ENFORCEMENT; speed cameras on the nearest segment within SNAP_M, red-light cameras on the nearest
  intersection node within SNAP_M. Speed-camera counts carry the weekday; red-light counts are monthly totals.
- Work zones: closures (8x25-yybr, all types) and street-use permits of the types in PERMIT_TYPES that occupy the roadway or
  parking lane, with statuses in PERMIT_OK, starting on or after WINDOW_START.
- 311: the five reo:ServiceRequestCategory categories by REQUEST_RULES, WINDOW_START to WINDOW_END, counted per segment
  (nearest within SNAP_M), month, hour and weekday.
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_citywork"
U = "urn:urban-kg:"
R = "urn:route-event-kg:"
API = "https://data.sf.gov/resource/"
SNAP_M = 30.0
WINDOW_START = "2018-01-01"
WINDOW_END = "2026-10-31"
TODAY = date.today().isoformat()
EDGE_SRC = "DataSF city datasets (PDDL 1.0), loaded 2026-12-04"
EDGE_METH = "San Francisco city datasets (relations/citydata.py)"

DS = {
    "calming_mid": "abhw-ffzx", "calming_int": "bp3t-bd4t", "circles": "c5wg-gcqb", "continental": "g9zy-srvv",
    "painted": "vtn2-q8ky", "slow": "hkz3-itiu", "greenwave": "a5zr-cehj", "speed": "3t7b-gebn", "signals": "ybh5-27n2",
    "bike": "ygmz-vaxd", "pci": "5aye-4rtt", "ase": "d5uh-bk84", "redlight": "uzmr-g2uc", "closures": "8x25-yybr",
    "permits": "b6tj-gt35", "requests": "vw6y-z8j6",
}
DS_NAME = {
    "calming_mid": "Mid-Block Traffic Calming Areas", "calming_int": "Intersection-Level Traffic Calming Devices",
    "circles": "Traffic Circles", "continental": "Continental Crosswalks", "painted": "Painted Safety Zones",
    "slow": "Slow Streets", "greenwave": "Greenwave Bicycle Signals", "speed": "Speed Limits per Street Segment",
    "signals": "Traffic Signals", "bike": "MTA Bike Network Linear Features", "pci": "Streets Data - Pavement Condition Index (PCI) Scores",
    "ase": "Automated Speed Enforcement Citations", "redlight": "Red Light Camera Citations",
    "closures": "Temporary Street Closures", "permits": "Street-Use Permits", "requests": "311 Cases",
}
MEASURE = [  # (regex on the city's measure name, intervention type)
    (r"speed hump|speed bump", "SpeedHump"), (r"cushion", "SpeedCushion"), (r"speed table", "SpeedTable"),
    (r"raised crosswalk", "RaisedCrosswalk"), (r"traffic circle", "TrafficCircle"),
    (r"island", "TrafficIsland"), (r"chicane", "Chicane"), (r"median extension", "MedianExtension"),
    (r"left turn traffic calming", "LeftTurnTrafficCalming"), (r"road diet", "RoadDiet"),
]
INTERVENTIONS = ["SpeedHump", "SpeedCushion", "RaisedCrosswalk", "TrafficIsland", "Chicane", "TrafficCircle", "MedianExtension",
                 "LeftTurnTrafficCalming", "ContinentalCrosswalk", "PaintedSafetyZone", "SlowStreet", "GreenwaveBicycleSignal",
                 "OtherTrafficCalming", "SpeedTable", "RoadDiet"]
SIGNAL_TYPES = ("SIGNAL", "SIGNAL (CONTRACTOR MAINTAINED)", "CALTRANS")
PERMIT_TYPES = ("Excavation", "ExcStreet", "Boring", "TempOccup", "StorCont", "StreetSpace", "AddlStSpac", "StrtImprov",
                "strtimprov", "DebrisBox")
PERMIT_OK = ("CLOSED", "RENEWED", "EXPIRED", "APPROVED", "ACTIVE", "ISSUED", "INACTIVE", "POSTAPPROVED", "EXTENSION")
REQUEST_RULES = [  # (category, SQL condition on lower(service_name) n and lower(service_subtype) s)
    ("SR_BLOCKED_DRIVEWAY", "s like 'blocking_driveway%'"),
    ("SR_ABANDONED_VEHICLE", "s = 'abandoned_vehicle' or n like 'abandoned vehicle%'"),
    ("SR_ILLEGAL_PARKING", "n = 'parking enforcement'"),
    ("SR_STREET_DEFECT", "n in ('street defects','street defect','sidewalk and curb','sidewalk or curb') and s like '%defect%'"),
    ("SR_SIDEWALK_OBSTRUCTION", "n like 'blocked street%'"),
]


def soda(ds, params, tries=6):
    url = API + ds + ".json?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=600) as r:
                return json.load(r)
        except Exception as e:
            log(step="soda_retry", ds=ds, attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit(f"DataSF request failed: {ds} {params}")


def pages(ds, select=None, where=None, size=50000):
    off = 0
    while True:
        p = {"$order": ":id", "$limit": size, "$offset": off}
        if select:
            p["$select"] = select
        if where:
            p["$where"] = where
        page = soda(ds, p)
        yield from page
        if len(page) < size:
            return
        off += size


def cnn(v):
    try:
        return str(int(float(v)))
    except (TypeError, ValueError):
        return None


def ymd(year, month=None):
    """(date, precision) from a year and an optional month; year 0 or blank gives (None, None)."""
    try:
        y = int(float(year))
    except (TypeError, ValueError):
        return None, None
    if y < 1900:
        return None, None
    try:
        m = int(float(month)) if month not in (None, "", "0") else None
    except (TypeError, ValueError):
        m = None
    if m and 1 <= m <= 12:
        return f"{y:04d}-{m:02d}-01", "month"
    return f"{y:04d}-01-01", "year"


def ms_date(v):
    try:
        return datetime.fromtimestamp(int(float(v)) / 1000, tz=timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return None


def iso_date(v):
    return v[:10] if v and re.match(r"\d{4}-\d\d-\d\d", v) else None


def measure_type(name):
    n = (name or "").strip().lower()
    if not n or n == "<null>":
        return None
    for pat, t in MEASURE:
        if re.search(pat, n):
            return t
    return "OtherTrafficCalming"


def src_urn(key):
    return f"{U}DataSource:datasf-{DS[key]}"


# --------------------------------------------------------------------------- steps

def step_individuals():
    for t in INTERVENTIONS:
        C.ent(U + t, "uko:InfrastructureInterventionType", "uko_individual")
    for b in ("I", "II", "III", "IV"):
        C.ent(f"{U}BIKEWAY_CLASS_{b}", "uko:BikewayClass", "uko_individual")
    C.ent(U + "CONTROL_SIGNAL", "uko:IntersectionControlType", "uko_individual")
    for o in ("ORIGIN_AUTOMATED_ENFORCEMENT", "ORIGIN_SERVICE_REQUEST", "ORIGIN_NHTSA_SGO", "ORIGIN_DMV_OL316"):
        C.ent(R + o, "reo:RecordOrigin", "reo_individual")
    for c, _ in REQUEST_RULES:
        C.ent(R + c, "reo:ServiceRequestCategory", "reo_individual")
    for c in ("NC_SPEEDING", "NC_RED_LIGHT"):
        C.ent(R + c, "reo:DangerousDrivingCategory", "reo_individual")
    C.ent(R + "PROC_MONTHLY_INCIDENT_COUNT", "uko:EstimationProcedure", "reo_individual")
    for k, d in DS.items():
        u = src_urn(k)
        X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
          "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
          {"g": G, "u": u, "n": f"DataSF {DS_NAME[k]} ({d}), Open Data Commons PDDL 1.0",
           "p": json.dumps({"dataset": d, "licence": "Open Data Commons PDDL 1.0", "downloaded": TODAY})})
        C.ent(u, "uko:DataSource", "aux:data_source")
    log(step="individuals", interventions=len(INTERVENTIONS), sources=len(DS))


def _store(table, cols, rows):
    X(f"drop table if exists {W}.{table}")
    X(f"create table {W}.{table} ({', '.join(c + ' text' for c in cols)})")
    with B.conn.cursor().copy(f"copy {W}.{table} ({', '.join(cols)}) from stdin") as cp:
        for r in rows:
            cp.write_row([None if r.get(c) is None else (json.dumps(r[c]) if isinstance(r[c], dict) else str(r[c])) for c in cols])
    return Q(f"select count(*) from {W}.{table}")[0][0]


def step_download():
    X(f"create schema if not exists {W}")
    which = sys.argv[2:] or list(DS)
    spec = {
        "calming_mid": (["cnn", "tc_measure", "units", "install_mo", "install_yr", "current_status", "shape"], None),
        "calming_int": (["cnn", "tc_measure", "units", "install_mo", "install_yr", "current_status", "shape"], None),
        "circles": (["cnn", "descript", "install_mo", "install_yr", "shape"], None),
        "continental": (["cnn", "nodelayer", "yr_install", "continental", "shape"], None),
        "painted": (["cnn", "units", "install_da", "status", "shape"], None),
        "slow": (["cnn", "status", "install_date", "slw_st"], None),
        "greenwave": (["cnn", "sig_num", "shape"], None),
        "speed": (["cnn", "speedlimit", "schoolzone", "schoolzone_limit", "mtab_date", "status"], None),
        "signals": (["cnn", "type", "ped_signal", "aps", "rlcam", "sig_num", "shape"], None),
        "bike": (["cnn", "facility_t", "install_yr", "install_mo", "buffered", "raised", "contraflow"], None),
        "pci": (["cnn", "pci_score", "pci_change_date"], None),
        "ase": (["date", "site_id", "location", "posted_speed", "issued_warnings", "issued_citations", "latitude", "longitude"], None),
        "redlight": (["intersection", "directions_enforced", "violation_type", "month", "count", "point"], None),
        "closures": (["case_num", "type", "status", "start_date", "end_date", "cnn", "veh_imp", "shape"], None),
        "permits": (["permit_number", "cnn", "permit_type", "status", "permit_start_date", "permit_end_date"],
                    f"permit_type in ({','.join(repr(t) for t in PERMIT_TYPES)}) and status in ({','.join(repr(s) for s in PERMIT_OK)}) "
                    f"and permit_start_date >= '{WINDOW_START}'"),
        "requests": (["requested_datetime", "service_name", "service_subtype", "lat", "long"],
                     f"requested_datetime >= '{WINDOW_START}' and requested_datetime < '2026-11-01' and lat is not null and "
                     "(service_name in ('Parking Enforcement','Street Defects','Street Defect','Sidewalk and Curb','Sidewalk or Curb',"
                     "'Blocked Street and Sidewalk','Blocked Street or SideWalk') or service_name like 'Abandoned Vehicle%')"),
    }
    for k in which:
        cols, where = spec[k]
        n = _store(k, cols, pages(DS[k], select=",".join(cols), where=where))
        log(step="download", dataset=k, id=DS[k], rows=n)


def _cm_rows():
    """(source key, row id, cnn, place kind 'seg' or 'node' or 'either', type, raw name, date, precision, status, units)"""
    out, skipped = [], {}
    for k, kind in (("calming_mid", "seg"), ("calming_int", "node")):
        for i, (c, m, units, mo, yr, st) in enumerate(Q(f"select cnn, tc_measure, units, install_mo, install_yr, current_status from {W}.{k}")):
            t = measure_type(m)
            if t is None:
                skipped[k] = skipped.get(k, 0) + 1
                continue
            d, p = ymd(yr, mo)
            out.append((k, i, cnn(c), kind, t, m, d, p, st, units))
    for i, (c, m, mo, yr) in enumerate(Q(f"select cnn, descript, install_mo, install_yr from {W}.circles")):
        d, p = ymd(yr, mo)
        out.append(("circles", i, cnn(c), "node", "TrafficCircle", m, d, p, None, None))
    for i, (c, layer, yr, cont) in enumerate(Q(f"select cnn, nodelayer, yr_install, continental from {W}.continental")):
        if (cont or "").strip().upper() not in ("YES", "Y", "TRUE"):
            skipped["continental:" + str(cont)] = skipped.get("continental:" + str(cont), 0) + 1
            continue
        d, p = ymd(yr)
        out.append(("continental", i, cnn(c), "node", "ContinentalCrosswalk", "continental crosswalk", d, p, None, None))
    for i, (c, units, da, st) in enumerate(Q(f"select cnn, units, install_da, status from {W}.painted")):
        d = ms_date(da) or iso_date(da)
        out.append(("painted", i, cnn(c), "either", "PaintedSafetyZone", "painted safety zone", d, "day" if d else None, st, units))
    for i, (c, st, da) in enumerate(Q(f"select cnn, status, install_date from {W}.slow")):
        d = iso_date(da) or ms_date(da)
        out.append(("slow", i, cnn(c), "seg", "SlowStreet", "slow street", d, "day" if d else None, st, None))
    for i, (c, sig) in enumerate(Q(f"select cnn, sig_num from {W}.greenwave")):
        out.append(("greenwave", i, cnn(c), "node", "GreenwaveBicycleSignal", "green-wave bicycle signal", None, None, None, None))
    return out, skipped


def step_countermeasures():
    X("delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id=%(g)s and src='uko:countermeasure')", {"g": G})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind='countermeasure'", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and src='uko:countermeasure'", {"g": G})
    rows, skipped = _cm_rows()
    segmap = {}
    for c, e in Q("select cnn, seg_eid from gkg.cnn_segment_map"):
        segmap.setdefault(c, []).append(e)
    nodemap = dict(Q("select cnn, node_eid from gkg.cnn_node_map"))
    X(f"drop table if exists {W}.cm_place; create table {W}.cm_place (urn text, place_eid bigint)")
    aux, places, unplaced = [], [], {}
    for k, i, c, kind, t, raw, d, p, st, units in rows:
        u = f"{U}InstalledCountermeasure:sf:{DS[k]}:{i}"
        targets = []
        if kind in ("node", "either") and c in nodemap:
            targets = [nodemap[c]]
        if not targets and kind in ("seg", "either"):
            targets = segmap.get(c, [])
        if not targets:
            unplaced[k] = unplaced.get(k, 0) + 1
            continue
        aux.append((u, dict(source=k, dataset=DS[k], countermeasureType=t, city_measure=raw, installDate=d,
                            installDatePrecision=p, countermeasureStatus=st, units=units, cnn=c)))
        places += [(u, e) for e in targets]
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, _ in aux:
            cp.write_row((u, G, "uko:InstalledCountermeasure", "uko:countermeasure"))
    with B.conn.cursor().copy("copy gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom) from stdin") as cp:
        for u, pr in aux:
            cp.write_row((G, u, "uko:InstalledCountermeasure", "countermeasure", pr["city_measure"], json.dumps(pr), None))
    with B.conn.cursor().copy(f"copy {W}.cm_place from stdin") as cp:
        for u, e in places:
            cp.write_row((u, e))
    log(step="countermeasures", loaded=len(aux), places=len(places), unplaced=unplaced, skipped=skipped,
        by_type=Q("select props->>'countermeasureType', count(*) from gkg.aux_entity where geofence_id=%(g)s and kind='countermeasure' group by 1 order by 2 desc", {"g": G}))


def step_segattrs():
    """Speed limits, school zones, pavement and bikeways per graph segment (gkg.segment_city_attr) plus bikeway classes."""
    X("""create table if not exists gkg.segment_city_attr (seg_eid bigint primary key, city_speed_limit_mph smallint,
         school_zone_limit_mph smallint, speed_limit_mtab_date text, pci numeric, pci_date text,
         bikeway_classes text[], bikeway_install_date text, cnn text)""")
    X("truncate gkg.segment_city_attr")
    X(f"""insert into gkg.segment_city_attr (seg_eid, cnn)
          select seg_eid, cnn from gkg.cnn_segment_map""")
    X(f"""update gkg.segment_city_attr a set city_speed_limit_mph = s.v, speed_limit_mtab_date = s.mtab
          from (select cnn, max(nullif(speedlimit,'')::numeric)::smallint v, max(mtab_date) mtab from {W}.speed
                where nullif(speedlimit,'')::numeric between 15 and 45 group by cnn) s where s.cnn = a.cnn""")
    X(f"""update gkg.segment_city_attr a set school_zone_limit_mph = s.v
          from (select cnn, min(nullif(schoolzone_limit,'')::numeric)::smallint v from {W}.speed
                where upper(schoolzone)='YES' and nullif(schoolzone_limit,'') ~ '^[0-9.]+$' group by cnn) s where s.cnn = a.cnn""")
    X(f"""update gkg.segment_city_attr a set pci = s.pci, pci_date = s.d
          from (select distinct on (cnn) cnn, nullif(pci_score,'')::numeric pci, left(pci_change_date,10) d from {W}.pci
                where nullif(pci_score,'') is not null order by cnn, pci_change_date desc nulls last) s where s.cnn = a.cnn""")
    bike = {}
    for c, fac, yr, mo in Q(f"select cnn, facility_t, install_yr, install_mo from {W}.bike"):
        c = cnn(c)
        m = re.fullmatch(r"CLASS (I|II|III|IV)", (fac or "").strip().upper())
        if not c or not m:
            continue
        b = bike.setdefault(c, [set(), None])
        b[0].add(m.group(1))
        d, _ = ymd(yr, mo)
        if d and (b[1] is None or d > b[1]):
            b[1] = d
    X("create temporary table _b (cnn text, classes text[], d text)")
    with B.conn.cursor().copy("copy _b from stdin") as cp:
        for c, (cl, d) in bike.items():
            cp.write_row((c, sorted(cl), d))
    X("update gkg.segment_city_attr a set bikeway_classes = b.classes, bikeway_install_date = b.d from _b b where b.cnn = a.cnn")
    log(step="segattrs", rows=Q("""select count(*), count(city_speed_limit_mph), count(school_zone_limit_mph), count(pci),
        count(bikeway_classes) from gkg.segment_city_attr""")[0])


def step_signals():
    X("""create table if not exists gkg.node_city_attr (node_eid bigint primary key, signal_type text, ped_signal text, aps text,
         rlcam text, sig_num text, cnn text)""")
    X("truncate gkg.node_city_attr")
    X(f"""insert into gkg.node_city_attr select distinct on (m.node_eid) m.node_eid, s.type, s.ped_signal, s.aps, s.rlcam,
          s.sig_num, m.cnn from {W}.signals s join gkg.cnn_node_map m on m.cnn = s.cnn
          where s.type = any(%(t)s) order by m.node_eid, s.sig_num""", {"t": list(SIGNAL_TYPES)})
    log(step="signals", signals_in_file=Q(f"select count(*) from {W}.signals where type = any(%(t)s)", {"t": list(SIGNAL_TYPES)})[0][0],
        nodes_with_signal=Q("select count(*) from gkg.node_city_attr")[0][0])


def _snap_table(src_sql, out, target):
    """Snap points (id, lon, lat) to the nearest graph segment or intersection node within SNAP_M."""
    tbl = ("(select e.eid, ST_Transform(s.geom, 3310) g from gkg.road_segment s join gkg.entity e "
           "on e.geofence_id=s.geofence_id and e.urn=s.urn where s.geofence_id='%s')" % G) if target == "seg" else \
          ("(select e.eid, ST_Transform(n.geom, 3310) g from gkg.intersection_node n join gkg.entity e "
           "on e.geofence_id=n.geofence_id and e.urn=n.urn where n.geofence_id='%s' and n.node_kind='intersection')" % G)
    X(f"drop table if exists {W}._t_{target}; create table {W}._t_{target} as select * from {tbl} t")
    X(f"create index on {W}._t_{target} using gist (g); analyze {W}._t_{target}")
    X(f"drop table if exists {W}.{out}")
    X(f"""create table {W}.{out} as select p.*, k.eid place, k.d from (
          select x.*, ST_Transform(ST_SetSRID(ST_MakePoint(x.lon, x.lat), 4326), 3310) pg from ({src_sql}) x
          where x.lon is not null and x.lat is not null and x.lon <> 0) p
          left join lateral (select t.eid, ST_Distance(t.g, p.pg) d from {W}._t_{target} t where ST_DWithin(t.g, p.pg, {SNAP_M})
                             order by t.g <-> p.pg limit 1) k on true""")


def _counts(kind, rows_sql, origin, src_key, precision):
    """rows_sql returns (category, place eid, month date, hour or null, dow or null, n). Loads entities and measured values."""
    X("delete from gkg.edge where subj in (select eid from gkg.measured_value where kind=%(k)s)", {"k": kind})
    X("delete from gkg.entity where eid in (select eid from gkg.measured_value where kind=%(k)s)", {"k": kind})
    X("delete from gkg.measured_value where kind=%(k)s", {"k": kind})
    X(f"drop table if exists _u; create temporary table _u as select a.*, p.urn place_urn, "
      f"'urn:route-event-kg:IncidentCount:{origin}:'||a.category||':'||to_char(a.m,'YYYY-MM')||':h'||coalesce(a.h::text,'all')"
      f"||':d'||coalesce(a.dow::text,'all')||':'||p.urn urn from ({rows_sql}) a(category, place, m, h, dow, n) "
      f"join gkg.entity p on p.eid=a.place")
    X("""insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, %(g)s, 'reo:IncidentCount', %(s)s from _u""",
      {"g": G, "s": "reo:" + kind})
    X("""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end,
          procedure, source_table, source_eid, crash_derived, count_hour, count_dow, category, origin, location_precision)
          select e.eid, %(k)s, u.place, 'reo:'||u.category, u.n, 'incidents', u.m, (u.m + interval '1 month - 1 day')::date,
                 'reo:PROC_MONTHLY_INCIDENT_COUNT', %(ds)s, d.eid, false, u.h, u.dow, 'reo:'||u.category, 'reo:'||%(o)s, %(p)s
          from _u u join gkg.entity e on e.geofence_id=%(g)s and e.urn=u.urn join gkg.entity d on d.geofence_id=%(g)s and d.urn=%(su)s""",
      {"k": kind, "ds": DS[src_key], "o": origin, "p": precision, "g": G, "su": src_urn(src_key)})
    return Q("select category, count(*), sum(value)::bigint from gkg.measured_value where kind=%(k)s group by 1", {"k": kind})


def step_cameras():
    _snap_table(f"""select site_id, location, date::date dt, (coalesce(nullif(issued_citations,''),'0')::numeric +
                    coalesce(nullif(issued_warnings,''),'0')::numeric) n, nullif(longitude,'')::float8 lon, nullif(latitude,'')::float8 lat
                    from {W}.ase""", "ase_s", "seg")
    a = _counts("camera_count_speed", f"""select 'NC_SPEEDING', place, date_trunc('month', dt)::date, null::smallint,
                 extract(isodow from dt)::smallint, sum(n) from {W}.ase_s where place is not null group by 2,3,5""",
                "ORIGIN_AUTOMATED_ENFORCEMENT", "ase", "camera location, nearest segment")
    _snap_table(f"""select intersection, month::date dt, nullif(count,'')::numeric n,
                    (point::json->'coordinates'->>0)::float8 lon, (point::json->'coordinates'->>1)::float8 lat from {W}.redlight""",
                "red_s", "node")
    b = _counts("camera_count_redlight", f"""select 'NC_RED_LIGHT', place, date_trunc('month', dt)::date, null::smallint,
                 null::smallint, sum(n) from {W}.red_s where place is not null group by 2,3""",
                "ORIGIN_AUTOMATED_ENFORCEMENT", "redlight", "camera intersection, nearest node")
    log(step="cameras", speed=a, red_light=b,
        unplaced=dict(speed=Q(f"select count(distinct site_id) from {W}.ase_s where place is null")[0][0],
                      red=Q(f"select count(distinct intersection) from {W}.red_s where place is null")[0][0]))


def step_workzones():
    X("delete from gkg.edge where subj in (select eid from gkg.entity where geofence_id=%(g)s and src='uko:work_zone')", {"g": G})
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind='work_zone'", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and src='uko:work_zone'", {"g": G})
    segmap = {}
    for c, e in Q("select cnn, seg_eid from gkg.cnn_segment_map"):
        segmap.setdefault(c, []).append(e)
    aux, places, unplaced = [], [], {"closures": 0, "permits": 0}
    for k, sql in (("closures", f"select case_num, type, start_date, end_date, cnn, veh_imp from {W}.closures"),
                   ("permits", f"select permit_number, permit_type, permit_start_date, permit_end_date, cnn, null from {W}.permits")):
        seen = set()
        for pid, typ, sd, ed, c, imp in Q(sql):
            c = cnn(c)
            key = (pid, c)
            if key in seen:
                continue
            seen.add(key)
            tg = segmap.get(c, [])
            if not tg:
                unplaced[k] += 1
                continue
            u = f"{U}WorkZone:sf:{DS[k]}:{pid}:{c}"
            aux.append((u, dict(source=k, dataset=DS[k], workZonePurpose=typ, workZoneStart=iso_date(sd), workZoneEnd=iso_date(ed),
                                vehicle_impact=imp, cnn=c, record_id=pid)))
            places += [(u, e) for e in tg]
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, _ in aux:
            cp.write_row((u, G, "uko:WorkZone", "uko:work_zone"))
    with B.conn.cursor().copy("copy gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom) from stdin") as cp:
        for u, pr in aux:
            cp.write_row((G, u, "uko:WorkZone", "work_zone", pr["workZonePurpose"], json.dumps(pr), None))
    X(f"drop table if exists {W}.wz_place; create table {W}.wz_place (urn text, place_eid bigint)")
    with B.conn.cursor().copy(f"copy {W}.wz_place from stdin") as cp:
        for u, e in places:
            cp.write_row((u, e))
    log(step="workzones", loaded=len(aux), places=len(places), unplaced=unplaced,
        by_purpose=Q("select props->>'workZonePurpose', count(*) from gkg.aux_entity where geofence_id=%(g)s and kind='work_zone' group by 1 order by 2 desc", {"g": G}))


def step_requests():
    case = " ".join(f"when {cond} then '{cat}'" for cat, cond in REQUEST_RULES)
    _snap_table(f"""select requested_datetime::timestamp dt, case {case} end category,
                    nullif(long,'')::float8 lon, nullif(lat,'')::float8 lat
                    from (select requested_datetime, lower(service_name) n, lower(coalesce(service_subtype,'')) s, lat, long
                          from {W}.requests) r""", "req_s", "seg")
    r = _counts("service_request_count", f"""select category, place, date_trunc('month', dt)::date, extract(hour from dt)::smallint,
                 extract(isodow from dt)::smallint, count(*) from {W}.req_s where place is not null and category is not null
                 and dt < '2026-11-01' group by 1,2,3,4,5""", "ORIGIN_SERVICE_REQUEST", "requests", "reported location, nearest segment")
    log(step="requests", counts=r, rows=Q(f"""select count(*), count(place), count(category) from {W}.req_s""")[0],
        unmatched_category=Q(f"select count(*) from {W}.req_s where category is null")[0][0])


def step_edges():
    rels = ["uko:countermeasureType", "uko:countermeasureOn", "uko:hasControlType", "uko:bikewayClass", "uko:workZoneOn",
            "uko:valueSource", "reo:countCategory", "reo:countPlace", "reo:recordOrigin", "reo:countDayOfWeek", "sosa:usedProcedure"]
    for c in rels:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    a = "gkg.aux_entity a join gkg.entity s on s.geofence_id=a.geofence_id and s.urn=a.urn"
    edges("uko:countermeasureType", *sm, f"""select s.eid, o.eid, null::real from {a} join gkg.entity o on o.geofence_id='{G}'
          and o.urn='urn:urban-kg:'||(a.props->>'countermeasureType') where a.geofence_id='{G}' and a.kind='countermeasure'""")
    edges("uko:countermeasureOn", *sm, f"""select s.eid, x.place_eid, null::real from {W}.cm_place x
          join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn""")
    edges("uko:workZoneOn", *sm, f"""select s.eid, x.place_eid, null::real from {W}.wz_place x
          join gkg.entity s on s.geofence_id='{G}' and s.urn=x.urn""")
    edges("uko:hasControlType", *sm, f"""select n.node_eid, o.eid, null::real from gkg.node_city_attr n
          join gkg.entity o on o.geofence_id='{G}' and o.urn='urn:urban-kg:CONTROL_SIGNAL'""")
    edges("uko:bikewayClass", *sm, f"""select a.seg_eid, o.eid, null::real from gkg.segment_city_attr a
          cross join lateral unnest(a.bikeway_classes) c(v) join gkg.entity o on o.geofence_id='{G}'
          and o.urn='urn:urban-kg:BIKEWAY_CLASS_'||c.v""")
    edges("uko:valueSource", *sm, f"""select s.eid, d.eid, null::real from {a} join gkg.entity d on d.geofence_id='{G}'
          and d.urn='urn:urban-kg:DataSource:datasf-'||(a.props->>'dataset') where a.geofence_id='{G}' and a.kind in ('countermeasure','work_zone')""")
    kinds = "('camera_count_speed','camera_count_redlight','service_request_count')"
    j = f"join gkg.entity i on i.geofence_id='{G}' and i.urn="
    edges("reo:countCategory", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'urn:route-event-kg:'||substr(v.category, 5) where v.kind in {kinds}")
    edges("reo:countPlace", *sm, f"select eid, feature_eid, null::real from gkg.measured_value where kind in {kinds}")
    edges("reo:recordOrigin", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'urn:route-event-kg:'||substr(v.origin, 5) where v.kind in {kinds}")
    dows = "array['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY']"
    edges("reo:countDayOfWeek", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'urn:route-event-kg:DOW_'||({dows})[v.count_dow] where v.kind in {kinds} and v.count_dow is not null")
    edges("uko:valueSource", *sm, f"select eid, source_eid, null::real from gkg.measured_value where kind in {kinds}")
    edges("sosa:usedProcedure", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}'urn:route-event-kg:PROC_MONTHLY_INCIDENT_COUNT' where v.kind in {kinds}")
    sub = (f"(select eid from gkg.entity where geofence_id='{G}' and src in ('uko:countermeasure','uko:work_zone') "
           f"union select eid from gkg.measured_value where kind in {kinds} union select node_eid from gkg.node_city_attr "
           f"union select seg_eid from gkg.segment_city_attr where bikeway_classes is not null)")
    removed = {}
    for c in rels:
        r = B.rid(c)
        dom, rng = Q("select domain_classes, range_classes from gkg.relation_type where rid=%(r)s", {"r": r})[0]
        for side, cls in (("subj", dom), ("obj", rng)):
            if not cls:
                continue
            bad = B.conn.execute(f"""delete from gkg.edge x where x.rid=%(r)s and x.pid in (select pid from gkg.provenance
                     where source=%(s)s) and not exists (select 1 from gkg.entity e join gkg.class_closure k on k.uko_class=e.uko_class
                     where e.eid=x.{side} and k.ancestor = any(%(c)s))""", {"r": r, "s": EDGE_SRC, "c": list(cls)}).rowcount
            if bad:
                removed[f"{c} {side}"] = bad
                X("insert into gkg.edge_rejected (rid, reason, n) values (%(r)s, %(w)s, %(n)s)",
                  {"r": r, "w": ("domain" if side == "subj" else "range") + " (city datasets)", "n": bad})
    log(step="edges", removed=removed)


def step_check():
    o = {"parameters": dict(snap_m=SNAP_M, window=[WINDOW_START, WINDOW_END], permit_types=PERMIT_TYPES, permit_ok=PERMIT_OK,
                            signal_types=SIGNAL_TYPES, request_rules=REQUEST_RULES)}
    o["countermeasures_by_type"] = dict(Q(f"select props->>'countermeasureType', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='countermeasure' group by 1"))
    o["countermeasures_by_source"] = dict(Q(f"select props->>'source', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='countermeasure' group by 1"))
    o["countermeasures_with_date"] = Q(f"select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='countermeasure' and props->>'installDate' is not null")[0][0]
    o["segment_attrs"] = dict(zip(["mapped_segments", "city_speed_limit", "school_zone", "pci", "bikeway"], Q(
        "select count(*), count(city_speed_limit_mph), count(school_zone_limit_mph), count(pci), count(bikeway_classes) from gkg.segment_city_attr")[0]))
    o["signal_nodes"] = Q("select count(*) from gkg.node_city_attr")[0][0]
    o["work_zones_by_source"] = dict(Q(f"select props->>'source', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='work_zone' group by 1"))
    o["counts"] = [dict(kind=k, category=c, entities=n, total=int(s)) for k, c, n, s in Q("""select kind, category, count(*), sum(value)
        from gkg.measured_value where kind in ('camera_count_speed','camera_count_redlight','service_request_count') group by 1,2 order by 1,2""")]
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
        where p.source=%(s)s group by 1 order by 1""", {"s": EDGE_SRC}))
    json.dump(o, open(f"citydata-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"individuals": step_individuals, "download": step_download, "countermeasures": step_countermeasures,
         "segattrs": step_segattrs, "signals": step_signals, "cameras": step_cameras, "workzones": step_workzones,
         "requests": step_requests, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
