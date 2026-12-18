"""Teacher-to-Common entity match for distillation (evaluation rules, R-W, "Entities distilled"; correction 8f).

python -I match.py EXPORT_DIR OUT_DIR            # writes match.parquet and match-report.json
python -I match.py --pairs MATCH.parquet TEACHER_RUN_DIR COMMON_EXPORT OUT.npz
                                                 # distillation pairs for one Teacher run (fold, seed)

Rules (R-W):
- Road segments match on the Overture GERS id plus the from and to fractions (gers_id, gers_from_frac,
  gers_to_frac), with a 1 m tolerance at each end (fraction difference times the segment length).
- Intersections match on the Overture connector id; a node without one, or without a partner, matches a node of
  the other graph within 1 m (EPSG:3310). Many-to-one cases are reported (R-W, T7) and left unmatched.
- Pedestrian entities (pedestrian edges and nodes, sidewalks, crosswalks, access points) are left out of
  distillation until a probe build shows that both graphs split them the same way.
- Other entity types: R-W says "only entities present in both graphs" and names the rule for segments and
  intersections only. PROPOSED here, for the verification chat: the same URN and the same class in both exports
  (both graphs come from one builder and one ontology release), one to one.
The report gives the matched share per type before any training. Nothing here reads client data.
"""
import argparse, json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PED = {"pedestrian_edge", "pedestrian_node", "access_point", "uko:Sidewalk", "uko:Crosswalk", "uko:AccessPoint",
       "uko:PedestrianEdge", "uko:PedestrianNode", "uko:SidewalkSegment", "uko:CrosswalkSegment"}
TOL_M = 1.0


def xy_of(wkb_hex):
    import shapely
    from pyproj import Transformer
    g = shapely.from_wkb(np.asarray(wkb_hex, dtype=object))
    c = shapely.centroid(g)
    x, y = shapely.get_x(c), shapely.get_y(c)
    if np.nanmax(np.abs(x)) <= 180:
        x, y = Transformer.from_crs(4326, 3310, always_xy=True).transform(x, y)
    return np.c_[x, y]


def one_to_one(a, b):
    """Keep pairs whose Teacher id and Common id each appear once; return (kept, many-to-one count)."""
    d = pd.DataFrame({"t": a, "c": b})
    ok = ~d.t.duplicated(keep=False) & ~d.c.duplicated(keep=False)
    return d[ok], int((~ok).sum())


def match_segments(T, C):
    m = T.merge(C, on="gers_id", suffixes=("_t", "_c"))
    L = m.length_m_t.to_numpy()
    ok = (np.abs(m.gers_from_frac_t - m.gers_from_frac_c).to_numpy() * L <= TOL_M) & \
         (np.abs(m.gers_to_frac_t - m.gers_to_frac_c).to_numpy() * L <= TOL_M)
    return one_to_one(m.eid_t.to_numpy()[ok], m.eid_c.to_numpy()[ok])


def match_nodes(T, C):
    from scipy.spatial import cKDTree
    a = T.dropna(subset=["connector_id"]).merge(C.dropna(subset=["connector_id"]), on="connector_id", suffixes=("_t", "_c"))
    by_id, many1 = one_to_one(a.eid_t.to_numpy(), a.eid_c.to_numpy())
    rest_t = T[~T.eid.isin(by_id.t)]
    rest_c = C[~C.eid.isin(by_id.c)]
    many2 = 0
    if len(rest_t) and len(rest_c):
        xt, xc = xy_of(rest_t.geom_wkb_hex), xy_of(rest_c.geom_wkb_hex)
        tree = cKDTree(xc)
        d, j = tree.query(xt, k=2, distance_upper_bound=TOL_M)
        single = np.isfinite(d[:, 0]) & ~np.isfinite(d[:, 1])     # exactly one Common node within 1 m
        near, m2 = one_to_one(rest_t.eid.to_numpy()[single], rest_c.eid.to_numpy()[j[single, 0]])
        many2 = m2 + int((np.isfinite(d[:, 1])).sum())
        by_id = pd.concat([by_id, near])
    return by_id, many1 + many2


def build(export_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    rd = lambda g, t, cols: pq.read_table(os.path.join(export_dir, g, "attributes", f"{t}.parquet"), columns=cols).to_pandas()
    rep, parts = {}, []
    seg, many = match_segments(rd("teacher", "road_segment", ["eid", "gers_id", "gers_from_frac", "gers_to_frac", "length_m"]),
                               rd("common", "road_segment", ["eid", "gers_id", "gers_from_frac", "gers_to_frac"]))
    parts.append(seg.assign(kind="road_segment")); rep["road_segment"] = {"matched": len(seg), "many_to_one": many}
    nod, many = match_nodes(rd("teacher", "intersection_node", ["eid", "connector_id", "geom_wkb_hex"]),
                            rd("common", "intersection_node", ["eid", "connector_id", "geom_wkb_hex"]))
    parts.append(nod.assign(kind="intersection_node")); rep["intersection_node"] = {"matched": len(nod), "many_to_one": many}
    nt = pq.read_table(os.path.join(export_dir, "teacher", "nodes.parquet"), columns=["eid", "uko_class", "src", "urn"]).to_pandas()
    nc = pq.read_table(os.path.join(export_dir, "common", "nodes.parquet"), columns=["eid", "uko_class", "src", "urn"]).to_pandas()
    for d in (nt, nc):
        d["kind"] = d.src.fillna(d.uko_class).astype(str)
    done = set(seg.t) | set(nod.t)
    road_src = set(rd("teacher", "road_segment", ["eid"]).eid) | set(rd("teacher", "intersection_node", ["eid"]).eid)
    ped_t = set()
    for t in ("pedestrian_edge", "pedestrian_node"):
        try:
            ped_t |= set(rd("teacher", t, ["eid"]).eid)
        except Exception:
            pass
    other = nt[~nt.eid.isin(road_src) & ~nt.eid.isin(ped_t) & ~nt.uko_class.isin(PED) & ~nt.kind.isin(PED)]
    m = other.merge(nc, on=["urn", "uko_class"], suffixes=("_t", "_c"))
    urn, many = one_to_one(m.eid_t.to_numpy(), m.eid_c.to_numpy())
    urn = urn.merge(nt[["eid", "uko_class"]].rename(columns={"eid": "t"}), on="t")
    parts.append(urn.rename(columns={"uko_class": "kind"}))
    tot_t = nt.uko_class.value_counts()
    for cls, g in urn.groupby("kind"):
        rep[cls] = {"matched": int(len(g)), "teacher_total": int(tot_t.get(cls, 0))}
    rep["by_urn_many_to_one"] = many
    rep["road_segment"]["teacher_total"] = int(len(rd("teacher", "road_segment", ["eid"])))
    rep["intersection_node"]["teacher_total"] = int(len(rd("teacher", "intersection_node", ["eid"])))
    rep["pedestrian_left_out"] = int(len(ped_t))
    rep["teacher_entities"] = int(len(nt)); rep["matched_total"] = int(sum(len(p) for p in parts))
    out = pd.concat(parts, ignore_index=True).rename(columns={"t": "teacher_eid", "c": "common_eid"})
    out.to_parquet(os.path.join(out_dir, "match.parquet"), index=False)
    json.dump(rep, open(os.path.join(out_dir, "match-report.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if not isinstance(v, dict) or "matched" in v}, default=str)[:4000])


def pairs(match_file, teacher_run, common_export, out_npz):
    """Distillation pairs for one Teacher run: Common-graph node index -> the Teacher run's relational block, for
    matched entities that the Teacher embedded (its fold's source entities)."""
    mt = pd.read_parquet(match_file)
    tn = np.load(os.path.join(teacher_run, "embed-source-nodes.npy"))
    tv = np.load(os.path.join(teacher_run, "embed-source.npy"))
    run = json.load(open(os.path.join(teacher_run, "run.json")))
    te = pq.read_table(os.path.join(run["args"]["graph"], "nodes.parquet"), columns=["eid"]).column(0).to_numpy()
    ce = pq.read_table(os.path.join(common_export, "nodes.parquet"), columns=["eid"]).column(0).to_numpy()
    t_row = pd.Series(np.arange(len(tn)), index=te[tn])            # teacher eid -> row of embed-source
    c_ix = pd.Series(np.arange(len(ce)), index=ce)                  # common eid -> node index
    ok = mt.teacher_eid.isin(t_row.index) & mt.common_eid.isin(c_ix.index)
    m = mt[ok]
    np.savez(out_npz, node=c_ix[m.common_eid].to_numpy(np.int64), vec=tv[t_row[m.teacher_eid].to_numpy()],
             fold=run["args"]["fold"], seed=run["args"]["seed"])
    print(json.dumps({"pairs": int(len(m)), "match_rows": int(len(mt)), "teacher_source_embedded": int(len(tn))}))


if __name__ == "__main__":
    if sys.argv[1] == "--pairs":
        pairs(*sys.argv[2:6])
    else:
        build(sys.argv[1], sys.argv[2])
