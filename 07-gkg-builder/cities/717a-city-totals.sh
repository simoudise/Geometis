#!/bin/bash
# 717a (build chat): city totals of population and households from the census's own city rows, in the five cities whose missing parts are in; the sums over tracts were too low by up to 9% (my error in job 713e).
set -u
source ~/.geometis-env
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/builder; I=~/Geometis-mini/jobs/inbox-files/r713d
cp $I/city_parts3.py $I/city_parts.py && cp $I/city_parts.py $C/relations/city_parts.py && cd $C || exit 1
export GEOMETIS_SOURCE_SET=common GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x GEOMETIS_PBF=x GEOMETIS_PBF_DATE=x
for q in "oakland 0653000" "sacramento 0664000" "fresno 0627000" "riverside 0662000" "long-beach 0643000"; do set -- $q
  echo "######## $1"; GEOMETIS_GEOFENCES=us-ca-$1 PLACE_GEOID=$2 GEOMETIS_PG_DSN="dbname=geometis_${1//-/_}" $PY -u -m relations.city_parts stats || exit 1; done
