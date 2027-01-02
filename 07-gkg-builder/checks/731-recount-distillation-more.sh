#!/bin/bash
# 731-recount-distillation-more (independent recounter): recount of jobs 720 to 729. Read-only; prints aggregates only; reads no trip table.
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
WIDE=(.9,1.)
def one(a):
    k,u,h=a; t0=time.time(); A,cols=oakland(k); q=A[A.unit==u]; tr,te=q[q.f!=h],q[q.f==h]; X,Z=tr[cols].to_numpy(float),te[cols].to_numpy(float); ok=~np.isnan(X).all(0); X,Z=X[:,ok],Z[:,ok]; w=tr.w.to_numpy(); y=tr.kept.to_numpy(float); i=folds(tr.block,7); E={}
    assert not set(tr.block)&set(te.block)
    def search(name,src,ws):
        for j in range(5):
            t=i!=j; assert not set(tr.block[t])&set(tr.block[~t])
            for W in ws:
                r=blend(y[t],src(j)[t],W)/w[t]
                for s in range(24): E[name,W,s]=E.get((name,W,s),0)+pdev(y[~t],fit(s,X[t],r,w[t],X[~t],(k,u,h,j))*w[~t]).sum()
    def best(name,ws): c=[("plain",0.,s) for s in range(24)]+[(name,W,s) for W in ws for s in range(24)]; return min(c,key=E.get)[1:]
    search("plain",lambda j:y,(0.,)); p=min(range(24),key=lambda s:E["plain",0.,s]); o={"plain":fit(p,X,y/w,w,Z)}; pick={"plain":(0.,p)}; W3=(.25,.5,.75)
    own={}
    def cross(m):
        v=np.full(len(y),np.nan)
        for g_ in np.unique(i[m]): a_=m&(i!=g_); b_=m&(i==g_); v[b_]=fit(p,X[a_],y[a_]/w[a_],w[a_],X[b_])*w[b_]
        return v
    for j in range(5): own[j]=cross(i!=j)
    full=cross(np.ones(len(y),bool)); src={"student":lambda j:tr.high.to_numpy(),"low teacher":lambda j:tr.low.to_numpy(),"self":lambda j:own[j]}; fin={"student":tr.high.to_numpy(),"low teacher":tr.low.to_numpy(),"self":full}
    for n in src:
        extra=WIDE if n!="self" else (); search(n,src[n],W3+extra); pick[n]=best(n,W3); W,s=pick[n]; o[n]=fit(s,X,blend(y,fin[n],W)/w,w,Z)
        if extra: pick[n+" wide"]=best(n,W3+extra); W,s=pick[n+" wide"]; o[n+" wide"]=fit(s,X,blend(y,fin[n],W)/w,w,Z)
    return k,u,h,pick,pd.DataFrame({n:v*te.w.to_numpy() for n,v in o.items()},index=te.index),time.time()-t0
def main():
    draws=[int(x) for x in sys.argv[1:]]; A,_=oakland(); R={k:[] for k in draws}; same={}; t0=time.time()
    X,cols=oakland(1); q=X[X.unit=="segment"]; x=q[cols].to_numpy(float); x=x[:,~np.isnan(x).all(0)]; v=q.w.to_numpy(); a=[fit(s,x,q.kept/v,v,x,key) for s in (16,0) for key in (None,"t","t")]; print("kept bins give equal predictions",[bool(np.array_equal(a[0],a[1])),bool(np.array_equal(a[0],a[2])),bool(np.array_equal(a[3],a[4]))])
    with ProcessPoolExecutor(max(2,os.cpu_count()-1)) as ex:
        for k,u,h,pick,d,s in ex.map(one,[(k,u,h) for k in draws for u in U for h in range(5)]):
            sv=json.load(open(D/f"r720/s10-d{k}.json"))["picks"][f"{u} {h}"]; R[k].append(d); print(k,u,h,pick,"saved",sv,"same",{n:list(pick[n])==[float(sv[n][0]),sv[n][1]] for n in sv},round(s),"s",flush=True)
    for k in draws:
        P=pd.concat(R[k]).loc[A.index]; P["sf model"]=A.direct
        for c in P: p=P[c]; P[c]=pdev(A.y.to_numpy(float),p*(A.groupby("unit").y.transform("sum")/p.groupby(A.unit).transform("sum")))
        S=pd.read_parquet(D/f"r720/s10-d{k}.parquet").set_index(["block","unit"]); Q=P.assign(block=A.block,unit=A.unit).groupby(["block","unit"]).sum(); q=Q.groupby("block").sum()
        print("draw",k,"mine",q.sum().round(2).to_dict(),"saved",S.sum().round(2).to_dict(),"largest block difference",{n:round(float((Q[n]-S[n]).abs().max()),5) for n in ("student","plain","low teacher","self")}); print("   student",{r:boot(q,"student",r) for r in ("plain","low teacher","self","sf model")},"student wide",{r:boot(q,"student wide",r) for r in ("student","low teacher wide","sf model")})
    print("total",round(time.time()-t0),"s")
if __name__=="__main__": main()
PYMAIN
cd $T && ~/geometis-venv/bin/python -s main.py 2 7
