#!/bin/bash
# s748 (build chat): which school subclasses of UKO the Low places hold,. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,pandas as pd
for k in (1,2):
    p=pd.read_parquet(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4/attributes/place.parquet"),columns=["uko_class","taxonomy_primary"])
    q=p[p.uko_class.astype(str).str.contains("School|Universit|College|Kindergarten|Education|Academy|Campus|Daycare|Childcare")]
    print("draw",k); [print("  ",c,len(d),d.taxonomy_primary.value_counts().head(12).to_dict()) for c,d in q.groupby("uko_class")]
P
