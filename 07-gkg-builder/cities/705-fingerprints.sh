#!/bin/bash
# 705 (build chat): the five fingerprints by the same code, with Evangelos's two rules of December 31 (register v93).
set -u
source ~/.geometis-env; export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home GEOMETIS_SOURCE_SET=common
export GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/builder; cp ~/Geometis-mini/jobs/inbox-files/r704/city_fp.py $C/transfer/ && cd $C || exit 1
D=~/geometis-data/gkg/public/2026-12-31-cityfp; O=~/geometis-data/gkg/public/2026-11-23-cityfp
for c in san-francisco oakland sacramento fresno riverside; do mkdir -p $D/$c; for f in $O/tl_2024_us_uac20.zip $O/faa_*.xlsx $O/ghcnd-stations.txt $O/isd-history.csv; do [ -e $D/$c/$(basename $f) ] || ln -s $f $D/$c/; done
db=geometis_$c; [ $c = san-francisco ] && db=geometis_common; M=norcal.osm.pbf; R=car/norcal.osrm; [ $c = riverside ] && { M=socal-261101.osm.pbf; R=car-socal/socal.osrm; }
echo "######## $c"; GEOMETIS_PBF=~/geometis-data/osrm/$M GEOMETIS_PBF_DATE=x GEOMETIS_OSRM_FILE=~/geometis-data/osrm/$R GEOMETIS_PG_DSN="dbname=$db" GEOMETIS_GEOFENCES=us-ca-$c $PY -u -m transfer.city_fp $c || exit 1; done
