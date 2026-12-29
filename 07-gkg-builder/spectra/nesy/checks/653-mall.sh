#!/bin/bash
# Job 653 (build chat): does the graph place the wrong RE-05 listings inside a mall (Evangelos: the Embarcadero Center)? Counts and names of public listings; no outcome; trains nothing.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
T=Transformer.from_crs(4326,3310,always_xy=True); L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4")); g=lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.c_[T.transform(a[:,0],a[:,1])])
p=pd.read_parquet(L/"attributes/place.parquet"); p["g"]=g(p); m=pd.read_parquet(next((L/"edges").glob("*uko_insideMall.parquet"))); nm=dict(zip(p.eid,p.name)); print("links",len(m),"malls",m.obj.map(nm).fillna("no place name").value_counts().head(15).to_dict())
p=p[p.operating_status.ne("permanently_closed")]; c=p.taxonomy_primary; q=p[p.uko_class.isin(["Hospital","AssistedLivingFacility"])|c.isin(["senior_citizen_service","retirement_home"])]; print("RE-05 places",len(q),"inside a mall",q.name[q.eid.isin(m.subj)].tolist())
e=p[p.name.astype(str).str.contains("Embarcadero Center",case=False)]; print("listings named Embarcadero Center",len(e),e.taxonomy_primary.value_counts().head(8).to_dict())
z=shapely.MultiPoint(list(e.g[e.taxonomy_primary.isin(["shopping_mall","shopping_center"])])) if e.taxonomy_primary.isin(["shopping_mall","shopping_center"]).any() else shapely.MultiPoint(list(e.g))
b=pd.read_parquet(L/"attributes/building.parquet"); bg=g(b); t=shapely.STRtree(bg)
for w in ("V1 Private Jets","Golden gate medical center","Lowe St Hospital","Crossover Health Center","St. Jude","Overcoming The Challenge","Verne S Doxey","Seniorly"):
    for r in q[q.name.astype(str).str.startswith(w)].itertuples(): i=t.query(r.g,predicate="intersects"); print(" ",r.name,"| m to the nearest Embarcadero Center listing",round(float(r.g.distance(z))),"| building",[(b["class"].iloc[j],b.subtype.iloc[j],b.num_floors.iloc[j]) for j in i])
P
