#!/bin/bash
# s800 (independent check): recount of the final expert rules on Low draw 1. Counts only; public Low data only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from collections import defaultdict
L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4"))
A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet"); E=lambda t:pd.read_parquet(next((L/"edges").glob(f"*{t}.parquet")))
T=Transformer.from_crs(4326,3310,always_xy=True)
geo=lambda d:shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.column_stack(T.transform(a[:,0],a[:,1])))
XY=lambda d:(lambda q:np.column_stack([shapely.get_x(q),shapely.get_y(q)]))(geo(d)); uk=lambda d:d.uko_class.astype(str).str.replace("uko:","",regex=False)
r,n,p,s,b=A("road_segment"),A("intersection_node"),A("place"),A("transit_stop"),A("building")
r=r[r.in_core&r.road_classification.isin("trunk primary secondary tertiary residential unclassified living_street".split())&(r.subclass.fillna("")!="link")].reset_index(drop=True)
g=geo(r); eid=r.eid.to_numpy(); SG=set(eid); art=r.road_classification.isin(["trunk","primary","secondary","tertiary"]).to_numpy(); B=shapely.bounds(g); ln=dict(zip(eid,r.length_m)); lg=dict(zip(eid,shapely.length(g)))
kind=dict(zip(n.eid,n.node_kind)); inter=set(n.eid[n.in_core&(n.node_kind=="intersection")])
ne,en=defaultdict(set),defaultdict(set); adj=E("uko_adjacentSegment")
for a,x in zip(adj.subj,adj.obj):
    if x in SG: ne[x].add(a); en[a].add(x)
def reach(x,le):
    out=set()
    for z in ne[x]:
        node,cur,d=z,x,0.
        while node not in inter:
            nx=en[node]-{cur}
            if len(nx)!=1: break
            cur=next(iter(nx)); d+=le[cur]; o=ne[cur]-{node}
            if d>20 or not o: d=99; break
            node=next(iter(o))
        if node in inter and d<=20: out.add(node)
    return out
R={x:reach(x,ln) for x in eid}; R2={x:reach(x,lg) for x in eid}
f=pd.read_parquet(os.path.expanduser("~/Geometis-mini/work/spectra/r654/expert-facts-draw1.parquet")) if os.path.exists(os.path.expanduser("~/Geometis-mini/work/spectra/r654/expert-facts-draw1.parquet")) else None
def show(t,m):
    e=set().union(*[R[x] for x in eid[m]]); q=set(eid[m])|e; same=None if f is None else q==set(f.eid[f.rule==t[:5]])
    print(t,"street pieces",int(m.sum()),"intersections",len(e),"with drawn length",len(set().union(*[R2[x] for x in eid[m]])),"same units as job 654",same)
def near(q,d):
    m=np.zeros(len(g),bool)
    for o in q:
        a=shapely.bounds(o); k=np.flatnonzero((B[:,0]<=a[2]+d)&(B[:,2]>=a[0]-d)&(B[:,1]<=a[3]+d)&(B[:,3]>=a[1]-d)&~m); m[k[shapely.distance(g[k],o)<=d]]=True
    return m
def cross(ls):
    m=np.zeros(len(g),bool)
    for a,c in ls:
        lo,hi=np.minimum(a,c),np.maximum(a,c); k=np.flatnonzero((B[:,0]<=hi[0])&(B[:,2]>=lo[0])&(B[:,1]<=hi[1])&(B[:,3]>=lo[1]))
        if len(k): m[k[shapely.intersects(g[k],shapely.LineString([a,c]))]]=True
    return m
def lines(a,c):
    o=[]
    for q in a:
        d=np.hypot(*(c-q).T)
        if d.min()<=400: o+=[(q,c[i]) for i in np.flatnonzero(d==d.min())]
    return o
c=p.taxonomy_primary.fillna(""); o=p.operating_status.fillna("").ne("permanently_closed").to_numpy(); P,S,gp,pk=XY(p),XY(s),geo(p),uk(p); I=lambda l:o&c.isin(l.split()).to_numpy()
st="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater"; ba="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar"
v=I(st+" "+ba); V=P[v]; sg=I(st)[v]; D=np.hypot(V[:,None,0]-V[None,:,0],V[:,None,1]-V[None,:,1])<=200
d1=near(gp[v][(D.sum(1)>=10)&((D&sg).sum(1)>=2)],50); show("RE-01",d1)
show("RE-02",cross(lines(P[I("music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium opera_and_ballet")],S[(uk(s)!="StationEntrance").to_numpy()])))
show("RE-03",cross(lines(P[o&pk.isin("School ElementarySchool MiddleSchool HighSchool PrivateSchool".split()).to_numpy()],P[I("park playground")])))
rt=defaultdict(set); e=E("uko_servesStop"); [rt[y].add(x) for x,y in zip(e.subj,e.obj)]; ix={x:i for i,x in enumerate(s.eid)}; t=E("uko_hasTransferTo")
show("RE-04",cross([(S[ix[x]],S[ix[y]]) for x,y in zip(t.subj,t.obj) if x in ix and y in ix and rt[x] and rt[y] and not rt[x]&rt[y] and 0<np.hypot(*(S[ix[x]]-S[ix[y]]))<=100]))
h=b[b["class"].astype(str)=="hospital"]; gh=geo(h); print("hospital buildings",len(h),"geometry kinds",pd.Series(shapely.get_type_id(gh)).value_counts().to_dict(),"(3 polygon, 6 multipolygon, 0 point) median area m2",round(float(np.median(shapely.area(gh)))))
al=o&(pk=="AssistedLivingFacility").to_numpy(); se=I("senior_citizen_service"); re_=I("retirement_home"); print("assisted living, senior service, retirement home",int(al.sum()),int(se.sum()),int(re_.sum()))
show("RE-05",(near(gh,150)|near(gp[al|se|re_],150))&art); show("RE-07",d1&art)
q=shapely.Point(T.transform(-122.4576,37.7484)); print("nearest hospital building to Laguna Honda, m",round(float(shapely.distance(gh,q).min())))
P
