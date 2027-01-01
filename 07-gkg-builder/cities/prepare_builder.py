"""Turn a fresh copy of the builder into the builder for other cities: everything that named San Francisco or a release now comes from the environment.

python -I prepare_builder.py COPY_DIR     Each replacement must match the expected number of times, or the script stops.
Environment read by the copy: GEOMETIS_GEOFENCES (one geofence), GEOMETIS_PBF, GEOMETIS_OSRM_REGION, GEOMETIS_WEATHER_STATION (GHCNh id), GEOMETIS_WEATHER_ISD, GEOMETIS_WEATHER_NAME.
"""
import sys
from pathlib import Path

C = Path(sys.argv[1]); OV, TD = "2026-12-16.0", "2026-12-31"


def sub(path, pairs):
    p = C / path; s = p.read_text()
    for a, b, n in pairs:
        k = s.count(a)
        if k == 0 or (n and k != n): raise SystemExit(f"{path}: expected {n or 'at least 1'} of {a!r}, found {k}")
        s = s.replace(a, b)
    p.write_text(s); print(path, "changed", len(pairs))


sub("gkg/config.py", [('OVERTURE_RELEASE = "2026-10-21.0"', f'OVERTURE_RELEASE = "{OV}"', 1),
                      ('OSRM_REGION = "Geofabrik norcal extract on the Mac mini"', 'OSRM_REGION = os.environ.get("GEOMETIS_OSRM_REGION", "Geofabrik norcal extract on the Mac mini")', 1)])
sub("relations/build.py", [('PBF = Path.home() / "geometis-data/osrm/norcal.osm.pbf"', 'PBF = Path(os.environ["GEOMETIS_PBF"])', 1),
                           ("2026-10-21.0", OV, 0), ("downloaded 2026-11-10", f"downloaded {TD}", 0),
                           ('"OpenStreetMap norcal.osm.pbf (2026-10-21)"', 'f"OpenStreetMap {os.path.realpath(PBF).rsplit(\'/\', 1)[1]} ({os.environ[\'GEOMETIS_PBF_DATE\']})"', 1)])
sub("relations/curbs.py", [('G = "us-ca-san-francisco"', 'import os\nG = os.environ["GEOMETIS_GEOFENCES"]', 1)])
s = (C / "relations/stats_build.py").read_text(); (C / "relations/stats_build.py").write_text(s.replace('G = "us-ca-san-francisco"', 'G = __import__("os").environ["GEOMETIS_GEOFENCES"]', 1))
sub("relations/weather.py", [('G = "us-ca-san-francisco"', 'G = os.environ["GEOMETIS_GEOFENCES"]', 1), ("public/2026-12-07-ghcnh", "public/2026-12-31-ghcnh-cities", 2),
    ('STATIONS = {"USW00023234": ("FM15", "72494023234"), "USL000FTPC1": ("FM13", "99401699999")}', 'STN = os.environ["GEOMETIS_WEATHER_STATION"]\nSTATIONS = {STN: ("FM15", os.environ["GEOMETIS_WEATHER_ISD"])}', 1),
    ('"NOAA NCEI GHCNh hourly, stations USW00023234 and USL000FTPC1, 2024-01 to latest"', 'f"NOAA NCEI GHCNh hourly, station {STN} ({os.environ[\'GEOMETIS_WEATHER_NAME\']}), 2024-01 to latest"', 1),
    ("range(FIRST_YEAR, now + 1)", "range(FIRST_YEAR, 2027)", 1)])
p = C / "relations/weather.py"; h, t = p.read_text().split('"""', 2)[1:]   # the three check queries name San Francisco's station
import re
t = re.sub(r"where station='USW00023234'", "where station='{STN}'", t); t = t.replace("%%USW00023234", "%%{STN}")
p.write_text('"""' + h + '"""' + t); print("weather checks:", t.count("{STN}"))
