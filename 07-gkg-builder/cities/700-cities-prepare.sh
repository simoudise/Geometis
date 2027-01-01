#!/bin/bash
# 700 (build chat): prepares Sacramento, Fresno and Riverside: a fresh builder copy, place codes against TIGER, weather stations, and the Southern California street map with its car router for Riverside.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; C=$W/builder; I=~/Geometis-mini/jobs/inbox-files/r700; O=~/geometis-data/osrm
[ -d $C ] && mv $C $C.old-$(date +%H%M%S); cp -R ~/Geometis-mini/work/07-gkg-builder $C && $PY -I $I/prepare_builder.py $C || exit 1
cp $I/us-ca-*.json $C/geofences/ && cp $I/city_build.sh $W/ && mkdir -p $C/transfer && touch $C/transfer/__init__.py || exit 1
(cd $C && GEOMETIS_GEOFENCES=x GEOMETIS_PBF=$O/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21 GEOMETIS_WEATHER_STATION=s GEOMETIS_WEATHER_ISD=i GEOMETIS_WEATHER_NAME=n GEOMETIS_PG_DSN=dbname=geometis_oakland GEOMETIS_SOURCE_SET=common $PY -c "
import relations.build as b, relations.weather as w, relations.stats_build as s, relations.curbs as c, gkg.config as g; print(b.PBF, w.G, w.STATIONS, w.EDGE_SRC, s.G, c.G, g.OVERTURE_RELEASE)") || exit 1
$PY - <<'P' || exit 1
import geopandas as gpd, os, json, pandas as pd
d=gpd.read_file("zip://"+os.path.expanduser("~/geometis-data/gkg/tiger/2024/tl_2024_06_place.zip"))
for g,n in (("0664000","Sacramento"),("0627000","Fresno"),("0662000","Riverside")):
    r=d[d.GEOID==g].iloc[0]; print(g,r.NAMELSAD,"land km2",round(r.ALAND/1e6,1)); assert r.NAME==n
h=pd.read_csv(os.path.expanduser("~/geometis-data/gkg/public/2026-11-23-cityfp/isd-history.csv"),dtype=str)
print(h[h.WBAN.isin(["23232","93225","93193","03171","23119"])][["USAF","WBAN","STATION NAME","LAT","LON","BEGIN","END"]].to_string())
P
for s in USW00023232 USW00093225 USW00093193 USW00003171 USW00023119; do for y in 2024 2025 2026; do echo "$s $y $(curl -sIL -m 60 -o /dev/null -w '%{http_code}' https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year/$y/parquet/GHCNh_${s}_$y.parquet)"; done; done
cd $O || exit 1; F=socal-261101.osm.pbf
if [ ! -s $F ]; then for u in https://download.geofabrik.de/north-america/us/california/$F https://download.geofabrik.de/north-america/us/california/socal/$F; do curl -fsSL --retry 3 -o $F.part $u && curl -fsSL -o $F.md5 $u.md5 && mv $F.part $F && echo "from $u" && break; done; fi
[ -s $F ] && [ "$(md5 -q $F)" = "$(cut -d' ' -f1 $F.md5)" ] || { echo "Southern California street map missing or damaged"; exit 1; }
ls -lh $F; mkdir -p $O/car-socal; L=$(find /opt/homebrew/ -name car.lua 2>/dev/null | head -1); echo "profile $L"
if [ ! -s $O/car-socal/socal.osrm.mldgr ]; then cp $F $O/car-socal/socal.osm.pbf && cd $O/car-socal && { /opt/homebrew/bin/osrm-extract -t 6 -p $L socal.osm.pbf && /opt/homebrew/bin/osrm-partition socal.osrm && /opt/homebrew/bin/osrm-customize socal.osrm; } > osrm.log 2>&1 || { tail -20 osrm.log; exit 1; }; rm -f socal.osm.pbf; fi
ls $O/car-socal | head -40; df -h ~ | tail -1
