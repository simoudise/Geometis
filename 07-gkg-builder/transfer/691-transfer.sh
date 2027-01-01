#!/bin/bash
# 691 (build chat): hypothesis 1, first pair. Attribute tables rebuilt after the devil's-advocate review, then San Francisco -> Oakland and back.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities/transfer; D=~/geometis-data/transfer/r691
mkdir -p $D && cp ~/Geometis-mini/jobs/inbox-files/r691-units.py $W/units.py && cp ~/Geometis-mini/jobs/inbox-files/r691-transfer.py $W/transfer.py || exit 1
for d in geometis geometis_oakland; do echo "== $d crashes by quarter"; g=us-ca-san-francisco; [ $d = geometis_oakland ] && g=us-ca-oakland
/opt/homebrew/opt/postgresql@17/bin/psql -d $d -Atc "select to_char(collision_date,'YYYY-Q'), count(*) from gkg.crash_attachment a join gkg.tims_crash using (case_id) where geofence_id='$g' and collision_date between '2022-01-01' and '2025-12-31' group by 1 order by 1" | paste -sd' ' - || exit 1; done
$PY -I $W/units.py geometis_common us-ca-san-francisco $D --labels-from geometis || exit 1
$PY -I $W/units.py geometis_oakland us-ca-oakland $D || exit 1
time $PY -I $W/transfer.py $D us-ca-san-francisco us-ca-oakland $D/transfer.json || exit 1
