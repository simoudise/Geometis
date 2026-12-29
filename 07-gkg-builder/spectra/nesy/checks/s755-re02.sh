#!/bin/bash
# s755 (s754 with a table name corrected) (build chat): cause of the differences between versions of RE-02, second step. Counts only; reads no outcome.
~/geometis-venv/bin/python -I - <<'P' || exit 1
# where do the SQL and the shapely version of RE-02 differ, and why does s746 give 316 streets?
import re,sys,pathlib
p=pathlib.Path("/Users/katevan/Geometis-mini/work/spectra/r643/run_expert_rules_on_low.py"); s=p.read_text().split("bad = 0\nfull =")[0].replace("Path(__file__)","Path('%s')"%p)
low=pathlib.Path.home()/"geometis-data/low/low-draw1-2026-12-27-r4"; sys.argv=["x",str(p.parent/"rules"),str(p.parents[1]/"r627/uko_ontology_v15_16_1.ttl"),str(low)]
exec(s)
hall="music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium".split()
v=thing[thing.category.isin(hall)&~(thing.status=="permanently_closed")]; t=thing[thing.uko_class.isin(SUB["TransitStop"]-SUB["StationEntrance"])]

from shapely import STRtree
tg,te=t.g.to_numpy(),t.eid.to_numpy(); L=[]
for g in v.g:
    d=shapely.distance(g,tg)
    if d.min()<=400: L+=[shapely.linestrings([g.coords[0],x.coords[0]]) for x in tg[d==d.min()]]
L=np.array(L,object); sg=street.g.to_numpy(); tree=STRtree(sg); j=tree.query(L,predicate="intersects"); A1={(int(a),int(b)) for a,b in j.T}
A2={(i,int(k)) for i,l in enumerate(L) for k in np.flatnonzero(shapely.intersects(l,sg))}
db=duckdb.connect(); db.execute("LOAD spatial")
for n,g in (("l",L),("s",sg)):
    d=pd.DataFrame({"i":range(len(g)),"g":shapely.to_wkb(g)}); db.register("in_"+n,d); db.execute(f"create table {n} as select i, ST_GeomFromWKB(g) g from in_{n}")
Q=lambda q:{(int(a),int(b)) for a,b in db.execute(q).fetchall()}
A3=Q("select l.i,s.i from s join l on ST_Intersects(s.g,l.g)"); A4=Q("select l.i,s.i from s join l on ST_Distance(s.g,l.g)=0"); A5=Q("select l.i,s.i from s join l on ST_Intersects(s.g,l.g) or l.i<0")
st=lambda a:len({y for _,y in a})
for n,a in (("tree",A1),("brute",A2),("sql join",A3),("sql distance 0",A4),("sql no spatial join",A5)): print(n,"pairs",len(a),"streets",st(a),"missing against brute",len(A2-a),"extra",len(a-A2))
for i,k in sorted(A2^A3)[:6]: print("line length",round(L[i].length,1),"street is within its ends", round(shapely.distance(shapely.points(L[i].coords[0]),sg[k]),4), round(shapely.distance(shapely.points(L[i].coords[1]),sg[k]),6), "length of street",round(sg[k].length,1))
s7=place[place.operating_status.ne("permanently_closed")&place.taxonomy_primary.isin(hall)]; print("venues",len(v),"by s746 filter",len(s7),"status values",place.operating_status.value_counts(dropna=False).to_dict())
print("lines",len(L),"stops",len(t),"streets marked by the module: sql",len(by_sql(*[street,end,thing,transfer,serves])["RE-02"]&set(street.eid)))

P
