#!/bin/bash
# 682, was 681 (build chat): how much training area is left when validation blocks inside the source area get a 1 km inner buffer. Reads no crash label; unit counts only. Also lists the saved stage 0 predictions.
~/geometis-venv/bin/python -I - <<'P' || exit 1
import os,numpy as np,pandas as pd
D=os.path.expanduser("~/geometis-data/stage0/"); f=D+"city/t1-crash-b0.parquet"
u=pd.read_parquet(f,columns=["eid","unit","block","rc","length_m"]+[f"{a}_{k}" for a in ("role","cv") for k in range(5)])
u[["i","j"]]=u.block.str.split("_",expand=True).astype(int); blocks=u.groupby("block")[["i","j"]].first()
print("city blocks",len(blocks),"units per block",u.groupby("block").size().describe().round(0).to_dict())
def ring(v):
    s=set(map(tuple,blocks.loc[sorted(v)].to_numpy())); return {b for b,(i,j) in blocks.iterrows() if b not in v and any((i+a,j+c) in s for a in (-1,0,1) for c in (-1,0,1))}
for k in range(5):
    s=u[u[f"role_{k}"]==0]; n=s.groupby("block").size(); print("fold",k,"source units",len(s),"blocks",len(n))
    for name,share in (("compact",.10),("compact",.15),("compact",.20),("random",.10),("random",.20)):
        out=[]
        for seed in range(1,6):
            r=np.random.default_rng([20261227,k,seed]); c=blocks.loc[n.index]
            if name=="compact":
                z=c.iloc[r.integers(len(c))]; o=(((c-z)**2).sum(axis=1)).sort_values(kind="stable").index
            else: o=c.index[r.permutation(len(c))]
            v=set(o[:int(np.searchsorted(n.loc[o].cumsum(),share*len(s)))+1]); q=ring(v); m=s.block.isin(v); t=~m&~s.block.isin(q)
            out.append((len(v),m.sum()/len(s),t.sum()/len(s),(s.unit[m]=="segment").sum(),(s.unit[m]=="intersection").sum()))
        print("  ",name,share,"blocks, validation share, training share left, streets, intersections (min and max over 5 draws):",[f"{min(x):.2f}-{max(x):.2f}" for x in zip(*out)])
for d in ("eval-t1","eval-t1-city"):
    for n in sorted(os.listdir(D+d)): print(d,n,len([x for x in os.listdir(D+d+"/"+n) if x.endswith("pred.parquet")]) if os.path.isdir(D+d+"/"+n) else "")
print([x for x in sorted(os.listdir(D+"features")) if "t1" in x])
P
