#!/bin/bash
# 714 (build chat): low-fidelity graph of Stockton with crashes and weather (row 8, register v94), by cities/city_build.sh.
export CITY=stockton COUNTY_DIR="San Joaquin" GEOID=0675000 TIMS_DATE=2027-01-01 GEOMETIS_WEATHER_STATION=USW00023237 GEOMETIS_WEATHER_ISD=72492023237 GEOMETIS_WEATHER_NAME="Stockton Metropolitan Airport"
export GEOMETIS_PBF=~/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
bash ~/Geometis-mini/work/cities/city_build.sh
