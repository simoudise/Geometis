#!/bin/bash
# 709 (build chat): Fresno's fingerprint again. The timetable of Fresno Area Express writes early hours with a leading space, which the frequent-stop filter dropped (found by job 707). Results go to work/cities/fp709; the files of job 705 stay as they are.
set -u
source ~/.geometis-env; export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home GEOMETIS_SOURCE_SET=common
export GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; C=$W/builder; N=$W/fp709; D=~/geometis-data/transfer/r691; T=$W/transfer
mkdir -p $N && cp $W/cityfp-*.json $N/ && cp ~/Geometis-mini/jobs/inbox-files/r709-city_fp.py $C/transfer/city_fp.py && cd $C || exit 1
GEOMETIS_PBF=~/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=x GEOMETIS_OSRM_FILE=~/geometis-data/osrm/car/norcal.osrm GEOMETIS_PG_DSN="dbname=geometis_fresno" GEOMETIS_GEOFENCES=us-ca-fresno $PY -u -m transfer.city_fp fresno > $N/fresno.log 2>&1; rc=$?
cp $W/cityfp-fresno.json $N/new.json; cp $N/cityfp-fresno.json $W/cityfp-fresno.json; [ $rc = 0 ] || { tail -20 $N/fresno.log; exit 1; }
mv $N/new.json $N/cityfp-fresno.json
$PY -I - $W/cityfp-fresno.json $N/cityfp-fresno.json <<'P' || exit 1
import json, sys
a, b = [{(c["factor"], c["component"]): c["value"] for c in json.load(open(f))["components"]} for f in sys.argv[1:]]
for k in b:
    if a.get(k) != b[k]: print("changed |", *k, "|", a.get(k), "->", b[k])
P
cd $T && PYTHONPATH=$T $PY -s transfer5.py distance $D/five.json $N $N/five-distance.json || exit 1
