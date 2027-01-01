#!/bin/bash
# 701 (build chat): Sacramento's low-fidelity graph with crashes and weather (row 7), by cities/city_build.sh.
export CITY=sacramento COUNTY_DIR="Sacramento" GEOID=0664000 GEOMETIS_WEATHER_STATION=USW00023232 GEOMETIS_WEATHER_ISD=72483023232 GEOMETIS_WEATHER_NAME="Sacramento Executive Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
bash ~/Geometis-mini/work/cities/city_build.sh
