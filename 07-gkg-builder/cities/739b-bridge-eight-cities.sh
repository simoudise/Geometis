#!/bin/bash
# 739b (build chat): row 9, step 1 (register v96): the high- against the low-fidelity San Francisco bridge in eight cities, no record of those cities used. Reads tables, writes one result file.
set -u
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
cp ~/Geometis-mini/jobs/inbox-files/r739b/bridge_check.py $T/ && cd $T || exit 1
mkdir -p $D/r739b
PYTHONPATH=$T $PY -s bridge_check.py $D/r711 $D/r8 ~/geometis-data/stage0/eval-t1 $D/r711/five-distance.json $D/r8/predict8.json $D/r739b/bridge.json || exit 1
