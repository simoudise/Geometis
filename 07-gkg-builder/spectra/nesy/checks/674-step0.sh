#!/bin/bash
# Job 674 (build chat): Step 0 with the frozen scripts (docs/step0-specification-2026-12-31.md, sections 3 and 4): injury crashes by type, then the score of R5 beside B0 on source blocks. READS CRASH LABELS as approved (register v86 AA, v88, v89). Trains nothing. A rerun reuses a finished label table; each output gets its final name only when it is complete. INPUT HASHES go in after job 673.
C=~/Geometis-mini/work/spectra/r673; F=~/Geometis-mini/work/spectra/r665; D=~/geometis-data; P=~/geometis-venv/bin/python; X=$D/spectra-export/2026-12-17-r2
[ "$(md5 -q $C/r673.tgz)" = "0116a54d773b5e7cac05fa977b60d3ac" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r673.tgz && shasum -a 256 -c sums.txt || exit 1
O=$D/stage0/step0; mkdir -p $O
shasum -a 256 -c inputs-674.txt || exit 1
if [ ! -e $O/t1-by-type.parquet ]; then
  rm -f $O/tmp-labels.parquet
  $P -I labels_by_type.py $X/teacher $D/stage0/city/t1-crash-b0.parquet $O/tmp-labels.parquet && mv $O/tmp-labels.parquet $O/t1-by-type.parquet || exit 1
fi
[ -e $O/r5-score.json ] && { echo "the score exists"; exit 1; }
rm -f $O/tmp-score.json
$P -I r5_score.py $O/t1-by-type.parquet $F/r5-units-draw1.parquet $F/r5-units-draw2.parquet $F/facts-draw1.parquet $F/facts-draw2.parquet $O/tmp-score.json > $O/r5-score-full.txt && mv $O/tmp-score.json $O/r5-score.json || exit 1
# prints only what section 4 lists: deviance, capture, ratios with interval and blocks; the crash counts stay in the files on the Mac mini
$P -I - <<'Q' || exit 1
import json,os,pandas as pd
r=json.load(open(os.path.expanduser("~/geometis-data/stage0/step0/r5-score.json"))); s=pd.DataFrame(r["scores"]); k=["type","unit","label","draw"]
print("deviance summed over the five folds; capture averaged over them"); print(s.groupby(k).deviance.sum().to_frame().join(s.groupby(k).capture10.mean()).round(3).to_string())
for n,v in r["observed_over_expected"].items(): print(n,None if v is None else {a:round(v[a],2) for a in ("ratio","low","high","blocks")})
Q
shasum -a 256 $O/*
