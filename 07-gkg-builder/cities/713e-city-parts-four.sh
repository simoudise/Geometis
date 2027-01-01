#!/bin/bash
# 713e (build chat): adds the missing parts to the city graphs (rows 1, 7 and 8): walkway slope, surface, lighting, seating, entrances, traffic stress, tract statistics (relations/city_parts.py).
set -u
source ~/.geometis-env
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/builder; I=~/Geometis-mini/jobs/inbox-files/r713d; O=~/geometis-data/osrm
cp $I/city_parts.py $I/comfort.py $C/relations/ && cd $C || exit 1
export GEOMETIS_SOURCE_SET=common GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x
one() { # city, place code, n or s
  export GEOMETIS_GEOFENCES=us-ca-$1 PLACE_GEOID=$2 GEOMETIS_PG_DSN="dbname=geometis_${1//-/_}" GEOMETIS_PBF=$O/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
  [ $3 = s ] && export GEOMETIS_PBF=$O/socal-261101.osm.pbf GEOMETIS_PBF_DATE=2026-11-01
  echo "######## $1"; $PY -u -m relations.city_parts fetch stage grade load edges lts stats check || return 1
  $PY -u -m relations.build views
}
bad=0
one sacramento 0664000 n || { echo "FAILED sacramento"; bad=1; }
one fresno 0627000 n || { echo "FAILED fresno"; bad=1; }
one riverside 0662000 s || { echo "FAILED riverside"; bad=1; }
one long-beach 0643000 s || { echo "FAILED long-beach"; bad=1; }
df -h ~ | tail -1
exit $bad
