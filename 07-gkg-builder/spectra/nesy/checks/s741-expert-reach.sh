#!/bin/bash
# s741 (build chat): how many streets, places and stops of each Low draw meet the conditions of the candidate expert rules. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import json,os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from shapely import STRtree
from scipy.spatial import cKDTree
T=Transformer.from_crs(4326,3310,always_xy=True)
def G(d): return shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.c_[T.transform(a[:,0],a[:,1])])
STAGE={"music_venue","theatre_venue","performing_arts_venue","jazz_and_blues_venue","comedy_club","dance_club","nightlife_venue","karaoke_venue","cabaret","dinner_theater"}
BARS={"bar","beer_bar","beer_garden","brewery","cocktail_bar","dive_bar","gastropub","gay_bar","hotel_bar","irish_pub","lounge","pub","sake_bar","sports_bar","tiki_bar","whiskey_bar","wine_bar"}
BIG={"music_venue","theatre_venue","performing_arts_venue","stadium_arena","baseball_stadium","football_stadium","soccer_stadium","arena"}
for k in (1,2):
    low=Path(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4")); A=lambda t:pd.read_parquet(low/"attributes"/f"{t}.parquet")
    E=lambda t:pd.read_parquet(next((low/"edges").glob(f"*{t}.parquet")))
    road,place,stop,rail=A("road_segment"),A("place"),A("transit_stop"),A("rail_segment")
    li=road.lts_inputs.map(lambda v: json.loads(v) if isinstance(v,str) else {})
    road["lanes"]=pd.to_numeric(pd.Series([v.get("lanes_total") if v.get("lanes_source")=="OSM lanes tag" else None for v in li],index=road.index))
    road["g"]=G(road); place["g"]=G(place); stop["g"]=G(stop); rail["g"]=G(rail)
    S=road[road.in_core&road.road_classification.isin(["trunk","primary","secondary","tertiary","residential","unclassified","living_street"])].reset_index(drop=True)
    art=S.road_classification.isin(["primary","secondary","tertiary","trunk"]).to_numpy(); tr=STRtree(S.g.to_numpy()); n=len(S)
    def show(name,m): m=np.asarray(m); print(f"  {name}: {int(m.sum())} of {n} streets ({100*m.mean():.1f}%), {S.length_m[m].sum()/1000:.1f} km; on arterials {int((m&art).sum())}")
    def near(pts,d): m=np.zeros(n,bool); m[tr.query(pts,predicate="dwithin",distance=d)[1]]=True; return m
    def crossed(lines): m=np.zeros(n,bool); m[tr.query(lines,predicate="intersects")[1]]=True; return m
    print("draw",k,"streets",n,"arterials",int(art.sum()),"with lane tag",int(S.lanes.notna().sum()),"LTS",S.level_of_traffic_stress.value_counts(dropna=False).to_dict())
    c=place.taxonomy_primary; P=lambda s:place[c.isin(s)]
    xy=lambda d:np.c_[shapely.get_x(d.g.to_numpy()),shapely.get_y(d.g.to_numpy())]
    v=P(STAGE|BARS); q=xy(v); t=cKDTree(q); cnt=np.array([len(x) for x in t.query_ball_point(q,200)])
    sg=cKDTree(xy(P(STAGE))); st=np.array([len(x) for x in sg.query_ball_point(q,200)])
    print("  venues and bars",len(v),"stage venues",len(P(STAGE)))
    for m in (5,10,15,20): show(f"entertainment district: {m}+ venues within 200 m, 2+ stages, street within 50 m",near(v.g.to_numpy()[(cnt>=m)&(st>=2)],50))
    big=P(BIG); sp=stop[~stop.uko_class.isin(["StationEntrance"])]; kd=cKDTree(xy(sp)); d,i=kd.query(xy(big)); ok=d<=400
    ln=shapely.linestrings(np.stack([xy(big)[ok],xy(sp)[i[ok]]],1)); show(f"street crossed between large venue ({len(big)}) and nearest stop",crossed(ln))
    sch=place[place.uko_class.astype(str).str.contains("ElementarySchool|MiddleSchool|HighSchool|PrivateSchool|School$")]; pk=P({"playground","park"})
    ns=pd.read_parquet(low/"nodes.parquet"); print("  classes with park geometry:",[f.stem for f in (low/"attributes").glob("*") if "space" in f.stem or "park" in f.stem], "node columns",list(ns.columns))
    kd=cKDTree(xy(pk)); d,i=kd.query(xy(sch)); ok=d<=400; ln=shapely.linestrings(np.stack([xy(sch)[ok],xy(pk)[i[ok]]],1)); show(f"street crossed between school ({len(sch)}) and nearest park or playground point",crossed(ln))
    old=place[place.uko_class.astype(str).str.contains("Hospital|AssistedLiving")|c.isin(["senior_citizen_service","assisted_living_facility","hospital"])]
    w=near(old.g.to_numpy(),150); show(f"hospital or senior place ({len(old)}) within 150 m",w); show("  of those, 4+ lanes tagged",w&(S.lanes>=4)); show("  of those, arterial",w&art)
    ramp=road[(road.road_classification=="motorway")&(road.subclass=="link")]; show("street end within 5 m of a freeway ramp end",near(shapely.boundary(ramp.g.to_numpy()),5))
    dw=road[road.subclass.isin(["driveway","parking_aisle"])]; ends=pd.Series(list(dw.from_node)+list(dw.to_node)).value_counts()
    cn=S.from_node.map(ends).fillna(0)+S.to_node.map(ends).fillna(0); mall=E("uko_insideMall"); mp=place[place.eid.isin(set(mall.subj))|place.eid.isin(set(mall.obj))]
    show("street that meets a mapped driveway or parking aisle",cn>0); show(f"  and lies within 50 m of a place in a mall ({len(mp)})",(cn>0).to_numpy()&near(mp.g.to_numpy(),50))
    walk=road[~road.road_classification.isin(["motorway","service","track","unknown"])&(road.subclass!="link")].reset_index(drop=True)
    bar=np.r_[road[(road.road_classification=="motorway")&(road.subclass!="link")].g.to_numpy(),rail[rail.rail_class=="standard_gauge"].g.to_numpy()]
    a,b=STRtree(bar).query(walk.g.to_numpy(),predicate="intersects"); cx=shapely.centroid(shapely.intersection(walk.g.to_numpy()[a],bar[b])); u=pd.Series(cx).groupby(a).first()
    nm=walk.name.iloc[u.index].fillna("").to_numpy() if "name" in walk else None; kq=np.c_[shapely.get_x(u.to_numpy()),shapely.get_y(u.to_numpy())]; tt=cKDTree(kq)
    for D in (200,300,400): 
        alone=np.array([all(nm[j]==nm[z] and nm[z]!="" for j in x) for z,x in enumerate(tt.query_ball_point(kq,D))]); e=set(walk.eid.iloc[u.index[alone]]); show(f"street crossing a freeway or railroad ({len(u)}), no other street crossing within {D} m",S.eid.isin(e))
    tx=E("uko_hasTransferTo"); g=stop.set_index("eid").g; r=stop.set_index("eid").route_urns.map(lambda x:set(x) if isinstance(x,(list,np.ndarray)) else set(json.loads(x)) if isinstance(x,str) and x[:1]=="[" else set(str(x).split("|")))
    tx=tx[tx.subj.isin(g.index)&tx.obj.isin(g.index)&(tx.subj!=tx.obj)]; o=np.array([not(r[x]&r[y]) for x,y in zip(tx.subj,tx.obj)]); a1,b1=g[tx.subj].to_numpy(),g[tx.obj].to_numpy(); ds=shapely.distance(a1,b1)
    print("  transfer links",len(tx),"no shared route",int(o.sum()),"distance quartiles",np.percentile(ds,[25,50,75,95]).round(0).tolist())
    kk=o&(ds<=150)&(ds>0); mm=crossed(shapely.linestrings(np.stack([np.c_[shapely.get_x(a1[kk]),shapely.get_y(a1[kk])],np.c_[shapely.get_x(b1[kk]),shapely.get_y(b1[kk])]],1))); show("street crossed between two stops of different routes that riders change between",mm); 
    for name in ("uko_pathThroughCommonSpace","uko_bordersCommonSpace"):
        x=E(name); print("  ",name,len(x),"subject",ns.set_index("eid").uko_class.reindex(x.subj).value_counts().head(3).to_dict(),"object",ns.set_index("eid").uko_class.reindex(x.obj).value_counts().head(3).to_dict())
    bc,pt=E("uko_bordersCommonSpace"),E("uko_pathThroughCommonSpace"); inner=set(pt.obj)|set(pt.subj); m=S.eid.isin(set(bc.subj[bc.obj.isin(inner)])|set(bc.obj[bc.subj.isin(inner)])).to_numpy()
    show("street that borders a park with a path through it",m); show("  and has traffic stress 3 or 4",m&pd.to_numeric(S.level_of_traffic_stress,errors="coerce").ge(3).to_numpy())
P
