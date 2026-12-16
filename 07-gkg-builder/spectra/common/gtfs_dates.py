"""Service-date range of the latest static GTFS feed of each graded city's transit agencies (Mobility Database).

Rules: download files.mobilitydatabase.org/<id>/latest.zip; read calendar.txt and calendar_dates.txt; a date has
service in a feed when at least one service_id is active on it (calendar weekday flag within start/end, plus
calendar_dates exception_type 1, minus exception_type 2). Prints, per feed, the first and last date with service,
and finally the dates (Wednesdays) on which every feed has service. Public data; nothing is stored but a JSON.
"""
import csv, io, json, sys, urllib.request, zipfile
from datetime import date, timedelta

FEEDS = {"mdb-3519": "Kansas City KCATA", "mdb-409": "Pittsburgh PRT", "mdb-1330": "Seattle King County Metro",
         "mdb-3728": "Seattle Sound Transit", "mdb-247": "Portland TriMet", "mdb-3621": "Sacramento SacRT",
         "mdb-2455": "Oakland AC Transit", "mdb-53": "Oakland BART", "mdb-90": "Fresno FAX",
         "mdb-98": "Riverside RTA"}

def d(s): return date(int(s[:4]), int(s[4:6]), int(s[6:8]))

def service_dates(z):
    days = set()
    names = z.namelist()
    if "calendar.txt" in names:
        for r in csv.DictReader(io.TextIOWrapper(z.open("calendar.txt"), "utf-8-sig")):
            wk = [r[k] == "1" for k in ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")]
            x, e = d(r["start_date"]), d(r["end_date"])
            while x <= e:
                if wk[x.weekday()]: days.add((r["service_id"], x))
                x += timedelta(1)
    if "calendar_dates.txt" in names:
        for r in csv.DictReader(io.TextIOWrapper(z.open("calendar_dates.txt"), "utf-8-sig")):
            k = (r["service_id"], d(r["date"]))
            if r["exception_type"].strip() == "1": days.add(k)
            else: days.discard(k)
    return {x for _, x in days}

out = {}
for fid, name in FEEDS.items():
    try:
        req = urllib.request.Request(f"https://files.mobilitydatabase.org/{fid}/latest.zip",
                                     headers={"User-Agent": "geometis-gtfs-check/1.0"})
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(req, timeout=120).read()))
        s = service_dates(z)
        out[fid] = {"name": name, "first": min(s).isoformat(), "last": max(s).isoformat(), "dates": sorted(x.isoformat() for x in s)}
        print(f"{fid:<9} {name:<28} {min(s)} .. {max(s)}  days with service {len(s)}", flush=True)
    except Exception as e:
        out[fid] = {"name": name, "error": str(e)}
        print(f"{fid:<9} {name:<28} ERROR {e}", flush=True)
common = None
for v in out.values():
    if "dates" in v:
        s = set(v["dates"]); common = s if common is None else common & s
weds = sorted(x for x in (common or []) if date.fromisoformat(x).weekday() == 2)
print("feeds with data:", sum("dates" in v for v in out.values()), "of", len(out))
print("Wednesdays with service in every feed:", weds[:20], "... total", len(weds))
for v in out.values(): v.pop("dates", None)
json.dump({"feeds": out, "common_wednesdays": weds}, open(sys.argv[1], "w"), indent=1)
