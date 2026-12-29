#!/bin/bash
# Job 651 (build chat): RE-05 with buildings mapped as hospitals instead of business listings tagged "hospital", and with retirement homes (decision R); two maps of the place that Evangelos called wrong. Public map data; no outcome; trains nothing.
mkdir -p ~/Geometis-mini/work/spectra/r651
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd,shapely,matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt; from matplotlib.collections import LineCollection
from pathlib import Path
from pyproj import Transformer
T=Transformer.from_crs(4326,3310,always_xy=True); tf=lambda a:np.c_[T.transform(a[:,0],a[:,1])]
g=lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),tf); CL=["trunk","primary","secondary","tertiary"]; O=Path(os.path.expanduser("~/Geometis-mini/work/spectra/r651"))
for k in (1,2):
    L=Path(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4/attributes")); A=lambda t:pd.read_parquet(L/f"{t}.parquet")
    r=A("road_segment"); r=r[r.in_core&r.road_classification.isin(CL+["residential","unclassified","living_street"])&~r.subclass.eq("link")].reset_index(drop=True); r["g"]=g(r); art=r.road_classification.isin(CL).to_numpy(); tree=shapely.STRtree(r.g.to_numpy())
    b=A("building"); b=b[b["class"].eq("hospital")]; b["g"]=g(b); p=A("place"); p["g"]=g(p); p=p[p.operating_status.ne("permanently_closed")]; c=p.taxonomy_primary
    def near(x,d=150): m=np.zeros(len(r),bool); m[tree.query(x,predicate="dwithin",distance=d)[1]]=True; return m&art
    H,S,A2,R=p[p.uko_class.eq("Hospital")],p[c.eq("senior_citizen_service")],p[p.uko_class.eq("AssistedLivingFacility")],p[c.eq("retirement_home")]; f=lambda d:d.g.to_numpy()
    print("draw",k,"hospital buildings",len(b),"geometry",pd.Series(shapely.get_type_id(f(b))).value_counts().to_dict(),"columns",[x for x in b.columns if x not in("urn","geom_wkb_hex")][:14])
    old,sen=near(f(H))|near(f(S))|near(f(A2)),near(f(S))|near(f(A2)); new=near(f(b))|sen
    for n,m in (("as accepted",old),("as accepted + retirement homes",old|near(f(R))),("hospital listings only",near(f(H))),("hospital buildings only",near(f(b))),("hospital buildings + the rest",new),("hospital buildings + the rest + retirement homes",new|near(f(R))),("senior + assisted + retirement only",sen|near(f(R)))): print("  ",n,int(m.sum()))
    d=np.array([shapely.distance(x,f(b)).min() for x in f(H)]); print("   hospital listings within 25 m of a hospital building",int((d<=25).sum()),"within 100 m",int((d<=100).sum()),"of",len(H))
    if k==1:
        q=b.assign(x=shapely.get_x(shapely.centroid(f(b))),y=shapely.get_y(shapely.centroid(f(b)))); 
        if "name" in b: print("   building names",sorted(set(b.name.dropna().astype(str))))
        big=["Laguna Honda Hospital & Rehabilitation Center","Zuckerberg San Francisco General","California Pacific Medical Center Van Ness Campus","Chinese Hospital","Saint Francis Memorial Hospital","San Francisco Va Medical Center","Kaiser Foundation Hospital San Francisco","Ucsf Mission Bay","UCSF Medical Center","St Marys Medical Center South Wing","CPMC Mission Bernal Campus & Orthopedic Institute","California Pacific Medical Ctr Davies Campus Hosp","Kentfield Hospital San Francisco","UCSF Mt Zion","Kaiser Permanente French Campus"]
        for n in big: z=H[H.name.eq(n)]; print("   ",n,"nearest hospital building, m",[round(float(shapely.distance(x,f(b)).min())) for x in f(z)])
        x,y=T.transform(-122.3965,37.7940); ref=shapely.points(x-120,y); al=[np.asarray(z.coords) for z in r.g]; fig,ax=plt.subplots(1,2,figsize=(16,8.6)); fig2=None
        for a,m,t in ((ax[0],old,"Rule as you accepted it: business listings tagged as hospitals"),(ax[1],new|near(f(R)),"Proposed: buildings mapped as hospitals, plus retirement homes")):
            a.add_collection(LineCollection(al,colors="#c9ced3",linewidths=1.6)); a.add_collection(LineCollection([al[i] for i in np.flatnonzero(m)],colors="#c8102e",linewidths=4)); a.set_xlim(x-720,x+280); a.set_ylim(y-500,y+500); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([]); a.set_title(t,fontsize=14)
            for d2,col in ((H if a is ax[0] else H.iloc[:0],"#7a3b9a"),(pd.concat([S,A2]+([R] if a is ax[1] else [])),"#1b7f4d")):
                for w in d2.itertuples():
                    if abs(w.g.x-x+220)<490 and abs(w.g.y-y)<490: a.scatter(w.g.x,w.g.y,s=50,color=col,zorder=5); a.text(w.g.x+10,w.g.y+8,str(w.name)[:38],fontsize=9.5,zorder=6,bbox=dict(fc="white",ec="none",alpha=.8,pad=.5))
        fig.suptitle("RE-05 near the Embarcadero. Purple: listing tagged hospital. Green: senior, assisted living or retirement place. No crash is shown.",fontsize=14,x=.01,ha="left"); fig.tight_layout(rect=(0,0,1,.95)); fig.savefig(O/"RE-05-embarcadero.png",dpi=90)
        fig,a=plt.subplots(figsize=(11,11)); m=new|near(f(R)); a.add_collection(LineCollection(al,colors="#c9ced3",linewidths=.4)); a.add_collection(LineCollection([al[i] for i in np.flatnonzero(m)],colors="#c8102e",linewidths=1.3))
        for d2,col,l in ((b,"#7a3b9a","building mapped as a hospital"),(pd.concat([S,A2,R]),"#1b7f4d","senior, assisted living or retirement place")): z=shapely.centroid(d2.g.to_numpy()); a.scatter(shapely.get_x(z),shapely.get_y(z),s=22,color=col,zorder=5,label=l)
        cx=shapely.centroid(r.g.to_numpy()); a.set_xlim(shapely.get_x(cx).min(),shapely.get_x(cx).max()); a.set_ylim(shapely.get_y(cx).min(),shapely.get_y(cx).max()); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([]); a.legend(loc="lower left",fontsize=12); a.set_title("RE-05 as proposed: main streets within 150 m (red). No crash is shown.",fontsize=14,loc="left"); fig.tight_layout(); fig.savefig(O/"RE-05-proposed.png",dpi=90)
P
