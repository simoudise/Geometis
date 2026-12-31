#!/bin/bash
# 676 (build chat): job 672 missed classes such as Preschool. How did every school-type place in Low get its class? Read-only; counts only; no crash data.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,pandas as pd
for k in (1,2):
    p=pd.read_parquet(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4/attributes/place.parquet"))
    q=p[p.uko_class.astype(str).str.contains("school",case=False)]
    print("draw",k,len(q),q.uko_class.value_counts().to_dict(),q.uko_class_via.value_counts().to_dict())
    v=q.uko_class_via.astype(str).str.split(":").str[-1]; n=q.name if "name" in q else None
    print("  matched word equals a category field:",int(((v==q.basic_category)|(v==q.taxonomy_primary)).sum()),"other:",q[~((v==q.basic_category)|(v==q.taxonomy_primary))].groupby(["uko_class_via","basic_category","taxonomy_primary"],dropna=False).size().to_dict())
P
