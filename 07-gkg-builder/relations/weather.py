"""Hourly weather at two San Francisco stations from NOAA's Global Historical Climatology Network hourly (GHCNh)
(comfort brief of 2026-12-06, step 3; source changed on 2026-12-07 at Evangelos's request for data "as current as
possible"). Public data only; nothing here reads trip tables.

python -m relations.weather STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: stage load edges check. Rerunning all four refreshes the load to the latest published report.

Source: NOAA NCEI GHCNh version 1 (doi:10.25921/jp3d-3v19), by-year parquet files from
https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/, downloaded by step stage
into ~/geometis-data/gkg/public/2026-12-07-ghcnh (MANIFEST.tsv beside the files; the current year is downloaded again
on every run). GHCNh replaces the Integrated Surface Database (ISD), which this loader used before; NCEI stopped
updating the ISD files of both stations after 2025-08-26. Documentation: ghcnh_DOCUMENTATION.pdf,
ghcnh-sky-cover-elements.pdf, ghcnh-present-weather-elements.pdf and ghcnh-source-list.pdf in the GHCNh doc folder.
US government data. GHCNh's source list marks sources 222 and 223 "WMO Resolution 40"; both are US government
networks (NOAA C-MAN and the US Air Force 14th Weather Squadron).
Period: 2024-01-01 (UTC) to the latest published report. On 2026-12-07 the SFO file ran to 2026-12-05 18:56 UTC.

Stations (status checks s412-s416 on 2026-12-07):
- USW00023234 San Francisco International Airport (ISD 72494023234): routine METAR reports (report type FM15) carry
  air temperature, dew point, wind, visibility, sky cover, present weather and precipitation.
- USL000FTPC1 Fort Point at the Presidio shore (ISD 99401699999, C-MAN station FTPC1; report type FM13): temperature
  and wind only. Its GHCNh record ends on 2026-03-26.
- USW00023272 "SAN FRANCISCO DWTN" is not used: its hourly record ends in August 2024 and holds precipitation only.

Rules (set by this loader):
- One report per station and hour (UTC): the routine report type above. When an hour holds more than one routine
  report, the loader keeps the one from the preferred source (343, 413, 222, 223, 412, other) and then the latest.
- Quality: a value is dropped when its quality code is a lower-case letter (GHCNh's own checks, documentation table
  3), or, for sources 220-223, 347 and 348, any code except 0, 1 and 4 (2 suspect, 3 erroneous, 5 removed), or, for
  other sources, any code except 0, 1, 4, 5, 9, A, U, P, I, M and R (2, 3, 6 and 7 are suspect or erroneous). An
  empty code passes.
- Each variable is taken only when its own report type is the routine type. GHCNh merges values from other report
  types into the same row; at SFO in April-November 2026 it filled precipitation from source 412 (report type FM94_1)
  with amounts that no METAR report shows (July 2026: 145 mm; the IEM archive of SFO's METAR reports: 0 mm).
- Visibility 0 is GHCNh's code for METAR 'M1/4SM' (less than a quarter mile); those values carry category
  "below 400 m".
- Units as published: degrees Celsius, meters per second, millimeters; visibility in kilometers is stored in meters.
- Precipitation: the routine report's value (the total since the previous routine report, documentation section IX).
  Measurement code T or 2 marks a trace (category "trace"); code 1 (measurement impossible or inaccurate) drops the
  value. An hour without a precipitation group gets no precipitation value (no zero is assumed).
- Sky cover: the highest reported summation layer (sky_cover_summation_1-4), stored as its METAR term (CLR, FEW, SCT,
  BKN, OVC; VV is stored as "obscured", X as "partially obscured"). An okta value is stored only when the source
  reports the second (okta) code; SFO reports none in 2024-2026, so cloud cover carries categories only.
- Present weather: the automated groups AU1-AU3 as METAR abbreviations; when no AU group is present, MW1 as 'ww NN'
  (WMO code table 4677).
- Relative humidity is computed from temperature and dew point (uko:PROC_DEWPOINT_RELATIVE_HUMIDITY, Magnus formula,
  Alduchov and Eskridge 1996) and marked computed; apparent temperature by the National Weather Service rule
  (uko:PROC_NWS_APPARENT_TEMPERATURE), marked computed; the other values are marked observed (uko:PROC_SOURCE_TAG).
- Each value is a uko:MeasuredValue whose feature of interest is the station (sosa:hasFeatureOfInterest), with the
  report time as sosa:resultTime (column observed_at) and the local calendar date as period start and end.
"""
import json, math, os, subprocess, sys, time
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_weatherwork"
U = "urn:urban-kg:"
DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-07-ghcnh")
COMMON = os.environ.get("GEOMETIS_SOURCE_SET", "full") == "common"
KIND = "weather"
SRC = "weather"
TZ = ZoneInfo("America/Los_Angeles")
STATIONS = {"USW00023234": ("FM15", "72494023234"), "USL000FTPC1": ("FM13", "99401699999")}
FIRST_YEAR = 2024
BASE = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year"
DS_URN = f"{U}DataSource:noaa-ncei-ghcnh"
EDGE_SRC = "NOAA NCEI GHCNh hourly, stations USW00023234 and USL000FTPC1, 2024-01 to latest"
EDGE_METH = "relations/weather.py (rules in the module docstring)"
OLD_EDGE_SRC = "NOAA NCEI Global Hourly (ISD), stations 72494023234 and 99401699999, 2024-01 to 2026-11"
OLD_DS_URN = f"{U}DataSource:noaa-ncei-global-hourly"
SOURCE_RANK = {"343": 0, "413": 1, "222": 2, "223": 3, "412": 4}
GOOD_LEGACY_A = set("014")                    # sources 220-223, 347, 348
GOOD_LEGACY_B = set("0145 9AUPIMR".replace(" ", ""))   # sources 313-315, 322, 335, 343, 344, 346 and others
SKY = {"CLR": "CLR", "FEW": "FEW", "SCT": "SCT", "BKN": "BKN", "OVC": "OVC", "VV": "obscured", "X": "partially obscured"}


def good(q, source):
    """True when a quality code lets the value through (rules in the module docstring)."""
    q = (q or "").strip()
    if not q:
        return True
    if any(ch.islower() for ch in q):
        return False
    s = (source or "").strip()
    ok = GOOD_LEGACY_A if s in ("220", "221", "222", "223", "347", "348") else GOOD_LEGACY_B
    return all(ch in ok for ch in q.replace(";", "").replace(",", ""))


def present_weather(r):
    """METAR abbreviations from AU1-AU3 (value before the colon, e.g. '-RA:02' -> '-RA'); else 'ww NN' from MW1."""
    parts = []
    for k in ("pres_wx_AU1", "pres_wx_AU2", "pres_wx_AU3"):
        v = (r.get(k) or "").strip()
        if v and good(r.get(k + "_Quality_Code"), r.get(k + "_Source_Code")):
            parts.append(v.split(":")[0])
    if parts:
        return " ".join(dict.fromkeys(parts))
    v = (r.get("pres_wx_MW1") or "").strip()
    if v and good(r.get("pres_wx_MW1_Quality_Code"), r.get("pres_wx_MW1_Source_Code")):
        code = v.split(":")[-1]
        if code.isdigit():
            return f"ww {int(code):02d}"
    return None


def cloud(r):
    """(oktas or None, category or None) from the highest reported sky-cover summation layer."""
    for i in (4, 3, 2, 1):
        k = f"sky_cover_summation_{i}"
        v = (r.get(k) or "").strip()
        if not v or not good(r.get(k + "_Quality_Code"), r.get(k + "_Source_Code")):
            continue
        c1, _, c2 = v.partition(";")
        term = SKY.get(c1.split(":")[0]) if c1 else None
        okta = float(int(c2)) if c2.strip().isdigit() and int(c2) <= 8 else None
        if term or okta is not None:
            return okta, term
    return None, None


def apparent_c(t_c, rh, wind_ms):
    """National Weather Service apparent temperature, returned in Celsius. Wind chill (NWS 2001 formula) at 50 F or
    below with wind above 3 mph; heat index (NWS Weather Prediction Center procedure, Rothfusz 1990) above 80 F;
    otherwise the air temperature (National Digital Forecast Database definition)."""
    t = t_c * 9 / 5 + 32
    v = wind_ms * 2.2369362921
    if t <= 50 and v > 3:
        f = 35.74 + 0.6215 * t - 35.75 * v ** 0.16 + 0.4275 * t * v ** 0.16
    elif t > 80:
        hi = (0.5 * (t + 61.0 + (t - 68.0) * 1.2 + rh * 0.094) + t) / 2   # simple formula averaged with T
        if hi >= 80:
            hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh - 0.22475541 * t * rh - 0.00683783 * t * t
                  - 0.05481717 * rh * rh + 0.00122874 * t * t * rh + 0.00085282 * t * rh * rh - 0.00000199 * t * t * rh * rh)
            if rh < 13 and 80 <= t <= 112:
                hi -= ((13 - rh) / 4) * math.sqrt((17 - abs(t - 95)) / 17)
            elif rh > 85 and 80 <= t <= 87:
                hi += ((rh - 85) / 10) * ((87 - t) / 5)
        f = hi
    else:
        f = t
    return (f - 32) * 5 / 9


MAIN = ("temperature", "dew_point_temperature", "wind_speed", "precipitation", "visibility")


def files():
    """(station, year, path) for every year file; downloads missing years and the current year again."""
    os.makedirs(DIR, exist_ok=True)
    now = datetime.now(timezone.utc).year
    out = []
    for st in STATIONS:
        for y in range(FIRST_YEAR, now + 1):
            f = f"{DIR}/GHCNh_{st}_{y}.parquet"
            url = f"{BASE}/{y}/parquet/GHCNh_{st}_{y}.parquet"
            if COMMON:
                # Common-source graph: read the year files the full GKG loaded, with no new download, so both graphs
                # hold the same weather records (build plan docs/common-graph-build-plan-2026-12-16.md).
                if os.path.exists(f):
                    out.append((st, y, f))
                continue
            if y == now or not os.path.exists(f):
                r = subprocess.run(["curl", "-sSfL", "--retry", "5", "--retry-delay", "20", "-m", "600", "-o", f + ".part", url])
                if r.returncode != 0:
                    if os.path.exists(f):
                        log(warning="download failed, keeping the earlier copy", url=url)
                    else:
                        log(warning="no file for this station and year", url=url); continue
                else:
                    os.replace(f + ".part", f)
                    md5 = subprocess.run(["md5", "-q", f], capture_output=True, text=True).stdout.strip()
                    with open(f"{DIR}/MANIFEST.tsv", "a") as m:
                        m.write(f"{os.path.basename(f)}\t{url}\t{datetime.now(timezone.utc).isoformat()}\t{os.path.getsize(f)}\t{md5}\n")
            out.append((st, y, f))
    return out


def routine_rows(path, rtype):
    """Rows of one year file whose main variables come from the routine report type, one per UTC hour."""
    import duckdb
    con = duckdb.connect()
    cur = con.execute(f"select * from read_parquet('{path}')")
    names = [d[0] for d in cur.description]
    best = {}
    for tup in cur.fetchall():
        r = dict(zip(names, tup))
        if rtype not in {r.get(f"{v}_Report_Type") for v in MAIN}:
            continue
        t = datetime.fromisoformat(str(r["DATE"])).replace(tzinfo=timezone.utc)
        h = t.replace(minute=0, second=0)
        srcs = [r.get(f"{v}_Source_Code") for v in MAIN if r.get(f"{v}_Report_Type") == rtype]
        rank = min(SOURCE_RANK.get(str(s), 9) for s in srcs)
        key = (rank, -t.timestamp())
        if h not in best or key < best[h][0]:
            best[h] = (key, t, r)
    return [(t, r) for _, t, r in best.values()], None


def num(r, var):
    v = r.get(var)
    if v is None or str(v).strip() == "":
        return None
    return float(v)


def step_stage():
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.obs; create table {W}.obs (station text, observed_at timestamptz, local_date date, var text,
          value double precision, derivation text, procedure text, category text, source_code text)""")
    X(f"drop table if exists {W}.station; create table {W}.station (station text primary key, isd_id text, name text, lat float, lon float, elev float)")
    tally = {"routine_hours": 0, "dropped_quality": 0, "dropped_precip_inaccurate": 0, "dropped_other_report_type": 0}
    stations = {}
    with B.conn.cursor().copy(f"copy {W}.obs from stdin") as cp:
        for st, y, path in files():
            rtype, isd = STATIONS[st]
            rows, _ = routine_rows(path, rtype)
            for t, r in rows:
                stations.setdefault(st, (isd, r.get("Station_name"), num(r, "LATITUDE"), num(r, "LONGITUDE"), num(r, "ELEVATION")))
                tally["routine_hours"] += 1
                ld = t.astimezone(TZ).date()
                vals, srcs = {}, {}
                for key, var in (("t", "temperature"), ("td", "dew_point_temperature"), ("wind", "wind_speed"),
                                 ("precip", "precipitation"), ("vis", "visibility")):
                    v = num(r, var)
                    if v is None:
                        continue
                    if r.get(f"{var}_Report_Type") != rtype:     # GHCNh merges other report types into the same row
                        tally["dropped_other_report_type"] = tally.get("dropped_other_report_type", 0) + 1; continue
                    s = r.get(f"{var}_Source_Code")
                    if not good(r.get(f"{var}_Quality_Code"), s):
                        tally["dropped_quality"] += 1; continue
                    if key == "precip" and (r.get("precipitation_Measurement_Code") or "").strip() == "1":
                        tally["dropped_precip_inaccurate"] += 1; continue
                    vals[key], srcs[key] = (v * 1000 if key == "vis" else v), s
                trace = (r.get("precipitation_Measurement_Code") or "").strip() in ("T", "2")
                row = lambda var, v, der="observed", proc="PROC_SOURCE_TAG", cat=None, s=None: cp.write_row([st, t, ld, var, v, der, proc, cat, s])
                for key, var in (("t", "VAR_AIR_TEMPERATURE_C"), ("td", "VAR_DEW_POINT_C"), ("wind", "VAR_WIND_SPEED_MS"),
                                 ("precip", "VAR_PRECIPITATION_MM"), ("vis", "VAR_VISIBILITY_M")):
                    if key in vals:
                        cat = "trace" if key == "precip" and trace else None
                        if key == "vis" and vals[key] == 0:
                            cat = "below 400 m"        # GHCNh writes METAR 'M1/4SM' (less than a quarter mile) as 0
                        row(var, vals[key], cat=cat, s=srcs[key])
                okta, cat = cloud(r)
                if okta is not None or cat is not None:
                    row("VAR_CLOUD_COVER_OKTAS", okta, cat=cat)
                wx = present_weather(r)
                if wx is not None:
                    row("VAR_PRESENT_WEATHER", None, cat=wx)
                if "t" in vals and "td" in vals:
                    a_, b_ = 17.625, 243.04
                    rh = min(100.0, 100 * math.exp(a_ * vals["td"] / (b_ + vals["td"])) / math.exp(a_ * vals["t"] / (b_ + vals["t"])))
                    row("VAR_RELATIVE_HUMIDITY_PCT", round(rh, 2), "computed", "PROC_DEWPOINT_RELATIVE_HUMIDITY")
                    if "wind" in vals:
                        row("VAR_APPARENT_TEMPERATURE_C", round(apparent_c(vals["t"], rh, vals["wind"]), 2), "computed",
                            "PROC_NWS_APPARENT_TEMPERATURE")
    with B.conn.cursor().copy(f"copy {W}.station from stdin") as cp:
        for st, (isd, n, la, lo, el) in stations.items():
            cp.write_row([st, isd, n, la, lo, el])
    log(step="stage", **tally, stations=Q(f"select * from {W}.station"),
        by_var=Q(f"""select station, var, count(*), min(observed_at), max(observed_at), round(min(value)::numeric,1),
                     round(max(value)::numeric,1) from {W}.obs group by 1,2 order by 1,2"""),
        sources=Q(f"select station, source_code, count(*) from {W}.obs group by 1,2 order by 1,2"),
        sfo_june_2024_mean_temp=Q(f"""select round(avg(value)::numeric,2), count(*) from {W}.obs where station='USW00023234'
                     and var='VAR_AIR_TEMPERATURE_C' and local_date between '2024-06-01' and '2024-06-30'"""),
        sfo_precip_by_year=Q(f"""select extract(year from observed_at at time zone 'UTC'), round(sum(value)::numeric,1),
                     count(*) filter (where category='trace') from {W}.obs where station='USW00023234' and var='VAR_PRECIPITATION_MM' group by 1 order by 1"""),
        cloud=Q(f"select category, count(*) from {W}.obs where var='VAR_CLOUD_COVER_OKTAS' group by 1 order by 2 desc"),
        wx_top=Q(f"select category, count(*) from {W}.obs where var='VAR_PRESENT_WEATHER' group by 1 order by 2 desc limit 15"))


def step_load():
    X("alter table gkg.measured_value add column if not exists observed_at timestamptz, add column if not exists derivation text, "
      "add column if not exists category_value text")
    for c in RELS:   # edges of the earlier ISD load (same relations, earlier source string)
        C.reset_source(c, OLD_EDGE_SRC, EDGE_METH)
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    X("delete from gkg.aux_entity where geofence_id=%(g)s and urn=%(u)s", {"g": G, "u": OLD_DS_URN})
    X("delete from gkg.entity where geofence_id=%(g)s and urn=%(u)s", {"g": G, "u": OLD_DS_URN})
    X(f"delete from gkg.measured_value where kind='{KIND}'")
    X(f"delete from gkg.entity where geofence_id='{G}' and src='{SRC}'")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind='weather_station'")
    for v in ("VAR_AIR_TEMPERATURE_C", "VAR_PRECIPITATION_MM", "VAR_WIND_SPEED_MS", "VAR_RELATIVE_HUMIDITY_PCT", "VAR_DEW_POINT_C",
              "VAR_VISIBILITY_M", "VAR_CLOUD_COVER_OKTAS", "VAR_APPARENT_TEMPERATURE_C", "VAR_PRESENT_WEATHER"):
        C.ent(U + v, "uko:WeatherVariable", "uko_individual")
    for p in ("PROC_SOURCE_TAG", "PROC_DEWPOINT_RELATIVE_HUMIDITY", "PROC_NWS_APPARENT_TEMPERATURE"):
        C.ent(U + p, "uko:EstimationProcedure", "uko_individual")
    for dv in ("OBSERVED", "COMPUTED"):
        C.ent(U + "DERIVATION_" + dv, "uko:ValueDerivation", "uko_individual")
    X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
      "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
      {"g": G, "u": DS_URN, "n": "NOAA NCEI Global Historical Climatology Network hourly (GHCNh) version 1",
       "p": json.dumps({"url": BASE, "doi": "10.25921/jp3d-3v19", "sourceLicense": "US government data; NOAA asks users not to present modified data as original NOAA data", "retrievedOn": date.today().isoformat(),
                        "sourceDate": date.today().isoformat(), "spatialResolutionM": None,
                        "sourceQualityNote": "Station reports; one routine report per hour; values kept only with passing quality codes (relations/weather.py). Latest report in this load: " + str(Q(f"select max(observed_at) from {W}.obs")[0][0])})})
    C.ent(DS_URN, "uko:DataSource", "aux:data_source")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', '{U}WeatherStation:ghcnh:'||station, 'uko:WeatherStation', 'weather_station', name,
                 jsonb_build_object('ghcnh_id', station, 'isd_id', isd_id, 'elevation_m', elev), ST_SetSRID(ST_MakePoint(lon, lat), 4326) from {W}.station""")
    X(f"""insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, geofence_id, uko_class, '{SRC}' from gkg.aux_entity
          where geofence_id='{G}' and kind='weather_station'""")
    X(f"""alter table {W}.obs add column if not exists urn text;
          update {W}.obs set urn='{U}MeasuredValue:ghcnh:'||station||':'||var||':'||to_char(observed_at at time zone 'UTC','YYYY-MM-DD"T"HH24:MI"Z"')""")
    dup = Q(f"select count(*) - count(distinct urn) from {W}.obs")[0][0]
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select distinct urn, '{G}', 'uko:MeasuredValue', '{SRC}' from {W}.obs")
    X(f"""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end, procedure, source_table,
             source_eid, crash_derived, derivation, observed_at, category_value)
          select distinct on (o.urn) e.eid, '{KIND}', s.eid, 'uko:'||o.var, o.value,
                 case o.var when 'VAR_AIR_TEMPERATURE_C' then 'degrees Celsius' when 'VAR_DEW_POINT_C' then 'degrees Celsius'
                            when 'VAR_APPARENT_TEMPERATURE_C' then 'degrees Celsius' when 'VAR_PRECIPITATION_MM' then 'millimeters in one hour'
                            when 'VAR_WIND_SPEED_MS' then 'meters per second' when 'VAR_VISIBILITY_M' then 'meters'
                            when 'VAR_CLOUD_COVER_OKTAS' then 'oktas' when 'VAR_RELATIVE_HUMIDITY_PCT' then 'percent' end,
                 o.local_date, o.local_date, 'uko:'||o.procedure, 'NOAA GHCNh '||o.station||coalesce(' source '||o.source_code, ''), d.eid, false, o.derivation, o.observed_at,
                 o.category
          from {W}.obs o join gkg.entity e on e.geofence_id='{G}' and e.urn=o.urn
          join gkg.entity s on s.geofence_id='{G}' and s.urn='{U}WeatherStation:ghcnh:'||o.station
          join gkg.entity d on d.geofence_id='{G}' and d.urn='{DS_URN}'""")
    log(step="load", duplicate_urns=dup, rows=Q(f"select variable, count(*) from gkg.measured_value where kind='{KIND}' group by 1 order by 1"))


RELS = ["sosa:hasFeatureOfInterest", "sosa:observedProperty", "sosa:usedProcedure", "uko:valueSource", "uko:valueDerivation"]


def step_edges():
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    mv = f"from gkg.measured_value v where v.kind='{KIND}'"
    ind = lambda col: f"join gkg.entity i on i.geofence_id='{G}' and i.urn='{U}'||substr(v.{col}, 5)"
    edges("sosa:hasFeatureOfInterest", *sm, f"select v.eid, v.feature_eid, null::real {mv}")
    edges("sosa:observedProperty", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {ind('variable')} where v.kind='{KIND}'")
    edges("sosa:usedProcedure", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {ind('procedure')} where v.kind='{KIND}'")
    edges("uko:valueSource", *sm, f"select v.eid, v.source_eid, null::real {mv}")
    edges("uko:valueDerivation", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          join gkg.entity i on i.geofence_id='{G}' and i.urn='{U}DERIVATION_'||upper(v.derivation) where v.kind='{KIND}'""")


def step_check():
    o = {}
    o["by_station_var"] = Q(f"""select a.name, v.variable, count(*), min(v.observed_at), max(v.observed_at), round(min(v.value)::numeric,1),
                                round(avg(v.value)::numeric,1), round(max(v.value)::numeric,1)
                                from gkg.measured_value v join gkg.entity s on s.eid=v.feature_eid
                                join gkg.aux_entity a on a.geofence_id=s.geofence_id and a.urn=s.urn
                                where v.kind='{KIND}' group by 1,2 order by 1,2""")
    o["latest_report"] = Q(f"select max(observed_at) from gkg.measured_value where kind='{KIND}'")[0][0]
    o["sfo_hours_with_temperature_by_year"] = Q(f"""select extract(year from v.observed_at at time zone 'UTC'), count(*) from gkg.measured_value v
                                  join gkg.entity s on s.eid=v.feature_eid where v.kind='{KIND}' and v.variable='uko:VAR_AIR_TEMPERATURE_C'
                                  and s.urn like '%%USW00023234' group by 1 order by 1""")
    o["edges_to_missing_entities"] = Q(f"""select count(*) from gkg.edge x join gkg.provenance p on p.pid=x.pid
                                  where p.source=%(s)s and (not exists (select 1 from gkg.entity e where e.eid=x.subj) or not exists (select 1 from gkg.entity e2 where e2.eid=x.obj))""", {"s": EDGE_SRC})[0][0]
    o["sfo_june_2024_mean_temp"] = Q(f"""select round(avg(v.value)::numeric,2) from gkg.measured_value v join gkg.entity s on s.eid=v.feature_eid
                                  where v.kind='{KIND}' and v.variable='uko:VAR_AIR_TEMPERATURE_C' and s.urn like '%%USW00023234'
                                  and v.period_start between '2024-06-01' and '2024-06-30'""")[0][0]
    o["sfo_2024_precip_total_mm"] = Q(f"""select round(sum(v.value)::numeric,1) from gkg.measured_value v join gkg.entity s on s.eid=v.feature_eid
                                  where v.kind='{KIND}' and v.variable='uko:VAR_PRECIPITATION_MM' and s.urn like '%%USW00023234'
                                  and v.observed_at >= '2024-01-01' and v.observed_at < '2025-01-01'""")[0][0]
    o["present_weather_top"] = Q(f"""select category_value, count(*) from gkg.measured_value where kind='{KIND}'
                                  and variable='uko:VAR_PRESENT_WEATHER' group by 1 order by 2 desc limit 15""")
    o["cloud_categories"] = Q(f"""select coalesce(value::text, category_value), count(*) from gkg.measured_value where kind='{KIND}'
                                  and variable='uko:VAR_CLOUD_COVER_OKTAS' group by 1 order by 2 desc""")
    o["sfo_apparent_minus_air_c"] = Q(f"""select round(min(a.value-t.value)::numeric,1), round(max(a.value-t.value)::numeric,1)
                                  from gkg.measured_value a join gkg.measured_value t on t.kind=a.kind and t.feature_eid=a.feature_eid
                                  and t.observed_at=a.observed_at and t.variable='uko:VAR_AIR_TEMPERATURE_C'
                                  where a.kind='{KIND}' and a.variable='uko:VAR_APPARENT_TEMPERATURE_C'""")
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
                           where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    json.dump(o, open(f"weather-check-{date.today().isoformat()}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"stage": step_stage, "load": step_load, "edges": step_edges, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
