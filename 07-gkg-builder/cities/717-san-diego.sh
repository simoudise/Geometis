#!/bin/bash
# 717 (build chat): low-fidelity graph of San Diego with crashes and weather (row 8, register v94), by cities/city_build.sh.
export CITY=san-diego COUNTY_DIR="San Diego" GEOID=0666000 TIMS_DATE=2027-01-01 GEOMETIS_WEATHER_STATION=USW00023188 GEOMETIS_WEATHER_ISD=72290023188 GEOMETIS_WEATHER_NAME="San Diego International Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/socal-261101.osm.pbf GEOMETIS_PBF_DATE=2026-11-01 GEOMETIS_OSRM_CAR=http://127.0.0.1:5056 GEOMETIS_OSRM_REGION="Geofabrik socal extract of 2026-11-01"
/opt/homebrew/bin/osrm-routed --algorithm mld --port 5056 ~/geometis-data/osrm/car-socal/socal.osrm > /tmp/osrm-socal.log 2>&1 & P=$!
trap "kill $P" EXIT; sleep 20
curl -fsS "http://127.0.0.1:5056/nearest/v1/driving/-117.16,32.716" | head -c 200 || exit 1; echo
bash ~/Geometis-mini/work/cities/city_build.sh
