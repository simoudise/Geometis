"""Job 456: which unknown inputs make the two bounds of low-stress connectivity differ (diagnostic; stores nothing).
Runs the whole city with one input group at a time at its highest stress and the rest at their lowest."""
import json, time
import numpy as np, pandas as pd
from relations import lowstress as L
from relations.build import Q, log

seg, nodes, paths = L.load_network()
cross = L.crossing_stress(seg, nodes)
pop, jobs = L.load_od(nodes)
dest = jobs.groupby("node").jobs.sum()
out = {}
# what the unknown segments are
unk = seg[(seg.lo != seg.hi)]
out["bounded_or_unknown_segments_by_class"] = unk.assign(k=unk.cls.fillna("-") + "/" + unk["sub"].fillna("-"), u=(unk.lo == 1) & (unk.hi == 4)) \
    .groupby(["k", "u"]).agg(n=("l", "size"), km=("l", lambda x: round(x.sum() / 1000))).reset_index().values.tolist()
out["unknown_inputs"] = dict(mph_missing=int(seg.mph.isna().sum()), lanes_missing=int(seg.lanes.isna().sum()),
                             both_missing=int((seg.mph.isna() & seg.lanes.isna()).sum()))
# crossing nodes whose bound differs: share where an unknown incident segment is a service road or alley
t = seg.copy(); t["t7"] = [L.table7(m, l) for m, l in zip(t.mph, t.lanes)]
inc = pd.concat([t[["a", "t7", "cls"]].rename(columns={"a": "n"}), t[["b", "t7", "cls"]].rename(columns={"b": "n"})])
und = cross[(cross.deg >= 3) & (cross.lo != cross.hi)].index
x = inc[inc.n.isin(und) & inc.t7.isna()]
out["crossing_unknown_nodes"] = len(und)
out["crossing_unknown_nodes_only_service_unknown"] = int(x.groupby("n").cls.apply(lambda s: set(s) <= {"service", "unknown"}).sum())
def city(seg_, cross_, paths_, bound_paths):
    net = L.build_graphs(seg_, nodes, paths_ if bound_paths == "lowest" else paths_[paths_.hw == "cycleway"], cross_, "lowest")
    S2, S4 = L.access(net, pop.node.unique(), dest)
    b = pop.assign(w2=pop["pop"] * pop.node.map(S2), w4=pop["pop"] * pop.node.map(S4))
    g = b.groupby("tract")[["w2", "w4"]].sum(); g["ra"] = g.w2 / g.w4
    return round(float(b.w2.sum() / b.w4.sum()), 4), g.ra
hi_seg = seg.assign(lo=seg.hi)
hi_cross = cross.assign(lo=cross.hi)
nonserv = seg.cls.isin(["service", "unknown"])
hi_seg_streets = seg.assign(lo=np.where(nonserv, seg.lo, seg.hi))
variants = {"all lowest": (seg, cross, "lowest"), "segments highest": (hi_seg, cross, "lowest"),
            "streets highest (service and unknown class at lowest)": (hi_seg_streets, cross, "lowest"),
            "crossings highest": (seg, hi_cross, "lowest"), "paths highest": (seg, cross, "highest"),
            "all highest": (hi_seg, hi_cross, "highest")}
res = {}
for k, (s_, c_, p_) in variants.items():
    t0 = time.time(); ra, g = city(s_, c_, paths, p_)
    res[k] = dict(city_ra=ra, tract_median=round(float(g.median()), 4), seconds=round(time.time() - t0, 1))
out["variants"] = res
log(step="decomp", **out)
