#!/bin/bash
# 720 (build chat): row 6, step 2: San Francisco's scores for Oakland, and the first draw at 10% of Oakland's crash records, which also measures the run time.
set -u
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
cp ~/Geometis-mini/jobs/inbox-files/r720/{distill_step2,fastfit}.py $T/ && cd $T || exit 1
PYTHONPATH=$T $PY -s distill_step2.py same $D/r711 || exit 1
PYTHONPATH=$T $PY -s distill_step2.py prepare $D/r711 ~/geometis-data/stage0/eval-t1 $D/r720 || exit 1
PYTHONPATH=$T $PY -s distill_step2.py draw $D/r711 $D/r720 10 1 || exit 1
