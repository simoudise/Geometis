#!/bin/bash
# 741 (build chat): row 6, step 2 repeated without place attributes (beside the result, does not decide): draw 10 of 10 at 10%.
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
cd $T && PYTHONPATH=$T $PY -s distill_step2.py draw $D/r711-noplace $D/r732 10 10 || exit 1
cd $T && PYTHONPATH=$T $PY -s distill_step2.py read $D/r732 10 || exit 1
