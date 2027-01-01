#!/bin/bash
# 687 (build chat): Oakland's relations, in geometis_oakland only, with the steps that built San Francisco's open-data graph (jobs 513, 515b) without crash, crash-type and traffic-volume steps.
set -u
source ~/.geometis-env
export GEOMETIS_PG_DSN="dbname=geometis_oakland" GEOMETIS_SOURCE_SET=common GEOMETIS_GEOFENCES=us-ca-oakland
PY=~/geometis-venv/bin/python; PG=/opt/homebrew/opt/postgresql@17/bin; L=~/Geometis-mini/jobs/logs/686-oakland-stages.log
tail -1 $L | grep -q "exit 0" || { echo "job 686 did not finish cleanly"; exit 1; }
cd ~/Geometis-mini/work/cities/07-gkg-builder || exit 1
sed -i '' 's/Overture Maps 2026-10-21.0/Overture Maps 2026-12-16.0/; s/downloaded 2026-11-10/downloaded 2026-12-31/' relations/build.py || exit 1
$PY -c "import relations.build as b; print(b.SOURCE_SET, b.GEOFENCES, b.DSN)" || exit 1
$PY -u -m relations.build schema catalogue entities aux blocks work stored containment proximity topology roadnet access commons other transit distances recreation retype index enforce views cleanup || exit 1
for d in geometis_oakland geometis_common; do $PG/psql -d $d -Atc "select r.curie, count(e.rid) from gkg.relation_type r left join gkg.edge e using (rid) group by 1 order by 1" > /tmp/rel-$d.txt || exit 1
$PG/psql -d $d -Atc "select uko_class, count(*) from gkg.entity group by 1 order by 1" > /tmp/ent-$d.txt || exit 1
$PG/psql -d $d -Atc "select '$d entities', count(*) from gkg.entity union all select '$d edges', count(*) from gkg.edge"; done
for k in rel ent; do echo "== $k present in San Francisco's open-data graph, missing in Oakland (name|San Francisco)"; join -t'|' -a1 -e0 -o 0,1.2,2.2 <(sort /tmp/$k-geometis_common.txt) <(sort /tmp/$k-geometis_oakland.txt) | awk -F'|' '$2>0 && $3==0 {print $1"|"$2}'; done
