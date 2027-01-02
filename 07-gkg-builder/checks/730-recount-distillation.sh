#!/bin/bash
# 730-recount-distillation (independent recounter): recount of jobs 720 to 729. Read-only; prints aggregates only; reads no trip table.
set -u
T=$(mktemp -d /tmp/r730.XXXXXX) || exit 1; trap 'rm -rf "$T"' EXIT
cat > $T/lib.py <<'PYLIB'
import os, sys, json, time, warnings
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","VECLIB_MAXIMUM_THREADS"): os.environ[v]="1"
import numpy as np, pandas as pd
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sklearn.ensemble._hist_gradient_boosting.gradient_boosting as GB
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore")
D=Path.home()/"geometis-data/transfer"; U=("segment","intersection"); MODELS=["student","plain","low teacher","self","bridge alone","simple rates","sf model"]
g=np.random.default_rng(1); sp=[("learning_rate",[.03,.05,.1]),("max_leaf_nodes",[15,31,63]),("min_samples_leaf",[20,50,100]),("l2_regularization",[0.,1.,10.]),("max_iter",[300,600])]
SET=[{k:v[int(g.integers(len(v)))] for k,v in sp} for _ in range(16)]
SET+=[dict(learning_rate=a,max_leaf_nodes=b,min_samples_leaf=c,l2_regularization=1.,max_iter=d) for a,b,c,d in [(.05,3,50,300),(.05,4,50,300),(.05,7,50,150),(.05,7,50,300),(.05,7,100,300),(.03,7,50,300),(.05,15,50,100),(.05,15,50,300)]]
# bins depend on attributes and weights only; they are kept while KEY stays the same
KEY=None; HOLD={}
class Keep(GB._BinMapper):
    def fit_transform(self,X,y=None,**k):
        if KEY is None: return super().fit_transform(X,**k)
        if HOLD.get("key")!=KEY:
            b=super().fit_transform(X,**k); HOLD.clear(); HOLD.update(key=KEY,b=b,s=dict(self.__dict__))
        self.__dict__.update(HOLD["s"]); return HOLD["b"]
GB._BinMapper=Keep
def fit(s,X,r,w,Z,key=None):
    global KEY
    KEY=key; m=HGB(loss="poisson",early_stopping=False,random_state=0,**SET[s]).fit(X,r,sample_weight=w); KEY=None
    return m.predict(Z)
def pdev(y,m):
    m=np.maximum(np.asarray(m,float),1e-9); return 2*(np.where(y>0,y*np.log(np.where(y>0,y,1)/m),0)-y+m)
def folds(b,seed):
    b=np.asarray(b,dtype=str); q=np.unique(b); return (np.random.default_rng(seed).permutation(len(q))%5)[np.searchsorted(q,b)]
def table(c):
    x=pd.read_parquet(D/f"r711/us-ca-{c}-x.parquet"); y=pd.read_parquet(D/f"r711/us-ca-{c}-y.parquet").set_index("urn"); y2=pd.read_parquet(D/f"r711/us-ca-{c}-y2425.parquet").set_index("urn")
    assert x.urn.is_unique and y.index.is_unique and set(x.urn)==set(y.index)
    cols=[k for k in x if k not in ("urn","unit","block","length_m")]
    x["y"]=y.y.reindex(x.urn).to_numpy(); x["y2"]=y2.y.reindex(x.urn).to_numpy(); x["cell"]=y.cell_band.reindex(x.urn).to_numpy()
    x["w"]=np.where(x.unit=="segment",np.maximum(x.length_m.fillna(1),1)/1000,1.); return x,cols
def oakland(k=None):
    A,cols=table("oakland"); s=pd.read_parquet(D/"r720/scores.parquet").set_index("urn"); assert s.index.is_unique and set(s.index)==set(A.urn)
    for c in ("high","low","direct"): A[c]=s[c].reindex(A.urn).to_numpy()
    A["f"]=folds(A.block,20261231)
    if k: A["kept"]=np.random.default_rng(10000+k).binomial(A.y.to_numpy(),0.1)
    return A,cols
def rates(tr,te,y):
    base=tr[y].sum()/tr.w.sum(); kl=tr.cell.str.split("|").str[0]; cl={a:(q[y].sum()+.5)/(q.w.sum()+.5/base) for a,q in tr.groupby(kl)}
    ce={a:(q[y].sum()+.5)/(q.w.sum()+.5/cl[a.split("|")[0]]) for a,q in tr.groupby("cell")}
    return np.array([ce.get(a,cl.get(a.split("|")[0],base)) for a in te.cell])*te.w.to_numpy()
def blend(y,s,w): return y.astype(float) if w==0 else (1-w)*y+w*s*y.sum()/s.sum()
def gain(B,a,b): return 100*(1-B[a].sum()/B[b].sum())
def boot(B,a,b,n=10000,seed=11,size2=None,weights=None):
    """B: one row per block"""
    V=B[[a,b]].to_numpy()
    if size2 is not None:
        ij=np.array([[int(t) for t in s.split("_")] for s in B.index]); c=pd.Series([f"{(i+size2[0])//2}_{(j+size2[1])//2}" for i,j in ij]); V=pd.DataFrame(V).groupby(c.to_numpy()).sum().to_numpy()
    r=np.random.default_rng(seed); o=[]
    for _ in range(0,n,2000): t=V[r.integers(len(V),size=(2000,len(V)))].sum(1); o.append(100*(1-t[:,0]/t[:,1]))
    o=np.concatenate(o); return [round(float(x),2) for x in (100*(1-V[:,0].sum()/V[:,1].sum()),*np.percentile(o,[2.5,97.5]))]+[round(float(100*(o<=0).mean()),2)]
PYLIB
cat > $T/main.py <<'PYMAIN'
from lib import *
def finals(a):
    """refits of all models of one draw, unit kind and outer fold, with the saved choices"""
    k,u,h,pick=a; A,cols=oakland(k); q=A[A.unit==u]; tr,te=q[q.f!=h],q[q.f==h]; X,Z=tr[cols].to_numpy(float),te[cols].to_numpy(float); ok=~np.isnan(X).all(0); X,Z=X[:,ok],Z[:,ok]; w=tr.w.to_numpy(); y=tr.kept.to_numpy(float); o={}
    o["plain"]=fit(pick["plain"][1],X,y/w,w,Z,(k,u,h))
    for n,s in (("student","high"),("low teacher","low")):
        W,c=pick[n]; o[n]=fit(c,X,blend(y,tr[s].to_numpy(),W)/w,w,Z,(k,u,h))
        for W in (.5,.75,.9,1.): o[f"{n} w{W}"]=fit(c,X,blend(y,tr[s].to_numpy(),W)/w,w,Z,(k,u,h))
    W,c=pick["self"]; i=folds(tr.block,7); own=np.zeros(len(y))
    for j in range(5): own[i==j]=fit(pick["plain"][1],X[i!=j],y[i!=j]/w[i!=j],w[i!=j],X[i==j])
    o["self"]=fit(c,X,blend(y,own*w,W)/w,w,Z,(k,u,h))
    o={n:v*te.w.to_numpy() for n,v in o.items()}; o["simple rates"]=rates(tr,te,"kept"); d=pd.DataFrame(o,index=te.index); d["k"]=k; d["train_kept"]=y.sum()
    d["train_high"]=tr.high.sum(); d["train_direct"]=tr.direct.sum(); return d
def sfcv(a):
    """one setting, one inner fold of San Francisco; lab y or y2"""
    u,lab,s,j=a; S,cols=table("san-francisco"); S=S[S.unit==u]; X=S[cols].to_numpy(float); X=X[:,~np.isnan(X).all(0)]; i=folds(S.block,7); w=S.w.to_numpy(); y=S[lab].to_numpy(float); t=i!=j
    return pdev(y[~t],fit(s,X[t],y[t]/w[t],w[t],X[~t])*w[~t]).sum()
def main():
    t0=time.time(); print("cpus",os.cpu_count()); A,cols=oakland(); print("attributes read by the models:",cols); N=A.y.sum(); print("units",A.unit.value_counts().to_dict(),"crashes",A.groupby("unit").y.sum().to_dict(),"1 km blocks",A.block.nunique(),"missing scores",int(A[["high","low","direct"]].isna().sum().sum()),"blocks in two folds",int((A.groupby("block").f.nunique()>1).sum()))
    S=[pd.read_parquet(D/f"r720/s10-d{k}.parquet").set_index(["block","unit"]) for k in range(1,11)]; J=[json.load(open(D/f"r720/s10-d{k}.json")) for k in range(1,11)]
    print("files hold",list(S[0].columns),[x.shape for x in S][:2])
    M=sum(S)/10; B=M.groupby("block").sum(); print("== saved deviance, mean",B.sum().round(2).to_dict())
    for k,x in enumerate(S,1): print("draw",k,"kept",J[k-1]["kept"],x.sum().round(1).to_dict())
    for r in MODELS[1:]: print("student vs",r,"1 km",boot(B,"student",r),"2 km",[boot(B,"student",r,size2=(a,b)) for a in (0,1) for b in (0,1)],"by draw",[round(float(gain(x,"student",r)),2) for x in S])
    for u in U:
        q=M.xs(u,level="unit"); print(u,{r:boot(q,"student",r) for r in MODELS[1:]})
    print("== against sf model, ten seeds of 20,000"); print([boot(B,"student","sf model",20000,s) for s in range(100,110)]); print("== their seed and count",boot(B,"student","sf model",2000,1))
    for a,b in (("low teacher","plain"),("low teacher","sf model"),("bridge alone","sf model"),("low teacher","bridge alone"),("self","plain")): print(a,"vs",b,boot(B,a,b))
    d=(B["sf model"]-B["student"]).sort_values(ascending=False); print("gain over sf model by block: total",round(d.sum(),1),"largest five",d.head(5).round(1).tolist(),"smallest five",d.tail(5).round(1).tolist(),"blocks better",int((d>0).sum()),"worse",int((d<0).sum()))
    # draws in the interval
    T=np.stack([x.groupby("block").sum().loc[B.index][MODELS].to_numpy() for x in S]); r=np.random.default_rng(5); nb=len(B)
    for mode in ("blocks only","blocks and ten draws resampled","blocks and one draw"):
        o=[]
        for _ in range(20000):
            b=r.integers(nb,size=nb); c=np.bincount(b,minlength=nb); kk={"blocks only":range(10),"blocks and ten draws resampled":r.integers(10,size=10),"blocks and one draw":r.integers(10,size=1)}[mode]; v=(c@T[list(kk)].mean(0)); o.append(100*(1-v[0]/v[1:]))
        o=np.array(o); print(mode,{m:np.percentile(o[:,i],[2.5,97.5]).round(2).tolist()+[round(float(100*(o[:,i]<=0).mean()),2)] for i,m in enumerate(MODELS[1:])})
    # draws
    print("== draws: my kept totals",[int(oakland(k)[0].kept.sum()) for k in range(1,11)],"saved",[j["kept"] for j in J],"expected",round(N*.1,1),"sd",round((N*.09)**.5,1)); K=np.stack([oakland(k)[0].kept.to_numpy() for k in range(1,11)]); print("kept more than recorded:",int((K>A.y.to_numpy()).sum()),"pairwise correlation of kept counts among units with a crash, mean",round(float(np.corrcoef((K-.1*A.y.to_numpy())[:,A.y>0])[np.triu_indices(10,1)].mean()),4))
    P=[v for j in J for v in j["picks"].values()]; print("weights chosen",{m:pd.Series([p[m][0] for p in P]).value_counts().sort_index().to_dict() for m in ("student","low teacher","self")}); print("settings chosen",{m:pd.Series([p[m][1] for p in P]).value_counts().sort_index().to_dict() for m in ("plain","student","low teacher","self")},flush=True)
    with ProcessPoolExecutor(max(2,os.cpu_count()-2)) as ex:
        R=pd.concat(ex.map(finals,[(k,u,h,J[k-1]["picks"][f"{u} {h}"]) for k in range(1,11) for u in U for h in range(5)])); print("refits done",round(time.time()-t0),"s",flush=True)
        L=[("y2",),("y",)]; jobs=[(u,lab,s,j) for lab in ("y2","y") for u in U for s in range(24) for j in range(5)]; V=dict(zip(jobs,ex.map(sfcv,jobs,chunksize=4)))
    R.to_parquet("/tmp/r730-refits.parquet")
    SF,_=table("san-francisco"); A["direct mine"]=0.; A["direct 2023-24"]=0.
    for lab,n in (("y2","direct mine"),("y","direct 2023-24")):
        for u in U:
            sc=[sum(V[u,lab,s,j] for j in range(5)) for s in range(24)]; s=int(np.argmin(sc)); q=SF[SF.unit==u]; X=q[cols].to_numpy(float); ok=~np.isnan(X).all(0); m=(A.unit==u).to_numpy(); w=q.w.to_numpy()
            A.loc[m,n]=fit(s,X[:,ok],q[lab].to_numpy(float)/w,w,A.loc[m,cols].to_numpy(float)[:,ok])*A.w[m]; print("San Francisco direct",lab,u,"units",len(q),"crashes",int(q[lab].sum()),"setting",s)
    print("largest relative difference of my direct model to the saved one",float((A["direct mine"]/A.direct-1).abs().max()),flush=True)
    names=[c for c in R if c not in ("k","train_kept","train_high","train_direct")]
    def score(scale,extra=()):
        out=[]
        for k in range(1,11):
            F=R[R.k==k].loc[A.index]; P=F[names].copy(); P["bridge alone"]=A.high; P["sf model"]=A.direct; P["sf 2023-24"]=A["direct 2023-24"]
            for c in P:
                p=P[c].to_numpy()
                if scale=="city": f=(A.groupby("unit").y.transform("sum")/pd.Series(p,A.index).groupby(A.unit).transform("sum")).to_numpy()
                elif scale=="one factor": f=N/p.sum()
                elif scale=="fold": f=(A.groupby(["unit","f"]).y.transform("sum")/pd.Series(p,A.index).groupby([A.unit,A.f]).transform("sum")).to_numpy()
                elif scale=="training":   # ten times the kept crashes of the training part; no test crash used
                    tot=pd.Series(p,A.index).groupby([A.unit,A.f]).transform("sum"); allp=pd.Series(p,A.index).groupby(A.unit).transform("sum")
                    f=(10*F.train_kept/(allp-tot)).to_numpy() if c in ("bridge alone","sf model","sf 2023-24") else np.full(len(p),10.)
                P[c]=pdev(A.y.to_numpy(float),p*f)
            out.append(P.assign(block=A.block,unit=A.unit).groupby(["block","unit"]).sum())
        return out
    for sc in ("city","one factor","fold","training"):
        Q=score(sc); 
        if sc=="city": print("== my refits with the saved choices: largest difference from the saved deviance, over blocks and draws",{m:round(float(max((Q[k][m]-S[k][m]).abs().max() for k in range(10))),4) for m in MODELS})
        q=(sum(Q)/10).groupby("block").sum(); print("== scaling",sc,q.sum().round(1).to_dict()); print("   student vs",{r:boot(q,"student",r) for r in MODELS[1:]+["sf 2023-24"]},"by draw vs sf",[round(float(gain(x,"student","sf model")),2) for x in Q])
        if sc=="city": print("   student at weight, against sf model",{w:boot(q,f"student w{w}","sf model") for w in (.5,.75,.9,1.)},"against low teacher at the same weight",{w:boot(q,f"student w{w}",f"low teacher w{w}") for w in (.5,.75,.9,1.)}); print("   low teacher at 2023-24 direct",boot(q,"low teacher","sf 2023-24"))
    # model of all Oakland records (plain recipe at setting 16..18 is NOT chosen here; see job 711c)
    print("total",round(time.time()-t0),"s")
if __name__=="__main__": main()
PYMAIN
cd $T && ~/geometis-venv/bin/python -s main.py 
