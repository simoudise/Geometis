#!/bin/bash
# Job 667 (build chat): all 26 rules on every unit of the T1 label table (62,977), not only those in the city's core area; both Low draws. Reads no crash label (only eid and unit of the label table); trains nothing.
C=~/Geometis-mini/work/spectra/r667; W=~/Geometis-mini/work/spectra/r629; U=~/Geometis-mini/work/spectra/r627/uko_ontology_v15_16_1.ttl; D=~/geometis-data; P=~/geometis-venv/bin/python; M=$D/low/signal-marks-2026-12-27-r3.parquet
[ "$(md5 -q $C/r667.tgz)" = "3113f47fab03da31ace482634a4ab73d" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r667.tgz && cp $W/*.whl . && cp $W/*.whl step0/ || exit 1
rc=0; for d in 1 2; do L=$D/low/low-draw$d-2026-12-27-r4
$P -I step0/r5_units.py rules $U $L $M $C/r5-units-draw$d.parquet $C/facts-draw$d.parquet || rc=1
$P -I run_expert_rules_on_low.py $C/rules $U $L $C/expert-facts-draw$d.parquet || rc=1
$P -I run_research_rules_on_low.py $C/rules $U $L $C/research-facts-draw$d.parquet || rc=1
$P -I step0/coverage.py $L $C/r5-units-draw$d.parquet $C/facts-draw$d.parquet $C/expert-facts-draw$d.parquet $D/stage0/features/t1-crash-b0.parquet $D/spectra-export/2026-12-17-r2/teacher/nodes.parquet || rc=1; done
for d in 1 2; do $P -I run_rules_on_low.py $C/rules $U $D/low/low-draw$d-2026-12-27-r4 $M || rc=1; done
exit $rc
