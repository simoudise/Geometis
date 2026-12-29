#!/bin/bash
# Job 646 (job 645 with the end names of the streets instead of the link table, which lacks some ends) (build chat): how far the next intersection is where a marked street does not reach one. Counts only; reads no outcome; trains nothing.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely
from pathlib import Path
L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4")); r=pd.read_parquet(L/"attributes/road_segment.parquet"); n=pd.read_parquet(L/"attributes/intersection_node.parquet")
CL=["trunk","primary","secondary","tertiary","residential","unclassified","living_street"]
S=r[r.in_core&r.road_classification.isin(CL)&~r.subclass.eq("link")].set_index("eid"); kind=dict(zip(n.urn,n.node_kind)); T1=set(n.urn[n.in_core&n.node_kind.eq("intersection")]); eid=dict(zip(n.urn,n.eid))
print("columns",[c for c in r.columns if "node" in c or "connector" in c],"examples",r.from_node.head(3).tolist(),n.urn.head(2).tolist())
z=pd.concat([S.from_node,S.to_node]); print("street ends",len(z),"null",int(z.isna().sum()),"by kind of node",z.map(kind).fillna("no node").value_counts().to_dict())
ends={s:(a,b) for s,a,b in zip(S.index,S.from_node,S.to_node)}; at={}
for s,(a,b) in ends.items():
    for x in {a,b}: at.setdefault(x,[]).append(s)
print("streets meeting at an end that has no node",pd.Series([len(v) for x,v in at.items() if x not in kind]).value_counts().head(5).to_dict())
f=pd.read_parquet(os.path.expanduser("~/Geometis-mini/work/spectra/r644/expert-facts-draw1.parquet"))
for rule,g in f.groupby("rule"):
    m=[e for e in g.eid if e in ends]; now={u for u in T1 if eid[u] in set(g.eid)} if len(g)<0 else set(n.urn[n.eid.isin(g.eid)]); new={}; same=0; stop={}
    for s in m:
        for x in ends[s]:
            if x in T1: continue
            d,seen=0.,{s}
            while x not in T1 and d<=300:
                nx=[q for q in at.get(x,[]) if q not in seen]
                if len(nx)!=1: stop[len(nx)]=stop.get(len(nx),0)+1; break
                p=nx[0]; seen.add(p); d+=S.length_m[p]; x=ends[p][1] if ends[p][0]==x else ends[p][0]
            if x in T1:
                if x in now: same+=1
                else: new[x]=min(d,new.get(x,1e9))
    print(rule,"streets",len(m),"intersections now",len(now),"| next one already marked",same,"| not marked",len(new),"within 10, 20, 50 m",[sum(v<=q for v in new.values()) for q in (10,20,50)],"| walk stopped, streets that go on",stop)
P
