#!/bin/bash
# Job 665 (build chat): the rule value and group of every T1 unit for the reasoned label R5, both Low draws, with the released ontology. Reads no crash label (from the label table only the columns eid and unit); trains nothing.
C=~/Geometis-mini/work/spectra/r665; W=~/Geometis-mini/work/spectra/r629; R=~/Geometis-mini/work/spectra/r627; L=~/geometis-data/low; P=~/geometis-venv/bin/python
[ "$(md5 -q $C/r665.tgz)" = "8f638fe2746f9e98f6eefacef49b7707" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r665.tgz && cp $W/*.whl step0/ || exit 1
for d in 1 2; do $P -I step0/r5_units.py rules $R/uko_ontology_v15_16_1.ttl $L/low-draw$d-2026-12-27-r4 $L/signal-marks-2026-12-27-r3.parquet $C/r5-units-draw$d.parquet $C/facts-draw$d.parquet || exit 1; done
$P -I - <<'Q' || exit 1
import os, pandas as pd
C=os.path.expanduser("~/Geometis-mini/work/spectra/r665/"); D=os.path.expanduser("~/geometis-data/")
l=pd.read_parquet(D+"stage0/features/t1-crash-b0.parquet",columns=["eid","unit"]); n=pd.read_parquet(D+"spectra-export/2026-12-17-r2/teacher/nodes.parquet",columns=["eid","urn"]); l=l.merge(n,on="eid",how="left")
for d in (1,2):
    u=pd.read_parquet(C+f"r5-units-draw{d}.parquet"); a,b=set(zip(l.urn,l.unit)),set(zip(u.urn,u.unit)); print("draw",d,"label units",len(a),"Low units",len(b),"in both",len(a&b))
    f=pd.read_parquet(C+f"facts-draw{d}.parquet"); g=pd.read_parquet(os.path.expanduser(f"~/Geometis-mini/work/spectra/r663/research-facts-draw{d}.parquet")); f=f[f.rule.str.startswith("RR")]
    print("  research facts equal job 663:", set(zip(f.rule,f.eid,f.value.round(4)))==set(zip(g.rule,g.eid,g.value.round(4))))
Q
