#!/bin/bash
# 718 (build chat): attribute and crash tables of the five new cities (row 8), by the frozen units.py. No model trains.
set -u
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer/r8; F=~/geometis-data/transfer/r8-frozen; mkdir -p $D
[ -s $F/frozen.json ] || { echo "the models are not frozen yet"; exit 1; }
grep -q $(shasum -a 256 $T/units.py | cut -d' ' -f1) $F/frozen.json || { echo "units.py is not the frozen one"; exit 1; }
for c in long-beach stockton bakersfield san-jose san-diego; do db=geometis_${c//-/_}; tail -1 $(ls -t ~/Geometis-mini/jobs/logs/71*-$c.log | head -1) | grep -q "exit 0" || { echo "$c is not built"; exit 1; }
/opt/homebrew/opt/postgresql@17/bin/psql -d $db -Atc "select '$c', to_char(collision_date,'YYYY'), count(*) from gkg.crash_attachment a join gkg.tims_crash using (case_id) group by 2 order by 2" | paste -sd' ' -
$PY -I $T/units.py $db us-ca-$c $D || exit 1; done
