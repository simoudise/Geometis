#!/bin/bash
# 719 (build chat): fingerprints of the five new cities (row 8) by the code of jobs 705 and 709. A city that fails does not stop the others; the job then ends with exit 1.
set -u
source ~/.geometis-env; export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home GEOMETIS_SOURCE_SET=common
export GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/builder; cp ~/Geometis-mini/jobs/inbox-files/r719/city_fp.py $C/transfer/ && cd $C || exit 1
D=~/geometis-data/gkg/public/2026-12-31-cityfp; O=~/geometis-data/gkg/public/2026-11-23-cityfp
bad=0; for c in long-beach stockton bakersfield san-jose san-diego; do mkdir -p $D/$c; for f in $O/tl_2024_us_uac20.zip $O/faa_*.xlsx $O/ghcnd-stations.txt $O/isd-history.csv; do [ -e $D/$c/$(basename $f) ] || ln -s $f $D/$c/; done
db=geometis_${c//-/_}; M=norcal.osm.pbf; R=car/norcal.osrm; case $c in long-beach|bakersfield|san-diego) M=socal-261101.osm.pbf; R=car-socal/socal.osrm;; esac
echo "######## $c"; GEOMETIS_PBF=~/geometis-data/osrm/$M GEOMETIS_PBF_DATE=x GEOMETIS_OSRM_FILE=~/geometis-data/osrm/$R GEOMETIS_PG_DSN="dbname=$db" GEOMETIS_GEOFENCES=us-ca-$c $PY -u -m transfer.city_fp $c || { echo "FAILED $c"; bad=1; }; done
exit $bad
