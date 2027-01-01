#!/bin/bash
# 702 (build chat): Fresno's low-fidelity graph with crashes and weather (row 7), by cities/city_build.sh.
export CITY=fresno COUNTY_DIR="Fresno" GEOID=0627000 GEOMETIS_WEATHER_STATION=USW00093193 GEOMETIS_WEATHER_ISD=72389093193 GEOMETIS_WEATHER_NAME="Fresno Yosemite International Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
bash ~/Geometis-mini/work/cities/city_build.sh
