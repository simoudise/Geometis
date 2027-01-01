#!/bin/bash
# Builds one city's low-fidelity graph in its own database geometis_<name>: the steps of Oakland's jobs 686, 687 and 696 in one script.
# Environment: CITY (e.g. sacramento), COUNTY_DIR (folder in tims-incoming), GEOID, GEOMETIS_PBF, GEOMETIS_PBF_DATE, GEOMETIS_WEATHER_*; optional GEOMETIS_OSRM_CAR, GEOMETIS_OSRM_REGION.
# Writes nothing to geometis, geometis_common or geometis_oakland. Crash records are labels only.
set -u
source ~/.geometis-env
G=us-ca-$CITY; DB=geometis_${CITY//-/_}; export GEOMETIS_PG_DSN="dbname=$DB" GEOMETIS_SOURCE_SET=common GEOMETIS_GEOFENCES=$G
PY=~/geometis-venv/bin/python; PG=/opt/homebrew/opt/postgresql@17/bin; W=~/Geometis-mini/work/cities; C=$W/builder
step() { echo "######## $(date +%H:%M:%S) $*"; "$@" || { echo "FAILED: $*"; exit 1; }; }
[ -s "$GEOMETIS_PBF" ] || { echo "no street map $GEOMETIS_PBF"; exit 1; }
for f in Crashes Parties Victims; do [ -s ~/Geometis-mini/tims-incoming/"$COUNTY_DIR"/$f.csv ] || { echo "missing $f for $COUNTY_DIR"; exit 1; }; done
mkdir -p $W/tims-$CITY && ln -sfn ~/Geometis-mini/tims-incoming/"$COUNTY_DIR" $W/tims-$CITY/"$COUNTY_DIR"
cd $C || exit 1; grep -q "$GEOID" geofences/$G.json || { echo "geofence $G missing or wrong"; exit 1; }
$PG/psql -d postgres -Atc "select 1 from pg_database where datname='$DB'" | grep -q 1 || { $PG/createdb $DB && $PG/psql -d $DB -qc "create extension if not exists postgis"; } || exit 1
step $PY -u run_stage1.py geofences/$G.json
step $PY -u run_stage1_rail.py $G
step $PY -u run_stage1_elevation.py $G
step $PY -u run_stage2.py $G
step $PY -u run_stage3_places.py $G
step $PY -u run_stage3_buildings.py $G
step $PY -u run_stage3_transit.py $G 20261209
step $PY -u run_stage4_crashes.py $W/tims-$CITY ${TIMS_DATE:-2026-12-31} $G
step $PY -u run_stage5_speed.py $G
step $PY -u -m relations.build schema catalogue entities aux blocks work stored containment proximity topology roadnet access commons other transit distances recreation retype index enforce views cleanup
export GEOMETIS_SOURCE_SET=full   # only lets weather.py download station files
step $PY -u -m relations.stats_build schema
for s in stage load edges check; do step $PY -u -m relations.weather $s; done
step $PY -u -m relations.build views
echo "== counts: measure|$CITY|oakland"
Q="select 'streets',count(*) from gkg.road_segment where in_core union all select 'nodes',count(*) from gkg.intersection_node where in_core union all select 'walkways',count(*) from gkg.pedestrian_edge where in_core union all select 'buildings',count(*) from gkg.building where in_core union all select 'places',count(*) from gkg.place where in_core union all select 'stops',count(*) from gkg.transit_stop where in_core union all select 'tracts',count(*) from gkg.census_tract union all select 'entities',count(*) from gkg.entity union all select 'edges',count(*) from gkg.edge union all select 'weather values',count(*) from gkg.measured_value where kind='weather' union all select 'crashes attached',count(*) from gkg.crash_attachment"
for d in $DB geometis_oakland; do $PG/psql -d $d -Atc "$Q" | sort > /tmp/cnt-$d.txt || exit 1; $PG/psql -d $d -Atc "select r.curie, count(e.rid) from gkg.relation_type r left join gkg.edge e using (rid) group by 1" | LC_ALL=C sort -t'|' -k1,1 > /tmp/rel-$d.txt || exit 1; done
paste -d'|' /tmp/cnt-$DB.txt /tmp/cnt-geometis_oakland.txt | awk -F'|' '{print $1"|"$2"|"$4}'
echo "== relations that Oakland has and $CITY lacks, or the reverse (relation|$CITY|oakland)"; LC_ALL=C join -t'|' /tmp/rel-$DB.txt /tmp/rel-geometis_oakland.txt | awk -F'|' '($2==0)!=($3==0)'
df -h ~ | tail -1
