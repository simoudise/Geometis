#!/bin/bash
# 706 (build chat): the five-city test; its reading was fixed beforehand in docs/five-city-test-2026-12-31.md.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; T=$W/transfer; D=~/geometis-data/transfer/r691
cp ~/Geometis-mini/jobs/inbox-files/r704/transfer.py ~/Geometis-mini/jobs/inbox-files/r704/transfer5.py $T/ || exit 1
C=$(for c in san-francisco oakland sacramento fresno riverside; do echo us-ca-$c; done); for c in $C; do [ -s $D/$c-x.parquet ] && [ -s $D/$c-y.parquet ] && [ -s $W/cityfp-${c#us-ca-}.json ] || { echo "missing input of $c"; exit 1; }; done
cd $T && PYTHONPATH=$T $PY -s transfer5.py crashes $D $D/five.json $C || exit 1
PYTHONPATH=$T $PY -s transfer5.py distance $D/five.json $W $D/five-distance.json || exit 1
