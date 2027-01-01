#!/bin/bash
# 704 (build chat): attribute and crash tables of Sacramento, Fresno and Riverside, by the code of job 691. No model trains.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities/transfer; D=~/geometis-data/transfer/r691
cp ~/Geometis-mini/jobs/inbox-files/r704/units.py $W/units.py || exit 1
for c in sacramento fresno riverside; do tail -1 ~/Geometis-mini/jobs/logs/70?-$c.log | grep -q "exit 0" || { echo "$c is not built"; exit 1; }
/opt/homebrew/opt/postgresql@17/bin/psql -d geometis_$c -Atc "select '$c', to_char(collision_date,'YYYY'), count(*) from gkg.crash_attachment a join gkg.tims_crash using (case_id) group by 2 order by 2" | paste -sd' ' -
$PY -I $W/units.py geometis_$c us-ca-$c $D || exit 1; done
