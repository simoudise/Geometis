#!/bin/bash
# 712a (build chat): row 8: freezes the five known cities' models, the fingerprint scaling and the best general source city before any new city has a crash table.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; T=$W/transfer94; D=~/geometis-data/transfer
ls $D/*/us-ca-{san-jose,san-diego,long-beach,stockton,bakersfield}-y.parquet 2>/dev/null && { echo "a new city has a crash table already"; exit 1; }
[ -s $D/r711/five.json ] || { echo "job 711c has no result"; exit 1; }
cp ~/Geometis-mini/jobs/inbox-files/r712a/predict8.py $T/ && cd $T || exit 1
PYTHONPATH=$T $PY -s predict8.py freeze $D/r711 $D/r711/five.json $W/fp709 $D/r8-frozen || exit 1
