#!/bin/bash
# s740 (build chat): the vocabulary of Low draw 1 that the expert rules could read. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,pandas as pd,pyarrow.parquet as pq
from pathlib import Path
L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4"))
for f in sorted((L/"attributes").glob("*.parquet")): m=pq.read_metadata(f); print(f.stem,m.num_rows,pq.read_schema(f).names if f.stem in("road_segment","rail_segment","common_space","place","transit_stop","pedestrian_edge","census_tract","transit_route","access_point","building") or "space" in f.stem or "park" in f.stem else "")
A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet")
r=A("road_segment"); r=r[r.in_core]; print(r.groupby(["road_classification","subclass"],dropna=False).size().to_dict()); print({c:r[c].describe().round(3).to_dict() for c in r if "grade" in c})
print("rail",A("rail_segment").rail_class.value_counts().to_dict())
n=pd.read_parquet(L/"nodes.parquet"); print(n.uko_class.value_counts().head(200).to_dict())
print({f.stem:pq.read_metadata(f).num_rows for f in sorted((L/"edges").glob("*.parquet"))})
p=A("place"); k=p.taxonomy_primary.value_counts(); w=("bar","club","music","theat","concert","stadium","arena","venue","hospital","clinic","senior","assisted","nursing","school","playground","hotel","shelter","casino","comedy","karaoke","event","park")
print({a:int(b) for a,b in k.items() if any(x in str(a) for x in w)})
P
