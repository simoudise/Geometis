#!/bin/bash
# 713b (independent recounter): recount of job 712 (distillation check, row 6, step 1) with separate code. Read-only; aggregates only; reads no trip table.
set -u
export PGOPTIONS="-c default_transaction_read_only=on" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export T=$(mktemp -d /tmp/r713b.XXXXXX) || exit 1
trap 'rm -rf "$T"' EXIT
cat > $T/recount713b.py <<'PY'
import os, re, json, time, pickle, warnings
import numpy as np, pandas as pd
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
warnings.filterwarnings("ignore")
H=Path.home(); D=H/"geometis-data/transfer/r711"; E=H/"geometis-data/stage0/eval-t1"; SF,OAK="us-ca-san-francisco","us-ca-oakland"; U=["segment","intersection"]; N=["teacher","common-full"]; TMP=os.environ["T"]
_g=np.random.default_rng(1); _sp=[("learning_rate",[.03,.05,.1]),("max_leaf_nodes",[15,31,63]),("min_samples_leaf",[20,50,100]),("l2_regularization",[0.,1.,10.]),("max_iter",[300,600])]
SET=[{k:v[int(_g.integers(len(v)))] for k,v in _sp} for _ in range(16)]
SET+=[dict(learning_rate=a,max_leaf_nodes=b,min_samples_leaf=c,l2_regularization=1.,max_iter=d) for a,b,c,d in [(.05,3,50,300),(.05,4,50,300),(.05,7,50,150),(.05,7,50,300),(.05,7,100,300),(.03,7,50,300),(.05,15,50,100),(.05,15,50,300)]]
def P(*a): print(*a,flush=True)
T0=time.time()
def stamp(s): P(f"[{(time.time()-T0)/60:.1f} min] {s}")
def pdev(y,m): m=np.maximum(m,1e-9); return 2*(np.where(y>0,y*np.log(np.where(y>0,y,1)/m),0)-y+m)
def folds(b,seed): q=np.unique(b); f=np.random.default_rng(seed).permutation(len(q))%5; return f[np.searchsorted(q,b)]
_J=None
def task(a):
    """('cv',unit,target,setting,cols,seed,h) -> deviance of the held-out fold; ('fit',unit,target,setting,cols,boot) -> predictions for Oakland; ('oof',...) -> held-out predictions"""
    global _J
    if _J is None: _J=pickle.load(open(TMP+"/j.pkl","rb"))
    k,u,n,s,cs=a[:5]; J=_J[u]; X=J["X"][:,J["cols"][cs]]; y=J["t"][n]; w=J["w"]; m=lambda i,v=None: HGB(loss="poisson",early_stopping=False,random_state=0,**SET[s]).fit(X[i],y[i]/w[i],sample_weight=w[i] if v is None else w[i]*v[i])
    if k in("cv","oof"):
        f=folds(J["b"],a[5]); i=f!=a[6]; p=m(i).predict(X[~i])*w[~i]; return float(pdev(y[~i],p).sum()) if k=="cv" else p
    if a[5] is None: M=m(np.ones(len(y),bool))
    else:
        q,ix=np.unique(J["b"],return_inverse=True); c=np.random.default_rng(a[5]).multinomial(len(q),np.ones(len(q))/len(q))[ix].astype(float); M=m(c>0,c)
    return M.predict(J["Z"][:,J["cols"][cs]])*J["wz"]
def simple(tr,te,key="cell_band"):
    base=tr.y.sum()/tr.w.sum(); kl=tr[key].str.split("|").str[0]; cl={k:(g.y.sum()+.5)/(g.w.sum()+.5/base) for k,g in tr.groupby(kl)}; ce={k:(g.y.sum()+.5)/(g.w.sum()+.5/cl[k.split("|")[0]]) for k,g in tr.groupby(key)}
    return np.array([ce.get(k,cl.get(k.split("|")[0],base)) for k in te[key]])*te.w.to_numpy()
def ci(a,b,seed=991,n=2000):
    k=len(a); W=np.random.default_rng(seed).multinomial(k,np.ones(k)/k,size=n); return [round(float(v),2) for v in (100*(1-a.sum()/b.sum()),*np.percentile(100*(1-(W@a)/(W@b)),[2.5,97.5]))]
def tab(c):
    d=pd.read_parquet(D/f"{c}-x.parquet").set_index("urn"); y=pd.read_parquet(D/f"{c}-y.parquet").set_index("urn"); z=pd.read_parquet(D/f"{c}-y2425.parquet").set_index("urn"); assert d.index.is_unique and y.index.is_unique and z.index.is_unique
    cols=[k for k in d if k not in("unit","block","length_m")]; d=d.join(y); d["y2"]=z.y.reindex(d.index); d["w"]=np.where(d.unit=="segment",np.maximum(d.length_m.fillna(1),1)/1000,1.); return d,cols
def main():
    import psycopg
    S,cols=tab(SF); O,c2=tab(OAK); assert cols==c2
    with psycopg.connect("dbname=geometis") as c: ent=pd.DataFrame(c.execute("select eid,urn from gkg.entity where geofence_id=%s",(SF,)).fetchall(),columns=["eid","urn"])
    with psycopg.connect("dbname=geometis_common") as c: ln=dict(c.execute("select urn,length_m::float8 from gkg.road_segment where geofence_id=%s",(SF,)).fetchall())
    assert ent.eid.is_unique; name=ent.set_index("eid").urn; pc=pd.read_parquet(D/f"{SF}-pieces.parquet"); P("pieces",pc.kind.value_counts().to_dict(),"pieces in two units",int(pc[pc.kind=="segment"].piece.duplicated().sum()))
    G={}; raw={}
    for n in N:
        R=[]; fs=sorted((E/n).glob("f?-s?-pred.parquet"))
        for f in fs: a,b=re.match(r"f(\d)-s(\d)",f.name).groups(); R.append(pd.read_parquet(f).assign(fold=a,seed=b))
        R=pd.concat(R,ignore_index=True); raw[n]=R; P(n,"files",len(fs),"columns",list(R.columns),"rows",len(R),"each unit once per seed:",not R.duplicated(["eid","seed"]).any(),"same fold over seeds:",bool((R.groupby("eid").fold.nunique()==1).all()),"no name:",int((~R.eid.isin(name.index)).sum()))
        M=R.pivot(index="eid",columns="seed",values="mu"); M.index=M.index.map(name); M["mean"]=M.mean(axis=1); tot={}
        for col in M:
            m=M[col].to_dict(); seg=pc[pc.kind=="segment"]; v=seg.piece.map(m); L=seg.piece.map(ln); g=pd.DataFrame({"unit":seg.unit,"v":v,"have":L.where(v.notna(),0.),"L":L}).groupby("unit").sum(); cov=g.have/g.L; val=(g.v/cov)[cov>=.5]
            dj=pc[pc.kind=="dropped_junction"]; part=(dj.piece.map(m)/dj.groupby("piece").unit.transform("size")).groupby(dj.unit).sum(); val=val.add(part.reindex(val.index).fillna(0))
            it=pc[pc.kind=="intersection"]; iv=pd.Series(it.piece.map(m).to_numpy(),index=it.unit).dropna(); tot[col]=pd.concat([val,iv])
        G[n]=pd.DataFrame(tot); P(n,"units",len(G[n]),"sum",round(G[n]["mean"].sum(),1),"by kind",G[n]["mean"].groupby(S.unit.reindex(G[n].index)).sum().round(1).to_dict(),"added by dropped junctions, total",round(float(part.sum()),1))
    a,b=raw["teacher"],raw["common-full"]; P("same units in both score sets",set(a.eid)==set(b.eid),"same fold",bool((a.groupby("eid").fold.first()==b.groupby("eid").fold.first()).all()))
    if "y" in a: P("same crash labels in both",bool((a.groupby("eid").y.first()==b.groupby("eid").y.first()).all()))
    both=G["teacher"].index.intersection(G["common-full"].index); Q=S[S.index.isin(both)]; P("training units",Q.unit.value_counts().to_dict())
    for lab in ("y2","y"):   # the advantage at home, before any bridge
        B={}
        for n in N: B[n]=sum(pd.Series(pdev(d[lab].to_numpy(float),(p:=G[n]["mean"].reindex(d.index).to_numpy())*d[lab].sum()/p.sum())).groupby(d.block.to_numpy()).sum().reindex(sorted(Q.block.unique())).fillna(0) for d in (Q[Q.unit==u] for u in U))
        P("AT HOME, San Francisco, held-out scores,",{"y2":"2024-25","y":"2023-24"}[lab],"teacher vs common-full %",ci(B["teacher"].to_numpy(),B["common-full"].to_numpy()))
    J={}; np_=[i for i,c in enumerate(cols) if not c.startswith(("p50_","places"))]
    for u in U:
        d,z=Q[Q.unit==u],O[O.unit==u]; ok=[i for i,c in enumerate(cols) if d[c].notna().any()]
        t={f"{n}|{k}":G[n][k].reindex(d.index).to_numpy() for n in N for k in G[n]}; t["crashes|24-25"]=d.y2.to_numpy(float); assert all(np.isfinite(v).all() for v in t.values())
        J[u]=dict(X=d[cols].to_numpy(float),w=d.w.to_numpy(),b=d.block.to_numpy(str),t=t,Z=z[cols].to_numpy(float),wz=z.w.to_numpy(),cols={"all":ok,"noplace":[i for i in ok if i in np_]})
        P(u,"rank agreement of the two score sets",round(float(pd.Series(t["teacher|mean"]/J[u]["w"]).corr(pd.Series(t["common-full|mean"]/J[u]["w"]),method="spearman")),3),"on counts",round(float(pd.Series(t["teacher|mean"]).corr(pd.Series(t["common-full|mean"]),method="spearman")),3))
    pickle.dump(J,open(TMP+"/j.pkl","wb")); ex=ProcessPoolExecutor(7); run=lambda ts: dict(zip(ts,ex.map(task,ts,chunksize=1)))
    blocks=np.unique(np.concatenate([O[O.unit==u].block.to_numpy(str) for u in U])); ix={u:np.searchsorted(blocks,O[O.unit==u].block.to_numpy(str)) for u in U}
    def bl(pred,lab,us=U): return sum(np.bincount(ix[u],pdev(y:=O[O.unit==u][lab].to_numpy(float),pred[u]*y.sum()/pred[u].sum()),len(blocks)) for u in us)
    def both_years(tag,A,B): 
        r=[ci(bl(A,l),bl(B,l)) for l in ("y","y2")]; P(tag,"| 2023-24",r[0],"| 2024-25",r[1]); return r[0]
    ALL=range(24); F=run([("fit",u,f"{n}|mean",s,"all",None) for u in U for n in N for s in ALL]); stamp("every setting fitted")
    def tune(names,cs,sd): r=run([("cv",u,n,s,cs,sd,h) for u in U for n in names for s in ALL for h in range(5)]); return {(u,n):[sum(r["cv",u,n,s,cs,sd,h] for h in range(5)) for s in ALL] for u in U for n in names}
    nm=[f"{n}|mean" for n in N]; out=[]; first=None
    for sd in (7,301,302,303,304,305):
        t=tune(nm,"all",sd); pk={k:int(np.argmin(v)) for k,v in t.items()}; first=first or pk; A,B=({u:F["fit",u,n,pk[u,n],"all",None] for u in U} for n in nm); q=both_years(f"MAIN fold seed {sd} settings {list(pk.values())}",A,B); out.append(q[1]>0)
        if sd==7:
            A0,B0=A,B; P("deviance 2023-24",[round(float(bl(x,'y').sum()),1) for x in (A,B)],"2024-25",[round(float(bl(x,'y2').sum()),1) for x in (A,B)]); lo=[ci(bl(A,'y'),bl(B,'y'),k)[1] for k in range(50)]; P("low bound over 50 bootstrap seeds",min(lo),max(lo))
            for u in U: P("  ",u,"2023-24",ci(bl(A,"y",[u]),bl(B,"y",[u])),"2024-25",ci(bl(A,"y2",[u]),bl(B,"y2",[u])),"| unscaled totals",round(A[u].sum(),1),round(B[u].sum(),1),"crashes",int(O[O.unit==u].y.sum()),int(O[O.unit==u].y2.sum()))
            for u in U:
                for n in nm: o=np.empty(len(J[u]["w"])); f=folds(J[u]["b"],7); [o.__setitem__(f==h,task(("oof",u,n,pk[u,n],"all",7,h))) for h in range(5)]; P("   how well the bridge copies its teacher in San Francisco,",u,n,"rank",round(float(pd.Series(o/J[u]["w"]).corr(pd.Series(J[u]["t"][n]/J[u]["w"]),method="spearman")),3))
        stamp("tuning")
    P("verdict 'step 2 runs' under fold seeds",out)
    P("SAME SETTING FOR BOTH BRIDGES AND BOTH KINDS, 2023-24:"); w=[]
    for s in ALL: q=[ci(bl({u:F["fit",u,nm[0],s,"all",None] for u in U},l),bl({u:F["fit",u,nm[1],s,"all",None] for u in U},l)) for l in ("y","y2")]; w.append(q[0]); P("  ",s,q)
    P("settings with low bound above zero",sum(q[1]>0 for q in w),"of 24; points",min(q[0] for q in w),max(q[0] for q in w)); stamp("settings")
    X=run([("fit",u,f"{n}|{k}",first[u,f"{n}|mean"],"all",None) for u in U for n in N for k in "12345"]); P("BY TEACHER TRAINING SEED (settings of the main run)")
    for k in "12345": both_years("  "+k,*({u:X["fit",u,f"{n}|{k}",first[u,f"{n}|mean"],"all",None] for u in U} for n in N))
    K=40; X=run([("fit",u,n,first[u,n],"all",k) for u in U for n in nm for k in range(K)]); r=[]; bl0=[]
    for k in range(K): A,B=({u:X["fit",u,n,first[u,n],"all",k] for u in U} for n in nm); a,b=bl(A,"y"),bl(B,"y"); r.append(100*(1-a.sum()/b.sum())); g=np.random.default_rng(k).multinomial(len(a),np.ones(len(a))/len(a),size=200); bl0.append(100*(1-(g@a)/(g@b)))
    P("SAN FRANCISCO'S BLOCKS RESAMPLED, both bridges refitted",K,"times, 2023-24: point median",round(np.median(r),2),"2.5/97.5",np.percentile(r,[2.5,97.5]).round(2).tolist(),"| with Oakland's blocks resampled too",np.percentile(np.concatenate(bl0),[2.5,97.5]).round(2).tolist()); stamp("resampling")
    t=tune(nm,"noplace",7); pk={k:int(np.argmin(v)) for k,v in t.items()}; X=run([("fit",u,n,pk[u,n],"noplace",None) for u in U for n in nm]); both_years("WITHOUT PLACE ATTRIBUTES",*({u:X["fit",u,n,pk[u,n],"noplace",None] for u in U} for n in nm))
    c="crashes|24-25"; t=tune([c],"all",7); pk={k:int(np.argmin(v)) for k,v in t.items()}; X=run([("fit",u,c,pk[u,c],"all",None) for u in U]); low={u:X["fit",u,c,pk[u,c],"all",None] for u in U}
    rt={u:simple(Q[Q.unit==u].assign(y=lambda d:d.y2),O[O.unit==u]) for u in U}
    both_years("teacher bridge vs San Francisco's model learned from crashes",A0,low); both_years("teacher bridge vs San Francisco's simple rates",A0,rt); both_years("common-full bridge vs San Francisco's model learned from crashes",B0,low)
    for l in ("y","y2"):
        ow={}
        for u in U: d=O[O.unit==u].assign(y=lambda q:q[l]); f=folds(d.block.to_numpy(str),20261231); p=np.empty(len(d)); [p.__setitem__(f==h,simple(d[f!=h],d[f==h])) for h in range(5)]; ow[u]=p
        P("teacher bridge vs Oakland's own simple rates",l,ci(bl(A0,l),bl(ow,l)))
    f=D/"distill-check.json"
    if f.exists(): r=json.load(open(f)); P("THEIRS",json.dumps({k:v for k,v in r.items() if k!="units"}))
    stamp("done")
if __name__=="__main__": main()
PY
~/geometis-venv/bin/python -I $T/recount713b.py
