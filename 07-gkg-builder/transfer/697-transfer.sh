#!/bin/bash
# 697 (build chat): the San Francisco and Oakland crash test with eight smaller-tree settings added (jobs 695, 695b showed that the first 16 overfit); same tables.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities/transfer; D=~/geometis-data/transfer/r691
cp ~/Geometis-mini/jobs/inbox-files/r697-transfer.py $W/transfer.py || exit 1
for c in us-ca-san-francisco us-ca-oakland; do [ -s $D/$c-x.parquet ] && [ -s $D/$c-y.parquet ] || { echo "missing tables of $c"; exit 1; }; done
time $PY -I $W/transfer.py $D us-ca-san-francisco us-ca-oakland $D/transfer-r697.json || exit 1
