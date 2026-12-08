"""Diagnostics for design 3.4 (low-stress connectivity), December 8, 2026, after Evangelos's 11:04 answers. Stores nothing.

python -m relations.lowstress_diag      (from 07-gkg-builder/, on the Mac mini, through the job runner)

Part 1, statutory speed defaults for segments without speed or lane data (options for Evangelos, not approved):
  A: alleys (OSM service=alley) at 15 mph, the prima facie limit on any alley (California Vehicle Code 22352(a)(3)).
  B: A, plus other service roads and unknown-class segments at 25 mph, the prima facie limit in business and residence
     districts (CVC 22352(b)(1)).
  Lanes: MTI Report 11-19 Table 4 (mixed traffic) and Table 7 (crossings) give the same level for 1, 2 or 3 lanes, so
  both options assume only "at most 3 lanes" (entered as 2). Table 4 at 25 mph or less with at most 3 lanes gives
  level 1 or 2 (centerline marking unknown), as relations/comfort.py does for other streets.
  Reported for the strict rule and for A and B: city relative accessibility at both bounds, tract gap distribution,
  the drop rule (gap > 0.3 in more than half the tracts) and the sanity check (Spearman with Class I/IV share).
Part 2, the failed sanity check, on the lowest bound (unknown inputs at their lowest stress; no default changes it):
  (a) how Class I/IV share is distributed over tracts;
  (b) counterfactual: every Class I/IV designation removed (those segments rated as mixed traffic or Class II from
      their stored inputs, exactly as comfort.py would without the bikeway); per-tract change in relative accessibility
      and its Spearman correlation with Class I/IV share;
  (c) Spearman correlation of relative accessibility with Class I/IV share after removing, by rank regression, the
      tract's distance to the Financial District/South Beach tracts (the business district fixed on 2026-11-30) and its
      share of street length on arterials (trunk, primary, secondary).
"""
import json, time
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, rankdata

from relations import lowstress as L
from relations.build import Q, log

G = L.G
FIDI = ["06075010500", "06075011700"] + [f"0607506150{i}" for i in range(1, 9)]


def lts_mixed(mph, lanes, oneway, bw, sub):
    """MTI 11-19 Tables 2-4 as in relations/comfort.py step lts, for the given bikeway set (no Class I/IV handling)."""
    if mph is None or lanes is None or (isinstance(mph, float) and np.isnan(mph)):
        return None, None
    if "II" in bw:
        per_dir = lanes if oneway else max(1, lanes // 2)
        w_lo = 1 if per_dir == 1 else 2 if per_dir == 2 else 3
        w_hi = 1 if per_dir == 1 else 3
        s_lo = 1 if mph <= 30 else 3 if mph <= 35 else 4
        s_hi = 1 if mph <= 25 else 2 if mph <= 30 else 3 if mph <= 35 else 4
        return max(w_lo, s_lo), max(w_hi, s_hi)
    col = 0 if lanes <= 3 else 1 if lanes <= 5 else 2
    row = 0 if mph <= 25 else 1 if mph <= 30 else 2
    t4 = [[(1, 2), (3, 3), (4, 4)], [(2, 3), (4, 4), (4, 4)], [(4, 4), (4, 4), (4, 4)]][row][col]
    if t4[0] != t4[1] and sub == "residential" and lanes < 3:
        return t4[0], t4[0]
    return t4


def tract_ra(seg, nodes, paths, pop, dest, bound):
    cross = L.crossing_stress(seg, nodes)
    net = L.build_graphs(seg, nodes, paths, cross, bound)
    S2, S4 = L.access(net, pop.node.unique(), dest)
    b = pop.assign(w2=pop["pop"] * pop.node.map(S2), w4=pop["pop"] * pop.node.map(S4))
    g = b.groupby("tract")[["pop", "w2", "w4"]].sum()
    g["ra"] = g.w2 / g.w4
    return g, round(float(b.w2.sum() / b.w4.sum()), 4)


def summarize(lo, hi, share):
    gap = lo.ra - hi.ra
    out = dict(tract_gap_p10_p50_p90=[round(float(gap.quantile(q)), 3) for q in (.1, .5, .9)],
               tracts_gap_over_0_3=int((gap > 0.3).sum()), tracts=len(gap), drop_rule_met=bool((gap > 0.3).sum() > len(gap) / 2))
    for k, g in (("lowest", lo), ("highest", hi)):
        ok = share.reindex(g.index).notna()
        r = spearmanr(share.reindex(g.index)[ok], g.ra[ok])
        out[f"spearman_{k}"] = round(float(r.correlation), 3)
    return out


def resid_rank(y, X):
    """Residual of rank(y) after least squares on the ranks of the columns of X."""
    ry = rankdata(y)
    A = np.column_stack([np.ones(len(y))] + [rankdata(c) for c in X.T])
    beta, *_ = np.linalg.lstsq(A, ry, rcond=None)
    return ry - A @ beta


def main():
    t0 = time.time()
    seg, nodes, paths = L.load_network()
    extra = pd.DataFrame(Q(f"""select s.urn, (s.lts_inputs->>'oneway')::boolean, coalesce(a.bikeway_classes, '{{}}'::text[])
                               from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                               left join gkg.segment_city_attr a on a.seg_eid=e.eid where s.geofence_id='{G}' and s.in_core"""),
                         columns=["urn", "oneway", "bw"])
    seg = seg.merge(extra, on="urn", how="left")
    seg["bw"] = seg.bw.apply(lambda v: set(v) if isinstance(v, (list, tuple)) else set())
    pop, jobs = L.load_od(nodes)
    dest = jobs.groupby("node").jobs.sum()
    share = L.bikeway_share(None)
    res = {"rows_without_speed_or_lanes": {}}

    def with_default(base, mask, mph):
        s = base.copy()
        s.loc[mask, "mph"] = float(mph); s.loc[mask, "lanes"] = 2
        unk = mask & (s.lo == 1) & (s.hi == 4)
        s.loc[unk, ["lo", "hi"]] = [1, 2]
        return s
    nodata = seg.mph.isna() & seg.lanes.isna()
    alley = nodata & (seg["sub"] == "alley")
    other = nodata & seg.cls.isin(["service", "unknown"]) & ~(seg["sub"] == "alley")
    res["rows_without_speed_or_lanes"] = dict(alley=int(alley.sum()), alley_km=round(float(seg.loc[alley, "l"].sum()) / 1000),
                                               other_service_or_unknown=int(other.sum()), other_km=round(float(seg.loc[other, "l"].sum()) / 1000),
                                               streets=int((nodata & ~alley & ~other).sum()))
    variants = {"strict": seg, "A_alleys_15mph": with_default(seg, alley, 15),
                "B_alleys_15mph_other_service_25mph": with_default(with_default(seg, alley, 15), other, 25)}
    lows = {}
    for name, s in variants.items():
        tv = time.time()
        lo, city_lo = tract_ra(s, nodes, paths, pop, dest, "lowest")
        hi, city_hi = tract_ra(s, nodes, paths, pop, dest, "highest")
        lows[name] = lo
        res[name] = dict(city_ra_lowest=city_lo, city_ra_highest=city_hi, **summarize(lo, hi, share), seconds=round(time.time() - tv, 1))

    # Part 2 on the lowest bound (identical across variants: unknown inputs at lowest stress already).
    lo = lows["strict"]
    sh = share.reindex(lo.index).fillna(0)
    res["class_I_IV_share"] = dict(tracts=len(sh), tracts_with_any=int((sh > 0).sum()),
                                   p50=round(float(sh.median()), 4), p90=round(float(sh.quantile(.9)), 4), max=round(float(sh.max()), 4))
    prot = seg.bw.apply(lambda b: bool(b & {"I", "IV"}))
    s_np = seg.copy()
    new = [lts_mixed(m, l, o, b - {"I", "IV"}, c) for m, l, o, b, c in zip(seg.mph, seg.lanes, seg.oneway, seg.bw, seg.cls)]
    s_np["lo"] = [n[0] if p and n[0] is not None else (1 if p else lo_) for n, p, lo_ in zip(new, prot, seg.lo)]
    s_np["hi"] = [n[1] if p and n[1] is not None else (4 if p else hi_) for n, p, hi_ in zip(new, prot, seg.hi)]
    lo_np, city_np = tract_ra(s_np, nodes, paths, pop, dest, "lowest")
    d = (lo.ra - lo_np.ra).reindex(lo.index)
    r = spearmanr(sh, d)
    top = sh >= sh.quantile(.9)
    res["counterfactual_no_class_I_IV"] = dict(protected_segments=int(prot.sum()), protected_km=round(float(seg.loc[prot, "l"].sum()) / 1000),
                                               city_ra_lowest_with=res["strict"]["city_ra_lowest"], city_ra_lowest_without=city_np,
                                               tract_change_p50=round(float(d.median()), 4), tract_change_p90=round(float(d.quantile(.9)), 4),
                                               spearman_change_vs_share=round(float(r.correlation), 3),
                                               mean_change_top10pct_share=round(float(d[top].mean()), 4),
                                               mean_change_other=round(float(d[~top].mean()), 4))
    cen = pd.DataFrame(Q(f"""select c.geoid, ST_X(ST_Transform(ST_Centroid(c.geom), 26910)), ST_Y(ST_Transform(ST_Centroid(c.geom), 26910))
                             from gkg.census_tract c where c.geofence_id='{G}'"""), columns=["tract", "x", "y"]).set_index("tract")
    fx, fy = cen.loc[cen.index.isin(FIDI), ["x", "y"]].mean()
    dist = np.hypot(cen.x - fx, cen.y - fy).reindex(lo.index)
    art = pd.DataFrame(Q(f"""select substr(c.geoid, 1, 11), sum(s.length_m) filter (where s.road_classification in ('trunk','primary','secondary')) / sum(s.length_m)
                             from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                             join gkg.edge x on x.subj=e.eid and x.rid=(select rid from gkg.relation_type where curie='uko:withinCensusTract')
                             join gkg.entity te on te.eid=x.obj join gkg.census_tract c on c.geofence_id=te.geofence_id and c.urn=te.urn
                             where s.geofence_id='{G}' and s.in_core group by 1"""), columns=["tract", "art"]).set_index("tract").art.astype(float)
    art = art.reindex(lo.index)
    ok = dist.notna() & art.notna() & lo.ra.notna()
    X = np.column_stack([dist[ok].values, art[ok].values])
    rp = spearmanr(resid_rank(lo.ra[ok].values, X), resid_rank(sh[ok].values, X))
    res["partial"] = dict(n=int(ok.sum()), spearman_raw=round(float(spearmanr(sh[ok], lo.ra[ok]).correlation), 3),
                          spearman_partial_dist_arterial=round(float(rp.correlation), 3),
                          spearman_share_vs_distance=round(float(spearmanr(sh[ok], dist[ok]).correlation), 3),
                          spearman_share_vs_arterial=round(float(spearmanr(sh[ok], art[ok]).correlation), 3),
                          spearman_ra_vs_distance=round(float(spearmanr(lo.ra[ok], dist[ok]).correlation), 3),
                          spearman_ra_vs_arterial=round(float(spearmanr(lo.ra[ok], art[ok]).correlation), 3))
    res["seconds"] = round(time.time() - t0, 1)
    L.OUT.mkdir(parents=True, exist_ok=True)
    (L.OUT / f"lowstress-diag-{L.TODAY}.json").write_text(json.dumps(res, indent=1, default=str))
    log(step="lowstress_diag", **res)


if __name__ == "__main__":
    main()
