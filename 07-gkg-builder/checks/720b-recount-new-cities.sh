#!/bin/bash
# 720b (independent recounter): recount of job 720a (five new cities predicted from five known ones) with separate code. Read-only; prints aggregates only; reads no trip table.
set -u
export PGOPTIONS="-c default_transaction_read_only=on" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
T=$(mktemp -d /tmp/r720b.XXXXXX) || exit 1
trap 'rm -rf "$T"' EXIT
cat > $T/recount720b.py <<'PY'
import os, sys, json, time, itertools, traceback, warnings, hashlib, pickle, re, datetime as dt
import numpy as np, pandas as pd
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore"); T0=time.time()
H=Path.home(); TR=H/"geometis-data/transfer"; OLD=TR/"r711"; NEW=TR/"r8"; FRZ=TR/"r8-frozen"; W=H/"Geometis-mini/work/cities"; LOGS=Path("/Volumes/Geometis-mini/jobs/logs")
if not LOGS.exists(): LOGS=H/"Geometis-mini/jobs/logs"
K=["san-francisco","oakland","sacramento","fresno","riverside"]; N=["san-jose","san-diego","long-beach","stockton","bakersfield"]; U=["segment","intersection"]
AB=dict(zip(K+N,["SF","OAK","SAC","FRE","RIV","SJ","SD","LB","STO","BAK"]))
POS=dict(zip(K+N,[(37.76,-122.44),(37.80,-122.22),(38.57,-121.47),(36.78,-119.79),(33.94,-117.39),(37.30,-121.87),(32.81,-117.13),(33.80,-118.17),(37.98,-121.30),(35.35,-119.04)]))
_g=np.random.default_rng(1); _sp=[("learning_rate",[.03,.05,.1]),("max_leaf_nodes",[15,31,63]),("min_samples_leaf",[20,50,100]),("l2_regularization",[0.,1.,10.]),("max_iter",[300,600])]
SET=[{k:v[int(_g.integers(len(v)))] for k,v in _sp} for _ in range(16)]
SET+=[dict(learning_rate=a,max_leaf_nodes=b,min_samples_leaf=c,l2_regularization=1.,max_iter=d) for a,b,c,d in [(.05,3,50,300),(.05,4,50,300),(.05,7,50,150),(.05,7,50,300),(.05,7,100,300),(.03,7,50,300),(.05,15,50,100),(.05,15,50,300)]]
NOTIN={"urn","unit","block","length_m"}; _D={}
def table(c):
    if c not in _D:
        p=OLD if c in K else NEW; x=pd.read_parquet(p/f"us-ca-{c}-x.parquet"); y=pd.read_parquet(p/f"us-ca-{c}-y.parquet"); assert x.urn.is_unique and y.urn.is_unique and set(x.urn)==set(y.urn)
        d=x.copy()
        for q in ("y","cell","cell_band"): d[q]=d.urn.map(y.set_index("urn")[q])
        d["w"]=np.where(d.unit=="segment",np.maximum(d.length_m.fillna(1),1)/1000,1.); _D[c]={u:d[d.unit==u].reset_index(drop=True) for u in U}; _D[c]["cols"]=[q for q in x.columns if q not in NOTIN]
    return _D[c]
def COLS(noplace=False):
    c=table(K[0])["cols"]; return [q for q in c if not q.startswith(("places","p50_"))] if noplace else c
def folds(b,seed):
    b=np.asarray(b,dtype=str); q=np.unique(b); return (np.random.default_rng(seed).permutation(len(q))%5)[np.searchsorted(q,b)]
def pdev(y,m):
    m=np.maximum(m,1e-9); return 2*(np.where(y>0,y*np.log(np.where(y>0,y,1)/m),0)-y+m)
def groups_of(ids):
    g={}
    for i in ids: g.setdefault(tuple((k,v) for k,v in SET[i].items() if k!="max_iter"),[]).append(i)
    return list(g.values())
def hgb(s,it=None):
    q=dict(SET[s]); q["max_iter"]=it or q["max_iter"]; return HGB(loss="poisson",early_stopping=False,random_state=0,**q)
def cv(a):
    """held-out deviance of several settings that differ only in the number of trees; outer fold left out first if given"""
    c,u,ids,outer,h=a; d=table(c)[u]; X=d[COLS()].to_numpy(float); y=d.y.to_numpy(float); w=d.w.to_numpy(); idx=np.arange(len(d))
    if outer is not None: idx=idx[folds(d.block,20261231)!=outer]
    ok=~np.isnan(X[idx]).all(0); f=folds(d.block.to_numpy()[idx],7); a_,b_=idx[f!=h],idx[f==h]; X=X[:,ok]
    want={SET[i]["max_iter"]:i for i in ids}; m=hgb(ids[0],max(want)).fit(X[a_],y[a_]/w[a_],sample_weight=w[a_]); o={}
    for n,p in enumerate(m.staged_predict(X[b_]),1):
        if n in want: o[want[n]]=float(pdev(y[b_],p*w[b_]).sum())
    return (c,u,outer),o
def own(a):
    c,u,s,h=a; d=table(c)[u]; X=d[COLS()].to_numpy(float); y=d.y.to_numpy(float); w=d.w.to_numpy(); tr=folds(d.block,20261231)!=h; ok=~np.isnan(X[tr]).all(0)
    return (c,u,h),hgb(s).fit(X[tr][:,ok],y[tr]/w[tr],sample_weight=w[tr]).predict(X[~tr][:,ok])*w[~tr]
def source(a):
    s,u,st,npl=a; d=table(s)[u]; co=COLS(npl); X=d[co].to_numpy(float); w=d.w.to_numpy(); ok=~np.isnan(X).all(0); m=hgb(st).fit(X[:,ok],d.y.to_numpy(float)/w,sample_weight=w)
    return (s,u,npl),{t:m.predict(table(t)[u][co].to_numpy(float)[:,ok])*table(t)[u].w.to_numpy() for t in K+N}
def simple(tr,te):
    base=tr.y.sum()/tr.w.sum(); kl=tr.cell_band.str.split("|").str[0]; cl={k:(g.y.sum()+.5)/(g.w.sum()+.5/base) for k,g in tr.groupby(kl)}
    ce={k:(g.y.sum()+.5)/(g.w.sum()+.5/cl[k.split("|")[0]]) for k,g in tr.groupby("cell_band")}
    return np.array([ce.get(k,cl.get(k.split("|")[0],base)) for k in te.cell_band])*te.w.to_numpy()
def km(a,b):
    (p,l),(q,m)=np.radians(POS[a]),np.radians(POS[b]); return 2*6371*np.arcsin(np.sqrt(np.sin((q-p)/2)**2+np.cos(p)*np.cos(q)*np.sin((m-l)/2)**2))
LG=("population","urbanized land","jobs reachable","median household income","annual airport enplanements","lodging","bridges")
def fps():
    V={}
    for c in K+N:
        for x in json.load(open((W/"fp709" if c in K else W)/f"cityfp-{c}.json"))["components"]:
            if not x["factor"].endswith("_OLD"): V.setdefault(c,{})[(x["factor"],x["component"])]=x["value"]
    return pd.DataFrame({c:pd.Series(V[c],dtype=float) for c in K+N})
def dist(F,skip=None):
    A=F[F.notna().all(axis=1)].copy()
    for i in A.index:
        if i[1].startswith(LG): assert (A.loc[i]>0).all(),i; A.loc[i]=np.log(A.loc[i])
    a=A.to_numpy(); k=a[:,:5]; sd=k.std(1); ok=sd>1e-12; z=(a[ok]-k[ok].mean(1,keepdims=True))/sd[ok][:,None]; f=np.array([i[0] for i in A.index])[ok]; fs=[q for q in sorted(set(f)) if q!=skip]
    return np.array([[np.mean([np.sqrt(np.mean((z[f==q,5+j]-z[f==q,i])**2)) for q in fs]) for j in range(5)] for i in range(5)]), fs, [i for i in F.index if i not in set(A.index[ok])]   # rows known, columns new
def rank(v): return pd.Series(v).rank().to_numpy()
def corr(a,b): return float(np.corrcoef(a,b)[0,1])
def sec(t): print(f"\n##### {t}  [{time.time()-T0:.0f} s]",flush=True)
def guard(f,*a):
    try: return f(*a)
    except Exception: print("SECTION FAILED"); traceback.print_exc(file=sys.stdout); return None
def stamp(p):
    s=os.stat(p); return dt.datetime.utcfromtimestamp(getattr(s,"st_birthtime",s.st_mtime)).strftime("%m-%d %H:%M:%S")+" / "+dt.datetime.utcfromtimestamp(s.st_mtime).strftime("%m-%d %H:%M:%S")

def provenance(J):
    print("created / modified, UTC")
    for p in [OLD/"five.json",FRZ/"frozen.pkl",FRZ/"frozen.json"]+[NEW/f"us-ca-{c}-{q}.parquet" for c in N for q in "xy"]+[W/f"cityfp-{c}.json" for c in N]+[W/f"fp709/cityfp-{c}.json" for c in K]: print("  ",p.name,stamp(p))
    print("other crash tables of new cities:",[str(p.relative_to(TR)) for c in N for p in TR.glob(f"**/us-ca-{c}-y*.parquet") if p.parent!=NEW] or "none")
    for n in ("712a-freeze","718-units-new","713-long-beach","714-stockton","715b-bakersfield","716-san-jose","717-san-diego"):
        t=(LOGS/f"{n}.log").read_text(errors="replace").splitlines(); print("  ",[l for l in t if l.startswith("===")]); cr=[l[:170] for l in t if re.search("crash|tims",l,re.I)][:3]; n!="718-units-new" and print("      crash lines:",cr)
    print("hash of frozen.pkl right:",hashlib.sha256((FRZ/"frozen.pkl").read_bytes()).hexdigest()==J["sha256"],"| code unchanged:",{f:hashlib.sha256((W/"transfer94"/f).read_bytes()).hexdigest()==h for f,h in J["code"].items()})

def checks():
    import psycopg
    ref=COLS(); print("inputs",len(ref),ref)
    for c in K+N:
        d=pd.concat([table(c)[u] for u in U]); a=np.where(d.pop_density.isna(),"unknown",np.where(d.pop_density<1000,"low",np.where(d.pop_density<5000,"mid","high")))
        cl="motorway trunk primary secondary tertiary unclassified residential living_street service track unknown".split(); r=d.rc.where(d.unit=="segment",d.top_class).fillna(10).astype(int); b=np.where(d.unit=="segment",np.digitize(d.length_m.fillna(0),[50,100,200]),np.clip(d.degree.fillna(0),2,4)).astype(int)
        mine=[f"{cl[i]}|{x}|{k}" for i,x,k in zip(r,a,b)]; db="geometis" if c=="san-francisco" else "geometis_"+c.replace("-","_")
        try:
            with psycopg.connect(f"dbname={db}") as q:
                v=q.execute("select count(*),count(distinct a.case_id),count(*) filter (where t.collision_date>='2024-01-01'),min(t.collision_date)::text,max(t.collision_date)::text from gkg.crash_attachment a join gkg.tims_crash t using (case_id) where a.geofence_id=%s and t.collision_date>='2023-01-01' and t.collision_date<'2025-01-01'",(f"us-ca-{c}",)).fetchone()
        except Exception as e: v=str(e)[:100]
        print(f"{AB[c]:4} same columns {table(c)['cols']==ref} | units {[len(table(c)[u]) for u in U]} crashes {[int(table(c)[u].y.sum()) for u in U]} | class cells differing from my own {int((np.array(mine)!=d.cell_band.to_numpy()).sum())} | records 2023-24 (rows, cases, of 2024, first, last) {v}")
    # an input that follows crashes would correlate far more in new cities than in known ones
    for u in U:
        q={c:table(c)[u][ref].corrwith(table(c)[u].y,method="spearman") for c in K+N}; q=pd.DataFrame(q); print(u,"largest rank correlation of an input with crashes: known",q[K].abs().mean(axis=1).nlargest(3).round(2).to_dict(),"new",q[N].abs().mean(axis=1).nlargest(3).round(2).to_dict())

def choice(Q,cities,ids,outers):
    S={}
    for k,o in Q.map(cv,[(c,u,g,o,h) for c in cities for u in U for o in outers for g in groups_of(ids) for h in range(5)],chunksize=1):
        for i,v in o.items(): S.setdefault(k,{}).setdefault(i,0); S[k][i]+=v
    return {k:min(sorted(v),key=lambda i:v[i]) for k,v in S.items()},S

def main():
    J=json.load(open(FRZ/"frozen.json")); R=json.load(open(NEW/"predict8.json")) if (NEW/"predict8.json").exists() else None; five=json.load(open(OLD/"five.json")); Z=pickle.load(open(FRZ/"frozen.pkl","rb")); print("result of 720a present:",R is not None,"| cores",os.cpu_count())
    sec("1 freeze and order of events"); guard(provenance,J)
    sec("2 inputs, units, labels"); guard(checks)
    sec("3 distances and weights"); F=fps(); D,fs,out=dist(F); G=np.array([[km(s,t) for t in N] for s in K]); nrm=lambda w:w/w.sum(0); print("left out",out,"factors",len(fs),"values",len(F)-len(out))
    fz=Z["fingerprints"]; print("frozen known fingerprints equal the files:",bool(np.allclose(fz[K].to_numpy(float),F.reindex(fz.index)[K].to_numpy(float),equal_nan=True)),"| values only in new cities",[i for i in F.index if i not in set(fz.index)])
    print("distance\n",pd.DataFrame(D,K,N).round(3).to_string(),"\nkm\n",pd.DataFrame(G,K,N).round(0).to_string(),"\nweights A\n",pd.DataFrame(nrm(D**-2),K,N).round(3).to_string(),"\nweights C\n",pd.DataFrame(nrm(G**-2),K,N).round(3).to_string())
    if R: print("largest difference from 720a: distance",max(abs(R["cities"][t]["distance"][s]-D[i,j]) for i,s in enumerate(K) for j,t in enumerate(N)),"km",max(abs(R["cities"][t]["km"][s]-G[i,j]) for i,s in enumerate(K) for j,t in enumerate(N)),"weights",{k:round(max(abs(R["cities"][t]["weights"][k][s]-w[i,j]) for i,s in enumerate(K) for j,t in enumerate(N)),5) for k,w in (("A",nrm(D**-2)),("B",np.full((5,5),.2)),("C",nrm(G**-2)))})
    with ProcessPoolExecutor(max(6,(os.cpu_count() or 8)-2)) as Q:
        sec("4 source models refitted with the frozen settings"); P={}
        for k,o in Q.map(source,[(s,u,J["settings"][f"{s} {u}"],q) for q in (False,True) for s in K for u in U]): P[k]=o
        for s in K:
            for u in U:
                m=Z["models"][(s,u)]; a=max(float(np.max(np.abs(m["model"].predict(table(t)[u][m["columns"]].to_numpy(float))*table(t)[u].w.to_numpy()/P[(s,u,False)][t]-1))) for t in K+N); print(f"{AB[s]} {u}: setting {m['setting']}, largest relative difference of a prediction {a:.1e}")
        dk={t:{s:sum(pdev(table(t)[u].y.to_numpy(float),P[(s,u,False)][t]*table(t)[u].y.sum()/P[(s,u,False)][t].sum()).sum() for u in U) for s in K if s!=t} for t in K}
        ml={s:np.mean([100*(dk[t][s]/five["deviance_scaled"][t]["model_own"]-1) for t in K if t!=s]) for s in K}; best=min(ml,key=ml.get); print("mean loss over the other four known cities",{k:round(v,2) for k,v in ml.items()},"-> F =",best,"| frozen",J["best general source"],J["mean loss over the other four known cities"])
        sec("5 own models of the new cities: choice among the 8 small settings"); ch,_=choice(Q,N,range(16,24),range(5)); OW={}
        for (c,u,h),p in Q.map(own,[(c,u,ch[(c,u,h)],h) for c in N for u in U for h in range(5)]):
            OW.setdefault((c,u),np.zeros(len(table(c)[u])))[folds(table(c)[u].block,20261231)==h]=p
        lg=[int(x) for x in re.findall(r"training units, \d+ attributes, setting (\d+)",(LOGS/"720a-predict-new-cities.log").read_text())]; my=[ch[(c,u,h)] for c in N for u in U for h in range(5)]; print("settings chosen equal to the log of 720a:",sum(a==b for a,b in zip(lg,my)),"of",len(lg),"| smallest setting number in their log",min(lg),"| mine",my)
        guard(scores,R,P,OW,D,G,F,fs,best)
        sec("9 full choice among 24 settings, two known cities"); cf,S=choice(Q,["oakland","sacramento"],range(24),[None]); print({f"{k[0]} {k[1]}":(v,"frozen",J["settings"][f"{k[0]} {k[1]}"]) for k,v in cf.items()})
        if time.time()-T0<22*60: sec("10 full choice among 24 settings, own model of Stockton"); cf,S=choice(Q,["stockton"],range(24),range(5)); print("same as among the small ones:",sum(cf[k]==ch[k] for k in cf),"of",len(cf))
        sec("done")

def scores(R,P,OW,D,G,F,fs,best):
    nrm=lambda w:w/w.sum(0); rng=np.random.default_rng(77); pool={u:pd.concat([table(s)[u] for s in K],ignore_index=True) for u in U}; Y={(t,u):table(t)[u].y.to_numpy(float) for t in N for u in U}
    Sh={(t,u,q):np.array([P[(s,u,q)][t]/P[(s,u,q)][t].sum() for s in K]) for t in N for u in U for q in (False,True)}
    def per(t,u,p): y=Y[(t,u)]; return pdev(y,p*y.sum()/p.sum())
    def mix(t,w,q=False): return [per(t,u,w@Sh[(t,u,q)]) for u in U]
    nearest=lambda M:(M==M.min(0)).astype(float); one=np.zeros((5,5)); one[K.index(best)]=1
    WT={"A":nrm(D**-2),"B":np.full((5,5),.2),"C":nrm(G**-2),"F":one,"1/d":nrm(1/D),"1/d4":nrm(D**-4),"near fp":nearest(D),"near km":nearest(G)}
    for i,s in enumerate(K): q=np.zeros((5,5)); q[i]=1; WT["only "+AB[s]]=q
    for f in fs: WT["A-"+f[-2:]]=nrm(dist(F,f)[0]**-2)
    V={}
    for j,t in enumerate(N):
        for k,w in WT.items(): V[(t,k)]=mix(t,w[:,j])
        for k in "ABCF": V[(t,k+" noplace")]=mix(t,WT[k][:,j],True)
        V[(t,"D")]=[per(t,u,simple(pool[u],table(t)[u])) for u in U]; E=[]
        for u in U:
            d=table(t)[u]; f=folds(d.block,20261231); o=np.empty(len(d))
            for h in range(5): o[f==h]=simple(d[f!=h],d[f==h])
            E.append(per(t,u,o))
        V[(t,"E")]=E; V[(t,"own")]=[per(t,u,OW[(t,u)]) for u in U]; V[(t,"mean")]=[per(t,u,table(t)[u].w.to_numpy()) for u in U]
    names=[k for t,k in V if t==N[0]]; dv=pd.DataFrame({t:{k:sum(x.sum() for x in V[(t,k)]) for k in names} for t in N}); ls=100*(dv/dv.loc["own"]-1)
    sec("6 deviance, losses, wins, verdict"); print(dv.loc[list("ABCDEF")+["own","mean"]].round(3).to_string()); print("loss, percent above the own model\n",ls.loc[list("ABCDEF")].round(2).assign(mean=ls.mean(axis=1).round(3)).to_string())
    def verdict(a="A",x=dv,l=ls):
        w={k:int((x.loc[a]<x.loc[k]).sum()) for k in "BCDEF"}; m=l.mean(axis=1)
        v="SUPPORTS"+("" if w["C"]==5 else ", not separable from closeness") if w["B"]==5 and w["F"]==5 and w["D"]>=4 else "AGAINST" if m[a]>=m["B"] or m[a]>=m["F"] else "UNDECIDED"; return w,round(m[a],2),v
    print("verdict by the design text:",verdict())
    if R: print("720a:",R["cities in which A beats"],R["mean loss percent"],R["verdict"]); mp=dict(zip(["own model","1/d","1/d4","near fp"],["own","A, 1/d"]));  print("largest relative difference of a deviance:",max(abs(R["cities"][t]["deviance"][b]/dv.loc[a,t]-1) for t in N for a,b in [(x,x) for x in "ABCDEF"]+[("own","own model"),("mean","mean"),("1/d","A, 1/d"),("1/d4","A, 1/d^4"),("near fp","nearest fingerprint")]))
    # block bootstrap: multinomial block weights, blocks shared by streets and intersections
    M={}
    for t in N:
        b=pd.concat([table(t)[u].block for u in U]).to_numpy(str); q,ix=np.unique(b,return_inverse=True); B={k:np.bincount(ix,weights=np.concatenate(V[(t,k)])) for k in names}
        uB={(k,u):np.bincount(ix,weights=np.concatenate([V[(t,k)][i]*(u==U[i]) for i in range(2)])) for k in "ABCDF" for u in U}; wt=rng.multinomial(len(q),np.full(len(q),1/len(q)),size=4000).astype(float)
        for k in names: M[(t,k)]=wt@B[k]
        for k in uB: M[(t,)+k]=wt@uB[k]
    def red(t,a,k,u=None):
        s=(u,) if u else (); x=100*(1-M[(t,a)+s]/M[(t,k)+s]); i=U.index(u) if u else None; f=lambda z:V[(t,z)][i].sum() if u else dv.loc[z,t]
        return f"{100*(1-f(a)/f(k)):6.2f} [{np.percentile(x,2.5):6.2f},{np.percentile(x,97.5):6.2f}]"
    sec("7 percent by which A's deviance lies below the rival's"); print(pd.DataFrame({AB[t]:{k:red(t,"A",k) for k in "BFCDE"}|{"F vs D":red(t,"F","D"),"own vs E":red(t,"own","E"),"F vs B":red(t,"F","B")} for t in N}).to_string())
    if R: print("720a's own:\n",pd.DataFrame({AB[t]:R["cities"][t]["A vs"] for t in N}).to_string()); print("largest difference of a point value",max(abs(R["cities"][t]["A vs"][k][0]-100*(1-dv.loc["A",t]/dv.loc[k,t])) for t in N for k in "BCDEF"))
    print("share of resamples in which A is not better:",{AB[t]:{k:round(float((M[(t,'A')]>=M[(t,k)]).mean()),3) for k in "BFCD"} for t in N})
    for k in "BFCD":
        x=np.mean([100*(M[(t,"A")]-M[(t,k)])/M[(t,"own")] for t in N],axis=0); print(f"mean loss of A minus {k}: {ls.loc['A'].mean()-ls.loc[k].mean():.2f} [{np.percentile(x,2.5):.2f},{np.percentile(x,97.5):.2f}] (blocks resampled, cities fixed)")
    for u in U:
        i=U.index(u); print(u,"\n",pd.DataFrame({AB[t]:{k:red(t,"A",k,u) for k in "BFCD"} for t in N}).to_string()); l=pd.DataFrame({t:{k:100*(V[(t,k)][i].sum()/V[(t,"own")][i].sum()-1) for k in "ABCDF"} for t in N}); print("mean loss",l.mean(axis=1).round(2).to_dict())
    sec("8 sensitivity"); 
    for k in ["A","1/d","1/d4","near fp","near km"]+[x for x in names if x.startswith("A-")]: print(f"{k:8}",verdict(k))
    x=dv.copy()
    for k in "ABCF": x.loc[k]=dv.loc[k+" noplace"]
    print("without place attributes:",verdict("A",x,100*(x/x.loc["own"]-1)),"mean loss",{k:round(float((100*(x.loc[k]/x.loc['own']-1)).mean()),2) for k in "ABCF"})
    L=ls.loc[["only "+AB[s] for s in K]].to_numpy(); print("loss of each single source\n",pd.DataFrame(L,K,N).round(1).assign(mean=L.mean(1).round(2)).to_string())
    for j,t in enumerate(N): print(f"{AB[t]}: best source {AB[K[L[:,j].argmin()]]}, nearest fingerprint {AB[K[D[:,j].argmin()]]} (rank {int((L[:,j]<L[D[:,j].argmin(),j]).sum())+1}), nearest on map {AB[K[G[:,j].argmin()]]} (rank {int((L[:,j]<L[G[:,j].argmin(),j]).sum())+1})")
    PM=[list(p) for p in itertools.permutations(range(5))]; cen=lambda M_:(M_-M_.mean(0)).ravel(); r2=lambda M_:np.apply_along_axis(rank,0,M_)
    for n,X in (("fingerprint distance",D),("map distance (log km)",np.log(G))):
        st=lambda Xp:(corr(rank(cen(Xp).round(12)),rank(cen(L).round(12))),corr(cen(r2(Xp)),cen(r2(L)))); o=st(X); a=[st(X[p]) for p in PM]; b=[st(X[p][:,q]) for p in PM for q in PM[::1]]; c=[st(np.column_stack([rng.permutation(X[:,j]) for j in range(5)])) for _ in range(4000)]
        pv=lambda z,i:round(float(np.mean([v[i]>=o[i]-1e-12 for v in z])),4)
        print(f"{n}: Spearman of city-centered values {o[0]:.3f}; mean within-city Spearman {o[1]:.3f}; raw over 25 {corr(rank(X.ravel()),rank(L.ravel())):.3f}; one-sided p, known cities relabeled (120) {pv(a,0)} / {pv(a,1)}; both sides relabeled (14,400) {pv(b,0)} / {pv(b,1)}; shuffled in each city apart {pv(c,0)} / {pv(c,1)}; by city {[round(corr(rank(X[:,j]),rank(L[:,j])),2) for j in range(5)]}")
    # does the right fingerprint weight better than the same weights given to the wrong known cities?
    for n,w in (("A",WT["A"]),("C",WT["C"])):
        mm=[np.mean([100*(sum(z.sum() for z in mix(t,w[p][:,j]))/dv.loc["own",t]-1) for j,t in enumerate(N)]) for p in PM]; print(f"{n}: mean loss {mm[0]:.2f}; with the weights given to relabeled known cities median {np.median(mm):.2f}, lowest {min(mm):.2f}; share of 120 relabelings at or below {np.mean(np.array(mm)<=mm[0]+1e-9):.3f}")
if __name__=="__main__": main()
PY
time ~/geometis-venv/bin/python -s $T/recount720b.py
