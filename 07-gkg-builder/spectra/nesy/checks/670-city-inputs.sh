#!/bin/bash
# Job 670 (build chat, register v88): the label table on the city's units and M2 without traffic-stress changes dated 2024-2025. Prints no crash count; trains nothing.
C=~/Geometis-mini/work/spectra/r670; D=~/geometis-data; X=$D/spectra-export/2026-12-17-r2; O=$D/stage0/city; P=~/geometis-venv/bin/python
[ "$(md5 -q $C/r670.tgz)" = "05acc6af45019e29d72513fc9f773463" ] || { echo "md5 mismatch"; exit 1; }
cd $C && tar xzf r670.tgz && mkdir -p $O || exit 1
$P -I stress_after_time_rule.py $X/teacher $D/low/signal-marks-2026-12-27-r3.parquet $O/stress.parquet || exit 1
$P -I - <<'Q' || exit 1
import os,pandas as pd
D=os.path.expanduser("~/geometis-data/"); T=D+"spectra-export/2026-12-17-r2/teacher/"
l=pd.read_parquet(D+"stage0/features/t1-crash-b0.parquet"); n=pd.read_parquet(T+"nodes.parquet",columns=["eid","urn"])
c=pd.concat([pd.read_parquet(T+f"attributes/{t}.parquet",columns=["urn","in_core"]) for t in ("road_segment","intersection_node")]).drop_duplicates("urn").set_index("urn").in_core
k=l[l.eid.map(n.drop_duplicates("eid").set_index("eid").urn).map(c).eq(True)].reset_index(drop=True)
assert len(k)==52118 and list(k.columns)==list(l.columns); k.to_parquet(D+"stage0/city/t1-crash-b0.parquet",index=False)
print("units",k.unit.value_counts().to_dict(),"roles",{f:k[f"role_{f}"].value_counts().sort_index().to_dict() for f in range(5)},"cells",k.b0_cell.nunique(),"of",l.b0_cell.nunique())
z=pd.read_parquet(D+"low/signal-marks-2026-12-27-r3.parquet"); z=z[(z.graph=="full")&(z.node_eid>=0)&(z.node_mark!="before 2024")]
print("signals that M2 reads although the loader leaves them out (from 2024 on, or no year):",z.node_eid.nunique(),"nodes, in the city",int(k.eid.isin(z.node_eid).sum()),z.drop_duplicates("node_eid").node_mark.value_counts().to_dict())
Q
$P -I features_m2.py $X $O/t1-crash-b0.parquet $O --stress $O/stress.parquet || exit 1
$P -I - <<'Q' || exit 1
import os,numpy as np,pandas as pd
D=os.path.expanduser("~/geometis-data/stage0/"); a=pd.read_parquet(D+"city/t1-m2.parquet").set_index("eid"); b=pd.read_parquet(D+"features/t1-m2.parquet").set_index("eid").loc[a.index,a.columns]
x,y=a.to_numpy(float),b.to_numpy(float); d=~((x==y)|(np.isnan(x)&np.isnan(y))|np.isclose(x,y)); print("columns of the new M2 that differ from the old one, with units:",{c:int(n) for c,n in zip(a.columns,d.sum(0)) if n})
Q
cd $O && shasum -a 256 *.parquet
