#!/bin/bash
# 711c (build chat): job 711 again. 711 and 711b stopped at the comparison with the old tables, because a joined street carries the name of its first piece and the database returned the pieces in another order. units.py now reads in a fixed order, and the comparison leaves names aside. The five-city test again with both corrections of register v94 (crash years 2023 and 2024; no station attribute); same settings, same reading. Tables go to a new folder, so the results of job 706 stay.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; T=$W/transfer94; D=~/geometis-data/transfer/r711; I=~/Geometis-mini/jobs/inbox-files/r711c; N=$W/fp709
mkdir -p $T $D && cp $I/units.py $I/transfer.py $I/transfer5.py $T/ || exit 1
$PY -I $T/units.py geometis_common us-ca-san-francisco $D --labels-from geometis || exit 1
for c in oakland sacramento fresno riverside; do $PY -I $T/units.py geometis_$c us-ca-$c $D || exit 1; done
$PY - $D <<'P' || exit 1
import pandas as pd, numpy as np, sys, os
bad=0; f=lambda d: d.round(6).astype({c: float for c in d.select_dtypes("number")}).sort_values(list(d.columns)).reset_index(drop=True); R=os.path.expanduser("~/geometis-data/transfer/r691")
for c in ("san-francisco","oakland","sacramento","fresno","riverside"):
    n=f"{sys.argv[1]}/us-ca-{c}"; o=f"{R}/us-ca-{c}"; a=pd.read_parquet(n+"-x.parquet"); b=pd.read_parquet(o+"-x.parquet").drop(columns="d_station"); y=pd.read_parquet(n+"-y2425.parquet"); z=pd.read_parquet(o+"-y.parquet")
    k=["unit","block","log_len","degree","rc","top_class","grade","pop_density","y","cell_band"]; a=a.merge(y,on="urn",validate="1:1"); b=b.merge(z,on="urn",validate="1:1"); cols=[q for q in a if q!="urn"]
    a=f(a[k+[q for q in cols if q not in k]]); b=f(b[a.columns]); assert len(a)==len(b)
    d={q:int((~np.isclose(a[q],b[q],atol=2e-6,equal_nan=True)).sum()) if a[q].dtype.kind=="f" else int((a[q].fillna("")!=b[q].fillna("")).sum()) for q in a}; d={q:v for q,v in d.items() if v}; bad+=sum(d.values())
    p=pd.read_parquet(n+"-pieces.parquet"); assert p.unit.notna().all(); print(c,len(a),"units; differing values, names aside, with the crash years of job 704:",d or "none","| pieces",p.kind.value_counts().to_dict())
sys.exit(1 if bad else 0)
P
C=$(for c in san-francisco oakland sacramento fresno riverside; do echo us-ca-$c; done); cd $T
PYTHONPATH=$T $PY -s transfer5.py crashes $D $D/five.json $C || exit 1
PYTHONPATH=$T $PY -s transfer5.py distance $D/five.json $N $D/five-distance.json || exit 1
