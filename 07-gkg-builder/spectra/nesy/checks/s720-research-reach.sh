#!/bin/bash
# s720 (build chat): how many intersections and streets of each Low draw meet the conditions of the research findings. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import json,os,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from scipy.spatial import cKDTree
T=Transformer.from_crs(4326,3310,always_xy=True)
for k in (1,2):
    low=Path(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4")); A=lambda t:pd.read_parquet(low/"attributes"/f"{t}.parquet")
    def xy(d):
        g=shapely.centroid(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object))); return np.c_[T.transform(shapely.get_x(g),shapely.get_y(g))]
    road,node,place,stop=A("road_segment"),A("intersection_node"),A("place"),A("transit_stop")
    node=node[node.in_core].reset_index(drop=True); adj=pd.read_parquet(next((low/"edges").glob("*uko_adjacentSegment.parquet")))
    li=road.lts_inputs.map(lambda v: json.loads(v) if isinstance(v,str) else {})
    road["lanes"]=[v.get("lanes_total") if v.get("lanes_source")=="OSM lanes tag" else None for v in li]; road["oneway"]=[v.get("oneway") for v in li]
    r=road.set_index("eid"); a=adj[adj.subj.isin(node.eid)].drop_duplicates(["subj","obj"]); a=a.assign(c=a.obj.map(r.road_classification),n=pd.to_numeric(a.obj.map(r.lanes)))
    a=a[a.c.notna()&~a.c.isin(["service","track","unknown"])]
    n=len(node); legs=node.eid.map(a.groupby("subj").size()).fillna(0); mx=node.eid.map(a.groupby("subj").n.max())
    pct=lambda m:f"{int(np.sum(m))} ({100*np.mean(m):.1f}%)"
    print("draw",k,"core intersections",n)
    print("  legs 0-2",pct(legs<3),"three",pct(legs==3),"four",pct(legs==4),"five or more",pct(legs>=5))
    has=lambda c:node.eid.isin(a.subj[a.c.isin(c)]); print("  class: primary or higher",pct(has(["primary","trunk","motorway"])),"secondary, no higher",pct(has(["secondary"])&~has(["primary","trunk","motorway"])),"tertiary, no higher",pct(has(["tertiary"])&~has(["primary","trunk","motorway","secondary"])))
    print("  largest leg: lane tag known",pct(mx.notna()),"five or more lanes",pct(mx>=5))
    st=stop[~stop.uko_class.isin(["StationEntrance","TransitStation"])]; cnt=lambda q,p,d:np.array([len(x) for x in cKDTree(q).query_ball_point(p,d)])
    P=xy(node); print("  a stop within 150 feet",pct(cnt(xy(st),P,45.72)>0),"places within 0.1 mile: any",pct(cnt(xy(place),P,160.9)>0))
    s=road[road.in_core&road.road_classification.isin(["motorway","trunk","primary","secondary","tertiary","residential","unclassified","living_street"])]; Q=xy(s)
    print("  streets",len(s),"km",round(s.length_m.sum()/1000,1),"lane tag known",pct(s.lanes.notna()),"four or more lanes",pct(pd.to_numeric(s.lanes)>=4),"one-way",pct(s.oneway==True))
    sc=xy(place[place.uko_class.astype(str).str.contains("School")]); L=pd.to_numeric(s.lanes)
    print("  four lanes and a school within 1,000 feet",pct((L==4).to_numpy()&(cnt(sc,Q,304.8)>0)),"two lanes and a stop within 1,000 feet",pct((L==2).to_numpy()&(cnt(xy(st),Q,304.8)>0)))
P
