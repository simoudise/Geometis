"""SFMTA Digital Curb: curb zones, curb policies and curb rules for San Francisco (UKO 15.9.0, design note O8).

python -m relations.digitalcurb STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps, in order: schema download snap load edges check

Source and permission. The SFMTA's Digital Curb, read from the map service behind its public web map
(https://services.sfmta.com/arcgis/rest/services/Parking/digitalcurb/MapServer, layer 1 "Curb Zones - Primary Policy
Category" for zone lines and layer 2 "Curb Zones - All Policies" for one row per zone and regulation; updated daily).
The CDS endpoint https://services.sfmta.com/streets/curbs serves zones but returned no policies on 2026-12-04.
Reuse: the SFMTA replied to Evangelos's request (relayed 2026-12-04 07:33 Pacific): "There are no restrictions on the
use of the Digital Curb data. We'd certainly appreciate attribution, but it's technically not required." Outputs that
use these data say "Source: SFMTA Digital Curb". Evangelos approved the load on 2026-12-04 07:37.

Mapping (the layer 2 description defines every field; it follows the Curb Data Specification):
- One uko:CurbZone per CURB_ZONE_ID, snapped to the eligible road segment that holds the longest part of the zone line
  within BLOCKFACE_SNAP_M (rule shared with relations/curbs.py), side left or right of the digitized direction.
  Length from LENGTH_FT. No paint color: the Digital Curb records regulation types, not paint.
- One uko:CurbPolicy per CURB_POLICY_ID (the SFMTA's unique regulation id), with START_DATE and END_DATE as the
  policy dates (END_DATE in year 9999 = open-ended), and one uko:CurbRule from the same row.
- ACTIVITY: parking -> ACT_PARKING; no parking -> ACT_NO_PARKING; no stopping -> ACT_NO_STOPPING; loading ->
  ACT_LOADING_GOODS when VEHICLE_TYPE is commercial or six wheeled truck, ACT_LOADING_PASSENGERS when it is passenger,
  taxi, transit vehicle, commuter shuttle or tour bus or when PURPOSE is accessible loading; other loading rows stay
  unmapped and are counted.
- VEHICLE_TYPE -> user class: NONE -> USER_ANY; commercial and six wheeled truck -> USER_COMMERCIAL; residential permit
  X -> USER_PERMIT_HOLDER with permit area X; accessible permit -> USER_ACCESSIBLE_PLACARD; taxi -> USER_TAXI; transit
  vehicle, commuter shuttle and tour bus -> USER_BUS; motorcycle -> USER_MOTORCYCLE; government and fire department ->
  USER_GOVERNMENT_PERMIT. Other vehicle types (passenger, car share, bikeshare, valet, patrons and others) get no user
  class; the raw value stays in the rule's properties. Rows with VEHICLE_TYPE_EXCEPT get no user class either.
- Days from DAYS_OF_WEEK (ISO numbering, Monday 1). Times from TIME_OF_DAY_START and TIME_OF_DAY_END; "23:59" means the
  end of the day and becomes "24:00". RATE is in cents; hourlyRateUSD is set when RATE_UNIT is hour. MAX_STAY is
  converted to minutes.
- Rules limited to certain weeks of the month, days of the month or months (street cleaning) are not loaded: the
  policy stays without a rule until UKO has terms for those limits (Evangelos, 2026-12-04 08:54). A rule that lists all
  five weeks applies every week and is loaded as a weekly rule (Evangelos, 2026-12-04 09:00).
- Other fields UKO 15.9.0 cannot express stay in the rule's properties and are counted in the check: DAYS_OF_MONTH, MONTHS,
  WEEKS_OF_MONTH (street cleaning), DESIGNATED_PERIOD and its exception (holidays), NO_RETURN, VEHICLE_TYPE_EXCEPT,
  VEHICLE_PROPERTY, PURPOSE, rates per unit other than an hour.
- The DataSF zones from relations/curbs.py stay. The check reports how many Digital Curb zones overlap a DataSF zone on
  the same segment and side (overlap length at least half the shorter zone).
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, date

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = C.G
W = "gkg_dcwork"
U = "urn:urban-kg:"
MS = "https://services.sfmta.com/arcgis/rest/services/Parking/digitalcurb/MapServer"
SRC_URN = f"{U}DataSource:sfmta-digitalcurb"
TODAY = date.today().isoformat()
EDGE_SRC = "SFMTA Digital Curb (no restrictions on use, SFMTA reply of 2026-12-04)"
EDGE_METH = "Digital Curb zones, policies and rules (relations/digitalcurb.py)"
DOW = {"mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6, "sun": 7}
GOODS = {"commercial", "six wheeled truck"}
PEOPLE = {"passenger", "taxi", "transit vehicle", "commuter shuttle", "tour bus"}
USERMAP = {"none": "USER_ANY", "commercial": "USER_COMMERCIAL", "six wheeled truck": "USER_COMMERCIAL",
           "accessible permit": "USER_ACCESSIBLE_PLACARD", "taxi": "USER_TAXI", "transit vehicle": "USER_BUS",
           "commuter shuttle": "USER_BUS", "tour bus": "USER_BUS", "motorcycle": "USER_MOTORCYCLE",
           "government": "USER_GOVERNMENT_PERMIT", "fire department": "USER_GOVERNMENT_PERMIT"}
ZFIELDS = ["CURB_ZONE_ID", "BLOCKFACE_ID", "STREET_NAME", "SIDE_OF_STREET", "LENGTH_FT", "NUM_SPACES", "STREET_CNN",
           "CZ_PRIMARY_CURB_POLICY"]
PFIELDS = ["CURB_ZONE_ID", "CURB_POLICY_ID", "POLICY_SUPER_CATEGORY", "POLICY_CATEGORY", "POLICY_SUB_CATEGORY",
           "CURB_POLICY_PRIORITY", "START_DATE", "END_DATE", "DAYS_OF_WEEK", "DAYS_OF_MONTH", "MONTHS", "WEEKS_OF_MONTH",
           "TIME_OF_DAY_START", "TIME_OF_DAY_END", "DESIGNATED_PERIOD", "DESIGNATED_PERIOD_EXCEPT", "MAX_STAY",
           "MAX_STAY_UNIT", "NO_RETURN", "NO_RETURN_UNIT", "VEHICLE_TYPE", "VEHICLE_TYPE_EXCEPT", "VEHICLE_PROPERTY",
           "ACTIVITY", "PURPOSE", "RATE", "RATE_UNIT", "RATE_UNIT_PERIOD", "PAID_PARKING_FLAG"]


def get(url, params, tries=6):
    q = url + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "GeoMetis/1.0"}), timeout=300) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(str(d["error"])[:300])
            return d
        except Exception as e:
            log(step="get_retry", attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit(f"Digital Curb request failed: {q[:300]}")


def pages(layer, fields, geometry):
    last = -1
    while True:
        d = get(f"{MS}/{layer}/query", {"where": f"OBJECTID > {last}", "outFields": "OBJECTID," + ",".join(fields),
                                       "orderByFields": "OBJECTID", "resultRecordCount": 10000,
                                       "returnGeometry": "true" if geometry else "false", "outSR": 4326, "f": "json"})
        feats = d.get("features", [])
        if not feats:
            return
        yield from feats
        last = feats[-1]["attributes"]["OBJECTID"]


def step_schema():
    X(f"create schema if not exists {W}")
    X(f"""create table if not exists {W}.zones (objectid bigint, zone_id text, blockface_id text, street text, side_card text,
          length_ft double precision, num_spaces double precision, cnn text, primary_policy text,
          geom geometry(MultiLineString, 4326))""")
    X(f"create table if not exists {W}.pol (objectid bigint, {', '.join(f.lower() + ' text' for f in PFIELDS)})")


def step_download():
    X(f"truncate {W}.zones; truncate {W}.pol")
    meta = {L: get(f"{MS}/{L}", {"f": "json"}) for L in (1, 2)}
    n = 0
    with B.conn.cursor().copy(f"copy {W}.zones (objectid, zone_id, blockface_id, street, side_card, length_ft, num_spaces, "
                              f"cnn, primary_policy, geom) from stdin") as cp:
        for f in pages(1, ZFIELDS, True):
            a, g = f["attributes"], f.get("geometry") or {}
            paths = g.get("paths") or []
            wkt = ("SRID=4326;MULTILINESTRING(" + ",".join("(" + ",".join(f"{x} {y}" for x, y, *_ in p) + ")" for p in paths
                   if len(p) >= 2) + ")") if any(len(p) >= 2 for p in paths) else None
            cp.write_row((a["OBJECTID"], a.get("CURB_ZONE_ID"), a.get("BLOCKFACE_ID"), a.get("STREET_NAME"),
                          a.get("SIDE_OF_STREET"), a.get("LENGTH_FT"), a.get("NUM_SPACES"), a.get("STREET_CNN"),
                          a.get("CZ_PRIMARY_CURB_POLICY"), wkt))
            n += 1
    m = 0
    with B.conn.cursor().copy(f"copy {W}.pol (objectid, {', '.join(f.lower() for f in PFIELDS)}) from stdin") as cp:
        for f in pages(2, PFIELDS, False):
            a = f["attributes"]
            cp.write_row([a["OBJECTID"]] + [None if a.get(k) is None else str(a.get(k)) for k in PFIELDS])
            m += 1
    X(f"create index on {W}.pol (curb_zone_id); create index on {W}.pol (curb_policy_id); analyze {W}.pol")
    json.dump({L: {k: meta[L].get(k) for k in ("name", "description", "copyrightText", "editFieldsInfo")} for L in meta},
              open(f"digitalcurb-meta-{TODAY}.json", "w"), indent=1)
    log(step="download", zones=n, policy_rows=m, zones_without_geometry=Q(f"select count(*) from {W}.zones where geom is null")[0][0])


def step_snap():
    """Zone lines -> eligible segments; reuses gkg_curbwork.segs from relations/curbs.py snap (eligible classes)."""
    X(f"drop table if exists {W}.zsnap")
    X("create temporary table _city as select ST_Buffer(ST_Transform(core, 3310), 50) c from gkg.geofence where geofence_id=%(g)s", {"g": G})
    X(f"""create temporary table _z as select z.zone_id, ST_Transform(z.geom, 3310) g from {W}.zones z, _city
          where z.geom is not null and ST_Intersects(ST_Transform(z.geom, 3310), _city.c)""")
    X("create index on _z using gist (g); analyze _z")
    X(f"""create temporary table _tract as select geoid, ST_Transform(geom, 3310) g from gkg.census_tract
          where geofence_id='{G}' and geoid like '06075%%'""")
    X("create index on _tract using gist (g); analyze _tract")
    X(f"""create table {W}.zsnap as
          select z.zone_id, z.g, k.eid seg, k.g sg, k.overlap, ST_ClosestPoint(z.g, ST_Centroid(z.g)) mid,
                 (select t.geoid from _tract t where ST_Intersects(t.g, ST_ClosestPoint(z.g, ST_Centroid(z.g))) limit 1) geoid
          from _z z left join lateral (
              select s.eid, s.g, ST_Length(ST_Intersection(z.g, ST_Buffer(s.g, {C.BLOCKFACE_SNAP_M}))) overlap
              from {C.W}.segs s where ST_DWithin(s.g, z.g, {C.BLOCKFACE_SNAP_M})
              order by 3 desc, ST_HausdorffDistance(s.g, z.g) limit 1) k on true""")
    X(f"update {W}.zsnap set seg = null where overlap = 0")
    X(f"alter table {W}.zsnap add column side text, add column d double precision")
    X(f"update {W}.zsnap set d = ST_Distance(sg, mid) where seg is not null")
    X(f"""update {W}.zsnap z set side = case when x.cr > 0 then 'left' else 'right' end
          from (select zone_id, (ST_X(b) - ST_X(a)) * (ST_Y(mid) - ST_Y(a)) - (ST_Y(b) - ST_Y(a)) * (ST_X(mid) - ST_X(a)) cr from (
                select zone_id, mid, ST_LineInterpolatePoint(sg, greatest(f - 1.0 / ST_Length(sg), 0)) a,
                       ST_LineInterpolatePoint(sg, least(f + 1.0 / ST_Length(sg), 1)) b
                from (select zone_id, mid, sg, ST_LineLocatePoint(sg, mid) f from {W}.zsnap where seg is not null) y) w) x
          where x.zone_id = z.zone_id and z.d >= {C.SIDE_MIN_M}""")
    r = Q(f"""select (select count(*) from {W}.zones), count(*), count(seg), count(side),
              round(percentile_cont(0.5) within group (order by d)::numeric, 1) from {W}.zsnap""")[0]
    log(step="snap", zones=r[0], inside=r[1], snapped=r[2], with_side=r[3], d50_m=r[4])


def _date(ms):
    if ms in (None, "", "None"):
        return None
    d = datetime.fromtimestamp(int(float(ms)) / 1000, tz=timezone.utc)
    return None if d.year >= 2200 else d.astimezone(timezone.utc).date().isoformat()


def _time(s):
    s = (s or "").strip()
    if s == "23:59":
        return "24:00"
    return C.hhmm(s)


def _rule(row):
    """(rule dict, list of reasons it is incomplete or partly unexpressed)"""
    p = dict(zip(PFIELDS, row))
    notes = []
    act, veh = (p["ACTIVITY"] or "").strip().lower(), (p["VEHICLE_TYPE"] or "none").strip().lower()
    purpose = (p["PURPOSE"] or "none").strip().lower()
    if act == "parking":
        a = "ACT_PARKING"
    elif act == "no parking":
        a = "ACT_NO_PARKING"
    elif act == "no stopping":
        a = "ACT_NO_STOPPING"
    elif act == "loading" and veh in GOODS:
        a = "ACT_LOADING_GOODS"
    elif act == "loading" and (veh in PEOPLE or purpose == "accessible loading"):
        a = "ACT_LOADING_PASSENGERS"
    else:
        return None, [f"activity not mapped: {act}/{veh}"]
    users, permit = [], []
    if p["VEHICLE_TYPE_EXCEPT"] not in (None, "", "None", "NONE"):
        notes.append("vehicle_type_except")
    elif veh.startswith("residential permit"):
        users, permit = ["USER_PERMIT_HOLDER"], [veh.replace("residential permit", "").strip().upper()]
    elif veh in USERMAP:
        users = [USERMAP[veh]]
    else:
        notes.append(f"vehicle type without class: {veh}")
    # A rule that lists all five weeks of the month applies every week (Evangelos, 2026-12-04 09:00: restore those).
    allweeks = set(re.findall(r"\d", p["WEEKS_OF_MONTH"] or "")) == {"1", "2", "3", "4", "5"}
    held = [k.lower() for k in ("WEEKS_OF_MONTH", "DAYS_OF_MONTH", "MONTHS") if p[k] not in (None, "", "None", "[]")
            and not (k == "WEEKS_OF_MONTH" and allweeks)]
    if held:
        # Evangelos, 2026-12-04 08:54: take these rules out until UKO can say which weeks, days or months they apply;
        # stored without that limit they would claim to apply every week. The policy stays, without a rule.
        return None, ["held back until UKO has a term: " + "+".join(held)]
    days = sorted({DOW[d] for d in re.findall(r"[a-z]{3}", (p["DAYS_OF_WEEK"] or "").lower()) if d in DOW})
    s, e = _time(p["TIME_OF_DAY_START"]), _time(p["TIME_OF_DAY_END"])
    if not days or not s or not e:
        return None, ["no readable days or times"]
    stay = None
    if p["MAX_STAY"] not in (None, "", "None", "0"):
        unit = (p["MAX_STAY_UNIT"] or "minute").lower()
        mult = {"minute": 1, "min": 1, "hour": 60, "day": 1440}.get(unit)
        if mult is None:
            notes.append(f"max stay unit {unit}")
        else:
            stay = int(round(float(p["MAX_STAY"]) * mult))
    if a in ("ACT_NO_PARKING", "ACT_NO_STOPPING"):
        stay = 0
    rate = None
    if p["RATE"] not in (None, "", "None"):
        if (p["RATE_UNIT"] or "").lower() == "hour":
            rate = str(round(float(p["RATE"]) / 100, 2))
        elif float(p["RATE"]) > 0:
            notes.append(f"rate unit {p['RATE_UNIT']}")
    for k in ("DAYS_OF_MONTH", "MONTHS", "DESIGNATED_PERIOD", "NO_RETURN", "VEHICLE_PROPERTY"):
        v = p[k]
        if v not in (None, "", "None", "NONE", "0", "[]"):
            notes.append(k.lower())
    if purpose not in ("none", ""):
        notes.append("purpose")
    return dict(act=a, users=users, days=days, start=s, end=e, rate=rate, stay=stay, permit=permit,
                extra={k.lower(): p[k] for k in ("DAYS_OF_MONTH", "MONTHS", "WEEKS_OF_MONTH", "DESIGNATED_PERIOD",
                                                 "DESIGNATED_PERIOD_EXCEPT", "NO_RETURN", "NO_RETURN_UNIT", "VEHICLE_TYPE",
                                                 "VEHICLE_TYPE_EXCEPT", "VEHICLE_PROPERTY", "PURPOSE", "RATE",
                                                 "RATE_UNIT", "RATE_UNIT_PERIOD", "CURB_POLICY_PRIORITY")
                       if p[k] not in (None, "", "None")}), notes


def step_load():
    X("delete from gkg.aux_entity where geofence_id=%(g)s and kind in ('dc_curb_zone','dc_curb_policy','dc_curb_rule')", {"g": G})
    X("delete from gkg.entity where geofence_id=%(g)s and src in ('uko:dc_curb_zone','uko:dc_curb_policy','uko:dc_curb_rule')", {"g": G})
    props = {"dataset": "SFMTA Digital Curb, " + MS + " layers 1 and 2", "licence":
             "No restrictions on use (SFMTA reply to Evangelos Simoudis, relayed 2026-12-04); attribution requested: "
             "'Source: SFMTA Digital Curb'", "downloaded": TODAY,
             "sourceQualityNote": "SFMTA: day(s) of week and time spans of each policy were modified relative to the other "
                                  "policies of the zone so that policies do not overlap; NUM_SPACES uses 18 ft per space and "
                                  "undercounts unmetered perpendicular and parallel spaces (layer 2 description, read 2026-12-04)."}
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": SRC_URN, "n": "SFMTA Digital Curb", "p": json.dumps(props)})
    C.ent(SRC_URN, "uko:DataSource", "aux:data_source")
    snapped = {z: (seg, side, d) for z, seg, side, d in Q(f"select zone_id, s.urn, z.side, z.d from {W}.zsnap z join {C.W}.segs s on s.eid=z.seg")}
    policies, rules, reasons, notes_n = {}, {}, {}, {}
    zone_pol = set()
    seen_conflict = 0
    for row in B.conn.execute(f"select curb_zone_id, curb_policy_id, {', '.join(f.lower() for f in PFIELDS)} from {W}.pol"):
        zid, pid_, vals = row[0], row[1], row[2:]
        if zid not in snapped:
            continue
        pk = f"{U}CurbPolicy:sf:dc:{pid_}"
        zone_pol.add((f"{U}CurbZone:sf:dc:{zid}", pk))
        if pk in policies:
            continue
        r, notes = _rule(vals)
        for n in notes:
            k = n if r is not None else "not loaded: " + n
            notes_n[k] = notes_n.get(k, 0) + 1
        p = dict(zip(PFIELDS, vals))
        pol = dict(policyValidFrom=_date(p["START_DATE"]), policyValidTo=_date(p["END_DATE"]), source="digitalcurb",
                   policy_super_category=p["POLICY_SUPER_CATEGORY"], policy_category=p["POLICY_CATEGORY"],
                   policy_sub_category=p["POLICY_SUB_CATEGORY"], sfmta_curb_policy_id=pid_, rules=[])
        if r is not None:
            ru = f"{U}CurbRule:sf:dc:" + C.h(r["act"], sorted(r["users"]), r["days"], r["start"], r["end"], r["rate"],
                                               r["stay"], r["permit"], r["extra"])
            rules[ru] = r
            pol["rules"] = [ru]
        policies[pk] = pol
    aux = []
    zones = Q(f"select zone_id, length_ft, num_spaces, side_card, street, blockface_id, cnn, primary_policy, ST_AsEWKB(geom) from {W}.zones")
    for zid, lft, nsp, card, street, bf, cnn, prim, wkb in zones:
        if zid not in snapped:
            continue
        seg, side, d = snapped[zid]
        aux.append((f"{U}CurbZone:sf:dc:{zid}", "uko:CurbZone", "dc_curb_zone", street,
                    dict(source="digitalcurb", curbSide=side, curbZoneLengthM=round(float(lft) * 0.3048, 2) if lft else None,
                         locationPrecision="SFMTA curb zone line", segment=seg, snap_distance_m=round(d, 1) if d is not None else None,
                         side_of_street=card, num_spaces=nsp, blockface_id=bf, street_cnn=cnn, primary_policy_category=prim,
                         sfmta_curb_zone_id=zid), wkb))
    for pk, p in policies.items():
        aux.append((pk, "uko:CurbPolicy", "dc_curb_policy", p["policy_category"], p, None))
    for ru, r in rules.items():
        aux.append((ru, "uko:CurbRule", "dc_curb_rule", None,
                    dict(curbActivity=r["act"], curbUserClass=r["users"], ruleDayOfWeek=r["days"], ruleStartTime=r["start"],
                         ruleEndTime=r["end"], hourlyRateUSD=r["rate"], maxStayMinutes=r["stay"], permitArea=r["permit"],
                         not_in_uko=r["extra"]), None))
    with B.conn.cursor().copy("copy gkg.entity (urn, geofence_id, uko_class, src) from stdin") as cp:
        for u, cls, kind, *_ in aux:
            cp.write_row((u, G, cls, "uko:" + kind))
    X("create temporary table _aux (urn text, uko_class text, kind text, name text, props jsonb, wkb bytea)")
    with B.conn.cursor().copy("copy _aux from stdin") as cp:
        for u, cls, kind, name, pr, wkb in aux:
            cp.write_row((u, cls, kind, name, json.dumps(pr, default=str), wkb))
    X(f"""insert into gkg.aux_entity select '{G}', urn, uko_class, kind, name, props,
          case when wkb is null then null else ST_GeomFromEWKB(wkb) end from _aux""")
    X("drop table _aux")
    X(f"drop table if exists {W}.zone_pol; create table {W}.zone_pol (zone text, policy text)")
    X(f"drop table if exists {W}.pol_rule; create table {W}.pol_rule (policy text, rule text)")
    with B.conn.cursor().copy(f"copy {W}.zone_pol from stdin") as cp:
        for z, p in zone_pol:
            cp.write_row((z, p))
    with B.conn.cursor().copy(f"copy {W}.pol_rule from stdin") as cp:
        for pk, p in policies.items():
            for ru in p["rules"]:
                cp.write_row((pk, ru))
    json.dump(notes_n, open(f"digitalcurb-notes-{TODAY}.json", "w"), indent=1)
    log(step="load", zones=sum(1 for a in aux if a[2] == "dc_curb_zone"), policies=len(policies), rules=len(rules),
        zone_policy_links=len(zone_pol), notes=notes_n)


def step_edges():
    for c in C.CURB_REL + ["uko:valueSource"]:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    a = "gkg.aux_entity a join gkg.entity s on s.geofence_id=a.geofence_id and s.urn=a.urn"
    e = lambda col: f"join gkg.entity o on o.geofence_id='{G}' and o.urn={col}"
    sm = (EDGE_SRC, EDGE_METH)
    edges("uko:curbZoneOnSegment", *sm, f"""select s.eid, o.eid, null::real from {a} {e("a.props->>'segment'")}
          where a.geofence_id='{G}' and a.kind='dc_curb_zone'""")
    edges("uko:hasCurbPolicy", *sm, f"""select z.eid, p.eid, null::real from {W}.zone_pol x
          join gkg.entity z on z.geofence_id='{G}' and z.urn=x.zone join gkg.entity p on p.geofence_id='{G}' and p.urn=x.policy""")
    edges("uko:hasCurbRule", *sm, f"""select p.eid, r.eid, null::real from {W}.pol_rule x
          join gkg.entity p on p.geofence_id='{G}' and p.urn=x.policy join gkg.entity r on r.geofence_id='{G}' and r.urn=x.rule""")
    edges("uko:curbActivity", *sm, f"""select s.eid, o.eid, null::real from {a}
          {e("'urn:urban-kg:'||(a.props->>'curbActivity')")} where a.geofence_id='{G}' and a.kind='dc_curb_rule'""")
    edges("uko:curbUserClass", *sm, f"""select s.eid, o.eid, null::real from {a}
          cross join lateral jsonb_array_elements_text(a.props->'curbUserClass') u(v)
          {e("'urn:urban-kg:'||u.v")} where a.geofence_id='{G}' and a.kind='dc_curb_rule'""")
    dows = "array['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY']"
    edges("uko:ruleDayOfWeek", *sm, f"""select s.eid, o.eid, null::real from {a}
          cross join lateral jsonb_array_elements_text(a.props->'ruleDayOfWeek') d(v)
          {e(f"'urn:route-event-kg:DOW_'||({dows})[d.v::int]")} where a.geofence_id='{G}' and a.kind='dc_curb_rule'""")
    edges("uko:valueSource", *sm, f"""select s.eid, o.eid, null::real from {a} {e(f"'{SRC_URN}'")}
          where a.geofence_id='{G}' and a.kind in ('dc_curb_zone','dc_curb_policy')""")
    sub = f"(select eid from gkg.entity where geofence_id='{G}' and src like 'uko:dc_curb%%')"
    for c in C.CURB_REL + ["uko:valueSource"]:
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
                  {"r": r, "w": ("domain" if side == "subj" else "range") + " (digital curb)", "n": bad})
                log(step="edges_check", relation=c, side=side, removed=bad)


def step_check():
    out = {}
    out["download"] = dict(zones=Q(f"select count(*) from {W}.zones")[0][0], policy_rows=Q(f"select count(*) from {W}.pol")[0][0])
    out["snap"] = dict(zip(["inside_city", "snapped", "with_side"], Q(f"select count(*), count(seg), count(side) from {W}.zsnap")[0]))
    out["snap_failures_by_tract"] = [dict(geoid=g, zones=int(n), failed=int(f)) for g, n, f in Q(f"""
        select coalesce(geoid,'no tract'), count(*), count(*) filter (where seg is null) from {W}.zsnap group by 1
        having count(*) filter (where seg is null) > 0 order by 3 desc""")]
    out["entities"] = dict(Q(f"select kind, count(*) from gkg.aux_entity where geofence_id='{G}' and kind like 'dc_curb%%' group by 1"))
    out["rules_by_activity"] = dict(Q(f"select props->>'curbActivity', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='dc_curb_rule' group by 1"))
    out["policies_by_super_category"] = dict(Q(f"""select props->>'policy_super_category', count(*) from gkg.aux_entity
        where geofence_id='{G}' and kind='dc_curb_policy' group by 1 order by 2 desc"""))
    out["policies_without_rule"] = Q(f"""select count(*) from gkg.aux_entity where geofence_id='{G}' and kind='dc_curb_policy'
        and jsonb_array_length(props->'rules')=0""")[0][0]
    out["zones_with_loading_rule"] = Q(f"""select count(distinct x.zone) from {W}.zone_pol x join {W}.pol_rule pr on pr.policy=x.policy
        join gkg.aux_entity r on r.geofence_id='{G}' and r.urn=pr.rule
        where r.props->>'curbActivity' in ('ACT_LOADING_GOODS','ACT_LOADING_PASSENGERS')""")[0][0]
    out["notes"] = json.load(open(f"digitalcurb-notes-{TODAY}.json"))
    # overlap with the DataSF zones from relations/curbs.py: same segment and side, overlap >= half of the shorter zone
    out["overlap_with_datasf"] = dict(Q(f"""
        with d as (select a.urn, a.props->>'segment' seg, a.props->>'curbSide' side, ST_Transform(a.geom, 3310) g
                   from gkg.aux_entity a where a.geofence_id='{G}' and a.kind='dc_curb_zone'),
             o as (select a.props->>'source' src, a.props->>'segment' seg, a.props->>'curbSide' side, ST_Transform(a.geom, 3310) g
                   from gkg.aux_entity a where a.geofence_id='{G}' and a.kind='curb_zone')
        select o.src, count(distinct d.urn) from d join o on o.seg=d.seg and o.side is not distinct from d.side
        where ST_Length(ST_Intersection(ST_Buffer(o.g, 8), d.g)) >= 0.5 * least(ST_Length(o.g), ST_Length(d.g))
        group by 1"""))
    z = out["entities"].get("dc_curb_zone", 0)
    ok_seg_src = Q(f"""select count(*) from gkg.entity z where z.geofence_id='{G}' and z.src='uko:dc_curb_zone' and
        exists (select 1 from gkg.edge x where x.subj=z.eid and x.rid={B.rid('uko:curbZoneOnSegment')}) and
        exists (select 1 from gkg.edge x where x.subj=z.eid and x.rid={B.rid('uko:valueSource')})""")[0][0]
    out["zones_with_segment_and_source"] = ok_seg_src
    out["edges"] = dict(Q(f"""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid)
        join gkg.provenance p on p.pid=x.pid where p.source=%(s)s group by 1 order by 1""", {"s": EDGE_SRC}))
    out["ok"] = z > 0 and ok_seg_src == z
    json.dump(out, open(f"digitalcurb-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **{k: v for k, v in out.items() if k != "snap_failures_by_tract"},
        tracts_with_failures=len(out["snap_failures_by_tract"]))


STEPS = {"schema": step_schema, "download": step_download, "snap": step_snap, "load": step_load, "edges": step_edges,
         "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
