#!/bin/bash
# 703 (build chat): Riverside's low-fidelity graph with crashes and weather (row 7), by cities/city_build.sh.
export CITY=riverside COUNTY_DIR="Riverside" GEOID=0662000 GEOMETIS_WEATHER_STATION=USW00003171 GEOMETIS_WEATHER_ISD=72286903171 GEOMETIS_WEATHER_NAME="Riverside Municipal Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/socal-261101.osm.pbf GEOMETIS_PBF_DATE=2026-11-01 GEOMETIS_OSRM_CAR=http://127.0.0.1:5056 GEOMETIS_OSRM_REGION="Geofabrik socal extract of 2026-11-01"
/opt/homebrew/bin/osrm-routed --algorithm mld --port 5056 ~/geometis-data/osrm/car-socal/socal.osrm > /tmp/osrm-socal.log 2>&1 & P=$!
trap "kill $P" EXIT; sleep 20
curl -fsS "http://127.0.0.1:5056/nearest/v1/driving/-117.39,33.95" | head -c 200 || exit 1; echo
bash ~/Geometis-mini/work/cities/city_build.sh
