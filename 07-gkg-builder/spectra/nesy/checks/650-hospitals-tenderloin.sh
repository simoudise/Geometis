#!/bin/bash
# Job 650 (build chat): quality of the hospital places behind RE-05, and what marks the Tenderloin in RE-01. Neighborhood outlines serve only to read the result; no rule uses them. Public map data; no outcome; trains nothing.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,json,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from scipy.spatial import cKDTree
T=Transformer.from_crs(4326,3310,always_xy=True); B=Path(os.path.expanduser("~/geometis-data")); L=B/"low/low-draw1-2026-12-27-r4"
tf=lambda a:np.c_[T.transform(a[:,0],a[:,1])]
g=lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),tf); A=lambda t:pd.read_parquet(L/"attributes"/f"{t}.parquet")
p=A("place"); p["g"]=g(p); p=p[p.operating_status.ne("permanently_closed")]; c=p.taxonomy_primary
for t in sorted(x.stem for x in (L/"attributes").glob("*.parquet")):
    d=A(t)
    for col in d.columns:
        if col in("eid","urn","geom_wkb_hex","name") or d[col].dtype.kind in "fib" or t=="place": continue
        try: m=d[col].astype(str).str.fullmatch(r"(?i).{0,40}(hospital|assisted.?living|nursing.?home).{0,20}")
        except Exception: continue
        if m.sum(): print("table",t,"column",col,int(m.sum()),d[col][m].astype(str).value_counts().head(4).to_dict())
h=p[p.uko_class.isin(["Hospital"])]; print("hospital places",len(h),"status",h.operating_status.value_counts(dropna=False).to_dict(),"confidence",h.confidence.describe().round(2).to_dict())
print(h.sort_values("confidence")[["name","confidence","operating_status"]].assign(confidence=lambda d:d.confidence.round(2)).to_csv(index=False,sep="|"))
for x in ("assisted_living_facility","senior_citizen_service","retirement_home"): q=p[c.eq(x)]; print(x,len(q),"status",q.operating_status.value_counts(dropna=False).to_dict(),"| "+"; ".join(f"{n} {z:.2f}" for n,z in zip(q.name.astype(str),q.confidence.fillna(0))))
J=json.load(open(B/"gkg/public/2026-11-20/sf_analysis_neighborhoods.geojson"))["features"]; key=next(k for k in J[0]["properties"] if "hood" in k.lower()); N={}
for f in J: N.setdefault(f["properties"][key],[]).append(shapely.transform(shapely.geometry.shape(f["geometry"]),tf))
N={k:shapely.union_all(v) for k,v in N.items()}
r=A("road_segment"); CL=["trunk","primary","secondary","tertiary","residential","unclassified","living_street"]; r=r[r.in_core&r.road_classification.isin(CL)&~r.subclass.eq("link")]; r["g"]=g(r); tree=shapely.STRtree(r.g.to_numpy()); mid=shapely.centroid(r.g.to_numpy())
hood=np.array(["?"]*len(r),object)
for k,z in N.items(): hood[shapely.within(mid,z)]=k
STAGE="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
BARS="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
def marks(v,n,s=2,R=200,D=50):
    q=np.c_[shapely.get_x(v.g.to_numpy()),shapely.get_y(v.g.to_numpy())]; st=v.taxonomy_primary.isin(STAGE).to_numpy(); b=cKDTree(q).query_ball_point(q,R)
    k=np.array([len(x)>=n and st[x].sum()>=s for x in b]); m=np.zeros(len(r),bool); m[tree.query(v.g.to_numpy()[k],predicate="dwithin",distance=D)[1]]=True; return m
v=p[c.isin(STAGE+BARS)]; tot=pd.Series(hood).value_counts(); out={}
for lab,a in {"10 now":(v,10),"12":(v,12),"15":(v,15),"20":(v,20),"open only, 10":(v[v.operating_status.eq("open")],10),"confidence 0.5+, 10":(v[v.confidence.ge(.5)],10),"confidence 0.77+, 10":(v[v.confidence.ge(.77)],10),"5 stages":(v,10,5)}.items(): m=marks(*a); out[lab]=pd.Series(hood[m]).value_counts(); print("total",lab,int(m.sum()))
print(pd.DataFrame(out).fillna(0).astype(int).sort_values("10 now",ascending=False).assign(streets=tot).to_string())
t=v[shapely.within(v.g.to_numpy(),N["Tenderloin"])]; print("Tenderloin venues",len(t),t.taxonomy_primary.value_counts().to_dict(),"status",t.operating_status.value_counts(dropna=False).to_dict()); print("; ".join(f"{n} [{k}] {z:.2f}" for n,k,z in zip(t.name.astype(str),t.taxonomy_primary,t.confidence.fillna(0))))
P
