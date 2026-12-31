#!/bin/bash
# 672 (build chat): two facts for the B4 answers. Read-only; counts only; reads no crash data.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,pandas as pd
from pathlib import Path
H=Path(os.path.expanduser("~/geometis-data")); C=H/"spectra-export/2026-12-17-r2/common"
R=lambda b,t: pd.read_parquet(b/"attributes"/f"{t}.parquet")
E=lambda b,k: pd.read_parquet(next((b/"edges").glob(f"*{k}.parquet")))
key=lambda d: set(zip(d.subj,d.obj))
for k in (1,2):
    L=H/f"low/low-draw{k}-2026-12-27-r4"; p=R(L,"place")
    q=p[p.uko_class.astype(str).str.contains("School")]
    print("draw",k,"school places",len(q),"classified_by",q.classified_by.value_counts().to_dict(),"via",q.uko_class_via.value_counts().to_dict())
    v=q.uko_class_via.astype(str).str.split(":").str[-1]
    print("  the matched word is the place's category or a level of its taxonomy:",int((v==q.basic_category).sum()),"equal basic_category;",int((v==q.taxonomy_primary).sum()),"equal taxonomy_primary")
    a,b=R(L,"transit_stop"),R(C,"transit_stop")
    print("  stops Low",len(a),"Common",len(b),"same ids",set(a.eid)==set(b.eid),"same places",dict(zip(a.eid,a.geom_wkb_hex))==dict(zip(b.eid,b.geom_wkb_hex)))
    for r in ("uko_servesStop","uko_hasTransferTo"):
        x,y=key(E(L,r)),key(E(C,r)); print("  ",r,"Low",len(x),"Common",len(y),"missing from Low",len(y-x),"added",len(x-y))
P
