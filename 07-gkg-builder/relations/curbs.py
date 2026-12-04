"""San Francisco curb zones, parking meters, curb policies and curb rules (UKO 15.9.0, design note O8).

python -m relations.curbs STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps, in order: schema individuals download snap load edges check

Source: the ontology audit chat's relay of November 30, 2026 (docs/relay-uko-curbs-o8.md and
docs/ontology-design-note-o8-curbs.md on branch ontology-audit, commit b2b395f), approved by Evangelos at 13:03 Pacific.

Rules taken from the relay:
- Sources on data.sf.gov, all under Open Data Commons PDDL 1.0: parking regulations hi6h-neyh (loaded despite the
  city's accuracy warning, which goes on the uko:DataSource), parking meters 8vzz-qzz9 (active_meter_flag M or T,
  on-street only) and meter policies qq7v-hds4. Blue Curb Spaces g69s-9jxr is not loaded by this version (see
  BLUE_NOTE). The SFMTA Digital Curb is not loaded.
- Each metered space becomes one curb zone of 6 m on the nearest road segment and side; the assumption is recorded
  on the meters' uko:DataSource. Each blockface line becomes a curb zone on the segment it overlaps most.
- Each distinct schedule is stored once as a uko:CurbPolicy. Schedule types: OP -> priced parking rule, FREE ->
  unpriced parking rule, TOW -> tow-away rule; PRE and ALT stay unmapped and are counted, with examples.
- Past policies stay with their dates. San Francisco only. Snap failures are reported per tract.

Parameters this loader sets (recorded in the check report, not in the relay):
- Segments eligible for curbs: road_classification in ELIGIBLE (no motorways, service roads, tracks or unknown).
- A meter snaps to the nearest eligible segment within METER_SNAP_M; a blockface to the eligible segment within
  BLOCKFACE_SNAP_M that holds the longest part of the blockface within that distance.
- Side of street: the sign of the cross product of the segment's direction at the nearest point and the vector to
  the meter point (or the blockface midpoint); "left" when positive. A blockface whose midpoint lies within
  SIDE_MIN_M of the segment gets no side.
- Regulations: each row becomes one policy with rules from REG_MAP; rows that share a geometry share one zone.
- Rules whose end time is earlier than their start time run past midnight into the next day.
- No curb color is set on meter or blockface zones: the sources do not state the curb's paint (Evangelos, 2026-11-30
  17:45).
- Meter cap colors (Evangelos, 2026-11-30 17:45, following SFMTA's published definition, sfmta.com/Meters: "Red and
  yellow meters are designated for commercial loading; yellow for all commercial vehicles and red for vehicles with six
  or more wheels"): the priced (OP) rule of a yellow-cap or red-cap meter is ACT_LOADING_GOODS for USER_COMMERCIAL.
  Every other meter rule keeps no user class; other cap colors are recorded on the meter only.
- Blue Curb Spaces is not loaded (Evangelos, 2026-11-30 17:45).
- Factor 10 (step f10): "the main business district" is the 2020 census tracts that DataSF assigns to the Analysis
  Neighborhood "Financial District/South Beach" (sevw-6tgi; Evangelos, 2026-11-30 17:45). The median weekday noon
  rate uses priced general-parking rules (ACT_PARKING with a rate) of policies in force on the run date, one value per
  meter and weekday (Monday to Friday) at 12:00; loading meters are left out because their price is not a parking
  price.
- Metered curb share (step f10share; denominator approved by Evangelos, 2026-12-04 07:37): metered curb length (6 m
  per snapped meter, every cap color, assigned to the tract that contains the meter point) divided by total curb
  length, taken as twice the length of the eligible road segments inside the area (both sides of every street;
  segments split at tract boundaries).
Distances in EPSG:3310 (California Albers).
"""
import hashlib, json, re, sys, time, urllib.parse, urllib.request
from datetime import date

from relations import build as B
from relations.build import X, Q, log, edges

G = "us-ca-san-francisco"
API = "https://data.sf.gov/resource/"
W = "gkg_curbwork"
PAGE = 50000
U = "urn:urban-kg:"
REO = "urn:route-event-kg:"
ELIGIBLE = ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "trunk")
METER_SNAP_M = 30.0
BLOCKFACE_SNAP_M = 20.0
SIDE_MIN_M = 1.0
SPACE_M = 6.0
TODAY = date.today().isoformat()

WARN_REGS = ("City and County of San Francisco, dataset description (read 2026-11-30): \"This dataset has not been "
             "comprehensively updated or vetted for accuracy. Dataset does not include color curb regulations such as "
             "loading zones or blue zones.\" Loaded by Evangelos's decision of 2026-11-30.")
WARN_METERS = ("Each metered space is stored as one curb zone 6 m long, centered on the meter's nearest point on the road "
               "segment (design note O8; 6 m is the typical space length, not a measured length).")
WARN_POL = ("DataSF does not define the schedule types; OP, FREE and TOW were mapped by design note O8, PRE and ALT are "
            "not loaded. The extract holds mostly schedules that start in 2026, so rate history is short.")
BLUE_NOTE = ("Blue Curb Spaces (g69s-9jxr) is PDDL 1.0 but is a sign inventory: 4,021 of 5,244 rows have status PI, "
             "about 450 legends are time-limit signs, and spacelength is blank for 5,023 rows. Its filter awaits approval.")

SOURCES = {
    "regs": dict(ds="hi6h-neyh", name="DataSF Parking regulations (except non-metered color curb) (hi6h-neyh), Open Data Commons PDDL 1.0",
                 note=WARN_REGS, precision="blockface line"),
    "meters": dict(ds="8vzz-qzz9", name="DataSF Parking Meters (8vzz-qzz9), Open Data Commons PDDL 1.0",
                   note=WARN_METERS, precision="meter point, snapped to the nearest segment"),
    "policies": dict(ds="qq7v-hds4", name="DataSF Meter Policies (qq7v-hds4), Open Data Commons PDDL 1.0",
                     note=WARN_POL, precision=None),
}
COLORS = ["CURB_WHITE", "CURB_YELLOW", "CURB_GREEN", "CURB_RED", "CURB_BLUE", "CURB_UNPAINTED"]
ACTS = ["ACT_PARKING", "ACT_LOADING_PASSENGERS", "ACT_LOADING_GOODS", "ACT_NO_STOPPING", "ACT_NO_PARKING", "ACT_TOW_AWAY"]
USERS = ["USER_ANY", "USER_COMMERCIAL", "USER_PERMIT_HOLDER", "USER_ACCESSIBLE_PLACARD", "USER_TAXI", "USER_BUS",
         "USER_MOTORCYCLE", "USER_GOVERNMENT_PERMIT", "USER_OVERSIZED_VEHICLE"]
DOW = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
COMMERCIAL_CAPS = ("Yellow", "Red")
NBHD = "Financial District/South Beach"
POL_DOW = {"Mo": 1, "Tu": 2, "We": 3, "Th": 4, "Fr": 5, "Sa": 6, "Su": 7}

# Regulation label (lower case) -> list of rule templates. "limit" takes hrlimit; "permit" adds a permit-holder rule
# when the row names permit areas and its exception text exempts permit holders.
REG_MAP = {
    "time limited": [dict(act="ACT_PARKING", user="USER_ANY", limit=True)],
    "no oversized vehicles": [dict(act="ACT_NO_PARKING", user="USER_OVERSIZED_VEHICLE", stay=0)],
    "no parking any time": [dict(act="ACT_NO_PARKING", user="USER_ANY", stay=0, allday=True)],
    "no parking anytime": [dict(act="ACT_NO_PARKING", user="USER_ANY", stay=0, allday=True)],
    "limited no parking": [dict(act="ACT_NO_PARKING", user="USER_ANY", stay=0)],
    "no overnight parking": [dict(act="ACT_NO_PARKING", user="USER_ANY", stay=0)],
    "no stopping": [dict(act="ACT_NO_STOPPING", user="USER_ANY", stay=0)],
    "government permit": [dict(act="ACT_PARKING", user="USER_GOVERNMENT_PERMIT")],
    "pay or permit": [],
    "paid + permit": [],
}
PERMIT_EXEMPT = re.compile(r"RPP holders are exempt", re.I)


def soda(ds, params, tries=6):
    url = API + ds + ".json?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=300) as r:
                return json.load(r)
        except Exception as e:
            log(step="soda_retry", ds=ds, attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit(f"DataSF request failed after {tries} tries: {ds} {params}")


def pages(ds, select, where=None):
    off = 0
    while True:
        p = {"$select": select, "$order": ":id", "$limit": PAGE, "$offset": off}
        if where:
            p["$where"] = where
        page = soda(ds, p)
        yield from page
        if len(page) < PAGE:
            return
        off += PAGE


def h(*parts):
    return hashlib.md5(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def ent(urn_, cls, src):
    X("insert into gkg.entity (urn, geofence_id, uko_class, src) values (%(u)s,%(g)s,%(c)s,%(s)s) "
      "on conflict (geofence_id, urn) do update set uko_class=excluded.uko_class", {"u": urn_, "g": G, "c": cls, "s": src})


def hhmm(s):
    """'4:30' -> '04:30'; '800' or '0800' -> '08:00'; '2400' -> '24:00'. None when unreadable."""
    s = (s or "").strip()
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", s) or re.fullmatch(r"(\d{1,2})(\d{2})", s)
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    return f"{hh:02d}:{mm:02d}" if hh <= 24 and mm < 60 else None


# --------------------------------------------------------------------------- steps

def step_schema():
    X(f"create schema if not exists {W}")
    X(f"""create table if not exists {W}.regs (objectid text, regulation text, days text, hours text, hrlimit text,
          rpparea1 text, rpparea2 text, rpparea3 text, exceptions text, enacted text, mtab_date text, length_ft text,
          gj text, geom geometry(MultiLineString, 4326))""")
    X(f"""create table if not exists {W}.meters (post_id text, parking_space_id text, cap_color text, flag text,
          onoff text, jurisdiction text, blockface_id text, ctrln_id text, geom geometry(Point, 4326))""")
    X(f"""create table if not exists {W}.pol (startdate date, enddate date, postid text, space text, dow text,
          starttime text, endtime text, stype text, rate numeric, limit_min integer)""")
    X(f"create table if not exists {W}.tally (src text, rule text, n bigint)")


def step_individuals():
    for c in COLORS:
        ent(U + c, "uko:CurbColor", "uko_individual")
    for a in ACTS:
        ent(U + a, "uko:CurbActivity", "uko_individual")
    for u in USERS:
        ent(U + u, "uko:CurbUserClass", "uko_individual")
    for d in DOW:
        ent(REO + "DOW_" + d, "reo:DayOfWeek", "reo_individual")
    for v in ("VAR_METERED_CURB_SHARE", "VAR_MEDIAN_WEEKDAY_NOON_METER_RATE"):
        ent(U + v, "uko:PlaceVariable", "uko_individual")
    for k, s in SOURCES.items():
        u = f"{U}DataSource:datasf-{s['ds']}"
        props = {"dataset": s["ds"], "licence": "Open Data Commons PDDL 1.0", "downloaded": TODAY,
                 "sourceQualityNote": s["note"]}
        X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
          "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
          {"g": G, "u": u, "n": s["name"], "p": json.dumps(props)})
        ent(u, "uko:DataSource", "aux:data_source")
    log(step="individuals", colors=len(COLORS), activities=len(ACTS), user_classes=len(USERS), sources=len(SOURCES))


def _tally(src, rule, n):
    X(f"insert into {W}.tally values (%(s)s,%(r)s,%(n)s)", {"s": src, "r": rule, "n": int(n)})


def download_regs():
    X(f"truncate {W}.regs"); X(f"delete from {W}.tally where src='regs'")
    rows = []
    for r in pages("hi6h-neyh", "objectid,regulation,days,hours,hrlimit,rpparea1,rpparea2,rpparea3,exceptions,enacted,"
                                "mtab_date,length_ft,shape"):
        g = r.get("shape")
        rows.append((r.get("objectid"), r.get("regulation"), r.get("days"), r.get("hours"), r.get("hrlimit"),
                     r.get("rpparea1"), r.get("rpparea2"), r.get("rpparea3"), r.get("exceptions"), r.get("enacted"),
                     r.get("mtab_date"), r.get("length_ft"), json.dumps(g) if g else None))
    with B.conn.cursor().copy(f"copy {W}.regs (objectid, regulation, days, hours, hrlimit, rpparea1, rpparea2, rpparea3, "
                              f"exceptions, enacted, mtab_date, length_ft, gj) from stdin") as cp:
        for r in rows:
            cp.write_row(r)
    X(f"update {W}.regs set geom = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(gj), 4326)) where gj is not null")
    _tally("regs", "rows downloaded", len(rows))
    _tally("regs", "rows without geometry", Q(f"select count(*) from {W}.regs where geom is null")[0][0])
    log(step="download", src="regs", rows=len(rows))


def download_meters():
    X(f"truncate {W}.meters"); X(f"delete from {W}.tally where src='meters'")
    tot = int(soda("8vzz-qzz9", {"$select": "count(*) as n"})[0]["n"])
    n = 0
    with B.conn.cursor().copy(f"copy {W}.meters (post_id, parking_space_id, cap_color, flag, onoff, jurisdiction, "
                              f"blockface_id, ctrln_id, geom) from stdin") as cp:
        for r in pages("8vzz-qzz9", "post_id,parking_space_id,cap_color,active_meter_flag,on_offstreet_type,jurisdiction,"
                                    "blockface_id,street_seg_ctrln_id,longitude,latitude",
                       "active_meter_flag in ('M','T') and on_offstreet_type='ON'"):
            lon, lat = r.get("longitude"), r.get("latitude")
            gw = f"SRID=4326;POINT({float(lon)} {float(lat)})" if lon and lat and float(lon) != 0 and float(lat) != 0 else None
            cp.write_row((r.get("post_id"), r.get("parking_space_id"), r.get("cap_color"), r.get("active_meter_flag"),
                          r.get("on_offstreet_type"), r.get("jurisdiction"), r.get("blockface_id"),
                          r.get("street_seg_ctrln_id"), gw))
            n += 1
    _tally("meters", "rows in the dataset", tot)
    _tally("meters", "rows kept (flag M or T, on-street)", n)
    _tally("meters", "kept rows without a location", Q(f"select count(*) from {W}.meters where geom is null")[0][0])
    log(step="download", src="meters", total=tot, kept=n)


def download_policies():
    X(f"truncate {W}.pol"); X(f"delete from {W}.tally where src='policies'")
    n = 0
    with B.conn.cursor().copy(f"copy {W}.pol (startdate, enddate, postid, space, dow, starttime, endtime, stype, rate, "
                              f"limit_min) from stdin") as cp:
        for r in pages("qq7v-hds4", "startdate,enddate,postid,parkingspaceid,dayofweek,starttime,endtime,scheduletype,"
                                    "hourlyrate,timelimitminutes"):
            cp.write_row(((r.get("startdate") or "")[:10] or None, (r.get("enddate") or "")[:10] or None, r.get("postid"),
                          r.get("parkingspaceid"), r.get("dayofweek"), r.get("starttime"), r.get("endtime"),
                          r.get("scheduletype"), r.get("hourlyrate"),
                          int(float(r["timelimitminutes"])) if r.get("timelimitminutes") else None))
            n += 1
    _tally("policies", "rows downloaded", n)
    log(step="download", src="policies", rows=n)


def step_download():
    for which in (sys.argv[2:] or ["regs", "meters", "policies"]):
        {"regs": download_regs, "meters": download_meters, "policies": download_policies}[which]()


def step_snap():
    """Snap meters and blockfaces to eligible segments; tally rows outside San Francisco and snap failures by tract."""
    X(f"drop table if exists {W}.segs; drop table if exists {W}.msnap; drop table if exists {W}.bf; drop table if exists {W}.bsnap")
    X(f"delete from {W}.tally where rule in ('kept rows outside San Francisco', 'blockface geometries', "
      f"'blockface geometries outside San Francisco')")
    X(f"""create table {W}.segs as select e.eid, s.urn, ST_Transform(s.geom, 3310) g from gkg.road_segment s
          join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
          where s.geofence_id=%(g)s and s.road_classification = any(%(c)s)""", {"g": G, "c": list(ELIGIBLE)})
    X(f"create index on {W}.segs using gist (g); analyze {W}.segs")
    X(f"""create temporary table _city as select ST_Buffer(ST_Transform(core, 3310), 50) c from gkg.geofence where geofence_id='{G}'""")
    X(f"""create temporary table _tract as select c.geoid, ST_Transform(c.geom, 3310) g from gkg.census_tract c
          where c.geofence_id='{G}' and c.geoid like '06075%%'""")
    X("create index on _tract using gist (g)")
    # meters
    X(f"""create table {W}.msnap as
          with m as (select distinct on (m.post_id) m.*, ST_Transform(m.geom, 3310) p
                     from {W}.meters m where m.geom is not null and m.post_id is not null order by m.post_id, m.flag),
          inside as (select m.* from m, _city where ST_Intersects(m.p, _city.c))
          select i.post_id, i.parking_space_id, i.cap_color, i.flag, i.p, k.eid seg, k.g sg, k.d,
                 (select t.geoid from _tract t where ST_Intersects(t.g, i.p) limit 1) geoid
          from inside i left join lateral (
              select s.eid, s.g, ST_Distance(s.g, i.p) d from {W}.segs s
              where ST_DWithin(s.g, i.p, {METER_SNAP_M}) order by s.g <-> i.p limit 1) k on true""")
    _tally("meters", "kept rows outside San Francisco",
           Q(f"select count(*) from {W}.meters where geom is not null")[0][0] - Q(f"select count(*) from {W}.msnap")[0][0])
    X(f"""alter table {W}.msnap add column f double precision, add column side text, add column zg geometry(LineString, 3310)""")
    X(f"""update {W}.msnap set f = ST_LineLocatePoint(sg, p) where seg is not null""")
    X(f"""update {W}.msnap set
          side = case when ((ST_X(b) - ST_X(a)) * (ST_Y(p) - ST_Y(a)) - (ST_Y(b) - ST_Y(a)) * (ST_X(p) - ST_X(a))) > 0
                      then 'left' else 'right' end,
          zg = ST_LineSubstring(sg, greatest(f - {SPACE_M / 2} / ST_Length(sg), 0), least(f + {SPACE_M / 2} / ST_Length(sg), 1))
          from (select post_id k, ST_LineInterpolatePoint(sg, greatest(f - 1.0 / ST_Length(sg), 0)) a,
                       ST_LineInterpolatePoint(sg, least(f + 1.0 / ST_Length(sg), 1)) b from {W}.msnap where seg is not null) x
          where x.k = {W}.msnap.post_id and {W}.msnap.seg is not null""")
    # blockfaces: rows with the same geometry share one zone
    X(f"""create table {W}.bf as select md5(ST_AsEWKB(geom)::text) gk, array_agg(objectid order by objectid) objectids,
          ST_Transform(min(geom), 3310) g from {W}.regs where geom is not null group by 1""")
    X(f"""create temporary table _bfin as select b.* from {W}.bf b, _city where ST_Intersects(b.g, _city.c)""")
    _tally("regs", "blockface geometries", Q(f"select count(*) from {W}.bf")[0][0])
    _tally("regs", "blockface geometries outside San Francisco",
           Q(f"select count(*) from {W}.bf")[0][0] - Q("select count(*) from _bfin")[0][0])
    X(f"""create table {W}.bsnap as
          select b.gk, b.objectids, b.g, k.eid seg, k.g sg, k.overlap, ST_ClosestPoint(b.g, ST_Centroid(b.g)) mid,
                 (select t.geoid from _tract t where ST_Intersects(t.g, ST_ClosestPoint(b.g, ST_Centroid(b.g))) limit 1) geoid
          from _bfin b left join lateral (
              select s.eid, s.g, ST_Length(ST_Intersection(b.g, ST_Buffer(s.g, {BLOCKFACE_SNAP_M}))) overlap
              from {W}.segs s where ST_DWithin(s.g, b.g, {BLOCKFACE_SNAP_M})
              order by 3 desc, ST_HausdorffDistance(s.g, b.g) limit 1) k on true""")
    X(f"""update {W}.bsnap set seg = null where overlap = 0""")
    X(f"""alter table {W}.bsnap add column side text, add column d double precision""")
    X(f"""update {W}.bsnap set d = ST_Distance(sg, mid) where seg is not null""")
    X(f"""update {W}.bsnap set side = case when x.cr > 0 then 'left' else 'right' end
          from (select gk, (ST_X(b) - ST_X(a)) * (ST_Y(mid) - ST_Y(a)) - (ST_Y(b) - ST_Y(a)) * (ST_X(mid) - ST_X(a)) cr from (
                select gk, mid, ST_LineInterpolatePoint(sg, greatest(f - 1.0 / ST_Length(sg), 0)) a,
                       ST_LineInterpolatePoint(sg, least(f + 1.0 / ST_Length(sg), 1)) b
                from (select gk, mid, sg, ST_LineLocatePoint(sg, mid) f from {W}.bsnap where seg is not null) y) z) x
          where x.gk = {W}.bsnap.gk and {W}.bsnap.d >= {SIDE_MIN_M}""")
    r = Q(f"""select count(*), count(seg), round(percentile_cont(0.5) within group (order by d)::numeric, 1),
              round(percentile_cont(0.95) within group (order by d)::numeric, 1) from {W}.msnap""")[0]
    r2 = Q(f"""select count(*), count(seg), count(side), round(percentile_cont(0.5) within group (order by d)::numeric, 1)
               from {W}.bsnap""")[0]
    log(step="snap", meters=dict(inside=r[0], snapped=r[1], d50_m=r[2], d95_m=r[3]),
        blockfaces=dict(inside=r2[0], snapped=r2[1], with_side=r2[2], d50_m=r2[3]))


def _reg_rules(row):
    """Rules for one regulations row, plus a reason when the row cannot be mapped."""
    reg, days, hours, hrl, a1, a2, a3, exc = row
    key = (reg or "").strip().lower()
    if key not in REG_MAP:
        return None, f"regulation not mapped: {reg!r}"
    d = (days or "").strip().upper().replace(" ", "")
    dayset = {"M-F": [1, 2, 3, 4, 5], "M-SA": [1, 2, 3, 4, 5, 6], "M-S": [1, 2, 3, 4, 5, 6], "M-SU": [1, 2, 3, 4, 5, 6, 7],
              "M,TH": [1, 4], "SA": [6]}.get(d)
    hm = re.fullmatch(r"(\d{1,4})-(\d{1,4})", (hours or "").replace(" ", ""))
    start, end = (hhmm(hm.group(1)), hhmm(hm.group(2))) if hm else (None, None)
    if start == "24:00":
        start = "00:00"
    areas = [x.strip() for x in (a1, a2, a3) if x and x.strip() and x.strip() != "0"]
    out = []
    for t in REG_MAP[key]:
        dd, s, e = dayset, start, end
        if t.get("allday"):
            dd, s, e = dayset or [1, 2, 3, 4, 5, 6, 7], s or "00:00", e or "24:00"
        if s == e == "00:00":
            s, e = (s, "24:00") if t.get("allday") else (None, None)
        if not dd or not s or not e:
            return None, "no readable days or hours"
        r = dict(act=t["act"], users=[t["user"]], days=dd, start=s, end=e, rate=None, permit=[])
        if "stay" in t:
            r["stay"] = t["stay"]
        elif t.get("limit"):
            try:
                v = float(hrl)
            except (TypeError, ValueError):
                v = 0
            if v <= 0:
                return None, "time limit missing or zero"
            r["stay"] = int(round(v * 60))
        else:
            r["stay"] = None
        out.append(r)
        if t.get("limit") and areas and PERMIT_EXEMPT.search(exc or ""):
            out.append(dict(act="ACT_PARKING", users=["USER_PERMIT_HOLDER"], days=dd, start=s, end=e, rate=None,
                            permit=areas, stay=None))
    if key in ("pay or permit", "paid + permit"):
        if not areas:
            return None, "permit areas missing"
        out.append(dict(act="ACT_PARKING", users=["USER_PERMIT_HOLDER"], days=None, start=None, end=None, rate=None,
                        permit=areas, stay=None))
        if not dayset or not start or not end:
            return None, "no readable days or hours"
        out[-1].update(days=dayset, start=start, end=end)
    return out, None


def _reg_dates(enacted, mtab):
    """(valid_from, enacted_by). The MTA Board date in mtab_date is stored as local midnight minus the UTC offset, so
    its UTC date is the meeting date. 'enacted' gives a full date (M/D/YYYY) or only a month; a month alone is kept in
    the enacted-by text and gives no start date."""
    if mtab:
        from datetime import datetime
        d = datetime.fromisoformat(mtab.replace(" ", "T"))
        from datetime import timezone
        return d.astimezone(timezone.utc).date().isoformat(), f"MTA Board, {d.astimezone(timezone.utc).date().isoformat()}"
    e = (enacted or "").strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})", e)
    if m:
        y = int(m.group(3)); y = y + 2000 if y < 100 else y
        return f"{y:04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}", f"enacted {e}"
    if e and e.lower() != "unknown":
        return None, f"enacted {e}"
    return None, None


def _rule_urn(r):
    k = h(r["act"], sorted(r["users"]) if r["users"] else None, sorted(r["days"]), r["start"], r["end"],
          str(r["rate"]) if r["rate"] is not None else None, r["stay"], sorted(r["permit"]))
    return f"{U}CurbRule:sf:{k}"


def step_load():
    """Entities and properties for zones, meters, policies and rules (aux_entity props hold the datatype values)."""
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind in ('curb_zone','parking_meter','curb_policy','curb_rule')", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and src in ('uko:curb_zone','uko:parking_meter','uko:curb_policy','uko:curb_rule')", {"g": G})
    X(f"drop table if exists {W}.zone_pol; create table {W}.zone_pol (zone text, policy text)")
    X(f"drop table if exists {W}.pol_rule; create table {W}.pol_rule (policy text, rule text)")
    X(f"delete from {W}.tally where rule like 'load:%%'")
    rules, policies = {}, {}
    aux = []   # (urn, cls, kind, name, props, wkb_3310 or None)

    # ---- meter policies: one policy per space and (startdate, enddate); identical schedules share one policy
    unmapped = {"PRE": 0, "ALT": 0}
    examples = {"PRE": [], "ALT": []}
    other = {}
    # The meters dataset leaves parking_space_id empty (job 276), so meters and schedules join on the post id.
    spaces = {r[0] for r in Q(f"select post_id from {W}.msnap where seg is not null")}
    capclass = {r[0]: ("commercial" if r[1] in COMMERCIAL_CAPS else "general")
                for r in Q(f"select post_id, cap_color from {W}.msnap where seg is not null")}
    space_of = {}
    cur = B.conn.execute(f"""select postid, space, startdate, enddate, dow, starttime, endtime, stype, rate, limit_min
                             from {W}.pol order by postid, startdate, enddate, dow, starttime""")
    groups = {}
    nrow = 0
    for space, sid, sd, ed, dow, st, et, ty, rate, lim in cur:
        nrow += 1
        if sid:
            space_of.setdefault(space, set()).add(sid)
        post = space
        if ty in unmapped:
            unmapped[ty] += 1
            if len(examples[ty]) < 6:
                examples[ty].append(dict(post_id=post, day=dow, start=st, end=et, rate=str(rate) if rate is not None else None,
                                         limit_min=lim, startdate=str(sd)))
        elif ty not in ("OP", "FREE", "TOW"):
            other[ty] = other.get(ty, 0) + 1
        groups.setdefault((space, sd, ed), []).append((dow, st, et, ty, rate, lim))
    pol_posts_unmatched = 0
    rows_bad = 0
    for (space, sd, ed), rows in groups.items():
        if space not in spaces:
            pol_posts_unmatched += 1
            continue
        tuples = sorted((d or "", s or "", e or "", t or "", str(r) if r is not None else "", l if l is not None else -1)
                        for d, s, e, t, r, l in rows)
        cc = capclass[space]
        pk = f"{U}CurbPolicy:sf:meter:{h(str(sd), str(ed), tuples, cc)}"
        if pk not in policies:
            by = {}
            for d, s, e, t, r, l in rows:
                if t not in ("OP", "FREE", "TOW"):
                    continue
                s2, e2 = hhmm(s), hhmm(e)
                if d not in POL_DOW or not s2 or not e2:
                    rows_bad += 1
                    continue
                act = "ACT_TOW_AWAY" if t == "TOW" else "ACT_PARKING"
                users = ()
                if t == "OP" and cc == "commercial":
                    act, users = "ACT_LOADING_GOODS", ("USER_COMMERCIAL",)
                stay = 0 if t == "TOW" else l
                rr = r if t == "OP" else None
                by.setdefault((act, users, s2, e2, str(rr) if rr is not None else None, stay), set()).add(POL_DOW[d])
            rl = []
            for (act, users, s2, e2, rr, stay), days in by.items():
                rd = dict(act=act, users=list(users), days=sorted(days), start=s2, end=e2, rate=rr, stay=stay, permit=[])
                ru = _rule_urn(rd)
                rules[ru] = rd
                rl.append(ru)
            policies[pk] = dict(src="policies", valid_from=str(sd) if sd else None,
                                valid_to=None if (ed is None or str(ed) >= "2200-01-01") else str(ed), enacted_by=None,
                                unmapped_rows=sum(1 for x in rows if x[3] in ("PRE", "ALT")), rules=sorted(set(rl)),
                                cap_class=cc)
        policies[pk].setdefault("spaces", set()).add(space)
    log(step="load_policies", rows=nrow, policies=len(policies), unmapped=unmapped, other_types=other,
        rows_unreadable=rows_bad, post_groups_without_snapped_meter=pol_posts_unmatched)

    # ---- meters and meter zones
    for space, post, cap, flag, side, d, seg_urn, wkb in Q(f"""select m.post_id, m.post_id, m.cap_color, m.flag, m.side, m.d,
            s.urn, ST_AsEWKB(m.zg) from {W}.msnap m join {W}.segs s on s.eid=m.seg"""):
        zu = f"{U}CurbZone:sf:meter:{space}"
        aux.append((zu, "uko:CurbZone", "curb_zone", None,
                    dict(source="meters", curbSide=side, curbZoneLengthM=SPACE_M, locationPrecision=SOURCES["meters"]["precision"],
                         segment=seg_urn, snap_distance_m=round(d, 1)), wkb))
        aux.append((f"{U}ParkingMeter:sf:{space}", "uko:ParkingMeter", "parking_meter", post,
                    dict(meterPostId=post, parkingSpaceId=",".join(sorted(space_of.get(post, []))) or None, meterCapColor=cap, meterStatus=f"active_meter_flag {flag}",
                         zone=zu), None))
    zone_pol = [(f"{U}CurbZone:sf:meter:{sp}", pk) for pk, p in policies.items() for sp in p["spaces"]]

    # ---- regulations: one policy per row (identical ones shared), zones by geometry
    reasons = {}
    for gk, objectids, side, d, seg_urn, wkb, length_ft in Q(f"""select b.gk, b.objectids, b.side, b.d, s.urn, ST_AsEWKB(b.g),
            (select max(nullif(regexp_replace(r.length_ft, '[^0-9.]', '', 'g'), '')::numeric) from {W}.regs r
             where r.objectid = any(b.objectids))
            from {W}.bsnap b join {W}.segs s on s.eid=b.seg"""):
        zu = f"{U}CurbZone:sf:blockface:{gk}"
        n_ok = 0
        for oid, reg, days, hours, hrl, a1, a2, a3, exc, enacted, mtab in Q(f"""select objectid, regulation, days, hours, hrlimit,
                rpparea1, rpparea2, rpparea3, exceptions, enacted, mtab_date from {W}.regs where objectid = any(%(o)s)""",
                                                                         {"o": objectids}):
            rl, why = _reg_rules((reg, days, hours, hrl, a1, a2, a3, exc))
            if rl is None:
                reasons[why] = reasons.get(why, 0) + 1
                continue
            vf, by = _reg_dates(enacted, mtab)
            rurns = []
            for rd in rl:
                ru = _rule_urn(rd)
                rules[ru] = rd
                rurns.append(ru)
            pk = f"{U}CurbPolicy:sf:regulation:{h(vf, by, sorted(rurns))}"
            policies.setdefault(pk, dict(src="regs", valid_from=vf, valid_to=None, enacted_by=by, unmapped_rows=0,
                                         rules=sorted(set(rurns)), regulation=reg))
            zone_pol.append((zu, pk))
            n_ok += 1
        lm = float(length_ft) * 0.3048 if length_ft else None
        aux.append((zu, "uko:CurbZone", "curb_zone", None,
                    dict(source="regs", curbSide=side, curbZoneLengthM=round(lm, 1) if lm else None,
                         length_from="length_ft" if lm else "geometry", locationPrecision=SOURCES["regs"]["precision"],
                         segment=seg_urn, regulation_rows=len(objectids), mapped_rows=n_ok,
                         snap_distance_m=round(d, 1) if d is not None else None), wkb))
    log(step="load_regulations", unmapped_rows=reasons)
    for k, v in reasons.items():
        _tally("regs", "load: " + k, v)
    for k, v in unmapped.items():
        _tally("policies", f"load: schedule type {k} rows (not loaded)", v)

    for pk, p in policies.items():
        aux.append((pk, "uko:CurbPolicy", "curb_policy", p.get("regulation"),
                    dict(source=p["src"], policyValidFrom=p["valid_from"], policyValidTo=p["valid_to"],
                         policyEnactedBy=p["enacted_by"], unmapped_schedule_rows=p["unmapped_rows"], rules=p["rules"],
                         meter_cap_class=p.get("cap_class")), None))
    for ru, r in rules.items():
        aux.append((ru, "uko:CurbRule", "curb_rule", None,
                    dict(curbActivity=r["act"], curbUserClass=r["users"], ruleDayOfWeek=r["days"], ruleStartTime=r["start"],
                         ruleEndTime=r["end"], hourlyRateUSD=r["rate"], maxStayMinutes=r["stay"], permitArea=r["permit"]), None))
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, cls, kind, *_ in aux:
            cp.write_row((u, G, cls, "uko:" + kind))
    X("create temporary table _aux (urn text, uko_class text, kind text, name text, props jsonb, wkb bytea)")
    with B.conn.cursor().copy("copy _aux from stdin") as cp:
        for u, cls, kind, name, props, wkb in aux:
            cp.write_row((u, cls, kind, name, json.dumps(props, default=str), wkb))
    X(f"""insert into gkg.aux_entity select '{G}', urn, uko_class, kind, name, props,
          case when wkb is null then null else ST_Transform(ST_GeomFromEWKB(wkb), 4326) end from _aux""")
    X("drop table _aux")
    with B.conn.cursor().copy(f"copy {W}.zone_pol from stdin") as cp:
        for z, p in set(zone_pol):
            cp.write_row((z, p))
    with B.conn.cursor().copy(f"copy {W}.pol_rule from stdin") as cp:
        for pk, p in policies.items():
            for ru in p["rules"]:
                cp.write_row((pk, ru))
    log(step="load", entities=Q(f"""select kind, count(*) from gkg.aux_entity where geofence_id='{G}'
          and kind in ('curb_zone','parking_meter','curb_policy','curb_rule') group by 1 order by 1"""),
        zone_policy_links=len(set(zone_pol)))
    json.dump(dict(PRE=examples["PRE"], ALT=examples["ALT"], counts=unmapped, other=other),
              open(f"curbs-unmapped-{TODAY}.json", "w"), indent=1, default=str)


CURB_REL = ["uko:curbZoneOnSegment", "uko:curbColor", "uko:hasCurbPolicy", "uko:meterOnZone", "uko:hasCurbRule",
            "uko:curbActivity", "uko:curbUserClass", "uko:ruleDayOfWeek"]


def reset_source(curie, source, method):
    """Delete only the edges and provenance row of one (relation, source, method), so that other loaders' edges of the
    same relation (for example the SFMTA Digital Curb's) survive a rebuild."""
    r = B.rid(curie)
    X("delete from gkg.edge where pid in (select pid from gkg.provenance where rid=%(r)s and source=%(s)s and method=%(m)s)",
      {"r": r, "s": source, "m": method})
    X("delete from gkg.provenance where rid=%(r)s and source=%(s)s and method=%(m)s", {"r": r, "s": source, "m": method})
    for k in [k for k in B._pid if k == (curie, source, method)]:
        del B._pid[k]


def step_edges():
    src = "DataSF hi6h-neyh, 8vzz-qzz9, qq7v-hds4 (PDDL 1.0)"
    meth = "curb zones, meters, policies and rules (relations/curbs.py)"
    for c in CURB_REL + ["uko:valueSource"]:
        reset_source(c, src, meth)
    a = f"gkg.aux_entity a join gkg.entity s on s.geofence_id=a.geofence_id and s.urn=a.urn"
    e = lambda col: f"join gkg.entity o on o.geofence_id='{G}' and o.urn={col}"
    edges("uko:curbZoneOnSegment", src, meth, f"""select s.eid, o.eid, null::real from {a} {e("a.props->>'segment'")}
          where a.geofence_id='{G}' and a.kind='curb_zone'""")
    edges("uko:meterOnZone", src, meth, f"""select s.eid, o.eid, null::real from {a} {e("a.props->>'zone'")}
          where a.geofence_id='{G}' and a.kind='parking_meter'""")
    edges("uko:hasCurbPolicy", src, meth, f"""select z.eid, p.eid, null::real from {W}.zone_pol x
          join gkg.entity z on z.geofence_id='{G}' and z.urn=x.zone join gkg.entity p on p.geofence_id='{G}' and p.urn=x.policy""")
    edges("uko:hasCurbRule", src, meth, f"""select p.eid, r.eid, null::real from {W}.pol_rule x
          join gkg.entity p on p.geofence_id='{G}' and p.urn=x.policy join gkg.entity r on r.geofence_id='{G}' and r.urn=x.rule""")
    edges("uko:curbActivity", src, meth, f"""select s.eid, o.eid, null::real from {a}
          {e("'urn:urban-kg:'||(a.props->>'curbActivity')")} where a.geofence_id='{G}' and a.kind='curb_rule'""")
    edges("uko:curbUserClass", src, meth, f"""select s.eid, o.eid, null::real from {a}
          cross join lateral jsonb_array_elements_text(a.props->'curbUserClass') u(v)
          {e("'urn:urban-kg:'||u.v")} where a.geofence_id='{G}' and a.kind='curb_rule'""")
    dows = "array['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY']"
    edges("uko:ruleDayOfWeek", src, meth, f"""select s.eid, o.eid, null::real from {a}
          cross join lateral jsonb_array_elements_text(a.props->'ruleDayOfWeek') d(v)
          {e(f"'urn:route-event-kg:DOW_'||({dows})[d.v::int]")} where a.geofence_id='{G}' and a.kind='curb_rule'""")
    smap = " ".join(f"when '{k}' then 'urn:urban-kg:DataSource:datasf-{s['ds']}'" for k, s in SOURCES.items())
    edges("uko:valueSource", src, meth, f"""select s.eid, o.eid, null::real from {a}
          {e(f"case a.props->>'source' {smap} end")} where a.geofence_id='{G}' and a.kind in ('curb_zone','curb_policy')""")
    sub = f"(select eid from gkg.entity where geofence_id='{G}' and src like 'uko:curb%%' or (geofence_id='{G}' and src='uko:parking_meter'))"
    for c in CURB_REL + ["uko:valueSource"]:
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
                  {"r": r, "w": ("domain" if side == "subj" else "range") + " (curbs)", "n": bad})
            log(step="edges_check", relation=c, side=side, removed=bad)


def step_check():
    out = {"parameters": dict(eligible=ELIGIBLE, meter_snap_m=METER_SNAP_M, blockface_snap_m=BLOCKFACE_SNAP_M,
                              side_min_m=SIDE_MIN_M, space_m=SPACE_M), "blue_curb": BLUE_NOTE}
    out["zones_by_source_and_color"] = [dict(source=s, color=c, zones=n, length_km=float(l or 0)) for s, c, n, l in Q(f"""
        select a.props->>'source', coalesce(o.urn, 'not stated'), count(*), round(sum((a.props->>'curbZoneLengthM')::numeric)/1000, 1)
        from gkg.aux_entity a join gkg.entity z on z.geofence_id=a.geofence_id and z.urn=a.urn
        left join gkg.edge x on x.subj=z.eid and x.rid={B.rid('uko:curbColor')} left join gkg.entity o on o.eid=x.obj
        where a.geofence_id='{G}' and a.kind='curb_zone' group by 1,2 order by 1,2""")]
    out["policies_by_source"] = dict(Q(f"""select props->>'source', count(*) from gkg.aux_entity
        where geofence_id='{G}' and kind='curb_policy' group by 1"""))
    out["rules_by_activity"] = dict(Q(f"""select props->>'curbActivity', count(*) from gkg.aux_entity
        where geofence_id='{G}' and kind='curb_rule' group by 1"""))
    out["rules_by_source_and_activity"] = [dict(source=s, activity=a, rules=n) for s, a, n in Q(f"""
        select distinct_src, act, count(*) from (select distinct p.props->>'source' distinct_src, r.urn, r.props->>'curbActivity' act
        from {W}.pol_rule x join gkg.aux_entity p on p.geofence_id='{G}' and p.urn=x.policy
        join gkg.aux_entity r on r.geofence_id='{G}' and r.urn=x.rule) y group by 1,2 order by 1,2""")]
    out["meters"] = Q(f"select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='parking_meter'")[0][0]
    out["tally"] = [dict(src=s, rule=r, n=int(n)) for s, r, n in Q(f"select src, rule, sum(n) from {W}.tally group by 1,2 order by 1,2")]
    out["snap_failures_by_tract"] = [dict(geoid=g, meters=int(m), meters_failed=int(mf), blockfaces=int(b), blockfaces_failed=int(bf))
        for g, m, mf, b, bf in Q(f"""
        with m as (select coalesce(geoid,'no tract') g, count(*) n, count(*) filter (where seg is null) f from {W}.msnap group by 1),
             b as (select coalesce(geoid,'no tract') g, count(*) n, count(*) filter (where seg is null) f from {W}.bsnap group by 1)
        select coalesce(m.g,b.g), coalesce(m.n,0), coalesce(m.f,0), coalesce(b.n,0), coalesce(b.f,0)
        from m full join b on b.g=m.g where coalesce(m.f,0)+coalesce(b.f,0) > 0 order by 1""")]
    out["blockfaces_without_side"] = Q(f"select count(*) from {W}.bsnap where seg is not null and side is null")[0][0]
    # completeness (the shape of acceptance tests 4 and 6)
    out["rules_missing"] = dict(zip(["no_activity", "no_day", "no_start", "no_end"], Q(f"""select
        count(*) filter (where props->>'curbActivity' is null), count(*) filter (where jsonb_array_length(props->'ruleDayOfWeek')=0),
        count(*) filter (where props->>'ruleStartTime' is null), count(*) filter (where props->>'ruleEndTime' is null)
        from gkg.aux_entity where geofence_id='{G}' and kind='curb_rule'""")[0]))
    out["policies_without_start_date"] = dict(Q(f"""select props->>'source', count(*) from gkg.aux_entity
        where geofence_id='{G}' and kind='curb_policy' and props->>'policyValidFrom' is null group by 1"""))
    z = Q(f"select count(*) from gkg.entity where geofence_id='{G}' and src='uko:curb_zone'")[0][0]
    out["edges"] = dict(Q(f"""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid)
        where x.subj in (select eid from gkg.entity where geofence_id='{G}' and src in
        ('uko:curb_zone','uko:curb_policy','uko:curb_rule','uko:parking_meter')) group by 1 order by 1"""))
    seg_ok = Q(f"""select count(*) from gkg.entity z where z.geofence_id='{G}' and z.src='uko:curb_zone' and
        exists (select 1 from gkg.edge x where x.subj=z.eid and x.rid={B.rid('uko:curbZoneOnSegment')}) and
        exists (select 1 from gkg.edge x where x.subj=z.eid and x.rid={B.rid('uko:valueSource')})""")[0][0]
    out["zones"], out["zones_with_segment_and_source"] = z, seg_ok
    out["zones_without_policy"] = dict(Q(f"""select a.props->>'source', count(*) from gkg.aux_entity a
        join gkg.entity z on z.geofence_id=a.geofence_id and z.urn=a.urn where a.geofence_id='{G}' and a.kind='curb_zone'
        and not exists (select 1 from gkg.edge x where x.subj=z.eid and x.rid={B.rid('uko:hasCurbPolicy')}) group by 1"""))
    out["meter_policies_starting_before"] = dict(Q(f"""select left(props->>'policyValidFrom', 4), count(*) from gkg.aux_entity
        where geofence_id='{G}' and kind='curb_policy' and props->>'source'='policies' group by 1 order by 1"""))
    out["ok"] = z > 0 and seg_ok == z and not any(out["rules_missing"].values())
    path = f"curbs-check-{TODAY}.json"
    json.dump(out, open(path, "w"), indent=1, default=str)
    log(step="check", ok=out["ok"], file=path, zones=z, zones_with_segment_and_source=seg_ok, edges=out["edges"],
        rules_missing=out["rules_missing"], policies_without_start_date=out["policies_without_start_date"])


def step_f10():
    """Factor 10, median weekday noon meter rate, per tract and for the business district (see the module docstring)."""
    from relations import stats_build as S
    X(f"create table if not exists {W}.tract_nbhd (geoid text primary key, nbhd text)")
    X(f"truncate {W}.tract_nbhd")
    rows = soda("sevw-6tgi", {"$select": "geoid,neighborhoods_analysis_boundaries", "$limit": 5000})
    with B.conn.cursor().copy(f"copy {W}.tract_nbhd from stdin") as cp:
        for r in rows:
            cp.write_row((r.get("geoid"), r.get("neighborhoods_analysis_boundaries")))
    district = [g for g, n in Q(f"select geoid, nbhd from {W}.tract_nbhd") if n == NBHD]
    nb = Q("""select e.eid, e.urn from gkg.aux_entity a join gkg.entity e using (geofence_id, urn)
              where a.geofence_id=%(g)s and a.kind='neighborhood' and a.name=%(n)s and a.urn like '%%datasf-j2bu-swwd%%'""",
           {"g": G, "n": NBHD})
    if len(nb) != 1 or not district:
        raise SystemExit(f"business district not found: neighborhood rows {len(nb)}, tracts {len(district)}")
    # one row per meter and weekday: the priced general-parking rate in force at 12:00 local time on the run date
    X(f"drop table if exists {W}.noon")
    X(f"""create table {W}.noon as
          select distinct on (m.post_id, d.v::int) m.post_id, m.geoid, d.v::int dow, (r.props->>'hourlyRateUSD')::numeric rate
          from {W}.msnap m
          join {W}.zone_pol zp on zp.zone = 'urn:urban-kg:CurbZone:sf:meter:' || m.post_id
          join gkg.aux_entity p on p.geofence_id='{G}' and p.urn=zp.policy
          join {W}.pol_rule pr on pr.policy=zp.policy
          join gkg.aux_entity r on r.geofence_id='{G}' and r.urn=pr.rule
          cross join lateral jsonb_array_elements_text(r.props->'ruleDayOfWeek') d(v)
          where m.seg is not null and d.v::int between 1 and 5
            and r.props->>'curbActivity'='ACT_PARKING' and r.props->>'hourlyRateUSD' is not null
            and (p.props->>'policyValidFrom') <= '{TODAY}'
            and coalesce(p.props->>'policyValidTo', '9999-12-31') >= '{TODAY}'
            and case when r.props->>'ruleEndTime' > r.props->>'ruleStartTime'
                     then r.props->>'ruleStartTime' <= '12:00' and r.props->>'ruleEndTime' > '12:00'
                     else r.props->>'ruleStartTime' <= '12:00' or r.props->>'ruleEndTime' > '12:00' end
          order by m.post_id, d.v::int, p.props->>'policyValidFrom' desc""")
    X("delete from gkg.edge where subj in (select eid from gkg.entity where src='stat:curbs') "
      "or obj in (select eid from gkg.entity where src='stat:curbs')")
    S.drop_src("stat:curbs")
    src = S.eid(f"{U}DataSource:datasf-qq7v-hds4")
    stats = Q(f"""select geoid, percentile_cont(0.5) within group (order by rate), count(*), count(distinct post_id)
                  from {W}.noon where geoid is not null group by 1""")
    dist = Q(f"""select percentile_cont(0.5) within group (order by rate), count(*), count(distinct post_id)
                 from {W}.noon where geoid = any(%(t)s)""", {"t": district})[0]
    tract_eid = dict(Q("""select t.geoid, e.eid from gkg.census_tract t join gkg.entity e on e.geofence_id=t.geofence_id
                          and e.urn=t.urn where t.geofence_id=%(g)s""", {"g": G}))
    base = dict(cls="uko:PlaceStatistic", variable="VAR_MEDIAN_WEEKDAY_NOON_METER_RATE", unit="US dollars per hour",
                p0=TODAY, p1=TODAY, source=src)
    vals = []
    for geoid, med, n, nm in stats:
        if geoid in tract_eid:
            vals.append(dict(base, feature=tract_eid[geoid], urn=S.murn("PlaceStatistic", G, geoid, "noonrate", TODAY),
                             value=float(med), table=f"qq7v-hds4; median of {n} meter-weekday rates from {nm} meters"))
    if dist[0] is not None:
        vals.append(dict(base, feature=nb[0][0], urn=S.murn("PlaceStatistic", G, "fidi-south-beach-tracts", "noonrate", TODAY),
                         value=float(dist[0]), table=f"qq7v-hds4; tracts of Analysis Neighborhood {NBHD} (sevw-6tgi, "
                         f"{len(district)} tracts); median of {dist[1]} meter-weekday rates from {dist[2]} meters"))
    S.add_values("place_statistic", "stat:curbs", vals)
    # edges for these values only (stats_build statedges would rebuild them too)
    mine = "(select eid from gkg.entity where src='stat:curbs')"
    sm = ("DataSF qq7v-hds4, sevw-6tgi (PDDL 1.0)", "factor 10 noon meter rate (relations/curbs.py f10)")
    edges("uko:hasPlaceStatistic", *sm, f"select feature_eid, eid, null::real from gkg.measured_value where eid in {mine}")
    edges("sosa:observedProperty", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v join gkg.entity i
          on i.geofence_id='{G}' and i.urn='urn:urban-kg:'||v.variable where v.eid in {mine}""")
    edges("uko:valueSource", *sm, f"select eid, source_eid, null::real from gkg.measured_value where eid in {mine}")
    out = dict(reference_date=TODAY, district_tracts=district, district=dict(median_usd_per_hour=dist[0],
               meter_weekdays=dist[1], meters=dist[2]), tracts_with_value=len(vals) - (1 if dist[0] is not None else 0),
               tracts=[dict(geoid=g, median=float(m), meter_weekdays=n, meters=nm) for g, m, n, nm in sorted(stats)])
    json.dump(out, open(f"curbs-f10-{TODAY}.json", "w"), indent=1, default=str)
    log(step="f10", district_tracts=len(district), district_median=dist[0], district_meter_weekdays=dist[1],
        district_meters=dist[2], tract_values=out["tracts_with_value"])


def step_f10share():
    """Factor 10, share of curb length that is metered, per tract and for the business district."""
    from relations import stats_build as S
    X(f"drop table if exists {W}.tract_curb")
    X(f"""create table {W}.tract_curb as
          select t.geoid, sum(ST_Length(ST_Intersection(s.g, t.g))) * 2 curb_m
          from {W}.segs s join (select geoid, ST_Transform(geom, 3310) g from gkg.census_tract
                                where geofence_id='{G}' and geoid like '06075%%') t on ST_Intersects(s.g, t.g)
          group by 1""")
    met = {g: float(v) for g, v in Q(f"select geoid, count(*) * {SPACE_M} from {W}.msnap where seg is not null and geoid is not null group by 1")}
    curb = {g: float(v) for g, v in Q(f"select geoid, curb_m from {W}.tract_curb")}
    district = [g for g, n in Q(f"select geoid, nbhd from {W}.tract_nbhd") if n == NBHD]
    nb = Q("""select e.eid from gkg.aux_entity a join gkg.entity e using (geofence_id, urn)
              where a.geofence_id=%(g)s and a.kind='neighborhood' and a.name=%(n)s and a.urn like '%%datasf-j2bu-swwd%%'""",
           {"g": G, "n": NBHD})
    tract_eid = dict(Q("""select t.geoid, e.eid from gkg.census_tract t join gkg.entity e on e.geofence_id=t.geofence_id
                          and e.urn=t.urn where t.geofence_id=%(g)s""", {"g": G}))
    X("delete from gkg.edge where subj in (select eid from gkg.entity where src='stat:curbshare') "
      "or obj in (select eid from gkg.entity where src='stat:curbshare')")
    S.drop_src("stat:curbshare")
    src = S.eid(f"{U}DataSource:datasf-8vzz-qzz9")
    base = dict(cls="uko:PlaceStatistic", variable="VAR_METERED_CURB_SHARE", unit="share 0-1", p0=TODAY, p1=TODAY, source=src)
    vals = []
    for geoid, c in curb.items():
        if geoid in tract_eid and c > 0:
            m = met.get(geoid, 0.0)
            vals.append(dict(base, feature=tract_eid[geoid], urn=S.murn("PlaceStatistic", G, geoid, "meteredshare", TODAY),
                             value=m / c, table=f"8vzz-qzz9; {m:.0f} m metered (6 m per meter) / {c:.0f} m curb (2 x eligible street length)"))
    dm, dc = sum(met.get(g, 0.0) for g in district), sum(curb.get(g, 0.0) for g in district)
    vals.append(dict(base, feature=nb[0][0], urn=S.murn("PlaceStatistic", G, "fidi-south-beach-tracts", "meteredshare", TODAY),
                     value=dm / dc, table=f"8vzz-qzz9; tracts of Analysis Neighborhood {NBHD} (sevw-6tgi); {dm:.0f} m metered / {dc:.0f} m curb"))
    S.add_values("place_statistic", "stat:curbshare", vals)
    mine = "(select eid from gkg.entity where src='stat:curbshare')"
    sm = ("DataSF 8vzz-qzz9, sevw-6tgi (PDDL 1.0)", "factor 10 metered curb share (relations/curbs.py f10share)")
    edges("uko:hasPlaceStatistic", *sm, f"select feature_eid, eid, null::real from gkg.measured_value where eid in {mine}")
    edges("sosa:observedProperty", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v join gkg.entity i
          on i.geofence_id='{G}' and i.urn='urn:urban-kg:'||v.variable where v.eid in {mine}""")
    edges("uko:valueSource", *sm, f"select eid, source_eid, null::real from gkg.measured_value where eid in {mine}")
    sh = sorted(v["value"] for v in vals[:-1])
    out = dict(reference_date=TODAY, district=dict(metered_m=dm, curb_m=dc, share=dm / dc), tracts=len(vals) - 1,
               tract_share_min=sh[0], tract_share_median=sh[len(sh) // 2], tract_share_max=sh[-1],
               tracts_over_1=[v["table"] for v in vals[:-1] if v["value"] > 1])
    json.dump(out, open(f"curbs-f10share-{TODAY}.json", "w"), indent=1, default=str)
    log(step="f10share", **{k: v for k, v in out.items() if k != "tracts_over_1"}, tracts_over_1=len(out["tracts_over_1"]))


STEPS = {"f10share": step_f10share, "f10": step_f10, "schema": step_schema, "individuals": step_individuals, "download": step_download, "snap": step_snap,
         "load": step_load, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
