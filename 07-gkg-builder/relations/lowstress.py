"""Low-stress bicycle connectivity per census tract (design 3.4 of docs/derived-attributes-design-2026-12-08.md).

python -m relations.lowstress sample|full|store|check      (from 07-gkg-builder/, on the Mac mini, through the job runner)

Approved by Evangelos on 2026-12-08: design 07:59; 08:27 "Use the propensity form"; 08:30 "proceed with 3.4".
Public data only; reads no trip table.

Measure (Furth, Putta and Moser 2018, Journal of Transport and Land Use 11(1) 815-831, doi:10.5198/jtlu.2018.1159):
- Equation 3, propensity p(L_ijk, L_ij4): with L1 = min(L_crit, L_ij4 * d1), L2 = L_ij4 * d2, L3 = L_ij4 * d3,
  p = 1 if L <= L1; exp(-alpha (L - L1)) if L1 <= L <= L2; exp(-alpha (L - L1)) (L3 - L) / (L3 - L2) if L2 <= L <= L3;
  0 if L > L3. Parameters as in the paper's case study: L_crit 4 mi, alpha 0.231 per mile, d1 1.2 (Figure 1 caption),
  d2 1.333, d3 2.0. L_ij4 is the shortest distance with every road except freeways allowed.
- Equation 4: GC_k = sum_i sum_j p O_i D_j / sum_i O_i, here with i over the residents' census blocks of one tract
  (O = 2020 population) and j over every San Francisco workplace block (D = LODES 2024 jobs, all jobs C000).
- Relative accessibility (p. 829) = GC_2 / GC_4.
Network (rules chosen for this module; flagged for Evangelos with the sample results):
- Road segments in the San Francisco core, except motorways and their ramps, tracks, driveways and parking aisles.
  Segment stress: gkg.road_segment level_of_traffic_stress, or lts_low and lts_high (relations/comfort.py, MTI Report
  11-19 Tables 2-4); a segment without stress inputs counts 1 to 4.
- Off-street paths from the pedestrian layer: OSM highway=cycleway counts as stress 1; OSM highway=path (bicycle
  access unknown: the stored OSM tags do not keep the bicycle key) counts as stress 1 when unknown inputs are at their
  lowest and is left out when they are at their highest. Footways, sidewalks, steps and crosswalks are left out
  (adults may not ride on San Francisco sidewalks). The pedestrian layer shares no nodes with the road layer, so each
  path endpoint joins the nearest road node within PATH_LINK_M (straight-line link of that length).
- Crossing stress at each road node with three or more road segments: 1 where a signal controls the node
  (gkg.node_city_attr, SFMTA and Caltrans signals); otherwise the highest MTI Report 11-19 Table 7 level (unsignalized,
  no median refuge) over the node's road segments, from each segment's speed limit and total lanes; a segment with an
  unknown speed or lane count counts 1 to 4. Table 8 (median refuge) and the intersection-approach criteria (Tables
  5-6) are not applied: the graph has no median or turn-lane data. The node value (stored as uko:crossingTrafficStress)
  is the highest over all the node's segments. Routing uses the crossing itself: a route at stress level 2 that passes
  through an unsignalized node with three or more road segments from segment e1 to segment e2 crosses the node's other
  road segments whose street name differs from both e1's and e2's (an unnamed segment counts as its own street); the
  pass is allowed when Table 7 gives level 2 or lower for every crossed segment. Routes may start or end at any node.
  The low-stress graph is therefore built on directed segments (one state per segment and direction) with a source and
  a sink vertex per road node. Limit: at a T where a high-stress street ends and a low-stress street continues, the
  continuing route counts as crossing the high-stress street.
- Routes ignore one-way rules (undirected network), as in Tests 1 and 2.
- Each census block's population and jobs sit at the road node nearest its centroid (the paper splits each block over
  the intersection nodes within 20 m of the block polygon; the graph holds block centroids only).
- Workplaces outside San Francisco are not destinations (the GKG covers San Francisco).
Bounds: everything is computed twice, with unknown inputs at their lowest stress ("lowest") and at their highest
("highest").
Sample (step sample): 20 tracts drawn with seed 20261208 among tracts with residents; logs the run time and the
projected full cost, and stores nothing.
"""
import json, math, sys, time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from relations.build import X, Q, log

G = "us-ca-san-francisco"
TODAY = date.today().isoformat()
OUT = Path.home() / "Geometis-mini" / "work" / "gkg-full"
MI = 1609.344
L_CRIT, ALPHA, D1, D2, D3 = 4.0, 0.231, 1.2, 1.333, 2.0     # miles, per mile, detour factors
K = 2                                                        # low-stress threshold (LTS 2)
PATH_LINK_M = 15.0
SAMPLE_N, SAMPLE_SEED = 20, 20261208
EXCLUDE = "coalesce(s.road_classification,'') not in ('motorway','track') and coalesce(s.subclass,'') not in ('driveway','parking_aisle')"


def propensity(L, L4):
    """Furth, Putta and Moser (2018) equation 3; L and L4 in miles (arrays of the same shape)."""
    L = np.asarray(L, float); L4 = np.asarray(L4, float)
    L1 = np.minimum(L_CRIT, L4 * D1); L2 = L4 * D2; L3 = L4 * D3
    p = np.zeros_like(L)
    with np.errstate(invalid="ignore", over="ignore", divide="ignore"):
        e = np.exp(-ALPHA * np.clip(L - L1, 0, None))
        p = np.where(L <= L1, 1.0, p)
        p = np.where((L > L1) & (L <= L2), e, p)
        mid = (L > L2) & (L <= L3) & (L3 > L2)
        p = np.where(mid, e * (L3 - L) / np.where(L3 > L2, L3 - L2, 1.0), p)
    p[~np.isfinite(L) | ~np.isfinite(L4)] = 0.0
    return p


def table7(mph, lanes):
    """MTI Report 11-19 Table 7 (unsignalized crossing, no median refuge); None when an input is unknown."""
    if mph is None or lanes is None or (isinstance(mph, float) and math.isnan(mph)):
        return None
    col = 0 if lanes <= 3 else 1 if lanes <= 5 else 2
    row = 0 if mph <= 30 else 1 if mph <= 35 else 2
    return [[1, 2, 4], [2, 3, 4], [3, 4, 4]][row][col]


def load_network():
    seg = pd.DataFrame(Q(f"""select s.urn, s.from_node, s.to_node, s.length_m, s.lts_low, s.lts_high,
                               (s.lts_inputs->>'speed_mph')::float, (s.lts_inputs->>'lanes_total')::int, s.road_classification, s.subclass,
                               coalesce(nullif(s.name, ''), 'unnamed:' || s.urn)
                             from gkg.road_segment s where s.geofence_id='{G}' and s.in_core and s.length_m > 0 and {EXCLUDE}
                               and not (coalesce(s.subclass,'')='link' and coalesce(s.road_classification,'')='motorway')"""),
                       columns=["urn", "a", "b", "l", "lo", "hi", "mph", "lanes", "cls", "sub", "name"])
    seg["lo"] = seg.lo.fillna(1).astype(int); seg["hi"] = seg.hi.fillna(4).astype(int)
    nodes = pd.DataFrame(Q(f"""select n.urn, ST_X(ST_Transform(n.geom, 26910)), ST_Y(ST_Transform(n.geom, 26910)), e.eid
                               from gkg.intersection_node n join gkg.entity e on e.geofence_id=n.geofence_id and e.urn=n.urn
                               where n.geofence_id='{G}'"""), columns=["urn", "x", "y", "eid"])
    used = pd.unique(pd.concat([seg.a, seg.b]))
    nodes = nodes[nodes.urn.isin(used)].reset_index(drop=True)
    sig = {r[0] for r in Q("select node_eid from gkg.node_city_attr where signal_type is not null")}
    nodes["signal"] = nodes.eid.isin(sig)
    paths = pd.DataFrame(Q(f"""select p.urn, p.from_node, p.to_node, p.length_m, w.tags->>'highway',
                                 ST_X(ST_Transform(ST_StartPoint(ST_LineMerge(p.geom)), 26910)), ST_Y(ST_Transform(ST_StartPoint(ST_LineMerge(p.geom)), 26910)),
                                 ST_X(ST_Transform(ST_EndPoint(ST_LineMerge(p.geom)), 26910)), ST_Y(ST_Transform(ST_EndPoint(ST_LineMerge(p.geom)), 26910))
                               from gkg.pedestrian_edge p join gkg.osm_crosswalk x on x.geofence_id=p.geofence_id and x.segment_urn=p.urn
                               join gkg_comfortwork.osm_way_tags w on w.way_id=x.osm_way_id
                               where p.geofence_id='{G}' and p.in_core and p.length_m > 0 and p.subclass is null
                                 and w.tags->>'highway' in ('cycleway','path')"""),
                         columns=["urn", "a", "b", "l", "hw", "ax", "ay", "bx", "by"]).drop_duplicates("urn")
    return seg, nodes, paths


def crossing_stress(seg, nodes):
    """(lo, hi) crossing stress per road node with three or more road segments; signal -> 1."""
    t = seg.copy()
    t["t7"] = [table7(m, l) for m, l in zip(t.mph, t.lanes)]
    inc = pd.concat([t[["a", "t7"]].rename(columns={"a": "n"}), t[["b", "t7"]].rename(columns={"b": "n"})])
    deg = inc.groupby("n").size()
    lo = inc.assign(v=inc.t7.fillna(1)).groupby("n").v.max()
    hi = inc.assign(v=inc.t7.fillna(4)).groupby("n").v.max()
    c = pd.DataFrame({"deg": deg, "lo": lo, "hi": hi})
    c.loc[c.deg < 3, ["lo", "hi"]] = 1
    sig = set(nodes.loc[nodes.signal, "urn"])
    c.loc[c.index.isin(sig), ["lo", "hi"]] = 1
    return c.astype(int)


def build_graphs(seg, nodes, paths, cross, bound):
    """Graphs for one bound. g4: undirected node graph of every allowed edge (all roads except freeways, plus paths).
    g2: directed graph on segment states for routes at stress level K or lower, with crossing checks at nodes.
    Vertex layout of g2: 0..2E-1 segment states (2e = a->b, 2e+1 = b->a); then a source and a sink per road node."""
    col = "lo" if bound == "lowest" else "hi"
    idx = {u: i for i, u in enumerate(nodes.urn)}
    n_road = len(nodes)
    use_p = paths if bound == "lowest" else paths[paths.hw == "cycleway"]
    pnodes = pd.unique(pd.concat([use_p.a, use_p.b]))
    pidx = {u: n_road + i for i, u in enumerate(pnodes)}
    pxy = {}
    for r in use_p.itertuples():
        pxy[r.a] = (r.ax, r.ay); pxy[r.b] = (r.bx, r.by)
    tree = cKDTree(nodes[["x", "y"]].values)
    links = []
    for u in pnodes:
        d, j = tree.query(pxy[u])
        if d <= PATH_LINK_M:
            links.append((pidx[u], j, d))
    N = n_road + len(pnodes)

    def csr(a, b, w, n, directed=False):
        """CSR matrix keeping the shortest of parallel arcs; self-loops dropped; undirected unless directed."""
        a = np.asarray(a, int); b = np.asarray(b, int); w = np.maximum(np.asarray(w, float), 0.01)  # scipy reads 0 as no edge
        keep = a != b
        a, b, w = a[keep], b[keep], w[keep]
        if not directed:
            a, b = np.minimum(a, b), np.maximum(a, b)
        order = np.lexsort((w, b, a))
        a, b, w = a[order], b[order], w[order]
        first = np.r_[True, (a[1:] != a[:-1]) | (b[1:] != b[:-1])]
        a, b, w = a[first], b[first], w[first]
        if not directed:
            a, b, w = np.r_[a, b], np.r_[b, a], np.r_[w, w]
        return csr_matrix((w, (a, b)), shape=(n, n))

    ra = seg.a.map(idx).values; rb = seg.b.map(idx).values; rl = seg.l.values.astype(float)
    pa = use_p.a.map(pidx).values; pb = use_p.b.map(pidx).values; pl = use_p.l.values.astype(float)
    la = np.array([x[0] for x in links], int); lb = np.array([x[1] for x in links], int); ll = np.array([x[2] for x in links], float)
    g4 = csr(np.r_[ra, pa, la], np.r_[rb, pb, lb], np.r_[rl, pl, ll], N)

    # Crossing levels per road segment (Table 7), at this bound; unknown -> 1 (lowest) or 4 (highest).
    t7 = np.array([table7(m, l) for m, l in zip(seg.mph, seg.lanes)], dtype=object)
    t7 = np.array([(1 if bound == "lowest" else 4) if v is None else v for v in t7], int)
    # Incident road legs per node (all road segments, low stress or not): (segment index, name, t7).
    legs = {}
    for k, (a, b) in enumerate(zip(ra, rb)):
        legs.setdefault(a, []).append(k); legs.setdefault(b, []).append(k)
    sig = set(np.nonzero(nodes.signal.values)[0])
    names = seg.name.values
    # Low-stress edges of g2: road segments at stress <= K, paths and links (stress 1). Edge attributes for turns.
    ok = seg[col].values <= K
    e_a = np.r_[ra[ok], pa, la].astype(int); e_b = np.r_[rb[ok], pb, lb].astype(int); e_l = np.r_[rl[ok], pl, ll]
    e_seg = np.r_[np.nonzero(ok)[0], np.full(len(pa) + len(la), -1)]             # road segment index or -1
    e_name = np.r_[names[ok], np.array([f"path:{i}" for i in range(len(pa) + len(la))], dtype=object)]
    E = len(e_a)
    S0 = 2 * E                       # sources S_v = S0 + v, sinks T_v = S0 + n_road + v
    A, B, W = [], [], []
    # source -> outgoing state; incoming state -> sink
    out_states, in_states = {}, {}
    for e in range(E):
        out_states.setdefault(e_a[e], []).append((2 * e, e)); in_states.setdefault(e_b[e], []).append((2 * e, e))
        out_states.setdefault(e_b[e], []).append((2 * e + 1, e)); in_states.setdefault(e_a[e], []).append((2 * e + 1, e))
    for v in range(n_road):
        for st, e in out_states.get(v, []):
            A.append(S0 + v); B.append(st); W.append(e_l[e])
        for st, e in in_states.get(v, []):
            A.append(st); B.append(S0 + n_road + v); W.append(0.01)
    turns_blocked = 0
    for v, ins in in_states.items():
        outs = out_states.get(v, [])
        check = v < n_road and v not in sig and len(legs.get(v, [])) >= 3
        for st_in, e1 in ins:
            for st_out, e2 in outs:
                if e1 == e2:
                    continue
                if check:
                    n1, n2 = e_name[e1], e_name[e2]
                    crossed = [t7[k] for k in legs[v] if names[k] != n1 and names[k] != n2]
                    if crossed and max(crossed) > K:
                        turns_blocked += 1
                        continue
                A.append(st_in); B.append(st_out); W.append(e_l[e2])
    g2 = csr(A, B, W, S0 + 2 * n_road, directed=True)
    return dict(g4=g4, g2=g2, S0=S0, n_road=n_road, links=len(links), path_nodes=len(pnodes),
                turns_blocked=turns_blocked, low_edges=int(ok.sum()))


def load_od(nodes):
    tree = cKDTree(nodes[["x", "y"]].values)
    pop = pd.DataFrame(Q("""select geoid, tract, pop20, ST_X(ST_Transform(ST_SetSRID(ST_MakePoint(lon, lat), 4326), 26910)),
                            ST_Y(ST_Transform(ST_SetSRID(ST_MakePoint(lon, lat), 4326), 26910)) from gkg.census_block_2020
                            where pop20 > 0 and geoid like '06075%'"""), columns=["geoid", "tract", "pop", "x", "y"])
    jobs = pd.DataFrame(Q("""select geoid, jobs, ST_X(ST_Transform(ST_SetSRID(ST_MakePoint(lon, lat), 4326), 26910)),
                             ST_Y(ST_Transform(ST_SetSRID(ST_MakePoint(lon, lat), 4326), 26910)) from gkg.lodes_wac
                             where year=2024 and geoid like '06075%' and jobs > 0"""), columns=["geoid", "jobs", "x", "y"])
    dp, pop["node"] = tree.query(pop[["x", "y"]].values)
    dj, jobs["node"] = tree.query(jobs[["x", "y"]].values)
    pop["snap_m"], jobs["snap_m"] = dp, dj
    pop["tract"] = pop.geoid.astype(str).str[:11]
    return pop, jobs


def access(net, orig_nodes, dest, chunk=200):
    """Per origin road node: (sum_j p(L2, L4) D_j, sum_j p(L4, L4) D_j). dest: Series road node -> jobs."""
    dn = dest.index.values.astype(int); dw = dest.values.astype(float)
    S0, n_road = net["S0"], net["n_road"]
    S2, S4 = {}, {}
    on = np.array(sorted(set(int(v) for v in orig_nodes)))
    for s in range(0, len(on), chunk):
        part = on[s:s + chunk]
        d4 = dijkstra(net["g4"], directed=False, indices=part)[:, dn] / MI
        d2 = dijkstra(net["g2"], directed=True, indices=S0 + part)[:, S0 + n_road + dn] / MI
        same = part[:, None] == dn[None, :]
        d2[same] = 0.0                                     # a block's own node: no trip needed
        s4 = (propensity(d4, d4) * dw).sum(1)
        s2 = (propensity(d2, d4) * dw).sum(1)
        for k, v in enumerate(part):
            S2[v], S4[v] = float(s2[k]), float(s4[k])
    return S2, S4


def run(tracts=None):
    t0 = time.time()
    seg, nodes, paths = load_network()
    cross = crossing_stress(seg, nodes)
    pop, jobs = load_od(nodes)
    dest = jobs.groupby("node").jobs.sum()
    sel = pop if tracts is None else pop[pop.tract.isin(tracts)]
    res, info = {}, dict(road_segments=len(seg), road_nodes=len(nodes), paths=paths.hw.value_counts().to_dict(),
                         crossing_nodes=int((cross.deg >= 3).sum()), signal_nodes=int(nodes.signal.sum()),
                         crossing_fixed=int(((cross.deg >= 3) & (cross.lo == cross.hi)).sum()),
                         crossing_hi_gt2=int(((cross.deg >= 3) & (cross.hi > K)).sum()), crossing_lo_gt2=int(((cross.deg >= 3) & (cross.lo > K)).sum()),
                         segment_stress=dict(fixed=int((seg.lo == seg.hi).sum()), unknown=int(((seg.lo == 1) & (seg.hi == 4)).sum()),
                                             le2_lowest=int((seg.lo <= K).sum()), le2_highest=int((seg.hi <= K).sum())),
                         blocks_pop=len(pop), residents=int(pop["pop"].sum()), blocks_jobs=len(jobs), jobs=int(jobs.jobs.sum()),
                         snap_m=dict(pop_median=round(float(pop.snap_m.median()), 1), pop_p95=round(float(pop.snap_m.quantile(.95)), 1),
                                     jobs_median=round(float(jobs.snap_m.median()), 1), jobs_p95=round(float(jobs.snap_m.quantile(.95)), 1)),
                         origin_nodes=int(sel.node.nunique()), origin_nodes_full=int(pop.node.nunique()), destination_nodes=len(dest))
    for bound in ("lowest", "highest"):
        tb = time.time()
        net = build_graphs(seg, nodes, paths, cross, bound)
        ta = time.time()
        S2, S4 = access(net, sel.node.unique(), dest)
        info[f"access_seconds_{bound}"] = round(time.time() - ta, 1)
        b = sel.assign(s2=sel.node.map(S2), s4=sel.node.map(S4))
        b["w2"], b["w4"] = b["pop"] * b.s2, b["pop"] * b.s4
        g = b.groupby("tract").agg(pop=("pop", "sum"), w2=("w2", "sum"), w4=("w4", "sum"))
        g["gc2"], g["gc4"] = g.w2 / g["pop"], g.w4 / g["pop"]
        g["ra"] = g.gc2 / g.gc4
        res[bound] = g
        info[f"graph_{bound}"] = dict(path_nodes=net["path_nodes"], path_links=net["links"], turns_blocked=net["turns_blocked"],
                                      low_stress_road_edges=net["low_edges"], seconds=round(time.time() - tb, 1))
        cw = b[["pop", "w2", "w4"]].sum()
        info[f"city_{bound}"] = dict(gc2=round(cw.w2 / cw["pop"]), gc4=round(cw.w4 / cw["pop"]), ra=round(cw.w2 / cw.w4, 4))
    out = res["lowest"][["pop", "gc2", "gc4", "ra"]].add_suffix("_lowest").join(res["highest"][["gc2", "gc4", "ra"]].add_suffix("_highest"))
    out["ra_gap"] = out.ra_lowest - out.ra_highest
    info["seconds"] = round(time.time() - t0, 1)
    return out, info, cross


def bikeway_share(tracts):
    """Share of each tract's street length (segments in the bike network) with a Class I or IV bikeway (sanity check)."""
    r = pd.DataFrame(Q(f"""select substr(c.geoid, 1, 11), sum(s.length_m), sum(s.length_m) filter (where a.bikeway_classes && array['I','IV'])
                           from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                           join gkg.edge x on x.subj=e.eid and x.rid=(select rid from gkg.relation_type where curie='uko:withinCensusTract')
                           join gkg.entity te on te.eid=x.obj join gkg.census_tract c on c.geofence_id=te.geofence_id and c.urn=te.urn
                           left join gkg.segment_city_attr a on a.seg_eid=e.eid
                           where s.geofence_id='{G}' and s.in_core and {EXCLUDE} group by 1"""), columns=["tract", "len", "prot"])
    r["share"] = r.prot.fillna(0) / r["len"]
    return r.set_index("tract").share


def report(out, info, name):
    from scipy.stats import spearmanr
    s = {}
    for c in ("ra_lowest", "ra_highest", "gc2_lowest", "gc2_highest", "gc4_lowest", "ra_gap"):
        v = out[c].dropna()
        s[c] = dict(p10=round(float(v.quantile(.1)), 4), median=round(float(v.median()), 4), p90=round(float(v.quantile(.9)), 4))
    s["tracts"] = len(out)
    s["tracts_gap_over_0_3"] = int((out.ra_gap > 0.3).sum())
    s["drop_rule_met"] = bool((out.ra_gap > 0.3).sum() > len(out) / 2)
    try:
        sh = bikeway_share(out.index).reindex(out.index)
        for c in ("ra_lowest", "ra_highest"):
            ok = sh.notna() & out[c].notna()
            r = spearmanr(sh[ok], out.loc[ok, c])
            s[f"spearman_{c}_vs_class_I_IV_share"] = dict(rho=round(float(r.correlation), 3), n=int(ok.sum()))
    except Exception as ex:   # the sanity check must not stop the run
        s["bikeway_check_error"] = str(ex)[:300]
    res = dict(info=info, summary=s, parameters=dict(L_crit_mi=L_CRIT, alpha_per_mi=ALPHA, d1=D1, d2=D2, d3=D3, K=K, path_link_m=PATH_LINK_M))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"lowstress-{name}-{TODAY}.json").write_text(json.dumps(res, indent=1, default=str))
    out.round(5).to_csv(OUT / f"lowstress-{name}-{TODAY}.csv")
    log(step=name, **res)


def step_sample():
    tr = sorted(set(r[0] for r in Q("select substr(geoid, 1, 11) from gkg.census_block_2020 where pop20 > 0 and geoid like '06075%'")))
    rng = np.random.default_rng(SAMPLE_SEED)
    pick = sorted(rng.choice(tr, size=SAMPLE_N, replace=False))
    out, info, _ = run(pick)
    info["sample_tracts"] = pick
    acc = info["access_seconds_lowest"] + info["access_seconds_highest"]
    info["projected_full_seconds"] = round(info["seconds"] - acc + acc / max(info["origin_nodes"], 1) * info["origin_nodes_full"], 1)
    report(out, info, "sample")


def step_full():
    out, info, cross = run(None)
    report(out, info, "full")


STEPS = [("sample", step_sample), ("full", step_full)]

if __name__ == "__main__":
    want = sys.argv[1:] or ["sample"]
    for name, fn in STEPS:
        if name in want:
            t = time.time()
            log(step=name, status="start")
            fn()
            log(step=name, status="done", seconds=round(time.time() - t, 1))
