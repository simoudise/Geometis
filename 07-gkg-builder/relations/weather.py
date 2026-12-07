"""Hourly weather at two San Francisco stations from NOAA's Global Hourly (Integrated Surface Database) data
(comfort brief of 2026-12-06, step 3). Public data only; nothing here reads trip tables.

python -m relations.weather STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: stage load edges check

Source: NOAA NCEI Access Data Service, dataset global-hourly (https://www.ncei.noaa.gov/access/services/data/v1),
downloaded by step stage into ~/geometis-data/gkg/public/2026-12-07-noaa (MANIFEST.tsv beside the files). US
government data, public domain. Period: 2024-01-01 to 2026-11-30 (UTC), which covers the April and June 2024 trip
deliveries and the months since.

Stations (checked in status checks s401 and s402 on 2026-12-07):
- 72494023234 San Francisco International Airport (KSFO): routine hourly METAR reports (report type FM-15) carry
  air temperature, dew point, wind and one-hour precipitation.
- 99401699999 "SAN FRANCISCO, CA US", 37.807 N 122.465 W, elevation 2 m (report type FM-13): hourly temperature, dew
  point and wind, no precipitation. The NCEI listing names no operator; the position is at the Presidio shore.
- The "SAN FRANCISCO DOWNTOWN" record (99999923272) holds daily summaries only in this dataset and is not used.

Rules (set by this loader):
- One report per station and hour: the routine report type above, the first one in the hour (UTC).
- Values: TMP and DEW in tenths of degrees Celsius, WND speed in tenths of meters per second (calm reports speed 0),
  AA1 depth in tenths of millimeters with a one-hour period only. 9999 means missing. A value is kept only when its
  quality code is one of 0, 1, 4, 5, 9, A, C, I, M, P, R, U (NOAA ISD format document: passed checks, or estimated
  and accepted); codes 2, 3, 6 and 7 (suspect or erroneous) drop the value.
- Also kept: dew point, visibility (VIS, meters; US reports stop at 16,093 m), total sky cover (GF1 oktas, else the
  highest GD1-GD3 summation layer as a METAR term), present weather (AU1-AU3 as METAR abbreviations, else MW1 as
  'ww NN'). Apparent temperature by the National Weather Service rule (uko:PROC_NWS_APPARENT_TEMPERATURE).
- Relative humidity is computed from temperature and dew point (uko:PROC_DEWPOINT_RELATIVE_HUMIDITY, Magnus formula,
  Alduchov and Eskridge 1996) and marked computed; the other values are marked observed (uko:PROC_SOURCE_TAG).
- Each value is a uko:MeasuredValue whose feature of interest is the station (sosa:hasFeatureOfInterest), with the
  report time as sosa:resultTime (column observed_at) and the local calendar date as period start and end.
"""
import csv, io, json, math, os, subprocess, sys, time
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_weatherwork"
U = "urn:urban-kg:"
DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-07-noaa")
KIND = "weather"
SRC = "weather"
TZ = ZoneInfo("America/Los_Angeles")
STATIONS = {"72494023234": "FM-15", "99401699999": "FM-13"}
CHUNKS = [("2024-01-01", "2024-12-31T23:59:59"), ("2025-01-01", "2025-12-31T23:59:59"), ("2026-01-01", "2026-11-30T23:59:59")]
GOOD_Q = set("0145 9ACIMPRU".replace(" ", ""))
API = "https://www.ncei.noaa.gov/access/services/data/v1"
DS_URN = f"{U}DataSource:noaa-ncei-global-hourly"
EDGE_SRC = "NOAA NCEI Global Hourly (ISD), stations 72494023234 and 99401699999, 2024-01 to 2026-11"
EDGE_METH = "relations/weather.py (rules in the module docstring)"


# --------------------------------------------------------------------------- report fields

AU_INT = {"1": "-", "2": "", "3": "+", "4": "VC"}
AU_DESC = {"1": "MI", "2": "PR", "3": "BC", "4": "DR", "5": "BL", "6": "SH", "7": "TS", "8": "FZ"}
AU_PRECIP = {"01": "DZ", "02": "RA", "03": "SN", "04": "SG", "05": "IC", "06": "PL", "07": "GR", "08": "GS", "09": "UP"}
AU_OBSC = {"1": "BR", "2": "FG", "3": "FU", "4": "VA", "5": "DU", "6": "SA", "7": "HZ", "8": "PY"}
AU_OTHER = {"1": "PO", "2": "SQ", "3": "FC", "4": "SS", "5": "DS"}
GD_COVER = {"0": "CLR", "1": "FEW", "2": "SCT", "3": "BKN", "4": "OVC", "5": "obscured", "6": "partially obscured"}


def present_weather(r):
    """METAR abbreviations from the automated present-weather groups AU1-AU3 (ISD format document code tables);
    'ww NN' from the manual group MW1 when no AU group is present; None when the report has neither."""
    parts = []
    for k in ("AU1", "AU2", "AU3"):
        f = (r.get(k) or "").split(",")
        if len(f) < 7 or f[6].strip() not in GOOD_Q:
            continue
        precip = (AU_INT.get(f[0], "") + AU_DESC.get(f[1], "") + AU_PRECIP.get(f[2], "")) if f[2] in AU_PRECIP or f[1] in AU_DESC else ""
        if precip:
            parts.append(precip)
        for code, table in ((f[3], AU_OBSC), (f[4], AU_OTHER)):
            if code in table:
                parts.append(table[code])
    if parts:
        return " ".join(parts)
    if any((r.get(k) or "").strip() for k in ("AU1", "AU2", "AU3")):
        return "none"
    mw = (r.get("MW1") or "").split(",")
    if len(mw) >= 2 and mw[0].isdigit() and mw[1].strip() in GOOD_Q:
        return f"ww {mw[0]}"
    return None


def cloud(r):
    """Total sky cover: oktas 0-8 from GF1 when given; otherwise the highest layer of the sky-cover summation (GD1-GD3)
    as a METAR term (CLR, FEW, SCT, BKN, OVC) with no okta value; 'obscured' for an obscured sky."""
    g = (r.get("GF1") or "").split(",")
    if len(g) >= 3 and g[2].strip() in GOOD_Q:
        if g[0].isdigit() and int(g[0]) <= 8:
            return float(int(g[0])), None
        if g[0] in ("09", "10"):
            return None, "obscured" if g[0] == "09" else "partially obscured"
    best = None
    for k in ("GD1", "GD2", "GD3"):
        f = (r.get(k) or "").split(",")
        if len(f) >= 3 and f[0] in GD_COVER and f[2].strip() in GOOD_Q:
            rank = int(f[0]) if f[0] in "01234" else 5
            if best is None or rank > best[0]:
                best = (rank, GD_COVER[f[0]])
    return (None, best[1]) if best else (None, None)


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


def step_stage():
    os.makedirs(DIR, exist_ok=True)
    for st in STATIONS:
        for a, b in CHUNKS:
            f = f"{DIR}/{st}_{a[:4]}_v2.csv"
            if not os.path.exists(f) or os.path.getsize(f) < 1000:
                url = (f"{API}?dataset=global-hourly&stations={st}&startDate={a}&endDate={b}"
                       "&dataTypes=TMP,DEW,WND,AA1,VIS,GF1,GD1,GD2,GD3,AU1,AU2,AU3,MW1,REPORT_TYPE,NAME,LATITUDE,LONGITUDE,ELEVATION&format=csv&units=metric")
                subprocess.run(["curl", "-sSfL", "--retry", "5", "--retry-delay", "20", "-m", "600", "-o", f, url], check=True)
                with open(f"{DIR}/MANIFEST.tsv", "a") as m:
                    m.write(f"{os.path.basename(f)}\t{url}\t{datetime.now(timezone.utc).isoformat()}\t{os.path.getsize(f)}\n")
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.obs; create table {W}.obs (station text, observed_at timestamptz, local_date date, var text,
          value double precision, derivation text, procedure text, category text)""")
    X(f"drop table if exists {W}.station; create table {W}.station (station text primary key, name text, lat float, lon float, elev float)")
    tally = {"rows": 0, "kept_hours": 0, "dropped_quality": 0, "missing": 0}
    stations = {}
    with B.conn.cursor().copy(f"copy {W}.obs from stdin") as cp:
        for st, rtype in STATIONS.items():
            seen = set()
            for a, _ in CHUNKS:
                for r in csv.DictReader(open(f"{DIR}/{st}_{a[:4]}_v2.csv", encoding="utf-8")):
                    tally["rows"] += 1
                    stations.setdefault(st, (r.get("NAME"), r.get("LATITUDE"), r.get("LONGITUDE"), r.get("ELEVATION")))
                    if (r.get("REPORT_TYPE") or "").strip() != rtype:
                        continue
                    t = datetime.fromisoformat(r["DATE"]).replace(tzinfo=timezone.utc)
                    hour = t.replace(minute=0, second=0)
                    if hour in seen:
                        continue
                    seen.add(hour)
                    tally["kept_hours"] += 1
                    ld = t.astimezone(TZ).date()
                    vals = {}

                    def take(field, idx_v, idx_q, scale, key, extra_ok=True):
                        p = (r.get(field) or "").split(",")
                        if len(p) <= max(idx_v, idx_q) or not extra_ok:
                            return
                        v, q = p[idx_v], p[idx_q].strip()
                        if v.lstrip("+-") in ("9999", "99999", "999"):
                            tally["missing"] += 1; return
                        if q not in GOOD_Q:
                            tally["dropped_quality"] += 1; return
                        vals[key] = int(v) / scale

                    take("TMP", 0, 1, 10, "t")
                    take("DEW", 0, 1, 10, "td")
                    take("WND", 3, 4, 10, "wind")
                    aa = (r.get("AA1") or "").split(",")
                    take("AA1", 1, 3, 10, "precip", extra_ok=len(aa) >= 4 and aa[0] == "01")
                    vis = (r.get("VIS") or "").split(",")
                    if len(vis) >= 2 and vis[0] != "999999":
                        if vis[1].strip() in GOOD_Q:
                            vals["vis"] = float(int(vis[0]))
                        else:
                            tally["dropped_quality"] += 1
                    cover, cover_cat = cloud(r)
                    wx = present_weather(r)
                    row = lambda var, v, der="observed", proc="PROC_SOURCE_TAG", cat=None: cp.write_row([st, t, ld, var, v, der, proc, cat])
                    for key, var in (("t", "VAR_AIR_TEMPERATURE_C"), ("td", "VAR_DEW_POINT_C"), ("wind", "VAR_WIND_SPEED_MS"),
                                     ("precip", "VAR_PRECIPITATION_MM"), ("vis", "VAR_VISIBILITY_M")):
                        if key in vals:
                            row(var, vals[key], cat=("trace" if key == "precip" and aa[2:3] == ["2"] else None))
                    if cover is not None or cover_cat is not None:
                        row("VAR_CLOUD_COVER_OKTAS", cover, cat=cover_cat)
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
        for st, (n, la, lo, el) in stations.items():
            cp.write_row([st, n, float(la), float(lo), float(el)])
    log(step="stage", **tally, stations=Q(f"select * from {W}.station"),
        by_var=Q(f"select station, var, count(*), round(min(value)::numeric,1), round(max(value)::numeric,1) from {W}.obs group by 1,2 order by 1,2"))


def step_load():
    X("alter table gkg.measured_value add column if not exists observed_at timestamptz, add column if not exists derivation text, "
      "add column if not exists category_value text")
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
      {"g": G, "u": DS_URN, "n": "NOAA NCEI Global Hourly (Integrated Surface Database)",
       "p": json.dumps({"url": API, "sourceLicense": "public domain (US government data)", "retrievedOn": date.today().isoformat(),
                        "sourceDate": date.today().isoformat(), "spatialResolutionM": None,
                        "sourceQualityNote": "Station reports; values kept only with passing quality codes (relations/weather.py)."})})
    C.ent(DS_URN, "uko:DataSource", "aux:data_source")
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          select '{G}', '{U}WeatherStation:noaa-isd:'||station, 'uko:WeatherStation', 'weather_station', name,
                 jsonb_build_object('isd_id', station, 'elevation_m', elev), ST_SetSRID(ST_MakePoint(lon, lat), 4326) from {W}.station""")
    X(f"""insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, geofence_id, uko_class, '{SRC}' from gkg.aux_entity
          where geofence_id='{G}' and kind='weather_station'""")
    X(f"""alter table {W}.obs add column if not exists urn text;
          update {W}.obs set urn='{U}MeasuredValue:noaa-isd:'||station||':'||var||':'||to_char(observed_at at time zone 'UTC','YYYY-MM-DD"T"HH24:MI"Z"')""")
    dup = Q(f"select count(*) - count(distinct urn) from {W}.obs")[0][0]
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select distinct urn, '{G}', 'uko:MeasuredValue', '{SRC}' from {W}.obs")
    X(f"""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, period_start, period_end, procedure, source_table,
             source_eid, crash_derived, derivation, observed_at, category_value)
          select distinct on (o.urn) e.eid, '{KIND}', s.eid, 'uko:'||o.var, o.value,
                 case o.var when 'VAR_AIR_TEMPERATURE_C' then 'degrees Celsius' when 'VAR_DEW_POINT_C' then 'degrees Celsius'
                            when 'VAR_APPARENT_TEMPERATURE_C' then 'degrees Celsius' when 'VAR_PRECIPITATION_MM' then 'millimeters in one hour'
                            when 'VAR_WIND_SPEED_MS' then 'meters per second' when 'VAR_VISIBILITY_M' then 'meters'
                            when 'VAR_CLOUD_COVER_OKTAS' then 'oktas' when 'VAR_RELATIVE_HUMIDITY_PCT' then 'percent' end,
                 o.local_date, o.local_date, 'uko:'||o.procedure, 'NOAA global-hourly '||o.station, d.eid, false, o.derivation, o.observed_at,
                 o.category
          from {W}.obs o join gkg.entity e on e.geofence_id='{G}' and e.urn=o.urn
          join gkg.entity s on s.geofence_id='{G}' and s.urn='{U}WeatherStation:noaa-isd:'||o.station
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
    o["hours_expected_per_station"] = 24 * (date(2026, 11, 30) - date(2024, 1, 1)).days + 24
    o["sfo_june_2024_mean_temp"] = Q(f"""select round(avg(v.value)::numeric,2) from gkg.measured_value v join gkg.entity s on s.eid=v.feature_eid
                                  where v.kind='{KIND}' and v.variable='uko:VAR_AIR_TEMPERATURE_C' and s.urn like '%%72494023234'
                                  and v.period_start between '2024-06-01' and '2024-06-30'""")[0][0]
    o["sfo_2024_precip_total_mm"] = Q(f"""select round(sum(v.value)::numeric,1) from gkg.measured_value v join gkg.entity s on s.eid=v.feature_eid
                                  where v.kind='{KIND}' and v.variable='uko:VAR_PRECIPITATION_MM' and s.urn like '%%72494023234'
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
