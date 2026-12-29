#!/bin/bash
# s742 (build chat): format of the route list at a stop, and transfer links between stops that share no route. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,re,numpy as np,pandas as pd,shapely
from pathlib import Path
from pyproj import Transformer
from shapely import STRtree
T=Transformer.from_crs(4326,3310,always_xy=True)
G=lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)),lambda a:np.c_[T.transform(a[:,0],a[:,1])])
for k in (1,2):
    low=Path(os.path.expanduser(f"~/geometis-data/low/low-draw{k}-2026-12-27-r4")); A=lambda t:pd.read_parquet(low/"attributes"/f"{t}.parquet")
    stop,road=A("transit_stop"),A("road_segment"); v=stop.route_urns
    print("draw",k,"type",v.map(lambda x:type(x).__name__).value_counts().to_dict(),"sample",[str(x)[:120] for x in v.head(2)])
    r=dict(zip(stop.eid,[set(re.findall(r"urn:[^\s\"',\]\[{}|;]+",str(list(x) if isinstance(x,(list,np.ndarray)) else x))) for x in v]))
    g=dict(zip(stop.eid,G(stop))); tx=pd.read_parquet(next((low/"edges").glob("*uko_hasTransferTo.parquet"))); print("  columns",list(tx.columns)[:12],"routes per stop",pd.Series([len(x) for x in r.values()]).describe().round(1).to_dict())
    S=road[road.in_core&road.road_classification.isin(["trunk","primary","secondary","tertiary","residential","unclassified","living_street"])].reset_index(drop=True); tr=STRtree(G(S)); art=S.road_classification.isin(["primary","secondary","tertiary","trunk"]).to_numpy()
    p=[(a,b) for a,b in zip(tx.subj,tx.obj) if a!=b and a in g and b in g]; share=np.array([bool(r[a]&r[b]) for a,b in p]); has=np.array([bool(r[a]) and bool(r[b]) for a,b in p]); ds=np.array([g[a].distance(g[b]) for a,b in p])
    print("  links",len(p),"share a route",int(share.sum()),"both list routes",int(has.sum()))
    for D in (50,100,150):
        ok=has&~share&(ds>0)&(ds<=D); ln=shapely.linestrings([[(g[a].x,g[a].y),(g[b].x,g[b].y)] for (a,b),o in zip(p,ok) if o]); m=np.zeros(len(S),bool); m[tr.query(ln,predicate="intersects")[1]]=True
        print("  within",D,"m, no shared route:",int(ok.sum()),"links;",int(m.sum()),"streets,",int((m&art).sum()),"on arterials,",round(S.length_m[m].sum()/1000,1),"km")
P
