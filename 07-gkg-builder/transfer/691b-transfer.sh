#!/bin/bash
# 691b (build chat): job 691 again on the same tables and with the same settings, with six fits at a time instead of one (691 was stopped after 90 minutes because its threads mostly waited).
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities/transfer; D=~/geometis-data/transfer/r691
cp ~/Geometis-mini/jobs/inbox-files/r691b-transfer.py $W/transfer_b.py || exit 1
for c in us-ca-san-francisco us-ca-oakland; do [ -s $D/$c-x.parquet ] && [ -s $D/$c-y.parquet ] || { echo "missing tables of $c"; exit 1; }; done
time $PY -I $W/transfer_b.py $D us-ca-san-francisco us-ca-oakland $D/transfer.json || exit 1
