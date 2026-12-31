#!/bin/bash
# Job 663 (build chat): codified and research rules after register v86 (closed places leave RC-02 and RC-03; RR-12 dropped), both Low draws. Public data; counts only; reads no outcome; trains nothing.
C=~/Geometis-mini/work/spectra/r663; W=~/Geometis-mini/work/spectra/r629; R=~/Geometis-mini/work/spectra/r627; L=~/geometis-data/low
[ "$(md5 -q $C/r663.tgz)" = "76e2a8ac5f8e67187f647912c9b25c70" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r663.tgz && cp $W/*.whl . || exit 1
rc=0; for d in 1 2; do ~/geometis-venv/bin/python -I $C/run_research_rules_on_low.py $C/rules $R/uko_ontology_v15_16_1.ttl $L/low-draw$d-2026-12-27-r4 $C/research-facts-draw$d.parquet || rc=1; done
for d in 1 2; do ~/geometis-venv/bin/python -I $C/run_rules_on_low.py $C/rules $R/uko_ontology_v15_16_1.ttl $L/low-draw$d-2026-12-27-r4 $L/signal-marks-2026-12-27-r3.parquet || rc=1; done
exit $rc
