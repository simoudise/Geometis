#!/bin/bash
# 712 (build chat): row 6, step 1: bridges from the high-fidelity teacher and from the low-fidelity recipe, both scored in Oakland (docs/distillation-design-2027-01-01.md). About 30 minutes.
set -u
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
cp ~/Geometis-mini/jobs/inbox-files/r712/distill_check.py $T/ || exit 1
for c in san-francisco oakland; do [ -s $D/r711/us-ca-$c-pieces.parquet ] || { echo "job 711 has no tables"; exit 1; }; done
cd $T && PYTHONPATH=$T $PY -s distill_check.py $D/r711 ~/geometis-data/stage0/eval-t1 $D/r711/distill-check.json || exit 1
