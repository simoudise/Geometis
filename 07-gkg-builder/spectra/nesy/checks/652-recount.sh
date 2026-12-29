#!/bin/bash
# Job 652 (checker): independent recount of jobs 650 and 651. Public map data, draw 1, counts only; no outcome; trains nothing.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import json,os,numpy as np,pandas as pd,geopandas as gpd
from shapely import from_wkb
B=os.path.expanduser("~/geometis-data/"); L=B+"low/low-draw1-2026-12-27-r4/attributes/"
def load(t):
    d=pd.read_parquet(L+t+".parquet"); return gpd.GeoDataFrame(d,geometry=from_wkb(d.geom_wkb_hex.to_numpy(object)),crs=4326).to_crs(3310).reset_index(drop=True)
r=load("road_segment"); main=["trunk","primary","secondary","tertiary"]
print("subclass",r.subclass.value_counts(dropna=False).to_dict())
r=r[r.in_core.astype(bool)&r.road_classification.isin(main+["residential","unclassified","living_street"])&(r.subclass.fillna("")!="link")].reset_index(drop=True)
p=load("place"); print("closed places",int((p.operating_status=="permanently_closed").sum())); p=p[p.operating_status.fillna("")!="permanently_closed"].reset_index(drop=True)
n=gpd.read_file(B+"gkg/public/2026-11-20/sf_analysis_neighborhoods.geojson").to_crs(3310); key=[c for c in n if "hood" in c.lower()][0]; n=n.dissolve(key)
S="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
R="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
v=p[p.taxonomy_primary.isin(S+R)].reset_index(drop=True); st=v.taxonomy_primary.isin(S).to_numpy(); X=np.c_[v.geometry.x,v.geometry.y]
D=np.hypot(X[:,None,0]-X[None,:,0],X[:,None,1]-X[None,:,1])<=200; cnt=D.sum(1); sc=(D&st[None,:]).sum(1)
def near(g,d,sub=None):
    m=np.zeros(len(r),bool)
    for q in g: m|=r.geometry.distance(q).to_numpy()<=d
    return m
cen=r.geometry.centroid; mid=r.geometry.interpolate(.5,normalized=True); T=n.geometry["Tenderloin"]
hood=np.full(len(r),"?",object)
for k,z in n.geometry.items(): hood[cen.within(z).to_numpy()]=k
tot=pd.Series(hood).value_counts(); print("streets",len(r),"venues",len(v),"in Tenderloin",int(v.within(T).sum()),"streets in Tenderloin centroid/halfway",int(cen.within(T).sum()),int(mid.within(T).sum()))
for k in (10,15,20):
    m=near(v.geometry[(cnt>=k)&(sc>=2)],50); c=pd.Series(hood[m]).value_counts(); s=(c/tot).dropna().sort_values(ascending=False).head(5).round(3)
    print("RE-01 min",k,"total",int(m.sum()),"Tenderloin",int((m&(hood=="Tenderloin")).sum()),"halfway",int((m&mid.within(T).to_numpy()).sum()),"shares",{a:(b,int(c[a]),int(tot[a])) for a,b in s.items()})
for w in ("Geary","Curran","Golden Gate Th","Orpheum","Warfield","Great American","American Music Hall"):
    q=p[p.name.astype(str).str.contains(w,case=False,regex=False)]; q=q[q.taxonomy_primary.isin(S+R)|q.name.str.contains("theat|music hall",case=False)]
    print(w,[(a,t,"Tenderloin" if T.covers(g) else next((k for k,z in n.geometry.items() if z.covers(g)),"none")) for a,t,g in zip(q.name,q.taxonomy_primary,q.geometry)])
art=r.road_classification.isin(main).to_numpy(); b=load("building"); b=b[b["class"]=="hospital"].reset_index(drop=True)
H=p[p.uko_class=="Hospital"]; SE=p[p.taxonomy_primary=="senior_citizen_service"]; AL=p[p.uko_class=="AssistedLivingFacility"]; RH=p[p.taxonomy_primary=="retirement_home"]
h,s,a,t,u=[near(z.geometry,150)&art for z in (H,SE,AL,RH,b)]
print("RE-05 accepted",int((h|s|a).sum()),"with retirement",int((h|s|a|t).sum()),"buildings+senior+assisted+retirement",int((u|s|a|t).sum()),"hospital buildings",len(b),"senior/assisted/retirement places",len(SE),len(AL),len(RH))
d=np.array([b.distance(g).min() for g in H.geometry]); print("listings",len(H),"over 100 m",int((d>100).sum()),"over 500 m",int((d>500).sum()))
print("over 500 m:","; ".join(f"{x} {y:.0f}" for y,x in sorted(zip(d,H.name.astype(str)),reverse=True) if y>500))
print("100-500 m:","; ".join(f"{x} {y:.0f}" for y,x in sorted(zip(d,H.name.astype(str)),reverse=True) if 100<y<=500))
c0=gpd.GeoSeries.from_xy([-122.3965],[37.794],crs=4326).to_crs(3310)[0]
from shapely.geometry import box
fr={"circle 500 m":c0.buffer(500),"map frame":box(c0.x-720,c0.y-500,c0.x+280,c0.y+500)}
for l,z in fr.items():
    i=r.intersects(z).to_numpy(); print(l,"accepted",int(((h|s|a)&i).sum()),"proposed",int(((u|s|a|t)&i).sum()))
    for nm,G in (("hospital building",b),("senior",SE),("assisted",AL),("retirement",RH)):
        for g,x in zip(G.geometry,(G["name"] if "name" in G else ["?"]*len(G))):
            if g.distance(z)<=150:
                k=int(((r.geometry.distance(g)<=150).to_numpy()&art&i).sum())
                if k: print("   ",nm,x,"marks",k,"inside",bool(g.intersects(z)))
P
