#!/bin/bash
# 715b (build chat): job 715 again; 715 stopped because the elevation service of the US Geological Survey timed out once (HTTP 504). This version waits for the service and tries three times. low-fidelity graph of Bakersfield with crashes and weather (row 8, register v94), by cities/city_build.sh.
export CITY=bakersfield COUNTY_DIR="Kern" GEOID=0603526 TIMS_DATE=2027-01-01 GEOMETIS_WEATHER_STATION=USW00023155 GEOMETIS_WEATHER_ISD=72384023155 GEOMETIS_WEATHER_NAME="Meadows Field Airport, Bakersfield"
export GEOMETIS_PBF=~/geometis-data/osrm/socal-261101.osm.pbf GEOMETIS_PBF_DATE=2026-11-01 GEOMETIS_OSRM_CAR=http://127.0.0.1:5056 GEOMETIS_OSRM_REGION="Geofabrik socal extract of 2026-11-01"
/opt/homebrew/bin/osrm-routed --algorithm mld --port 5056 ~/geometis-data/osrm/car-socal/socal.osrm > /tmp/osrm-socal.log 2>&1 & P=$!
trap "kill $P" EXIT; sleep 20
curl -fsS "http://127.0.0.1:5056/nearest/v1/driving/-119.02,35.373" | head -c 200 || exit 1; echo
for k in 1 2 3; do
  for j in $(seq 1 20); do [ "$(curl -s -m 90 -o /dev/null -w '%{http_code}' 'https://tnmaccess.nationalmap.gov/api/v1/products?datasets=National+Elevation+Dataset+(NED)+1/3+arc-second&bbox=-119.2,35.2,-118.8,35.5&max=5')" = 200 ] && break; sleep 60; done
  bash ~/Geometis-mini/work/cities/city_build.sh && exit 0; echo "attempt $k failed"; sleep 60
done
exit 1
