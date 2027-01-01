#!/bin/bash
# 707b (independent checker): read-only check of the graphs of Sacramento, Fresno and Riverside. Reads no trip table; prints aggregates only.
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
def times_census():
    for c in ALL: P(c,"stored departure times by feed: rows, leading space, blank, leading space at 7-18 h",q(c,"select feed_id,count(*),count(*) filter (where departure_time ~ '^ '),count(*) filter (where departure_time='' or departure_time is null),count(*) filter (where departure_time ~ '^ ' and split_part(ltrim(departure_time),':',1)::int between 7 and 18) from gkg.transit_stop_time where geofence_id=%s group by 1 having count(*) filter (where departure_time ~ '^ ' or departure_time='')>0",(gf(c),)))
    z=gz("mdb-90",[f for f in feeds("fresno") if f["feed"]=="mdb-90"][0]["dataset"]); raw=z.open([n for n in z.namelist() if n.endswith("stop_times.txt")][0]).read().decode("utf-8-sig").splitlines()
    k=raw[0].split(","); i=k.index("departure_time"); h=[l.split(",")[i] for l in raw[1:]]; P("FAX raw file: header",k,"times with leading space",sum(x.startswith(" ") for x in h),"quoted",sum(x.startswith('"') for x in h),"hours among those",sorted({x.split(":")[0] for x in h if x.startswith(" ")}))

@sec
def frequent():
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra; from scipy.spatial import cKDTree
    bl=gpd.read_file(f"zip://{DATA}/public/2026-11-22b/tl_2020_06_tabblock20.zip",ignore_geometry=True,where="COUNTYFP20 in ('067','019','065','001','075')")
    for c in ALL:
        x=bl[bl.COUNTYFP20==CIT[c][4]].copy(); x["lo"]=x.INTPTLON20.astype(float); x["la"]=x.INTPTLAT20.astype(float); x=x[shapely.contains_xy(S[c]["core"],x.lo,x.la)]; x["t"]=x.GEOID20.str[:11]
        tp=dict(q(c,"select geoid,population::float8 from gkg.census_tract where geofence_id=%s and share_in_core>=0.5",(gf(c),))); tot=x.groupby("t").POP20.transform("sum"); pop=np.where(tot>0,x.POP20*x.t.map(tp).fillna(0)/tot.replace(0,1),0)
        nd=df(c,"select urn,ST_AsBinary(geom) w from gkg.intersection_node where geofence_id=%(g)s union all select urn,ST_AsBinary(geom) from gkg.pedestrian_node where geofence_id=%(g)s",{"g":gf(c)}); xy=shapely.get_coordinates(m(c,wkb(nd.w))); ix={u:i for i,u in enumerate(nd.urn)}
        e=df(c,"select from_node a,to_node b,length_m::float8 w from gkg.road_segment where geofence_id=%(g)s and coalesce(road_classification,'')<>'motorway' union all select from_node,to_node,length_m::float8 from gkg.pedestrian_edge where geofence_id=%(g)s union all select intersection_node,pedestrian_node,0 from gkg.access_point where geofence_id=%(g)s",{"g":gf(c)})
        e["a"]=e.a.map(ix); e["b"]=e.b.map(ix); e=e.dropna(); e["w"]=e.w.clip(lower=.01); e["lo"]=e[["a","b"]].min(axis=1).astype(int); e["hi"]=e[["a","b"]].max(axis=1).astype(int); e=e[e.lo!=e.hi].groupby(["lo","hi"]).w.min().reset_index(); M=coo_matrix((e.w,(e.lo,e.hi)),shape=(len(nd),)*2).tocsr()
        T=cKDTree(xy); off,bn=T.query(shapely.get_coordinates(m(c,shapely.points(x.lo.values,x.la.values))))
        d=df(c,"select stop_urn u,departure_time ~ '^ ' sp,split_part(ltrim(departure_time),':',1)::int h,count(*) n from gkg.transit_stop_time where geofence_id=%s and departure_time<>'' and split_part(ltrim(departure_time),':',1)::int between 7 and 18 group by 1,2,3",(gf(c),))
        st=df(c,"select urn,in_core,ST_AsBinary(geom) w from gkg.transit_stop where geofence_id=%s",(gf(c),)); sxy=shapely.get_coordinates(m(c,wkb(st.w)))
        for nm,dd in (("builder's text filter (no leading space)",d[~d.sp]),("all times",d)):
            n=dd.pivot_table(index="u",columns="h",values="n",aggfunc="sum",fill_value=0).reindex(columns=range(7,19),fill_value=0); z=n.index[(n>=4).all(axis=1)]; k=st.urn.isin(z).values
            if k.any():
                D=dijkstra(M,directed=False,indices=np.unique(T.query(sxy[k])[1]),limit=400,min_only=True); sh=pop[(D[bn]+off)<=400].sum()/pop.sum()
            else: sh=0
            P(c,nm,"| frequent stops",int(k.sum()),"in city",int((k&st.in_core.values).sum()),"| share of residents within 400 m walk",round(float(sh),4))

@sec
def riverside_flags():
    for c in ALL:
        f=sorted(glob.glob(str(H/f"Geometis-mini/tims-incoming/{CIT[c][2]}/Crashes*.csv"))); r=pd.concat([pd.read_csv(x,dtype=str,encoding_errors="replace") for x in f]).drop_duplicates("CASE_ID"); S[c]["raw"]=r; r["F"]=r.INTERSECTION.fillna("blank").str.strip()
        nm={"oakland":"OAKLAND","san-francisco":"SAN FRANCISCO"}.get(c,c.upper()); o=r[r.CITY.str.strip().str.upper().eq(nm)&r.ACCIDENT_YEAR.ge("2022")&r.ACCIDENT_YEAR.le("2025")&~r.STATE_HWY_IND.eq("Y")]
        P("==",c,"flag by year, share, not state highway\n",pd.crosstab(o.ACCIDENT_YEAR,o.F,normalize="index").round(3).to_string()); P("  without map point by year, share",o.assign(x=pd.to_numeric(o.POINT_X,errors="coerce").fillna(0)==0).groupby("ACCIDENT_YEAR").x.mean().round(3).to_dict())
    r=S["riverside"]["raw"]; o=r[r.CITY.str.strip().str.upper().eq("RIVERSIDE")&~r.STATE_HWY_IND.eq("Y")&r.ACCIDENT_YEAR.ge("2024")].copy(); o["mo"]=o.COLLISION_DATE.str[:7]
    P("Riverside by month\n",pd.crosstab(o.mo,o.F).to_string()); b=r[r.F.eq("-")]; P("county: '-' by city and year",b.groupby(["CITY","ACCIDENT_YEAR"]).size().sort_values(ascending=False).head(10).to_dict())
    P("DISTANCE field for '-' (2025) and for Y, N (2024): blank, zero, positive",{k:(int(g.DISTANCE.isna().sum()),int((pd.to_numeric(g.DISTANCE,errors="coerce")==0).sum()),int((pd.to_numeric(g.DISTANCE,errors="coerce")>0).sum())) for k,g in o.groupby("F")})

@sec
def units_alternatives():
    for c in ALL:
        a=df(c,"select a.case_id,a.segment_urn,a.node_urn from gkg.crash_attachment a join gkg.tims_crash t using (case_id) where a.geofence_id=%s and t.collision_date between '2022-01-01' and '2025-12-31'",(gf(c),),L=True); z=a.merge(S[c]["raw"],left_on="case_id",right_on="CASE_ID"); s,n=S[c]["seg"],S[c]["node"]
        kept=set(n.urn[n.kept]); ks=set(s.urn[s.ks]); z["u"]=np.where(z.node_urn.isin(kept),"I",np.where(z.segment_urn.isin(ks),"S","none")); z=z[z.u!="none"].copy(); z["ft"]=pd.to_numeric(z.DISTANCE,errors="coerce"); z["yr"]=z.ACCIDENT_YEAR
        k=n[(n.node_kind=="intersection")&(n.rdeg>=3)&(n.sdeg>=1)]; pt=m(c,shapely.points(pd.to_numeric(z.POINT_X),pd.to_numeric(z.POINT_Y))); w=shapely.STRtree(k.gm.values).query_nearest(pt,return_distance=True,all_matches=False); z["dk"]=w[1]; z["kcore"]=k.in_core.values[w[0][1]]
        z["fix1"]=z.u.eq("I")|((z.F=="-")&z.ft.fillna(0).eq(0)&(z.dk<=50))
        P("==",c,"share at intersections by year: as built / '-' with distance 0 counted as intersection / junction within 10 m / 20 m"); P(z.groupby("yr").apply(lambda g:pd.Series({"n":len(g),"built":(g.u=="I").mean(),"blank0":g.fix1.mean(),"m10":(g.dk<=10).mean(),"m20":(g.dk<=20).mean()})).round(3).to_string())
        y=z[(z.F=="Y")&(z.u=="S")&z.yr.ge("2024")]; x=y.merge(n[["urn","in_core","rdeg","sdeg"]],left_on="node_urn",right_on="urn",how="left"); P("  flagged Y but on a street, 2024-25:",len(x),"attached node outside the city",int((x.in_core==False).sum()),"node in city with fewer than 3 road legs",int((x.in_core.eq(True)&(x.rdeg<3)).sum()),"of those a street junction within 20 m",int((x.in_core.eq(True)&(x.rdeg<3)&(x.dk<=20)).sum()),"no node",int(x.in_core.isna().sum()))

@sec
def stations():
    for c in ALL: P(c,"TransitStation rows by feed: extent, city",q(c,"select feed_id,count(*),count(*) filter (where in_core) from gkg.transit_stop where geofence_id=%s and uko_class like '%%TransitStation' group by 1",(gf(c),)),"StationEntrance",q(c,"select feed_id,count(*) from gkg.transit_stop where geofence_id=%s and uko_class like '%%StationEntrance' group by 1",(gf(c),)))
    f=[f for f in feeds("fresno") if f["feed"]=="mdb-2894"][0]; z=gz("mdb-2894",f["dataset"]); tr=rd(z,"trips.txt"); tr=tr[tr.service_id.isin(services(z,"20261209"))]; fr=rd(z,"frequencies.txt"); P("Clovis frequencies.txt, rows of trips on the day",fr[fr.trip_id.isin(tr.trip_id)][["start_time","end_time","headway_secs"]].values.tolist())

@sec
def whole_ways():
    for c in NEW:
        out=f"{TMP}/{c}.gpkg"; subprocess.run(["/opt/homebrew/bin/ogr2ogr","-f","GPKG",out,str(CIT[c][5]),"lines","-where","highway IS NOT NULL","-spat",*map(str,S[c]["core"].bounds),"--config","OSM_USE_CUSTOM_INDEXING","NO","--config","OGR_INTERLEAVED_READING","YES"],capture_output=True)
        o=gpd.read_file(out); g=m(c,o.geometry.values); b=o.highway.str.replace("_link","",regex=False).isin(DRIVE).values&shapely.intersects(g,S[c]["corem"]); P(c,"OpenStreetMap km, ways that touch the city kept whole",round(shapely.length(g[b]).sum()/1e3,1),"clipped",round(shapely.length(shapely.intersection(g[b],S[c]["corem"])).sum()/1e3,1)); os.remove(out)

@sec
def router():
    import h3, shutil
    from shapely.geometry import Point
    cd=Path(TMP)/"cache/r5py"; cd.mkdir(parents=True)
    for j in (H/".cache/r5py").glob("*.jar"): os.symlink(j,cd/j.name)
    os.environ["XDG_CACHE_HOME"]=TMP+"/cache"; sys.argv=[sys.argv[0]]
    import r5py
    osm=Path(TMP)/"fresno.osm.pbf"; shutil.copy(DATA/"r5/fresno-norcal-region3.osm.pbf",osm); L=DATA/"public/2026-11-22b"
    xw=pd.read_csv(L/"ca_xwalk.csv.gz",dtype=str,usecols=["tabblk2020","blklatdd","blklondd"]); wa=pd.read_csv(glob.glob(str(L/"ca_wac_S000_JT00_*.csv.gz"))[0],dtype={"w_geocode":str},usecols=["w_geocode","C000"]); b=wa.merge(xw,left_on="w_geocode",right_on="tabblk2020"); b["lat"]=b.blklatdd.astype(float); b["lon"]=b.blklondd.astype(float); x0,y0,x1,y1=S["fresno"]["core"].bounds; b=b[b.lon.between(x0-.1,x1+.1)&b.lat.between(y0-.1,y1+.1)&(b.C000>0)]
    b["cell"]=[h3.latlng_to_cell(a,o,10) for a,o in zip(b.lat,b.lon)]; D=b.groupby("cell").apply(lambda v:pd.Series({"jobs":v.C000.sum(),"lat":np.average(v.lat,weights=v.C000),"lon":np.average(v.lon,weights=v.C000)})).reset_index()
    bl=gpd.read_file(f"zip://{L}/tl_2020_06_tabblock20.zip",ignore_geometry=True,where="COUNTYFP20='019'"); bl["lo"]=bl.INTPTLON20.astype(float); bl["la"]=bl.INTPTLAT20.astype(float); bl=bl[shapely.contains_xy(S["fresno"]["core"],bl.lo,bl.la)&(bl.POP20>0)]; bl["t"]=bl.GEOID20.str[:11]; O=bl.groupby("t").apply(lambda v:pd.Series({"lon":np.average(v.lo,weights=v.POP20),"lat":np.average(v.la,weights=v.POP20)})).reset_index()
    tp=dict(q("fresno","select geoid,population::float8 from gkg.census_tract where share_in_core>=0.5")); O["p"]=O.t.map(tp).fillna(0)
    o=gpd.GeoDataFrame({"id":O.t},geometry=[Point(a) for a in zip(O.lon,O.lat)],crs=4326); d=gpd.GeoDataFrame({"id":D.cell},geometry=[Point(a) for a in zip(D.lon,D.lat)],crs=4326); jb=dict(zip(D.cell,D.jobs)); F={f["feed"]:DATA/"gtfs/mobilitydatabase"/f["feed"]/f"{f['dataset']}.zip" for f in feeds("fresno")}
    fx=Path(TMP)/"fax-stripped.zip"; fa=Path(TMP)/"fax-as-is.zip"; shutil.copy(F["mdb-90"],fa)
    with zipfile.ZipFile(F["mdb-90"]) as zi, zipfile.ZipFile(fx,"w",zipfile.ZIP_DEFLATED) as zo:
        for n in zi.namelist():
            y=zi.read(n)
            if n.endswith("stop_times.txt"):
                t=pd.read_csv(io.BytesIO(y),dtype=str,keep_default_na=False,encoding="utf-8-sig")
                for k in ("arrival_time","departure_time"): t[k]=t[k].str.strip()
                y=t.to_csv(index=False).encode()
            zo.writestr(n,y)
    for nm,fs in (("FAX as published",[fa]),("FAX with spaces removed",[fx]),("walking only",None)):
        net=r5py.TransportNetwork(str(osm),[str(z) for z in (fs or [fa])]); tt=r5py.TravelTimeMatrix(net,origins=o,destinations=d,departure=dt.datetime(2026,12,9,7,0),departure_time_window=dt.timedelta(hours=2),percentiles=[50],transport_modes=([r5py.TransportMode.TRANSIT] if fs else [])+[r5py.TransportMode.WALK],max_time=dt.timedelta(minutes=30),speed_walking=4.8)
        k=[x for x in tt.columns if x.startswith("travel_time")][0]; t=tt[tt[k].notna()&(tt[k]<=30)]; r=t.assign(j=t.to_id.map(jb)).groupby("from_id").j.sum(); v=O.t.map(r).fillna(0); P(nm,"jobs within 30 minutes, resident-weighted mean",round(float((v*O.p).sum()/O.p.sum())),"median tract",round(float(v.median())))

bad=0
for f in SEC:
    t=time.time(); P("\n#####",f.__name__)
    try: f()
    except Exception: bad+=1; P("SECTION FAILED"); P(traceback.format_exc()[-1500:])
    P(f"[{time.time()-t:.0f} s]")
sys.exit(1 if bad else 0)
PY
export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home
~/geometis-venv/bin/python -I $T/c.py $T; R=$?
rm -rf $T
exit $R
