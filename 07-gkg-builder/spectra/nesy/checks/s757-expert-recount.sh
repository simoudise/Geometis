#!/bin/bash
# s757 (independent check): recount of the expert rules on Low draw 1. Counts only; public Low data only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from collections import defaultdict
L=Path(os.path.expanduser("~/geometis-data/low/low-draw1-2026-12-27-r4"))
A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet")
E=lambda t:pd.read_parquet(next((L/"edges").glob(f"*{t}.parquet")))
r,n,p,s=A("road_segment"),A("intersection_node"),A("place"),A("transit_stop")
ART={"trunk","primary","secondary","tertiary"}
r=r[r.in_core & r.road_classification.isin(ART|{"residential","unclassified","living_street"}) & (r.subclass.fillna("")!="link")].reset_index(drop=True)
cls=lambda d:d.uko_class.astype(str).str.replace("uko:","",regex=False)
print("streets",len(r),"node kinds in core",n[n.in_core].node_kind.value_counts().to_dict())
inter=set(n.eid[n.in_core & (n.node_kind=="intersection")]); print("intersections",len(inter))
adj=E("uko_adjacentSegment"); ends=defaultdict(set)
for a,b in zip(adj.subj,adj.obj): ends[b].add(a)
print("eids unique",r.eid.is_unique,p.eid.is_unique,s.eid.is_unique)
c=p.taxonomy_primary.fillna(""); opn=(p.operating_status.fillna("")!="permanently_closed").to_numpy()
print("status",p.operating_status.fillna("none").value_counts().to_dict())
import re
vc=c[opn].value_counts()
print("related categories",{k:int(v) for k,v in vc.items() if re.search("bar$|bar_|pub|club|lounge|brew|night|theat|music|concert|opera|audit|perform|cabaret|comedy|karaoke|stadium|arena|jazz|dance|senior|assisted|nursing|retire|hospital|park$|playground|dinner|tavern|saloon|speakeasy|wine|beer|hospice|memory",k)})
STAGE="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
BAR="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
H="music_venue theatre_venue performing_arts_venue".split(); ST=["stadium_arena","arena","baseball_stadium","football_stadium","soccer_stadium"]
SCH=["School","ElementarySchool","MiddleSchool","HighSchool","PrivateSchool"]
pk,sk=cls(p),cls(s)
print("place rows by transit class",{k:int(v) for k,v in pk[opn].value_counts().items() if re.search("Stop|Station|Terminal|Transit",k)}); print("stop classes",sk.value_counts().to_dict()); print("school-like classes",{k:int(v) for k,v in pk[opn].value_counts().items() if "School" in k or "Hosp" in k or "Assist" in k})
rs,ss=E("uko_servesStop"),E("uko_hasTransferTo"); rt=defaultdict(set)
for a,b in zip(rs.subj,rs.obj): rt[b].add(a)
def run(epsg,full):
    T=Transformer.from_crs(4326,epsg,always_xy=True)
    def geo(d): return shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.column_stack(T.transform(a[:,0],a[:,1])))
    g=geo(r); P=np.column_stack([f(geo(p)) for f in (shapely.get_x,shapely.get_y)]); S=np.column_stack([f(geo(s)) for f in (shapely.get_x,shapely.get_y)])
    art=r.road_classification.isin(ART).to_numpy(); eid=r.eid.to_numpy(); B=shapely.bounds(g)
    def near(pts,d):
        m=np.zeros(len(g),bool)
        for x,y in pts:
            k=np.flatnonzero((B[:,0]<=x+d)&(B[:,2]>=x-d)&(B[:,1]<=y+d)&(B[:,3]>=y-d)&~m); m[k[shapely.distance(g[k],shapely.Point(x,y))<=d]]=True
        return m
    def cross(ls):
        m=np.zeros(len(g),bool)
        for a,b in ls:
            lo,hi=np.minimum(a,b),np.maximum(a,b); k=np.flatnonzero((B[:,0]<=hi[0])&(B[:,2]>=lo[0])&(B[:,1]<=hi[1])&(B[:,3]>=lo[1])&~m)
            if len(k): m[k[shapely.intersects(g[k],shapely.LineString([a,b]))]]=True
        return m
    def show(t,m):
        e=set().union(*[ends[x] for x in eid[m]])&inter if m.any() else set(); print(f"  {t}: streets {int(m.sum())} intersections {len(e)}"); return e
    def lines(a,b):
        o=[];ties=0
        for q in a:
            d=np.hypot(*(b-q).T); w=np.flatnonzero(d==d.min())
            if d.min()<=400: o+=[(q,b[i]) for i in w]; ties+=len({tuple(b[i]) for i in w})>1
        return o,ties
    print("projection",epsg)
    iv=np.flatnonzero(opn&c.isin(STAGE+BAR).to_numpy()); V=P[iv]; stg=c.isin(STAGE).to_numpy()[iv]
    D=np.hypot(V[:,None,0]-V[None,:,0],V[:,None,1]-V[None,:,1])<=200; core=(D.sum(1)>=10)&((D&stg).sum(1)>=2)
    print("  bars and venues",len(iv),"district centers",int(core.sum()),"no status",int(p.operating_status.isna().to_numpy()[iv].sum()))
    d1=near(V[core],50); show("RE-01",d1); show("RE-07",d1&art)
    sched=(sk!="StationEntrance").to_numpy(); tp=opn&pk.isin(list(set(sk)-{"StationEntrance"})).to_numpy()
    base=c.isin(H+ST).to_numpy()&opn; ext=c.isin(H+ST+["tennis_stadium","track_stadium"]).to_numpy()&opn
    l,t=lines(P[ext],S[sched]); e2=cross(l); show(f"RE-02 (venues {int(ext.sum())}, lines {len(l)}, ties {t})",e2)
    l3,t=lines(P[opn&pk.isin(SCH).to_numpy()],P[opn&c.isin(["park","playground"]).to_numpy()]); e3=cross(l3); show(f"RE-03 (lines {len(l3)}, ties {t})",e3)
    ix={e:i for i,e in enumerate(s.eid)}; tr={(a,b) for a,b in zip(ss.subj,ss.obj)}
    ok=lambda a,b:a in ix and b in ix and rt[a] and rt[b] and not rt[a]&rt[b] and 0<np.hypot(*(S[ix[a]]-S[ix[b]]))<=100
    q=[(a,b) for a,b in tr if ok(a,b)]; e4=cross([(S[ix[a]],S[ix[b]]) for a,b in q]); show(f"RE-04 (pairs {len({frozenset(x) for x in q})})",e4)
    e5=near(P[opn&(pk.isin(["Hospital","AssistedLivingFacility"])|(c=="senior_citizen_service")).to_numpy()],150)&art; show("RE-05",e5)
    if not full: return
    print("  -- variants"); show("RE-02 without tennis and track (venues %d)"%base.sum(),cross(lines(P[base],S[sched])[0]))
    show("RE-02 stops of the place data added (%d)"%tp.sum(),cross(lines(P[ext],np.vstack([S[sched],P[tp]]))[0]))
    al=[e for e in s.eid if rt[e]]; X=np.array([S[ix[e]] for e in al]); pr=set()
    for i,e in enumerate(al):
        for j in np.flatnonzero(np.hypot(*(X-X[i]).T)<=100):
            if j>i and ok(e,al[j]): pr.add((e,al[j]))
    show("RE-04 on every pair of stops within 100 m, without the transfer link (pairs %d)"%len(pr),cross([(S[ix[a]],S[ix[b]]) for a,b in pr]))
    # do marked streets end at intersections?
    allint=n[n.in_core&(n.node_kind=="intersection")]; I=shapely.STRtree(geo(allint)); kind=dict(zip(n.eid,n.node_kind)); 
    for t,m in (("RE-01",d1),("RE-02",e2),("RE-03",e3),("RE-04",e4),("RE-05",e5),("RE-07",d1&art)):
        k=defaultdict(int)
        for x in eid[m]:
            z=ends[x]; k["ends recorded %d"%len(z)]+=1; k["ends that are intersections %d"%len(z&inter)]+=1
        idx=np.flatnonzero(m); pts=np.concatenate([shapely.get_point(g[idx],0),shapely.get_point(g[idx],-1)]); dd=I.query_nearest(pts,return_distance=True,all_matches=False)[1]
        print("  ends",t,dict(k),"street ends",len(pts),"at an intersection",int((dd<.5).sum()),"0.5 to 20 m short of one",int(((dd>=.5)&(dd<=20)).sum()),"farther",int((dd>20).sum()),"median length m",round(float(np.median(shapely.length(g[idx]))),1))
    if "name" in p: nm=p.name.astype(str); w=nm.str.contains("Opera House",case=False).to_numpy()
    else: w=np.zeros(len(p),bool)
    print("  places named Opera House, open",int((w&opn).sum()),"read by RE-02",int((w&ext).sum()),"their categories",c[w&opn].value_counts().to_dict())
run(3310,True); run(26910,False)
P
