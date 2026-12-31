#!/bin/bash
# Job 666 (build chat): fold roles of the units that the label table holds and Low's core does not. Reads the columns eid, unit and role only, no crash count.
~/geometis-venv/bin/python -I - <<'Q' || exit 1
import os, pandas as pd
D=os.path.expanduser("~/geometis-data/"); R=[f"role_{f}" for f in range(5)]
l=pd.read_parquet(D+"stage0/features/t1-crash-b0.parquet",columns=["eid","unit"]+R); n=pd.read_parquet(D+"spectra-export/2026-12-17-r2/teacher/nodes.parquet",columns=["eid","urn"]); l=l.merge(n,on="eid")
u=set(pd.read_parquet(os.path.expanduser("~/Geometis-mini/work/spectra/r665/r5-units-draw1.parquet"),columns=["urn"]).urn); l["low"]=l.urn.isin(u)
for (k,w),d in l.groupby(["unit","low"]): print(k,"in Low's core" if w else "not in Low's core",len(d),{r:d[r].value_counts().sort_index().to_dict() for r in R})
import glob
for t in ("road_segment","intersection_node"):
    a=pd.read_parquet(D+f"spectra-export/2026-12-17-r2/teacher/attributes/{t}.parquet",columns=["urn","in_core"]); x=l[~l.low].merge(a,on="urn"); print(t,"of the units not in Low's core, in_core in the full graph:",x.in_core.value_counts(dropna=False).to_dict())
Q
