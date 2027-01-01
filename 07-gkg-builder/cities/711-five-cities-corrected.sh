#!/bin/bash
# 711 (build chat): the five-city test again with both corrections of register v94 (crash years 2023 and 2024; no station attribute); same settings, same reading. Tables go to a new folder, so the results of job 706 stay.
set -u
PY=~/geometis-venv/bin/python; W=~/Geometis-mini/work/cities; T=$W/transfer94; D=~/geometis-data/transfer/r711; I=~/Geometis-mini/jobs/inbox-files/r711; N=$W/fp709
mkdir -p $T $D && cp $I/units.py $I/transfer.py $I/transfer5.py $T/ || exit 1
$PY -I $T/units.py geometis_common us-ca-san-francisco $D --labels-from geometis || exit 1
for c in oakland sacramento fresno riverside; do $PY -I $T/units.py geometis_$c us-ca-$c $D || exit 1; done
$PY - $D <<'P' || exit 1
import pandas as pd, sys, os
for c in ("san-francisco","oakland","sacramento","fresno","riverside"):
    a=pd.read_parquet(f"{sys.argv[1]}/us-ca-{c}-x.parquet"); b=pd.read_parquet(os.path.expanduser(f"~/geometis-data/transfer/r691/us-ca-{c}-x.parquet")).drop(columns="d_station"); assert a.equals(b), c; p=pd.read_parquet(f"{sys.argv[1]}/us-ca-{c}-pieces.parquet"); assert p.unit.notna().all(); print(c,"attributes equal to job 704's except the station distance; pieces",p.kind.value_counts().to_dict())
P
C=$(for c in san-francisco oakland sacramento fresno riverside; do echo us-ca-$c; done); cd $T
PYTHONPATH=$T $PY -s transfer5.py crashes $D $D/five.json $C || exit 1
PYTHONPATH=$T $PY -s transfer5.py distance $D/five.json $N $D/five-distance.json || exit 1
