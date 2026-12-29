#!/bin/bash
# s758 (independent check): where marked streets end, and two readings of RE-02. Counts only; public Low data only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from collections import defaultdict
L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4"))
A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet")
r,n,p,s=A("road_segment"),A("intersection_node"),A("place"),A("transit_stop"); adj=pd.read_parquet(next((L/"edges").glob("*uko_adjacentSegment.parquet")))
T=Transformer.from_crs(4326,3310,always_xy=True)
geo=lambda d:shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.column_stack(T.transform(a[:,0],a[:,1])))
r=r[r.in_core&r.road_classification.isin("trunk primary secondary tertiary residential unclassified living_street".split())&(r.subclass.fillna("")!="link")].reset_index(drop=True); g=geo(r); eid=r.eid.to_numpy()
ln=dict(zip(eid,shapely.length(g))); kind=dict(zip(n.eid,n.node_kind)); ic=dict(zip(n.eid,n.in_core)); SG=set(eid); inter={e for e in kind if kind[e]=="intersection" and ic[e]}
ne,en=defaultdict(set),defaultdict(set)
for a,b in zip(adj.subj,adj.obj):
    if b in SG: ne[b].add(a); en[a].add(b)
f=pd.read_parquet(os.path.expanduser("~/Geometis-mini/work/spectra/r644/expert-facts-draw1.parquet"))
def reach(m,cap):
    out=set()
    for x in m:
        for z in ne[x]:
            d,cur,node,seen=0,x,z,{x}
            while node not in inter:
                nx=[k for k in en[node] if k not in seen]
                if kind.get(node)!="through" or len(nx)!=1: break
                cur=nx[0]; seen.add(cur); d+=ln[cur]
                if d>cap: break
                o=ne[cur]-{node}
                if not o: break
                node=next(iter(o))
            if node in inter and d<=cap: out.add(node)
    return out
for k,d in f.groupby("rule"):
    m=set(d.eid)&SG; b=reach(m,0); fact=set(d.eid)-SG
    print(k,"streets",len(m),"intersections marked",len(fact),"same as walk of 0 m",b==fact,"with a walk of up to 10, 20, 30, 50 m",[len(reach(m,c)) for c in (10,20,30,50)], "streets with no marked end",sum(not(ne[x]&inter) for x in m))
XY=lambda q:np.column_stack([shapely.get_x(q),shapely.get_y(q)])
P,S=XY(geo(p)),XY(geo(s)); c=p.taxonomy_primary.fillna(""); o=p.operating_status.fillna("").ne("permanently_closed").to_numpy(); uk=lambda d:d.uko_class.astype(str).str.replace("uko:","",regex=False)
H="music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium".split(); tree=shapely.STRtree(g)
def mark(a,b):
    ls=[]
    for q in a:
        d=np.hypot(*(b-q).T)
        if d.min()<=400: ls+=[shapely.LineString([q,b[i]]) for i in np.flatnonzero(d==d.min())]
    return set(eid[tree.query(np.array(ls,object),predicate="intersects")[1]])
hall=o&c.isin(H).to_numpy(); sched=S[(uk(s)!="StationEntrance").to_numpy()]; base=mark(P[hall],sched)
TS="Airport BoardingArea BusStation BusStop FerryTerminal LightRailStation StopLocation SubwayStation TrainStation TransitStation TransitStop".split(); pt=uk(p).isin(TS).to_numpy()
def cmp(t,x): print("  RE-02",t,"streets",len(x),"new",len(x-base),"lost",len(base-x))
print("place rows that UKO calls stops",int((pt&o).sum()),p.taxonomy_primary[pt&o].value_counts().head(8).to_dict())
cmp("as coded",base); cmp("with stops of the place data",mark(P[hall],np.vstack([sched,P[pt&o]])))
for x in (["opera_and_ballet"],["auditorium"],["jazz_and_blues_venue"]): k=o&c.isin(H+x).to_numpy(); cmp("plus %s (%d venues)"%(x[0],k.sum()-hall.sum()),mark(P[k],sched))
w=np.array(T.transform(-122.4209,37.7786)); nr=o&(np.hypot(*(P-w).T)<=120); print("open places within 120 m of the War Memorial Opera House by category",{a:int(b) for a,b in c[nr].value_counts().items() if a in H+["opera_and_ballet","auditorium"]})
# lines whose street list is empty: venue and stop on the same side
pk=uk(p)
print("shares: places without status among hospitals and senior places",int((p.operating_status.isna()&pk.isin(["Hospital","AssistedLivingFacility"])).sum()))
P
