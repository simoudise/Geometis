#!/bin/bash
# 716 (build chat): low-fidelity graph of San Jose with crashes and weather (row 8, register v94), by cities/city_build.sh.
export CITY=san-jose COUNTY_DIR="Santa Clara" GEOID=0668000 TIMS_DATE=2027-01-01 GEOMETIS_WEATHER_STATION=USW00023293 GEOMETIS_WEATHER_ISD=72494523293 GEOMETIS_WEATHER_NAME="San Jose Mineta International Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
bash ~/Geometis-mini/work/cities/city_build.sh
