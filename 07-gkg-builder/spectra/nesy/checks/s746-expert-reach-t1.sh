#!/bin/bash
# s746 (build chat): reach of the corrected expert rules on T1's units (street segments without link pieces, and intersections). Closed places left out. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,re,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from shapely import STRtree
from scipy.spatial import cKDTree
T=Transformer.from_crs(4326,3310,always_xy=True)
def G(d): return shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.c_[T.transform(a[:,0],a[:,1])])
CL=["trunk","primary","secondary","tertiary","residential","unclassified","living_street"]
STAGE="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
BARS="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
BIG="stadium_arena baseball_stadium football_stadium soccer_stadium arena".split(); HALL="music_venue theatre_venue performing_arts_venue".split()
for k in (1,2):
    L=Path(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4")); A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet"); E=lambda t:pd.read_parquet(next((L/"edges").glob(f"*{t}.parquet")))
    r,p,s,n=A("road_segment"),A("place"),A("transit_stop"),A("intersection_node"); p=p[p.operating_status.ne("permanently_closed")].copy()
    S=r[r.in_core&r.road_classification.isin(CL)&~r.subclass.eq("link")].reset_index(drop=True); n=n[n.in_core&n.node_kind.eq("intersection")]; art=S.road_classification.isin(CL[:4]).to_numpy()
    tr=STRtree(G(S)); p["g"]=G(p); s["g"]=G(s); s=s[s.uko_class!="StationEntrance"]; c=p.taxonomy_primary; nodes=set(n.urn); xy=lambda g:np.c_[shapely.get_x(g),shapely.get_y(g)]
    print("draw",k,"segments",len(S),"arterials",int(art.sum()),"intersections",len(n))
    def show(a,m):
        e=(set(S.from_node[m])|set(S.to_node[m]))&nodes; print(f"  {a}: {int(m.sum())} segments ({100*m.mean():.1f}%), arterials {int((m&art).sum())}; intersections at their ends {len(e)} ({100*len(e)/len(n):.1f}%)"); return m
    def near(g,d): m=np.zeros(len(S),bool); m[tr.query(g,predicate="dwithin",distance=d)[1]]=True; return m
    def cross(a,b): m=np.zeros(len(S),bool); m[tr.query(shapely.linestrings(np.stack([xy(a),xy(b)],1)),predicate="intersects")[1]]=True; return m
    v=p[c.isin(STAGE+BARS)]; q=xy(v.g.to_numpy()); cnt=np.array([len(x) for x in cKDTree(q).query_ball_point(q,200)]); st=np.array([len(x) for x in cKDTree(xy(v.g[v.taxonomy_primary.isin(STAGE)].to_numpy())).query_ball_point(q,200)]); print("  venues and bars",len(v))
    for m0 in (5,10,20):
        d=show(f"RE-01 with {m0} venues",near(v.g.to_numpy()[(cnt>=m0)&(st>=2)],50)); show(f"RE-07 with {m0} venues",d&art)
    def toward(a,b,D): kd=cKDTree(xy(b)); d,i=kd.query(xy(a)); ok=d<=D; return cross(a[ok],b[i[ok]])
    sg=s.g.to_numpy()
    for a,z in (("RE-02 all venues",BIG+HALL),("RE-02 stadiums and arenas",BIG)): w=p.g[c.isin(z)].to_numpy(); print("  places",len(w)); show(a,toward(w,sg,400))
    sc=p.g[p.uko_class.isin(["School","ElementarySchool","MiddleSchool","HighSchool","PrivateSchool"])].to_numpy(); print("  schools",len(sc)); show("RE-03",toward(sc,p.g[c.isin(["park","playground"])].to_numpy(),400))
    R={e:set(x.split(";")) if isinstance(x,str) else set() for e,x in zip(s.eid,s.route_urns)}; g=dict(zip(s.eid,s.g)); t=E("uko_hasTransferTo")
    q=[(a,b) for a,b in zip(t.subj,t.obj) if a in g and b in g and a!=b and R[a] and R[b] and not R[a]&R[b] and 0<g[a].distance(g[b])<=100]; show("RE-04",cross(np.array([g[a] for a,b in q],object),np.array([g[b] for a,b in q],object)))
    h=p[p.uko_class.isin(["Hospital","AssistedLivingFacility"])|c.eq("senior_citizen_service")]; print("  health and senior places",len(h),"hospital",int(h.uko_class.eq("Hospital").sum())); show("RE-05",near(h.g.to_numpy(),150)&art)
    m=r[(r.road_classification=="motorway")&(r.subclass=="link")]; ac=m.access_restrictions.astype(str); fw=ac.str.contains('"heading": "forward"').to_numpy(); mw=r[r.road_classification=="motorway"]
    a,b=np.where(fw,m.to_node,m.from_node),np.where(fw,m.from_node,m.to_node); mf,mt=set(mw.from_node),set(mw.to_node); known=(ac.str.contains('"heading": "backward"').to_numpy()|fw); ex=set(b[known])-(mf|mt).difference(b)-set(a[known])-set(mw[mw.subclass.ne("link")].from_node)-set(mw[mw.subclass.ne("link")].to_node)
    print("  ramp pieces",len(m),"travel direction known",int(known.sum()),"exit ends",len(ex)); hit=(S.from_node.isin(ex)|S.to_node.isin(ex)).to_numpy(); show("RE-06",hit); print("  RE-06 intersections that are exit ends",len(ex&nodes))
P
