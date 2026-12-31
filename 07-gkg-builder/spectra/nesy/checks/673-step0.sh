#!/bin/bash
# Job 673 (build chat): Step 0 with the frozen scripts (docs/step0-specification-2026-12-31.md, sections 3 to 5). Twins first (no crash data), then injury crashes by type, then the score of R5 beside B0 on source blocks. READS CRASH LABELS as approved (register v86 AA, v88, v89). Trains nothing.
C=~/Geometis-mini/work/spectra/r673; F=~/Geometis-mini/work/spectra/r665; D=~/geometis-data; O=$D/stage0/step0; P=~/geometis-venv/bin/python
[ "$(md5 -q $C/r673.tgz)" = "0116a54d773b5e7cac05fa977b60d3ac" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r673.tgz && shasum -a 256 -c sums.txt || exit 1
mkdir -p $O
X=$D/spectra-export/2026-12-17-r2
$P -I twins_check.py $X/common $F/facts-draw1.parquet $F/facts-draw2.parquet || exit 1
$P -I labels_by_type.py $X/teacher $D/stage0/city/t1-crash-b0.parquet $O/t1-by-type.parquet || exit 1
$P -I r5_score.py $O/t1-by-type.parquet $F/r5-units-draw1.parquet $F/r5-units-draw2.parquet $F/facts-draw1.parquet $F/facts-draw2.parquet $O/r5-score.json || exit 1
shasum -a 256 $O/*
