#!/bin/bash
# 707 (independent checker): read-only check of the graphs of Sacramento, Fresno and Riverside. Reads no trip table; prints aggregates only.
set -u
export PGOPTIONS="-c default_transaction_read_only=on"
T=$(mktemp -d /tmp/r707.XXXXXX) || exit 1
cat > $T/c.py <<'PY'
import glob, io, json, os, sys, time, traceback, zipfile, subprocess, warnings, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, shapely, psycopg
from pyproj import Transformer
warnings.filterwarnings("ignore"); pd.set_option("display.width",220); pd.set_option("display.max_columns",40)
TMP=sys.argv[1]; H=Path.home(); DATA=H/"geometis-data/gkg"; OS=H/"geometis-data/osrm"
#         db, place, county dir, utm, county fips, pbf
CIT={"sacramento":("geometis_sacramento","0664000","Sacramento",26910,"067",OS/"norcal.osm.pbf"),
     "fresno":("geometis_fresno","0627000","Fresno",26911,"019",OS/"norcal.osm.pbf"),
     "riverside":("geometis_riverside","0662000","Riverside",26911,"065",OS/"socal-261101.osm.pbf"),
     "oakland":("geometis_oakland","0653000","Alameda",26910,"001",None),
     "san-francisco":("geometis_common","0667000","San Francisco",26910,"075",None)}
NEW=["sacramento","fresno","riverside"]; ALL=list(CIT)
DB={c:psycopg.connect("dbname="+v[0]) for c,v in CIT.items()}; LAB=dict(DB); LAB["san-francisco"]=psycopg.connect("dbname=geometis")
for k in list(DB.values())+list(LAB.values()): k.autocommit=True
TR={c:Transformer.from_crs(4326,v[3],always_xy=True) for c,v in CIT.items()}
gf=lambda c:"us-ca-"+c
def q(c,s,a=None,L=False): return (LAB if L else DB)[c].execute(s,a).fetchall()
def df(c,s,a=None,L=False):
    u=(LAB if L else DB)[c].execute(s,a); return pd.DataFrame(u.fetchall(),columns=[d.name for d in u.description])
def m(c,g): return shapely.transform(np.asarray(g,dtype=object),lambda xy:np.column_stack(TR[c].transform(xy[:,0],xy[:,1])))
def wkb(s): return shapely.from_wkb([bytes(x) for x in s])
def P(*a): print(*a,flush=True)
SEC=[]
def sec(f): SEC.append(f); return f
S={c:{} for c in CIT}
DRIVE=["motorway","trunk","primary","secondary","tertiary","unclassified","residential","living_street"]; STREET=DRIVE[1:]
pc=lambda x:np.percentile(x,[10,25,50,75,90]).round(1).tolist() if len(x) else []

@sec
def boundary():
    pl=gpd.read_file(f"zip://{DATA}/tiger/2024/tl_2024_06_place.zip")
    for c,v in CIT.items():
        r=pl[pl.GEOID==v[1]].iloc[0]; core=shapely.from_wkb(bytes(q(c,"select ST_AsBinary(core) from gkg.geofence where geofence_id=%s",(gf(c),))[0][0]))
        a,b=m(c,[r.geometry,core]); S[c].update(core=core,corem=b,land=r.ALAND/1e6); shapely.prepare(core); shapely.prepare(b)
        P(c,r.NAME,"TIGER km2",round(a.area/1e6,3),"core",round(b.area/1e6,3),"sym diff m2",round(shapely.symmetric_difference(shapely.make_valid(a),b).area,2),"land km2",round(r.ALAND/1e6,1),q(c,"show default_transaction_read_only")[0][0],q(c,"select geofence_id,buffer_m,counties from gkg.geofence"))

@sec
def load():
    for c in ALL:
        s=df(c,"select urn,from_node,to_node,coalesce(road_classification,'') cls,coalesce(subclass,'') sub,name,length_m::float8 length_m,in_core,coalesce(is_bridge,false) br,coalesce(is_tunnel,false) tu,grade::float8 grade,ST_AsBinary(geom) w from gkg.road_segment where geofence_id=%s",(gf(c),))
        s["gm"]=m(c,wkb(s.pop("w"))); s["inm"]=shapely.intersects(S[c]["corem"],s.gm.values); s["ckm"]=0.0
        i=np.where(s.inm)[0]; s.loc[s.index[i],"ckm"]=shapely.length(shapely.intersection(s.gm.values[i],S[c]["corem"]))/1e3
        n=df(c,"select urn,degree,node_kind,in_core,elevation_m::float8 el,ST_AsBinary(geom) w from gkg.intersection_node where geofence_id=%s",(gf(c),)); n["gm"]=m(c,wkb(n.pop("w"))); n["inm"]=shapely.intersects(S[c]["corem"],n.gm.values)
        road=~s.cls.isin(["service","track","unknown",""]); strt=s.cls.isin(STREET)&(s["sub"]!="link")
        dg=pd.concat([s.from_node[road],s.to_node[road]]).value_counts(); ds=pd.concat([s.from_node[strt],s.to_node[strt]]).value_counts()
        n["rdeg"]=n.urn.map(dg).fillna(0); n["sdeg"]=n.urn.map(ds).fillna(0)
        n["kept"]=(n.node_kind=="intersection")&n.in_core&(n.rdeg>=3)&(n.sdeg>=1); s["ks"]=strt&s.in_core
        S[c]["seg"],S[c]["node"]=s,n

@sec
def A_riverside():
    R=[]
    for c in ALL:
        f=sorted(glob.glob(str(H/f"Geometis-mini/tims-incoming/{CIT[c][2]}/Crashes*.csv"))); r=pd.concat([pd.read_csv(x,dtype=str,encoding_errors="replace") for x in f]).drop_duplicates("CASE_ID"); S[c]["raw"]=r
        a=df(c,"select a.case_id,a.segment_urn,a.node_urn,a.node_snap_m::float8 nd,a.segment_snap_m::float8 sd,t.collision_date from gkg.crash_attachment a join gkg.tims_crash t using (case_id) where a.geofence_id=%s and t.collision_date between '2024-01-01' and '2025-12-31'",(gf(c),),L=True)
        z=a.merge(r,left_on="case_id",right_on="CASE_ID",how="left"); s,n=S[c]["seg"],S[c]["node"]; kept=set(n.urn[n.kept]); ks=set(s.urn[s.ks])
        z["u"]=np.where(z.node_urn.isin(kept),"intersection",np.where(z.segment_urn.isin(ks),"street","none"))
        P("==",c,"crashes 2024-2025 with attachment",len(z),"no raw row",int(z.CASE_ID.isna().sum()),"counted",z.u.value_counts().to_dict())
        x=z[(z.u!="none")&z.CASE_ID.notna()].copy(); x["F"]=x.INTERSECTION.fillna("blank").str.strip().replace("","blank"); x["ft"]=pd.to_numeric(x.DISTANCE,errors="coerce")
        pt=m(c,shapely.points(pd.to_numeric(x.POINT_X),pd.to_numeric(x.POINT_Y))); k=n[n.kept|(~n.in_core&(n.rdeg>=3)&(n.sdeg>=1))]; x["dk"]=shapely.STRtree(k.gm.values).query_nearest(pt,return_distance=True,all_matches=False)[1]
        nn=n[n.degree>=3]; ix=shapely.STRtree(nn.gm.values).query_nearest(pt,return_distance=True,all_matches=False); x["dn"]=ix[1]
        P(" flag x counted\n",pd.crosstab(x.F,x.u).to_string()); P(" INTERSECTION=Y share",round((x.F=="Y").mean(),3),"by year",x.assign(y=x.ACCIDENT_YEAR).groupby("y").F.apply(lambda v:round((v=="Y").mean(),3)).to_dict())
        P(" distance to nearest street junction, p10 p25 p50 p75 p90: all",pc(x.dk),"| Y",pc(x.dk[x.F=="Y"]),"| not Y",pc(x.dk[x.F!="Y"]),"| counted on street",pc(x.dk[x.u=="street"]))
        st=x[x.u=="street"]; y=st[st.F=="Y"]
        P(" counted on a street:",len(st),"| junction within 10 m",int((st.dk<=10).sum()),"20 m",int((st.dk<=20).sum()),"30 m",int((st.dk<=30).sum()),"| shares",round((st.dk<=10).mean(),3),round((st.dk<=20).mean(),3),"| of those within 20 m flagged Y",int(((st.dk<=20)&(st.F=="Y")).sum()))
        P(" flagged Y but counted on a street:",len(y),"no node",int(y.node_urn.isna().sum()),"junction within 10/20/50 m",int((y.dk<=10).sum()),int((y.dk<=20).sum()),int((y.dk<=50).sum()),"nearest degree>=3 node is closer than junction by >1 m",int((y.dk-y.dn>1).sum()))
        N=x[x.F!="Y"]; P(" not Y: officer's DISTANCE feet: 0",int((N.ft.fillna(0)==0).sum()),"1-20",int(N.ft.between(.01,20).sum()),"21-50",int(N.ft.between(20.01,50).sum()),"51-100",int(N.ft.between(50.01,100).sum()),"over 100",int((N.ft>100).sum()),"| Y with DISTANCE>0",int((x[x.F=='Y'].ft>0).sum()),"| share of not-Y at most 50 ft",round((N.ft.fillna(0)<=50).mean(),3))
        d=abs(N.dk-N.ft.fillna(0)*.3048); P("  not Y: |map distance to junction - officer's distance| p50 p90",d.quantile([.5,.9]).round(1).tolist(),"| map distance for not-Y with DISTANCE 0",pc(N.dk[N.ft.fillna(0)==0]))
        P(" by police agency (JURIS): n, Y share",{j:(len(g),round((g.F=='Y').mean(),3)) for j,g in sorted(x.groupby("JURIS"),key=lambda t:-len(t[1]))[:4]})
        P(" map point moved? intersections if the rule were 'junction within 10/15/20 m':",int((x.dk<=10).sum()),int((x.dk<=15).sum()),int((x.dk<=20).sum()),"of",len(x),"shares",[round((x.dk<=t).mean(),3) for t in (10,15,20)])
        R.append((c,len(x),round((x.F=="Y").mean(),3),round((x.u=="intersection").mean(),3),*[round((x.dk<=t).mean(),3) for t in (10,20)]))
        r["nh"]=~r.STATE_HWY_IND.eq("Y"); P(" whole county file, not state highway, Y share by CITY (top 6)",{k:(len(g),round(g.INTERSECTION.eq("Y").mean(),3)) for k,g in sorted(r[r.nh].groupby("CITY"),key=lambda t:-len(t[1]))[:6]})
        k=r[r.nh&r.CITY.str.strip().str.upper().eq(CIT[c][2].upper() if c!="oakland" else "OAKLAND")]; P(" city's own, by year Y share",k.groupby("ACCIDENT_YEAR").INTERSECTION.apply(lambda v:(len(v),round(v.eq("Y").mean(),3))).to_dict())
    P(pd.DataFrame(R,columns=["city","crashes","Y share","counted at intersections","junction within 10 m","within 20 m"]).to_string())

def gz(feed,ds): return zipfile.ZipFile(DATA/"gtfs/mobilitydatabase"/feed/f"{ds}.zip")
def rd(z,n):
    k=[x for x in z.namelist() if x.split("/")[-1]==n]
    if not k: return None
    d=pd.read_csv(z.open(k[0]),dtype=str,keep_default_na=False,encoding="utf-8-sig"); d.columns=d.columns.str.strip(); return d
def feeds(c): return [f for f in q(c,"select source_versions from gkg.build where stage='stage3-transit' order by build_id desc limit 1")[0][0]["feeds"] if f.get("status")=="loaded"]
def services(z,day):
    o=set(); ca=rd(z,"calendar.txt"); wd=dt.datetime.strptime(day,"%Y%m%d").strftime("%A").lower()
    if ca is not None and len(ca): o|=set(ca.service_id[(ca.start_date<=day)&(ca.end_date>=day)&(ca[wd]=="1")])
    cd=rd(z,"calendar_dates.txt")
    if cd is not None and len(cd): x=cd[cd.date==day]; o|=set(x.service_id[x.exception_type=="1"]); o-=set(x.service_id[x.exception_type=="2"])
    return o

@sec
def gtfs_raw():
    for c in ALL:
        try: F=feeds(c)
        except Exception as e: P(c,"no feed list",str(e)[:80]); continue
        tot=0; P("==",c)
        for f in F:
            z=gz(f["feed"],f["dataset"]); s=rd(z,"stops.txt"); x=pd.to_numeric(s.stop_lon,errors="coerce").fillna(0); y=pd.to_numeric(s.stop_lat,errors="coerce").fillna(0); k=shapely.contains_xy(S[c]["core"],x,y); tot+=int(k.sum())
            g=q(c,"select count(*) filter (where in_core), count(*) filter (where in_core and departures_on_service_day=0) from gkg.transit_stop where feed_id=%s",(f["feed"],))[0]
            lt=s.location_type.replace("","0") if "location_type" in s else pd.Series("0",index=s.index)
            rt=rd(z,"routes.txt").route_type.value_counts().to_dict(); fr=rd(z,"frequencies.txt")
            P("  ",f["feed"],f["provider"][:34],"raw stops in city",int(k.sum()),"graph",g[0],"no service",g[1],"| location_type in feed",lt.value_counts().to_dict(),"in city",lt[k].value_counts().to_dict(),"| parent_station used",int((s.get("parent_station",pd.Series("",index=s.index))!="").sum()),"| route types",rt,"| frequencies rows",0 if fr is None else len(fr))
        P("  total raw in city",tot,"graph",q(c,"select count(*) from gkg.transit_stop where in_core")[0][0])

@sec
def C_stations():
    for c in ALL:
        P("==",c,"class counts in extent",q(c,"select uko_class,count(*),count(*) filter (where in_core) from gkg.transit_stop where geofence_id=%s group by 1 order by 2 desc",(gf(c),)))
        d=df(c,"select distinct s.urn,s.name,s.feed_id,s.in_core,s.location_type,s.uko_class,r.route_type from gkg.transit_stop s join gkg.transit_route r on r.geofence_id=s.geofence_id and r.urn=any(s.route_urns) where s.geofence_id=%s",(gf(c),))
        d["mode"]=np.where(d.route_type.isin([0,5,900]),"light rail/tram",np.where(d.route_type.isin([1]),"subway",np.where(d.route_type.isin([2,12])|d.route_type.between(100,199),"rail",np.where(d.route_type.eq(4),"ferry","bus/other"))))
        t=d[d["mode"]!="bus/other"]; P("  stops served, by mode: extent / city",t.groupby("mode").urn.nunique().to_dict(),t[t.in_core].groupby("mode").urn.nunique().to_dict(),"distinct names in city",t[t.in_core].groupby("mode").name.nunique().to_dict())
        P("   classes of those",t.groupby(["mode","uko_class"]).urn.nunique().to_dict())
        if c in NEW: P("   names (rail; light rail first 6)",t[(t["mode"]=="rail")][["feed_id","name","in_core"]].drop_duplicates().values.tolist(),t[t["mode"]=="light rail/tram"].name.drop_duplicates().head(6).tolist())
        P("  relation edges that need a station class",q(c,"select t.curie,count(*) from gkg.edge e join gkg.relation_type t using (rid) where t.curie in ('uko:parentStation','uko:anchorStation') group by 1"))

@sec
def B_fresno():
    z=gz("mdb-2174",[f for f in feeds("fresno") if f["feed"]=="mdb-2174"][0]["dataset"]); P("mdb-2174 agency",rd(z,"agency.txt")[["agency_name"]].values.tolist(),"files",[n for n in z.namelist()])
    s=rd(z,"stops.txt"); tr=rd(z,"trips.txt"); so=rd(z,"stop_times.txt"); ro=rd(z,"routes.txt"); ext=shapely.from_wkb(bytes(q("fresno","select ST_AsBinary(extent) from gkg.geofence")[0][0]))
    k=shapely.contains_xy(ext,pd.to_numeric(s.stop_lon,errors="coerce").fillna(0),pd.to_numeric(s.stop_lat,errors="coerce").fillna(0)); on=services(z,"20261209"); t=tr[tr.service_id.isin(on)]; w=so[so.trip_id.isin(t.trip_id)]
    P(" stops",len(s),"in extent",int(k.sum()),"trips",len(tr),"on 2026-12-09",len(t),"| departures at the stop in the extent that day",int(w.stop_id.isin(s.stop_id[k]).sum()),"routes",ro[[x for x in ("route_short_name","route_long_name") if x in ro]].values.tolist()[:8])
    P(" blanks: stop lat",int((s.stop_lat=="").sum()),"stop_times with unknown stop",int((~so.stop_id.isin(s.stop_id)).sum()),"blank stop_id",int((so.stop_id=="").sum()),"blank departure",round((so.departure_time=="").mean(),3),"first/last stop without time",int((so.assign(q=pd.to_numeric(so.stop_sequence)).sort_values("q").groupby("trip_id").departure_time.agg(["first","last"])=="").sum().sum()),"trips with unknown route/service",int((~tr.route_id.isin(ro.route_id)).sum()),"location_groups/flex columns",[x for x in so if "location" in x or "window" in x], "trips with shape_id",int((tr.get("shape_id",pd.Series("",index=tr.index))!="").sum()))
    for c,fe in (("fresno","mdb-90"),("fresno","mdb-2894"),("sacramento","mdb-3621"),("riverside","mdb-98"),("oakland","mdb-2455")):
        f=[x for x in feeds(c) if x["feed"]==fe][0]; z=gz(fe,f["dataset"]); tr=rd(z,"trips.txt"); tr=tr[tr.service_id.isin(services(z,"20261209"))]; so=rd(z,"stop_times.txt"); so=so[so.trip_id.isin(tr.trip_id)].merge(tr[["trip_id","route_id"]+(["direction_id"] if "direction_id" in tr else [])],on="trip_id"); ro=rd(z,"routes.txt").set_index("route_id"); s=rd(z,"stops.txt")
        inn=set(s.stop_id[shapely.contains_xy(S[c]["core"],pd.to_numeric(s.stop_lon,errors="coerce").fillna(0),pd.to_numeric(s.stop_lat,errors="coerce").fillna(0))]); P("==",c,fe,f["provider"],f["dataset"],"span",f["service_span"],"trips on the day",len(tr),"stop times",len(so),"blank departure share",round((so.departure_time=="").mean(),3),"leading space",int(so.departure_time.str.startswith(" ").sum()),"stored in graph",q(c,"select count(*), count(*) filter (where departure_time='') from gkg.transit_stop_time where feed_id=%s",(fe,)))
        h=so.departure_time.str.strip().str.split(":",expand=True); so["t"]=pd.to_numeric(h[0],errors="coerce")*60+pd.to_numeric(h[1],errors="coerce") if 1 in h else np.nan; so["sq"]=pd.to_numeric(so.stop_sequence); so=so.sort_values(["trip_id","sq"]); so["ti"]=so.groupby("trip_id").t.transform(lambda v:v.interpolate())
        def stat(col):
            x=so[so.stop_id.isin(inn)&so[col].between(420,1139.999)]; n=x.groupby(["stop_id",(x[col]//60)]).size().unstack(fill_value=0).reindex(columns=range(7,19),fill_value=0); mn=n.min(axis=1); g=x.sort_values(col).groupby("stop_id")[col].agg(lambda v:np.diff(v.values).max() if len(v)>1 else 999)
            P("  ",col,"stops in city with departures",len(n),"| every hour 7-18 at least 4:",int((mn>=4).sum()),"3:",int((mn>=3).sum()),"2:",int((mn>=2).sum()),"| 4+ in at least 11 hours",int(((n>=4).sum(1)>=11).sum()),"10",int(((n>=4).sum(1)>=10).sum()),"| 48+ departures in 12 h",int((n.sum(1)>=48).sum()),"| largest gap <=15 min",int((g<=15).sum()),"<=16",int((g<=16).sum()),"<=20",int((g<=20).sum()),"| highest hourly minimum",int(mn.max()),"| busiest stop departures",int(n.sum(1).max())); return n
        n=stat("t")
        if (so.departure_time=="").any(): n=stat("ti")
        S[c].setdefault("freq",{})[fe]=(n,s)
        if c=="fresno" and fe=="mdb-90":
            x=so[so.ti.between(420,1139.999)]; L=[]
            for (r,d),g in x.groupby(["route_id","direction_id"] if "direction_id" in x else ["route_id","route_id"]):
                v=g.stop_id.value_counts(); tt=np.sort(g.ti[g.stop_id==v.index[0]].values); gp=np.diff(tt); L.append((ro.route_short_name.get(r),ro.route_long_name.get(r,"")[:30],d,len(tt),round(float(np.median(gp)),1) if len(gp) else None,round(float(gp.max()),1) if len(gp) else None))
            P(pd.DataFrame(L,columns=["route","name","dir","departures 7-19 at its busiest stop","median headway min","largest gap"]).sort_values("median headway min").head(16).to_string())
            b=n.loc[n.sum(1).sort_values(ascending=False).index[:6]]; P("  hourly departures at the six busiest stops (hours 7..18)",b.values.tolist())
    bl=gpd.read_file(f"zip://{DATA}/public/2026-11-22b/tl_2020_06_tabblock20.zip",ignore_geometry=True,where="COUNTYFP20 in ('067','019','065','001','075')"); S["blk"]=bl
    for c in ALL:
        x=bl[bl.COUNTYFP20==CIT[c][4]]; lo,la=x.INTPTLON20.astype(float).values,x.INTPTLAT20.astype(float).values; k=shapely.contains_xy(S[c]["core"],lo,la); p=x.POP20.astype(float).values[k]; xy=m(c,shapely.points(lo[k],la[k]))
        d=df(c,"select s.stop_urn u, split_part(ltrim(s.departure_time),':',1)::int h, count(*) n from gkg.transit_stop_time s where geofence_id=%s and s.departure_time<>'' and split_part(ltrim(s.departure_time),':',1)::int between 7 and 18 group by 1,2",(gf(c),)); n=d.pivot_table(index="u",columns="h",values="n",fill_value=0).reindex(columns=range(7,19),fill_value=0)
        st=df(c,"select urn,ST_AsBinary(geom) w from gkg.transit_stop where geofence_id=%s",(gf(c),)); st["gm"]=m(c,wkb(st.pop("w"))); o=[]
        for nm,z in (("builder: 4+ in each of 12 h",n.index[(n>=4).all(axis=1)]),("3+ in each",n.index[(n>=3).all(axis=1)]),("48+ in 12 h",n.index[n.sum(axis=1)>=48]),("2+ in each",n.index[(n>=2).all(axis=1)])):
            G=st.gm[st.urn.isin(z)].values; o.append((nm,len(z),round(p[shapely.STRtree(G).query_nearest(xy,return_distance=True,all_matches=False)[1]<=400].sum()/p.sum(),3) if len(G) else 0.0))
        P(c,"blocks' 2020 population",int(p.sum()),"| definition, stops, share of residents within 400 m straight line",o)

@sec
def streets():
    for c in NEW:
        s,n=S[c]["seg"],S[c]["node"]; P("==",c,"segments",len(s),"in_core stored/own",int(s.in_core.sum()),int(s.inm.sum()),"differ",int((s.in_core!=s.inm).sum()),"nodes in_core differ",int((n.in_core!=n.inm).sum()))
        d=s[s.cls.isin(DRIVE)]; P(" km motorway..living_street clipped: with ramps",round(d.ckm.sum(),1),"without ramps",round(d.ckm[d["sub"]!="link"].sum(),1),"| all classes clipped",round(s.ckm.sum(),1),"|",s.groupby("cls").ckm.sum().round(0).to_dict())
        e=pd.concat([s.from_node,s.to_node]).value_counts(); P(" wrong degree",int((n.urn.map(e).fillna(0)!=n.degree).sum()),"segment ends without node",int((~e.index.isin(n.urn)).sum()),"length vs geometry max rel diff",round(float((abs(shapely.length(s.gm.values)-s.length_m)/s.length_m.clip(lower=1)).max()),4))
        out=f"{TMP}/{c}.gpkg"; r=subprocess.run(["/opt/homebrew/bin/ogr2ogr","-f","GPKG",out,str(CIT[c][5]),"lines","-where","highway IS NOT NULL","-spat",*map(str,S[c]["core"].bounds),"--config","OSM_USE_CUSTOM_INDEXING","NO","--config","OGR_INTERLEAVED_READING","YES"],capture_output=True,text=True)
        if r.returncode: P("ogr2ogr",r.stderr[-300:])
        o=gpd.read_file(out); o["km"]=shapely.length(shapely.intersection(m(c,o.geometry.values),S[c]["corem"]))/1e3; b=o.highway.str.replace("_link","",regex=False)
        P(" OpenStreetMap km in the city: with ramps",round(o.km[b.isin(DRIVE)].sum(),1),"without",round(o.km[o.highway.isin(DRIVE)].sum(),1),"| by class",o.km.groupby(b).sum()[lambda x:x>20].round(0).to_dict()); os.remove(out)

@sec
def overture():
    import duckdb
    con=duckdb.connect()
    for c in NEW:
        for f in sorted((DATA/"overture/2026-12-16.0"/gf(c)).glob("*.parquet")):
            if f.stem not in ("place","places","building","buildings"): continue
            x=con.execute(f"select id,wkb from read_parquet('{f}')").df(); ge=wkb(x.wkb); t="building" if f.stem.startswith("b") else "place"; k=shapely.intersects(S[c]["core"],shapely.make_valid(ge) if t=="building" else ge)
            db=set(r[0] for r in q(c,f"select gers_id from gkg.{t} where geofence_id=%s and in_core",(gf(c),))); raw=set(x.id[k]); P(c,t,"raw rows",len(x),"in city",len(raw),"graph",len(db),"raw not in graph",len(raw-db),"graph not in raw",len(db-raw))

@sec
def tracts():
    t=gpd.read_file(f"zip://{DATA}/tiger/2024/tl_2024_06_tract.zip")
    for c in NEW:
        k=t[t.to_crs(4326).intersects(S[c]["core"])]; d=df(c,"select geoid,share_in_core::float8 sh,population::float8 p from gkg.census_tract where geofence_id=%s",(gf(c),)); P(c,"TIGER tracts touching",len(k),"graph",len(d),"same",set(d.geoid)==set(k.GEOID),"weighted population",round((d.p*d.sh).sum()),"population of tracts with half inside",round(d.p[d.sh>=.5].sum()))

@sec
def crashes():
    for c in NEW:
        r=S[c]["raw"].copy(); X=pd.to_numeric(r.POINT_X,errors="coerce").fillna(0); Y=pd.to_numeric(r.POINT_Y,errors="coerce").fillna(0); r["pt"]=(X!=0)&(Y!=0); r["inb"]=shapely.contains_xy(S[c]["core"],X,Y); r["own"]=r.CITY.str.strip().str.upper().eq(c.upper()); r["yr"]=r.ACCIDENT_YEAR
        a=df(c,"select a.case_id,a.segment_urn,a.node_urn,a.segment_snap_m::float8 sd,a.node_snap_m::float8 nd,c.in_core incity from gkg.crash_attachment a join (select case_id, ST_Intersects(t.geom,g.core) in_core from gkg.tims_crash t, gkg.geofence g where t.geom is not null) c using (case_id)")
        i=r[r.inb].merge(a,left_on="CASE_ID",right_on="case_id",how="left"); att=i.segment_urn.notna()|i.node_urn.notna()
        P("==",c,"rows",len(r),"in city by year raw",r[r.inb].yr.value_counts().sort_index().to_dict(),"graph in city",int(a.incity.sum()),"attached by year",i[att].yr.value_counts().sort_index().to_dict(),"share attached",round(att.mean(),5))
        P("  CITY field = city",int(r.own.sum()),"without point",int((r.own&~r.pt).sum()),round(float((~r.pt)[r.own].mean()),4),"with point outside boundary",int((r.own&r.pt&~r.inb).sum()),"other CITY inside",int((r.inb&~r.own).sum()))
        s,n=S[c]["seg"].set_index("urn"),S[c]["node"].set_index("urn"); ok=i.segment_urn.notna(); pt=m(c,shapely.points(pd.to_numeric(i.POINT_X),pd.to_numeric(i.POINT_Y))); d=shapely.distance(pt[ok.values],s.gm.reindex(i.segment_urn[ok]).values); on=i.node_urn.notna(); dn=shapely.distance(pt[on.values],n.gm.reindex(i.node_urn[on]).values)
        P("  own distance to attached street p50 p90 p99 max",np.percentile(d,[50,90,99,100]).round(1).tolist(),"max gap to stored",round(float(abs(d-i.sd[ok]).max()),2),"| to node p50 p90 max",np.percentile(dn,[50,90,100]).round(1).tolist(),"max gap",round(float(abs(dn-i.nd[on]).max()),2))
        N=S[c]["node"]; N=N[N.degree>=3]; w=shapely.STRtree(N.gm.values).query_nearest(pt[on.values],all_matches=False); P("  nearest degree>=3 node agrees",round((N.urn.values[w[1]]==i.node_urn[on].values).mean(),4))
        cl=i.segment_urn.map(s.cls); fw=i.STATE_HWY_IND.eq("Y")&i.LOCATION_TYPE.eq("H"); P("  mainline state-highway crashes",int(fw.sum()),"attached class",cl[fw].value_counts().to_dict(),"| other crashes on motorway class",int((cl[i.STATE_HWY_IND.ne('Y')]=="motorway").sum()),"of",int(i.STATE_HWY_IND.ne("Y").sum()))

@sec
def weather():
    st={"sacramento":"USW00023232","fresno":"USW00093193","riverside":"USW00003171"}
    for c in NEW:
        v=q(c,"""select round(avg(value) filter (where variable='uko:VAR_AIR_TEMPERATURE_C' and (observed_at at time zone 'America/Los_Angeles') >= '2024-06-01' and (observed_at at time zone 'America/Los_Angeles')<'2024-07-01')::numeric,2),
           round(sum(value) filter (where variable='uko:VAR_PRECIPITATION_MM' and extract(year from observed_at at time zone 'America/Los_Angeles')=2024)::numeric,1), count(*) from gkg.measured_value where kind='weather'""")[0]
        f=DATA/"public/2026-12-31-cityfp"/c/f"ghcnd_{st[c]}.csv"; d=pd.read_csv(f,low_memory=False); d["D"]=pd.to_datetime(d.DATE); j=d[(d.D>="2024-06-01")&(d.D<"2024-07-01")]; y=d[d.D.dt.year==2024]
        P(c,"graph June 2024 mean C, 2024 mm, values",v,"| daily file: June mean of (max+min)/2",round(float((j.TMAX+j.TMIN).mean()/20),2),"days",len(j),"2024 mm",round(float(y.PRCP.sum()/10),1),"days",int(y.PRCP.notna().sum()))
        z=d[d.D.dt.year.between(2015,2024)]; P("   days/yr rain>=10 mm",(z.PRCP>=100).sum()/10,"max>=35 C",(z.TMAX>=350).sum()/10)

@sec
def fingerprint():
    import h3; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    L=DATA/"public/2026-11-22b"; xw=pd.read_csv(L/"ca_xwalk.csv.gz",dtype=str,usecols=["tabblk2020","blklatdd","blklondd"]); wa=pd.read_csv(glob.glob(str(L/"ca_wac_S000_JT00_*.csv.gz"))[0],dtype={"w_geocode":str},usecols=["w_geocode","C000"]); b=wa.merge(xw,left_on="w_geocode",right_on="tabblk2020"); b["lat"]=b.blklatdd.astype(float); b["lon"]=b.blklondd.astype(float)
    for c in NEW:
        s,n=S[c]["seg"],S[c]["node"]; r=s[~s.cls.isin(["service","track","unknown"])]; k=pd.concat([r.from_node,r.to_node]).value_counts(); k=k[k.index.isin(n.urn[n.inm])]; t=(k!=2).sum()
        P("==",c,"four-way share",round((k>=4).sum()/t,5),"dead-end share",round((k==1).sum()/t,5),"junctions+ends",int(t))
        v=s[s.inm&~s.cls.isin(["track","unknown"])&~s["sub"].isin(["parking_aisle","driveway"])]; g=v[~v.br&~v.tu&v.grade.notna()]; el=dict(zip(n.urn,n.el)); own=abs(g.to_node.map(el)-g.from_node.map(el))/g.length_m.clip(lower=1)
        P("  grade shares >5% >8%: stored grade",[round(g.length_m[g.grade.abs()>x].sum()/g.length_m.sum(),5) for x in (.05,.08)],"from node elevations",[round(g.length_m[own>x].sum()/g.length_m.sum(),5) for x in (.05,.08)],"km",round(v.length_m.sum()/1e3,1))
        w=gpd.read_file(f"zip://{DATA}/public/2026-12-31-cityfp/{c}/tl_2024_06{CIT[c][4]}_areawater.zip").to_crs(4326); land=S[c]["core"].difference(w.union_all()); j=b[shapely.contains_xy(land,b.lon,b.lat)]; J=j.groupby([h3.latlng_to_cell(a,o,8) for a,o in zip(j.lat,j.lon)]).C000.sum()
        cells=sorted(set(h3.geo_to_cells(land.__geo_interface__,8))|set(J.index)); jb=np.array([J.get(x,0) for x in cells],float); de=jb/np.array([h3.cell_area(x,unit="km^2") for x in cells]); hi=[x for x,y in zip(cells,de) if y>de.mean()+de.std()]; seen=set(); C=[]
        for x in hi:
            if x in seen: continue
            stack,grp=[x],set()
            while stack:
                y=stack.pop()
                if y in grp: continue
                grp.add(y); stack+=[u for u in h3.grid_disk(y,1) if u in hi and u not in grp]
            seen|=grp; C.append(sum(J.get(u,0) for u in grp))
        C=sorted([x for x in C if x>=.01*jb.sum()],reverse=True); P("  employment centers",len(C),"largest share",round(C[0]/jb.sum(),5),"jobs",int(jb.sum()),"land km2",round(m(c,[land])[0].area/1e6,2))
        A=json.loads((DATA/"public/2026-12-31-cityfp"/c/"acs_place_cbsa.json").read_text())["1600000US"+CIT[c][1]]; f=lambda z:float(A[z]); P("  ACS file: income",f("B19013_E001"),"population",f("B01003_E001"),"no vehicle",round((f("B25044_E003")+f("B25044_E010"))/f("B25044_E001"),5))
        try:
            import urllib.request; u=urllib.request.urlopen(f"https://api.census.gov/data/2024/acs/acs5?get=NAME,B19013_001E,B01003_001E,B25044_001E,B25044_003E,B25044_010E&for=place:{CIT[c][1][2:]}&in=state:06",timeout=60).read(); P("  Census API",json.loads(u)[1])
        except Exception as e: P("  Census API not available",type(e).__name__)

@sec
def integrity():
    for c in NEW:
        P(c,"edges, missing subject, object, relation, provenance",q(c,"select count(*), count(*) filter (where s.eid is null), count(*) filter (where o.eid is null), count(*) filter (where r.rid is null), count(*) filter (where p.pid is null) from gkg.edge x left join gkg.entity s on s.eid=x.subj left join gkg.entity o on o.eid=x.obj left join gkg.relation_type r on r.rid=x.rid left join gkg.provenance p on p.pid=x.pid")[0],"| repeated edges",q(c,"select coalesce(sum(n-1),0) from (select count(*) n from gkg.edge group by rid,subj,obj having count(*)>1) z")[0][0])

bad=0
for f in SEC:
    t=time.time(); P("\n#####",f.__name__)
    try: f()
    except Exception: bad+=1; P("SECTION FAILED"); P(traceback.format_exc()[-1500:])
    P(f"[{time.time()-t:.0f} s]")
sys.exit(1 if bad else 0)
PY
~/geometis-venv/bin/python -I $T/c.py $T; R=$?
rm -rf $T
exit $R
