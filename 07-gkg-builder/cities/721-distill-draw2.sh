#!/bin/bash
# 721 (build chat): row 6, step 2: draw 2 of 10 at 10% of Oakland's crash records.
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
cd $T && PYTHONPATH=$T $PY -s distill_step2.py draw $D/r711 $D/r720 10 2 || exit 1
