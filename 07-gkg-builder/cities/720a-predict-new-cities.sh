#!/bin/bash
# 720a (build chat): row 8: predicts the five new cities from the frozen models of the five known cities, guided by the fingerprint. Sent only after the independent check of the graphs, tables and fingerprints.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; T=$W/transfer94; D=~/geometis-data/transfer
cd $T && PYTHONPATH=$T $PY -s predict8.py score $D/r8-frozen $D/r8 $W $D/r8/predict8.json san-jose san-diego long-beach stockton bakersfield || exit 1
