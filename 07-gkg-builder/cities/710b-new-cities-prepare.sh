#!/bin/bash
# 710b (build chat): job 710 again with the repository's own reader for the airport table, because the Mac mini has no openpyxl. Prepares row 8 (register v94): geofences, place codes, weather stations, street maps, crash files and airports of five new cities; intersection marking by month; what job 596 stored. No model trains.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; C=$W/builder; I=~/Geometis-mini/jobs/inbox-files/r710; O=~/geometis-data/osrm
cp $I/us-ca-*.json $C/geofences/ && cp $I/city_build.sh $W/ || exit 1
for f in relations/stats_build.py relations/city_fingerprint.py; do [ $(grep -c "ltrim(s.departure_time)" $C/$f) -gt 0 ] || sed -i '' "s/split_part(s.departure_time,':',1)/split_part(ltrim(s.departure_time),':',1)/g; s/s.departure_time ~ '^\[0-9\]+:'/ltrim(s.departure_time) ~ '^[0-9]+:'/" $C/$f; grep -c "ltrim(s.departure_time)" $C/$f; done
$PY - <<'P' || exit 1
import geopandas as gpd, os, pandas as pd, glob, re
H=os.path.expanduser; import ast, io, zipfile, pathlib
src=open(H("~/Geometis-mini/work/cities/builder/transfer/city_fp.py")).read(); fn=[ast.get_source_segment(src,q) for q in ast.parse(src).body if isinstance(q,ast.FunctionDef) and q.name=="_xlsx_rows"][0]; exec(fn)
d=gpd.read_file("zip://"+H("~/geometis-data/gkg/tiger/2024/tl_2024_06_place.zip")).to_crs(4326); c={}
for g,n in (("0668000","San Jose"),("0666000","San Diego"),("0643000","Long Beach"),("0675000","Stockton"),("0603526","Bakersfield")):
    r=d[d.GEOID==g].iloc[0]; assert r.NAME==n; c[n]=(float(r.INTPTLAT),float(r.INTPTLON)); print(g,r.NAMELSAD,"land km2",round(r.ALAND/1e6,1),"bounds",[round(v,2) for v in r.geometry.bounds])
h=pd.read_csv(H("~/geometis-data/gkg/public/2026-11-23-cityfp/isd-history.csv"),dtype=str)
print(h[h.WBAN.isin(["23293","23188","23129","23237","23155"])][["USAF","WBAN","STATION NAME","LAT","LON","BEGIN","END"]].to_string())
for f in map(pathlib.Path,glob.glob(H("~/geometis-data/gkg/public/2026-11-23-cityfp/faa_*.xlsx"))):
    x=pd.DataFrame(_xlsx_rows(f)).astype(str); m=x[x.apply(lambda r: r.astype(str).str.strip().isin(["SJC","SAN","CRQ","LGB","LAX","SNA","BUR","SCK","BFL","ONT","SFO","OAK"]).any(),axis=1)]; print(os.path.basename(f)); print(m.to_string(max_colwidth=32))
print("== crash files")
I={"San Jose":"Santa Clara","San Diego":"San Diego","Long Beach":"Los Angeles","Stockton":"San Joaquin","Bakersfield":"Kern","San Francisco":"San Francisco","Oakland":"Alameda","Sacramento":"Sacramento","Fresno":"Fresno","Riverside":"Riverside"}
for n,co in I.items():
    k=pd.read_csv(H(f"~/Geometis-mini/tims-incoming/{co}/Crashes.csv"),dtype=str,low_memory=False); k.columns=k.columns.str.upper(); q=k[k.CITY.str.upper()==n.upper()]; t=pd.to_datetime(q.COLLISION_DATE)
    print(n,"| county rows",len(k),"duplicate ids",int(k.CASE_ID.duplicated().sum()),"years",k.COLLISION_DATE.str[:4].value_counts().sort_index().to_dict(),"| counties",k.COUNTY.unique().tolist())
    print("   city rows per year",t.dt.year.value_counts().sort_index().to_dict(),"no map point",round(q.POINT_X.isna().mean() if "POINT_X" in q else -1,3))
    for y in (2023,2024,2025): print("   share marked Y by month",y,[round((q.INTERSECTION[(t.dt.year==y)&(t.dt.month==m)]=="Y").mean(),2) for m in range(1,13)],"other marks",round((~q.INTERSECTION[t.dt.year==y].isin(["Y","N"])).mean(),3))
P
for s in USW00023293 USW00023188 USW00023129 USW00023237 USW00023155; do for y in 2024 2025 2026; do echo "$s $y $(curl -sIL -m 60 -o /dev/null -w '%{http_code}' https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/$y/parquet/GHCNh_${s}_$y.parquet)"; done; done
near() { /opt/homebrew/bin/osrm-routed --algorithm mld --port 5057 $1 > /dev/null 2>&1 & p=$!; sleep 25; shift; for q in "$@"; do echo "$q $(curl -fsS http://127.0.0.1:5057/nearest/v1/driving/$q | $PY -c 'import json,sys; print("meters to the nearest road", json.load(sys.stdin)["waypoints"][0]["distance"])')"; done; kill $p; wait $p 2>/dev/null; }
echo "== northern router: San Jose, Stockton, Bakersfield"; near $O/car/norcal.osrm -121.886,37.334 -121.291,37.958 -119.02,35.373
echo "== southern router: Long Beach, San Diego, Bakersfield"; near $O/car-socal/socal.osrm -118.189,33.77 -117.16,32.716 -119.02,35.373
echo "== job 596"; cat ~/Geometis-mini/jobs/done/596-teacher-check-t1.sh; E=$(grep -o '~/geometis-data/stage0/[a-zA-Z0-9_-]*' ~/Geometis-mini/jobs/done/596-teacher-check-t1.sh | sort -u); echo "$E"; find ~/geometis-data/stage0 -name "*-pred.parquet" | sed 's#/f[0-9]-s[0-9]-pred.parquet##' | sort | uniq -c
$PY - <<'P'
import glob, os, pandas as pd
R=os.path.expanduser("~/geometis-data/stage0")
for n in ("teacher","common-full"):
    for p in sorted(glob.glob(f"{R}/**/{n}/f0-s1-pred.parquet",recursive=True))[:3]: q=pd.read_parquet(p); print(p.replace(R,""),len(q),q.dtypes.to_dict(),q.unit.value_counts().to_dict(),round(q.mu.sum(),1))
for p in glob.glob(f"{R}/**/*label*.parquet",recursive=True)[:12]: q=pd.read_parquet(p); print(p.replace(R,""),q.shape,list(q.columns)[:40])
P
df -h ~ | tail -1
