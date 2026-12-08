"""Job 458: low-stress connectivity bounds if service roads, alleys and unknown-class segments WITHOUT speed or lane
data took a default of 2 lanes at 25 mph (a proposal for Evangelos; not approved; stores nothing). With that default,
MTI Report 11-19 Table 4 (mixed traffic, fewer than 3 lanes, up to 25 mph) gives stress 1, or 1-2 where centerline
marking is unknown, and Table 7 gives crossing stress 1."""
import json, time
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from relations import lowstress as L
from relations.build import log

seg, nodes, paths = L.load_network()
svc = seg.cls.isin(["service", "unknown"]) & seg.mph.isna() & seg.lanes.isna()
seg_d = seg.copy()
seg_d.loc[svc, ["mph", "lanes"]] = [25.0, 2]
seg_d.loc[svc & (seg_d.lo == 1) & (seg_d.hi == 4), ["lo", "hi"]] = [1, 2]   # Table 4 row <=25 mph, col <=3 lanes: (1, 2)
cross = L.crossing_stress(seg_d, nodes)
pop, jobs = L.load_od(nodes)
dest = jobs.groupby("node").jobs.sum()
res = dict(defaulted_segments=int(svc.sum()), defaulted_km=round(float(seg.loc[svc, "l"].sum()) / 1000),
           crossing_undetermined=int(((cross.deg >= 3) & (cross.lo != cross.hi)).sum()))
tr = {}
for bound in ("lowest", "highest"):
    net = L.build_graphs(seg_d, nodes, paths, cross, bound)
    S2, S4 = L.access(net, pop.node.unique(), dest)
    b = pop.assign(w2=pop["pop"] * pop.node.map(S2), w4=pop["pop"] * pop.node.map(S4))
    g = b.groupby("tract")[["pop", "w2", "w4"]].sum(); g["ra"] = g.w2 / g.w4; g["gc2"] = g.w2 / g["pop"]
    tr[bound] = g
    res[f"city_{bound}"] = dict(ra=round(float(b.w2.sum() / b.w4.sum()), 4), gc2=round(float(b.w2.sum() / b["pop"].sum())))
    res[f"tract_ra_{bound}"] = [round(float(g.ra.quantile(q)), 4) for q in (.1, .5, .9)]
gap = tr["lowest"].ra - tr["highest"].ra
res["tracts"] = len(gap); res["gap_p10_p50_p90"] = [round(float(gap.quantile(q)), 4) for q in (.1, .5, .9)]
res["tracts_gap_over_0_3"] = int((gap > 0.3).sum()); res["drop_rule_met"] = bool((gap > 0.3).sum() > len(gap) / 2)
sh = L.bikeway_share(gap.index).reindex(gap.index)
for k in ("lowest", "highest"):
    ok = sh.notna() & tr[k].ra.notna()
    r = spearmanr(sh[ok], tr[k].ra[ok]); res[f"spearman_ra_{k}_vs_class_I_IV"] = [round(float(r.correlation), 3), int(ok.sum())]
log(step="service_default_variant", **res)
