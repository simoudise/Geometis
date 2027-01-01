#!/bin/bash
# 686 (build chat): Oakland's low-fidelity graph, stages 1 to 5, in its own database geometis_oakland, with the code that built San Francisco's open-data graph (jobs 509 to 511, 524).
# Writes nothing to geometis or geometis_common. Overture release 2026-12-16.0, because 2026-10-21.0 (San Francisco's) is no longer offered. Crash records are labels only.
set -u
source ~/.geometis-env
export GEOMETIS_PG_DSN="dbname=geometis_oakland" GEOMETIS_SOURCE_SET=common GEOMETIS_GEOFENCES=us-ca-oakland
G=us-ca-oakland; PY=~/geometis-venv/bin/python; PG=/opt/homebrew/opt/postgresql@17/bin; S=~/Geometis-mini/work/07-gkg-builder; W=~/Geometis-mini/work/cities; C=$W/07-gkg-builder
mkdir -p $W && { [ -d $C ] || cp -R $S $C; } && { [ -e $W/01-ontologies ] || ln -s ~/Geometis-mini/work/01-ontologies $W/01-ontologies; } || exit 1
sed -i '' 's/^OVERTURE_RELEASE = .*/OVERTURE_RELEASE = "2026-12-16.0"/' $C/gkg/config.py && grep -n '^OVERTURE_RELEASE' $C/gkg/config.py || exit 1
grep -n 'DSN' $C/gkg/config.py | head -3
mkdir -p $W/tims-oakland && ln -sfn ~/Geometis-mini/tims-incoming/Alameda $W/tims-oakland/Alameda
cp $W/us-ca-oakland.json $C/geofences/ && cd $C || exit 1
ls ../01-ontologies | head -3
$PG/psql -d postgres -Atc "select 1 from pg_database where datname='geometis_oakland'" | grep -q 1 || { $PG/createdb geometis_oakland && $PG/psql -d geometis_oakland -qc "create extension if not exists postgis"; } || exit 1
$PY -u run_stage1.py geofences/$G.json || exit 1
$PY -u run_stage1_rail.py $G || exit 1
$PY -u run_stage1_elevation.py $G || exit 1
$PY -u run_stage2.py $G || exit 1
$PY -u run_stage3_places.py $G || exit 1
$PY -u run_stage3_buildings.py $G || exit 1
$PY -u run_stage3_transit.py $G 20261209 || exit 1
$PY -u run_stage4_crashes.py $W/tims-oakland 2026-12-31 $G || exit 1
$PY -u run_stage5_speed.py $G || exit 1
for d in geometis_oakland geometis_common; do echo "== $d, inside the city"; $PG/psql -d $d -Atc "select 'streets',count(*) from gkg.road_segment where in_core union all select 'nodes',count(*) from gkg.intersection_node where in_core union all select 'walkways',count(*) from gkg.pedestrian_edge where in_core union all select 'buildings',count(*) from gkg.building where in_core union all select 'places',count(*) from gkg.place where in_core union all select 'stops',count(*) from gkg.transit_stop where in_core union all select 'tracts',count(*) from gkg.census_tract union all select 'speed '||coalesce(speed_limit_source,'-'),count(*) from gkg.road_segment where in_core group by 1" || exit 1; done
df -h ~ | tail -1
