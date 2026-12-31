"""Stage 0, task T1: the hand-chosen attribute sets M2 (Teacher export) and M2-common (Common export).

python -I features_m2.py EXPORT_DIR LABELS.parquet OUT_DIR [--stress STRESS.parquet]
--stress (register v88, GG): M2 only, and the traffic-stress values come from STRESS (eid, lts_low, lts_high), which nesy/stress_after_time_rule.py writes without the changes dated 2024-2025.
Runs on the Mac mini. Reads only the public exports and the eid column of the T1 label table. Writes
OUT_DIR/t1-m2.parquet and OUT_DIR/t1-m2-common.parquet (eid plus feature columns, no label) and
OUT_DIR/t1-m2-report.json (column lists and missing-value counts).

M2 follows the December 7 list (analysis/baseline_sf/models.py, branch ontology-audit) without the five inputs that the
rules keep out of every model (register, Dec 18, stage 0 answer 6a): HPMS volume, curb-violation citations, tract jobs
(and so job density), zero-vehicle share and median household income. Exposure is segment length and road class.

Segment columns, each read from the graph's own export:
- both graphs: log length, road-class code, speed limit, grade, maximum absolute grade, bridge, tunnel, level of
  traffic stress (low and high), highest endpoint degree, transit stops within 30 m, tract population density
  (tract containing the segment's centroid);
- Teacher only (city datasets outside the common-source set C1): city speed limit, school zone, pavement condition
  index, bikeway classes, endpoint signal and pedestrian signal, curb zones by source, loading zones.
M2-common is the same recipe run on the Common export, so it holds only what that export holds.

Intersection columns (PROPOSED, for the verification chat; the December 7 list covered segments only): the node's own
degree, signal and pedestrian signal (Teacher only) and tract population density, plus the mean and the maximum of
every segment column over the node's incident segments, and the highest incident road class.
"""
import json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

CLASS_RANK = {c: i for i, c in enumerate(["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
                                          "residential", "living_street", "service", "track", "unknown"])}
LOADING = ("ACT_LOADING_GOODS", "ACT_LOADING_PASSENGERS")
OWN = ["speed_limit_mph", "grade", "max_abs_grade", "is_bridge", "is_tunnel", "lts_low", "lts_high"]


def to3310(g):
    x = shapely.get_x(shapely.centroid(g))
    if np.nanmax(np.abs(x)) <= 180:
        tf = Transformer.from_crs(4326, 3310, always_xy=True)
        g = shapely.transform(g, lambda a: np.c_[tf.transform(a[:, 0], a[:, 1])])
    return g


def rd(G, name, cols=None):
    p = os.path.join(G, "attributes", name + ".parquet")
    return pq.read_table(p, columns=cols).to_pandas() if os.path.exists(p) else None


def edges(G, rel):
    p = [f for f in os.listdir(os.path.join(G, "edges")) if f.endswith(f"_{rel}.parquet")]
    return pq.read_table(os.path.join(G, "edges", p[0]), columns=["subj", "obj"]).to_pandas() if p else None


def build(G, stress=None):
    seg = rd(G, "road_segment", ["eid", "urn", "road_classification", "length_m", "from_node", "to_node", "geom_wkb_hex"]
             + OWN)
    if stress is not None:
        t = pd.read_parquet(stress).set_index("eid")
        if set(t.index) != set(seg.eid):
            raise SystemExit("the stress file covers other segments")
        old = seg[["lts_low", "lts_high"]].astype(float).to_numpy()
        for c in ("lts_low", "lts_high"):
            seg[c] = seg.eid.map(t[c]).astype(float)
        new = seg[["lts_low", "lts_high"]].to_numpy(float)
        print("segments whose traffic stress changed:", int((~((old == new) | (np.isnan(old) & np.isnan(new)))).any(axis=1).sum()))
    nod = rd(G, "intersection_node", ["eid", "urn", "degree", "geom_wkb_hex"])
    S = seg[["urn"]].copy()
    S["log_len"] = np.log(seg.length_m.clip(lower=1.0))
    S["rc_code"] = seg.road_classification.fillna("unknown").map(CLASS_RANK).fillna(CLASS_RANK["unknown"])
    for c in OWN:
        S[c] = pd.to_numeric(seg[c], errors="coerce").astype(float)
    deg = nod.set_index("urn").degree
    S["max_degree"] = np.fmax(seg.from_node.map(deg).to_numpy(float), seg.to_node.map(deg).to_numpy(float))
    st = rd(G, "stop_road", ["segment_urn", "distance_m"])
    n_st = st[st.distance_m <= 30].groupby("segment_urn").size()
    S["n_stops"] = seg.urn.map(n_st).fillna(0).to_numpy(float)
    # Tract population density by containing tract.
    tr = rd(G, "census_tract", ["population", "geom_wkb_hex"])
    tg = to3310(shapely.from_wkb(tr.geom_wkb_hex.to_numpy(object)))
    dens = tr.population.astype(float).to_numpy() / (shapely.area(tg) / 1e6)
    tree = shapely.STRtree(tg)

    def density(wkb):
        pts = shapely.centroid(to3310(shapely.from_wkb(wkb.to_numpy(object))))
        pi, ti = tree.query(pts, predicate="within")
        d = np.full(len(pts), np.nan); d[pi] = dens[ti]
        return d
    S["pop_density"] = density(seg.geom_wkb_hex)
    N = nod[["urn"]].copy()
    N["degree"] = nod.degree.astype(float).to_numpy()
    N["pop_density"] = density(nod.geom_wkb_hex)
    # Teacher-only city datasets: present only when the export carries them.
    sca = rd(G, "segment_city_attr")
    if sca is not None:
        a = sca.set_index("seg_eid").reindex(seg.eid)
        S["city_speed_limit_mph"] = pd.to_numeric(a.city_speed_limit_mph, errors="coerce").to_numpy(float)
        S["school_zone"] = a.school_zone_limit_mph.notna().astype(float).to_numpy()
        S["pci"] = pd.to_numeric(a.pci, errors="coerce").to_numpy(float)
        S["n_bikeway"] = a.bikeway_classes.map(lambda v: len(v) if hasattr(v, '__len__') and not isinstance(v, str) else 0).to_numpy(float)
    nca = rd(G, "node_city_attr")
    if nca is not None:
        e2u = nod.set_index("eid").urn
        nca = nca.assign(urn=nca.node_eid.map(e2u)).dropna(subset=["urn"]).drop_duplicates("urn").set_index("urn")
        sig = nca.signal_type.fillna("").astype(str).ne("").astype(float)
        ped = nca.ped_signal.fillna("").astype(str).ne("").astype(float)
        N["signal"] = nod.urn.map(sig).fillna(0).to_numpy(float)
        N["ped_signal"] = nod.urn.map(ped).fillna(0).to_numpy(float)
        S["any_signal"] = np.fmax(seg.from_node.map(sig).fillna(0).to_numpy(float), seg.to_node.map(sig).fillna(0).to_numpy(float))
        S["any_ped_signal"] = np.fmax(seg.from_node.map(ped).fillna(0).to_numpy(float), seg.to_node.map(ped).fillna(0).to_numpy(float))
    cz = edges(G, "uko_curbZoneOnSegment")
    if cz is not None:
        nodes = pq.read_table(os.path.join(G, "nodes.parquet"), columns=["eid", "src", "urn"]).to_pandas().set_index("eid")
        e2s = seg.set_index("eid").urn
        cz = cz.assign(seg=cz.obj.map(e2s), src=cz.subj.map(nodes.src)).dropna(subset=["seg"])
        cw = cz.pivot_table(index="seg", columns="src", values="subj", aggfunc="count", fill_value=0)
        for c in cw.columns:
            S["curb_" + str(c).replace("uko:", "")] = seg.urn.map(cw[c]).fillna(0).to_numpy(float)
        pol, rule, act = edges(G, "uko_hasCurbPolicy"), edges(G, "uko_hasCurbRule"), edges(G, "uko_curbActivity")
        act = act[act.obj.map(nodes.urn).astype(str).str.endswith(LOADING)]
        load_rules = set(act.subj)
        load_pols = set(rule[rule.obj.isin(load_rules)].subj)
        load_zones = pol[pol.obj.isin(load_pols)].subj.unique()
        n_load = cz[cz.subj.isin(load_zones)].groupby("seg").subj.nunique()
        S["n_loading_zones"] = seg.urn.map(n_load).fillna(0).to_numpy(float)
    # Intersections: incident-segment mean and maximum of every segment column, plus the highest class.
    segcols = [c for c in S.columns if c != "urn"]
    inc = pd.concat([pd.DataFrame({"node": seg.from_node.values, "i": np.arange(len(seg))}),
                     pd.DataFrame({"node": seg.to_node.values, "i": np.arange(len(seg))})])
    vals = S[segcols].iloc[inc.i.values].reset_index(drop=True); vals["node"] = inc.node.values
    g = vals.groupby("node")
    mean = g.mean().add_prefix("inc_mean_"); mx = g.max().add_prefix("inc_max_")
    N = N.merge(mean, left_on="urn", right_index=True, how="left").merge(mx, left_on="urn", right_index=True, how="left")
    N["inc_top_class"] = N.urn.map(g.rc_code.min()).to_numpy(float)
    return S, N


def main():
    export, labels, out = sys.argv[1:4]
    stress = sys.argv[sys.argv.index("--stress") + 1] if "--stress" in sys.argv else None
    os.makedirs(out, exist_ok=True)
    U = pd.read_parquet(labels, columns=["eid", "unit"])
    tn = pq.read_table(os.path.join(export, "teacher", "nodes.parquet"), columns=["eid", "urn"]).to_pandas()
    U = U.merge(tn, on="eid", how="left")
    rep = {}
    for name, g in (("t1-m2", "teacher"), ("t1-m2-common", "common"))[:1 if stress else 2]:
        S, N = build(os.path.join(export, g), stress)
        seg_u, node_u = U[U.unit == "segment"], U[U.unit == "intersection"]
        a = seg_u[["eid", "urn"]].merge(S, on="urn", how="left")
        b = node_u[["eid", "urn"]].merge(N, on="urn", how="left")
        cols = sorted(set(S.columns) | set(N.columns) - {"urn"})
        cols = [c for c in cols if c != "urn"]
        F = pd.concat([a.reindex(columns=["eid"] + cols), b.reindex(columns=["eid"] + cols)], ignore_index=True)
        if len(F) != len(U) or F.eid.duplicated().any():
            raise SystemExit(f"{name}: {len(F)} rows for {len(U)} units")
        bad = [c for c in cols if any(k in c for k in ("crash", "aadt", "cites", "job", "zero_vehicle", "income"))]
        if bad:
            raise SystemExit(f"{name}: excluded inputs among the columns: {bad}")
        F.to_parquet(os.path.join(out, name + ".parquet"), index=False)
        rep[name] = {"rows": int(len(F)), "segment_columns": [c for c in S.columns if c != "urn"],
                     "intersection_columns": [c for c in N.columns if c != "urn"],
                     "units_without_match": {"segment": int(a.log_len.isna().sum()), "intersection": int(b.degree.isna().sum())},
                     "missing_share": {c: round(float(F[c].isna().mean()), 4) for c in cols}}
    json.dump(rep, open(os.path.join(out, "t1-m2-report.json"), "w"), indent=1)
    print(json.dumps({k: {kk: v[kk] for kk in ("rows", "units_without_match")} | {"n_seg": len(v["segment_columns"]),
                      "n_node": len(v["intersection_columns"])} for k, v in rep.items()}))


if __name__ == "__main__":
    main()
