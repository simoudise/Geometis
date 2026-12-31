#!/bin/bash
# Job 673 (build chat): rehearsal of Step 0 on the real units with made-up counts. Reads no crash label: the label table is opened without its count columns. Trains nothing. Also runs the count of wrongly fired twins (no crash data).
C=~/Geometis-mini/work/spectra/r673; F=~/Geometis-mini/work/spectra/r665; D=~/geometis-data; P=~/geometis-venv/bin/python; X=$D/spectra-export/2026-12-17-r2
[ "$(md5 -q $C/r673.tgz)" = "0116a54d773b5e7cac05fa977b60d3ac" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r673.tgz && shasum -a 256 -c sums.txt || exit 1
O=$C/rehearsal; mkdir -p $O; rm -f $O/*
$P -I - <<'Q' || exit 1
import os,numpy as np,pandas as pd,pyarrow.parquet as pq
D=os.path.expanduser("~/geometis-data/"); W=os.path.expanduser("~/Geometis-mini/work/spectra/"); T=D+"spectra-export/2026-12-17-r2/teacher/"
f=D+"stage0/city/t1-crash-b0.parquet"; cols=[c for c in pq.read_schema(f).names if c not in ("y","y_past")]; print("columns read",cols)
u=pd.read_parquet(f,columns=cols).merge(pd.read_parquet(T+"nodes.parquet",columns=["eid","urn"]),on="eid",how="left",validate="one_to_one")
c=pd.concat([pd.read_parquet(T+f"attributes/{t}.parquet",columns=["urn","in_core"]) for t in ("road_segment","intersection_node")]).drop_duplicates("urn").set_index("urn").in_core
print("units",len(u),"all in the city",bool(u.urn.map(c).eq(True).all()),"segments without length",int((~(u.length_m>0)&(u.unit=="segment")).sum()))
for k in range(5):
    s=u[u[f"role_{k}"]==0]; print("fold",k,"source units",len(s),"with a block group outside 0 to 4",int((~s[f"cv_{k}"].between(0,4)).sum()))
for d in (1,2):
    r=pd.read_parquet(W+f"r665/r5-units-draw{d}.parquet"); g=pd.read_parquet(W+f"r665/facts-draw{d}.parquet"); print("draw",d,"same units",set(zip(r.urn,r.unit))==set(zip(u.urn,u.unit)),"facts",len(g),{x:int((g.rule==x).sum()) for x in ("RR-01m","RR-06m","RR-10m")})
rng=np.random.default_rng(673)
for t,m in (("ped",.1),("bike",.07),("other",.25)): u["y_"+t]=rng.poisson(m,len(u))
u["y"]=u.y_ped+u.y_bike+u.y_other; u.to_parquet(W+"r673/rehearsal/madeup.parquet",index=False)
Q
$P -I r5_score.py $O/madeup.parquet $F/r5-units-draw1.parquet $F/r5-units-draw2.parquet $F/facts-draw1.parquet $F/facts-draw2.parquet $O/madeup-score.json || exit 1
$P -I twins_check.py $X/common $F/facts-draw1.parquet $F/facts-draw2.parquet || exit 1
shasum -a 256 $F/*.parquet $D/stage0/city/*.parquet
