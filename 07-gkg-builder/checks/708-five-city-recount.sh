#!/bin/bash
# 708 (independent recounter): recount of the five-city crash transfer test with separate code. Read-only; prints aggregates only; reads no trip table.
set -u
export PGOPTIONS="-c default_transaction_read_only=on" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
T=$(mktemp -d /tmp/r708.XXXXXX) || exit 1
trap 'rm -rf "$T"' EXIT
cat > $T/recount708.py <<'PY'
import os, sys, json, time, itertools, traceback, warnings
import numpy as np, pandas as pd
from pathlib import Path
import functools
from concurrent.futures import ProcessPoolExecutor
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore")
H=Path.home(); DIR=H/"geometis-data/transfer/r691"; FP=H/"Geometis-mini/work/cities"
C=["san-francisco","oakland","sacramento","fresno","riverside"]; AB=dict(zip(C,["SF","OAK","SAC","FRE","RIV"])); U=["segment","intersection"]
NOT_INPUT=["urn","unit","block","length_m"]
# the 24 settings as transfer.py draws them: 16 random draws (generator seed 1), then 8 small ones
_g=np.random.default_rng(1); _sp=[("learning_rate",[.03,.05,.1]),("max_leaf_nodes",[15,31,63]),("min_samples_leaf",[20,50,100]),("l2_regularization",[0.,1.,10.]),("max_iter",[300,600])]
SET=[{k:v[int(_g.integers(len(v)))] for k,v in _sp} for _ in range(16)]
SET+=[dict(learning_rate=a,max_leaf_nodes=b,min_samples_leaf=c,l2_regularization=1.,max_iter=d) for a,b,c,d in [(.05,3,50,300),(.05,4,50,300),(.05,7,50,150),(.05,7,50,300),(.05,7,100,300),(.03,7,50,300),(.05,15,50,100),(.05,15,50,300)]]
SMALL=list(range(16,24)); ALL24=list(range(24)); _D={}
def table(c):
    if c not in _D:
        x=pd.read_parquet(DIR/f"us-ca-{c}-x.parquet"); y=pd.read_parquet(DIR/f"us-ca-{c}-y.parquet"); assert x.urn.is_unique and y.urn.is_unique and len(x)==len(y)
        d=x.set_index("urn").join(y.set_index("urn"),how="inner"); assert len(d)==len(x)
        d["w"]=np.where(d.unit=="segment",np.maximum(d.length_m.fillna(1),1)/1000,1.); _D[c]={u:d[d.unit==u] for u in U}; _D[c]["cols"]=[k for k in x.columns if k not in NOT_INPUT]
    return _D[c]
def COLS(): return table(C[0])["cols"]
def folds(blocks,seed):
    b=np.unique(np.asarray(blocks,dtype=str)); f=np.random.default_rng(seed).permutation(len(b))%5; return f[np.searchsorted(b,np.asarray(blocks,dtype=str))]
def pdev(y,m):
    m=np.maximum(m,1e-9); return 2*(np.where(y>0,y*np.log(np.where(y>0,y,1)/m),0)-y+m)
def cols_for(variant): return [k for k in COLS() if not (variant=="nostation" and k=="d_station")]
def task(a):
    """kind cv: deviance of one held-out fold inside the training part; kind fit: predictions. outer=(seed,h) leaves out the home fold h first."""
    kind,c,u,variant,s,outer,inner=a; d=table(c)[u]; X=d[cols_for(variant)].to_numpy(float); y=d.y.to_numpy(float); w=d.w.to_numpy(); tr=np.ones(len(d),bool)
    if outer: of=folds(d.block,outer[0]); tr=of!=outer[1]
    ok=~np.isnan(X[tr]).all(0)
    if kind=="cv":
        idx=np.where(tr)[0]; f=folds(d.block.to_numpy()[idx],inner[0]); a_,b_=idx[f!=inner[1]],idx[f==inner[1]]
        m=HGB(loss="poisson",early_stopping=False,random_state=0,**SET[s]).fit(X[a_][:,ok],y[a_]/w[a_],sample_weight=w[a_]); return float(pdev(y[b_],m.predict(X[b_][:,ok])*w[b_]).sum())
    m=HGB(loss="poisson",early_stopping=False,random_state=0,**SET[s]).fit(X[tr][:,ok],y[tr]/w[tr],sample_weight=w[tr])
    if outer: return m.predict(X[~tr][:,ok])*w[~tr]
    return {t:m.predict(table(t)[u][cols_for(variant)].to_numpy(float)[:,ok])*table(t)[u].w.to_numpy() for t in C if t!=c}
def simple(train,test,key):
    """crash rate per cell, each cell topped up with half a crash at the rate of its street class; each class topped up at the overall rate"""
    Y,W=train.y.sum(),train.w.sum(); base=Y/W; kl=train[key].str.split("|").str[0]; cl={k:(g.y.sum()+.5)/(g.w.sum()+.5/base) for k,g in train.groupby(kl)}
    ce={}
    for k,g in train.groupby(key): r=cl[k.split("|")[0]]; ce[k]=(g.y.sum()+.5)/(g.w.sum()+.5/r)
    return np.array([ce.get(k,cl.get(k.split("|")[0],base)) for k in test[key]])*test.w.to_numpy()
def simple_home(d,seed,key):
    f=folds(d.block,seed); o=np.empty(len(d))
    for h in range(5): o[f==h]=simple(d[f!=h],d[f==h],key)
    return o
def scaled(p,y): return p*y.sum()/p.sum()
T0=time.time()
def P(*a): print(*a,flush=True)
def stamp(s): P(f"[{(time.time()-T0)/60:.1f} min] {s}")
class City:   # block sums for one target
    def __init__(s,t): s.t=t; s.y={u:table(t)[u].y.to_numpy(float) for u in U}; s.b,s.ix=np.unique(np.concatenate([table(t)[u].block.to_numpy(str) for u in U]),return_inverse=True)
    def blk(s,pred,scale=True): return np.bincount(s.ix,np.concatenate([pdev(s.y[u],scaled(pred[u],s.y[u]) if scale else pred[u]) for u in U]),len(s.b))
    def parts(s,pred):   # for the bootstrap that rescales inside each resample
        o=[]; n0=len(s.y[U[0]])
        for u,ix in zip(U,(s.ix[:n0],s.ix[n0:])):
            y=s.y[u]; m=np.maximum(pred[u],1e-9); B=len(s.b); o.append([np.bincount(ix,np.where(y>0,y*np.log(np.where(y>0,y,1)/m),0),B),np.bincount(ix,y,B),np.bincount(ix,m,B)])
        return o
def ci(a,b,seed,n=2000):
    k=len(a); N=np.random.default_rng(seed).multinomial(k,np.ones(k)/k,size=n); r=100*(1-(N@a)/(N@b)); return 100*(1-a.sum()/b.sum()),*np.percentile(r,[2.5,97.5])
def ci_re(pa,pb,seed,n=4000):
    k=len(pa[0][0]); N=np.random.default_rng(seed).multinomial(k,np.ones(k)/k,size=n); D=[]
    for p in (pa,pb): D.append(sum(2*(N@l-(N@y)*np.log((N@y)/(N@m))) for l,y,m in p))
    return np.percentile(100*(1-D[0]/D[1]),[2.5,97.5])
def rank(v): return pd.Series(np.round(v,10)).rank().to_numpy()
def sp(a,b): return float(np.corrcoef(rank(a),rank(b))[0,1])
def permtest(M,L,ix):
    """M, L: 5x5 arrays, L[s,t]; within-target centering; all relabelings"""
    n=len(ix); off=~np.eye(n,dtype=bool); M=M[np.ix_(ix,ix)]; L=L[np.ix_(ix,ix)]
    def cen(A): A=A.copy(); A[~off]=np.nan; return (A-np.nanmean(A,0))[off]
    y=cen(L); o=sp(cen(M),y); r=[sp(cen(M[np.ix_(q,q)]),y) for q in itertools.permutations(range(n))]; return o,float(np.mean(np.array(r)>=o-1e-9)),len(r)
def fp_dist():
    LG=("population","urbanized land","jobs reachable","median household income","annual airport enplanements","lodging","bridges"); R={}
    for c in C:
        for k in json.load(open(FP/f"cityfp-{c}.json"))["components"]:
            if k["factor"].endswith("_OLD"): continue
            q=(k["factor"],k["component"]); assert c not in R.setdefault(q,{}),q; R[q][c]=k["value"]
    Fm,Z=[],[]; out=[]
    for q,v in R.items():
        x=[v.get(c) for c in C]
        if any(a is None or a!=a for a in x): out.append(q); continue
        x=np.array(x,float); x=np.log(x) if q[1].startswith(LG) else x
        if x.std()<1e-12: out.append(q); continue
        Fm.append(q[0]); Z.append((x-x.mean())/x.std())
    Z=np.array(Z); Fm=np.array(Fm); D=np.mean([np.sqrt(((Z[Fm==f][:,:,None]-Z[Fm==f][:,None,:])**2).mean(0)) for f in np.unique(Fm)],0); return D,out,len(Z),len(np.unique(Fm))
XY=dict(zip(C,[(37.7793,-122.4193),(37.8044,-122.2712),(38.5816,-121.4944),(36.7378,-119.7871),(33.9806,-117.3755)]))
def km(a,b):
    a,b=np.radians(a),np.radians(b); h=np.sin((b[0]-a[0])/2)**2+np.cos(a[0])*np.cos(b[0])*np.sin((b[1]-a[1])/2)**2; return 12742*np.arcsin(np.sqrt(h))
def checks():
    P("inputs",len(COLS()),COLS()); 
    for c in C: P(c,"same columns",table(c)["cols"]==COLS(),{u:(len(table(c)[u]),int(table(c)[u].y.sum()),int(table(c)[u].y.max())) for u in U},"blocks",len(set(table(c)[U[0]].block)|set(table(c)[U[1]].block)))
    ids={c:set(table(c)[U[0]].index)|set(table(c)[U[1]].index) for c in C}; P("units shared by two cities",{f"{AB[a]}-{AB[b]}":len(ids[a]&ids[b]) for a,b in itertools.combinations(C,2)})
    for c in C:
        for u in U:
            d=table(c)[u]; k=[x for x in COLS() if d[x].notna().any()]; dup=d.duplicated(subset=k+["block"],keep=False); P(c,u,"rows identical in every input and block:",int(dup.sum()),"crashes on them",int(d.y[dup].sum()),"| non-numeric inputs",[x for x in COLS() if d[x].dtype==object])
    for u in U:
        r=[]
        for x in COLS():
            if all(table(c)[u][x].isna().all() for c in C): continue
            r.append([x]+[f"{table(c)[u][x].isna().mean():.3f}/{table(c)[u][x].mean():.3g}/{table(c)[u][x].corr(table(c)[u].y,method='spearman'):.2f}" for c in C])
        P(u,"missing share / mean / rank correlation with crashes\n"+pd.DataFrame(r,columns=["input"]+[AB[c] for c in C]).to_string())
    import psycopg
    for c in C:
        try:
            g=f"us-ca-{c}"; db="geometis_common" if c=="san-francisco" else f"geometis_{c}"; lb="geometis" if c=="san-francisco" else db
            with psycopg.connect(f"dbname={lb}") as k:
                P(c,"attached 2024-25 rows, cases, with node, with segment",k.execute("select count(*),count(distinct case_id),count(node_urn),count(segment_urn) from gkg.crash_attachment a join gkg.tims_crash t using (case_id) where a.geofence_id=%s and t.collision_date between '2024-01-01' and '2025-12-31'",(g,)).fetchone(),
                  "by quarter",[x[0] for x in k.execute("select count(*) from gkg.crash_attachment a join gkg.tims_crash t using (case_id) where a.geofence_id=%s and t.collision_date between '2024-01-01' and '2025-12-31' group by to_char(collision_date,'YYYY-Q') order by to_char(collision_date,'YYYY-Q')",(g,)).fetchall()])
            with psycopg.connect(f"dbname={db}") as k:
                P("  transit classes",k.execute("select uko_class,count(*),count(*) filter (where in_core) from gkg.transit_stop where geofence_id=%s group by 1 order by 2 desc",(g,)).fetchall())
                P("  road classes in city",k.execute("select road_classification,count(*),round(sum(length_m)::numeric/1000) from gkg.road_segment where geofence_id=%s and in_core group by 1 order by 2 desc",(g,)).fetchall()[:9])
        except Exception as e: P(c,"db:",str(e)[:200])
def main():
    for f in (checks,):
        try: f()
        except Exception: traceback.print_exc()
    stamp("checks"); CT={t:City(t) for t in C}; D,out,nv,nf=fp_dist(); P("values",nv,"factors",nf,"left out",out); P(pd.DataFrame(D,C,C).round(3).to_string()); KM=np.array([[km(XY[a],XY[b]) for b in C] for a in C]); P("km",KM.round(0).tolist())
    R=json.load(open(DIR/"five.json")); base={t:simple_home_all(t,20261231) for t in C}; srate={(s,t):{u:simple(table(s)[u],table(t)[u],"cell_band") for u in U} for s in C for t in C if s!=t}
    for t in C: P("rate_own",t,round(CT[t].blk(base[t]).sum(),3),"theirs",round(R["deviance_scaled"][t]["rate_own"],3))
    P("rate:source, largest relative difference from theirs",max(abs(CT[t].blk(srate[s,t]).sum()/R["deviance_scaled"][t][f"rate:{s}"]-1) for s,t in srate))
    W=max(4,(os.cpu_count() or 8)-1); P("cores",os.cpu_count(),"workers",W); ex=ProcessPoolExecutor(W); pair=[(s,t) for s in C for t in C if s!=t]; new=[p for p in pair if set(p)!={"san-francisco","oakland"}]
    def run(ts): return dict(zip(ts,ex.map(task,ts,chunksize=2)))
    def cvpick(res,c,u,var,outer,seed,sets): return sets[int(np.argmin([sum(res["cv",c,u,var,s,outer,(seed,h)] for h in range(5)) for s in sets]))]
    # 1. source models, all 24 settings, original tuning seed 7
    fin=run([("fit",c,u,"full",s,None,None) for c in C for u in U for s in ALL24]); stamp("240 source fits")
    cv=run([("cv",c,u,"full",s,None,(7,h)) for c in C for u in U for s in ALL24 for h in range(5)]); stamp("source tuning, seed 7")
    pk={(c,u):cvpick(cv,c,u,"full",None,7,ALL24) for c in C for u in U}; P("settings chosen",{AB[c]:[pk[c,u] for u in U] for c in C})
    src=lambda pk,F=fin,var="full":{(s,t):{u:F["fit",s,u,var,pk[s,u],None,None][t] for u in U} for s,t in pair}
    def home(oseed,iseed):
        ts=[("cv",c,u,"full",s,(oseed,o),(iseed,h)) for c in C for u in U for o in range(5) for s in SMALL for h in range(5)]; r=run(ts)
        f=[("fit",c,u,"full",cvpick(r,c,u,"full",(oseed,o),iseed,SMALL),(oseed,o),None) for c in C for u in U for o in range(5)]; g=run(f); H_={}
        for c in C:
            H_[c]={}
            for u in U:
                d=table(c)[u]; of=folds(d.block,oseed); p=np.empty(len(d))
                for k in f:
                    if k[1]==c and k[2]==u: p[of==k[5][1]]=g[k]
                H_[c][u]=p
        return H_,[k[4] for k in f]
    hm={}; hm[20261231]=home(20261231,7); stamp("home models, original seeds, 8 small settings"); P("home settings",hm[20261231][1])
    S0=src(pk); bm={p:CT[p[1]].blk(S0[p]) for p in pair}; br={p:CT[p[1]].blk(srate[p]) for p in pair}; ho={t:CT[t].blk(hm[20261231][0][t]) for t in C}; rh={t:CT[t].blk(base[t]) for t in C}
    P("\nHOME: target | my % vs own simple rates, interval | theirs")
    for t in C: P(AB[t],np.round(ci(ho[t],rh[t],991),2).tolist(),R["reduction_pct"][t]["model_own vs rate_own"],"deviance",round(ho[t].sum(),2),round(R["deviance_scaled"][t]["model_own"],2),"bounds over 30 bootstrap seeds",np.round([f([ci(ho[t],rh[t],k)[1] for k in range(30)]) for f in (min,max)],2).tolist())
    P("\nPAIRS source->target | mine [point, low, high] | theirs | low bound over 30 bootstrap seeds (min, max; share>0) | rescaled in each resample | vs target's own rates: mine, theirs | unscaled | segments, intersections")
    npass=np.zeros(30,int); mine=beat=uns=resc=0; segp=intp=0
    for s,t in pair:
        p=(s,t); a=ci(bm[p],br[p],991); lo=[ci(bm[p],br[p],k)[1] for k in range(30)]; rr=ci_re(CT[t].parts(S0[p]),CT[t].parts(srate[p]),5); v=ci(bm[p],rh[t],991); z=ci(CT[t].blk(S0[p],False),CT[t].blk(srate[p],False),991); r=R["reduction_pct"][t]; n0=len(CT[t].y[U[0]]); kinds=[]
        for j,u in enumerate(U):
            ix=CT[t].ix[:n0] if j==0 else CT[t].ix[n0:]; q=[np.bincount(ix,pdev(CT[t].y[u],scaled(x[p][u],CT[t].y[u])),len(CT[t].b)) for x in (S0,srate)]; kinds.append(np.round(ci(q[0],q[1],991),1).tolist())
        if p in new: npass+=np.array(lo)>0; mine+=a[1]>0; beat+=v[1]>0; uns+=z[1]>0; resc+=rr[0]>0; segp+=kinds[0][1]>0; intp+=kinds[1][1]>0
        P(f"{AB[s]}->{AB[t]}",np.round(a,2).tolist(),r[f"model:{s} vs rate:{s}"],"|",round(min(lo),2),round(max(lo),2),round(np.mean(np.array(lo)>0),2),"|",np.round(rr,2).tolist(),"|",np.round(v,2).tolist(),r[f"model:{s} vs rate_own"],"|",np.round(z,1).tolist(),"|",kinds)
    P("PASS of 18: mine",mine,"| over 30 bootstrap seeds",npass.min(),npass.max(),"| rescaled inside",resc,"| beat target's own rates",beat,"| unscaled",uns,"| streets only",segp,"| intersections only",intp)
    lossm=lambda M,Ho:np.array([[0 if s==t else 100*(M[s,t].sum()/Ho[t].sum()-1) for t in C] for s in C])
    def B(L,tag):
        o=[]; 
        for nm,M in (("fingerprint",D),("log km",np.log(KM+np.eye(5)))):
            for ix in (list(range(5)),[1,2,3,4]): o.append(f"{nm} {len(ix)} cities rho {permtest(M,L,ix)[0]:.3f} p {permtest(M,L,ix)[1]:.4f}")
        P(tag,"; ".join(o)); return permtest(D,L,list(range(5)))[:2]+permtest(D,L,[1,2,3,4])[:2]
    L0=lossm(bm,ho); P("my loss (row source, column target)\n"+pd.DataFrame(L0,[AB[c] for c in C],[AB[c] for c in C]).round(2).to_string()); B(L0,"B, my refit:")
    th=np.array([[0 if s==t else 100*(R["deviance_scaled"][t][f"model:{s}"]/R["deviance_scaled"][t]["model_own"]-1) for t in C] for s in C]); B(th,"B, their losses:")
    # 2. every small setting
    P("\nEVERY SMALL SETTING (same setting for streets and intersections): point and low bound per pair"); cnt=[]
    for s_ in SMALL:
        X=src({(c,u):s_ for c in C for u in U}); q={p:ci(CT[p[1]].blk(X[p]),br[p],991) for p in pair}; cnt.append(sum(q[p][1]>0 for p in new)); P(s_,"pass",cnt[-1],{f"{AB[a]}->{AB[b]}":(round(q[a,b][0],1),round(q[a,b][1],1)) for a,b in pair})
    # 3. attribute d_station left out
    v4=[c for c in C if table(c)[U[0]]["d_station"].notna().any()]; P("cities where d_station holds values",v4)
    f2=run([("fit",c,u,"nostation",s,None,None) for c in v4 for u in U for s in SMALL]); c2=run([("cv",c,u,"nostation",s,None,(7,h)) for c in v4 for u in U for s in SMALL for h in range(5)])
    pk2={(c,u):cvpick(c2,c,u,"nostation",None,7,SMALL) for c in v4 for u in U}; bm2=dict(bm); n2=0
    for p in pair:
        if p[0] in v4: bm2[p]=CT[p[1]].blk({u:f2["fit",p[0],u,"nostation",pk2[p[0],u],None,None][p[1]] for u in U}); P("without d_station",AB[p[0]],"->",AB[p[1]],np.round(ci(bm2[p],br[p],991),2).tolist(),"with",np.round(ci(bm[p],br[p],991),2).tolist())
        n2+=(p in new) and ci(bm2[p],br[p],991)[1]>0
    P("PASS of 18 without d_station",n2,"settings",pk2); B(lossm(bm2,ho),"B without d_station in the source models (home models unchanged):"); stamp("d_station")
    # 4. seeds: new tuning folds for the sources, new outer and inner folds for home
    res=[]; tally={p:0 for p in pair}; lows={p:[] for p in pair}
    for k in range(20):
        if time.time()-T0>63*60: break
        sd=100+k; r=run([("cv",c,u,"full",s,None,(sd,h)) for c in C for u in U for s in SMALL for h in range(5)]); q={(c,u):cvpick(r,c,u,"full",None,sd,SMALL) for c in C for u in U}; X=src(q); M={p:CT[p[1]].blk(X[p]) for p in pair}
        if k<6 and time.time()-T0<52*60: hs=500+k; hm[hs]=home(hs,sd)
        else: hs=(list(hm))[k%len(hm)]
        Ho={t:CT[t].blk(hm[hs][0][t]) for t in C}; Rh={t:CT[t].blk(simple_home_all(t,hs)) for t in C}; n=0
        for p in pair: lo=ci(M[p],br[p],2000+k)[1]; lows[p].append(round(lo,2)); tally[p]+=lo>0; n+=(p in new) and lo>0
        hw=[AB[t] for t in C if ci(Ho[t],Rh[t],2000+k)[1]<=0]; nb=sum(ci(M[p],Rh[p[1]],2000+k)[1]>0 for p in new); b=permtest(D,lossm(M,Ho),[0,1,2,3,4]); b4=permtest(D,lossm(M,Ho),[1,2,3,4]); g=permtest(np.log(KM+np.eye(5)),lossm(M,Ho),[0,1,2,3,4]); res.append((n,nb,b[0],b[1]))
        stamp(f"seed {sd} home seed {hs}: pass {n}, beat target's own {nb}, targets not counted {hw}, rho {b[0]:.3f} p {b[1]:.4f}, four cities {b4[0]:.3f} {b4[1]:.4f}, km {g[0]:.3f} {g[1]:.4f}, home % {[round(ci(Ho[t],Rh[t],1)[0],1) for t in C]}, settings {[q[c,u] for c in C for u in U]}")
    r=pd.DataFrame(res,columns=["pass","beat","rho","p"]); P("seeds",len(r),"pass counts",r["pass"].value_counts().sort_index().to_dict(),"beat",r.beat.value_counts().sort_index().to_dict(),"rho",round(r.rho.min(),3),round(r.rho.max(),3),"p",r.p.round(4).value_counts().sort_index().to_dict())
    for p in pair: P(AB[p[0]],"->",AB[p[1]],"passes",tally[p],"of",len(r),"low bound",min(lows[p]),max(lows[p]))
    stamp("done")
def simple_home_all(t,seed): return {u:simple_home(table(t)[u],seed,"cell_band") for u in U}
if __name__=="__main__": main()
PY
~/geometis-venv/bin/python -I $T/recount708.py
