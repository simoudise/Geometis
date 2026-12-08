"""Modeled motor-vehicle traffic volume on San Francisco street segments (design 3.3 of
docs/derived-attributes-design-2026-12-08.md, approved by Evangelos on 2026-12-08 07:59).

python -m relations.volume_model features|sample|cv|store      (from 07-gkg-builder/, on the Mac mini, job runner)

Public data only; reads no trip table. Rules fixed before any result was seen (written 2026-12-08 09:40 Pacific):
- Segments: the 38,728 street segments of the December 7 crash baseline (~/geometis-data/gkg/exports/baseline-sf/
  features.parquet, written by analysis/baseline_sf/features.py on branch ontology-audit): road classes primary,
  secondary, tertiary, residential, unclassified, living_street and trunk, inside a census tract.
- Label: the 2024 HPMS AADT of the section matched to the segment (gkg.segment_volume_match -> gkg.hpms_section),
  natural log. Left out: matches where HPMS marks a one-way facility (facility_type 1) but the segment is two-way
  (594 matches; these are the directional values of unknown direction in HANDOFF).
- Inputs (design 3.3, nothing else): road class; FHWA functional system (gkg.segment_fc_match); OSM lane count where
  the OSM lanes tag gives it (the residential default of 2026-12-07 is not used as an input); one-way flag; segment
  length; edge betweenness on the vehicle network for paths up to 1 km and 5 km (igraph, undirected, length-weighted,
  as in 09-demo/test2/network_metrics.py); network distance to the nearest node of a freeway ramp (motorway link).
  Vehicle network: every road segment of the geofence except driveways, parking aisles and tracks, motorways
  included.
- Model: scikit-learn HistGradientBoostingRegressor on ln(AADT), squared error, learning rate 0.05, at most 500
  iterations, 31 leaves, at least 50 samples per leaf, L2 1.0, early stopping on 10 percent, seed 20261208; road class
  and functional system as categorical inputs. Settings are fixed, not tuned.
- Validation: the five folds of the December 7 baseline (KMeans with 20 clusters on tract centroids, seed 20261207,
  blocks to folds as in analysis/baseline_sf/models.py). Every segment of one HPMS section goes to the fold that holds
  most of the section's matched length, so no section is split across folds.
- Score per held-out fold, at section level: the section prediction is the length-weighted mean of its segments'
  predicted ln(AADT); error = mean absolute difference from ln(AADT) over held-out sections. Comparator: the median
  ln(AADT) of the training sections of the same road class (the class with most of the section's length).
- Check and drop rule (design 3.3): the model must beat the comparator in all five folds, or it is dropped and the
  graph keeps HPMS volumes only. Local-street values (residential, living_street, unclassified) are not stored until
  the city's own counts confirm them within a tolerance set when those counts are matched.
"""
import json, os, sys, time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from relations.build import Q, log

G = "us-ca-san-francisco"
TODAY = date.today().isoformat()
BASE = Path.home() / "geometis-data" / "gkg" / "exports" / "baseline-sf" / "features.parquet"
OUT = Path.home() / "Geometis-mini" / "work" / "gkg-full" / "volume"
FEAT = OUT / "volume-features.parquet"
SEED, BASE_SEED = 20261208, 20261207
LOCAL = ("residential", "living_street", "unclassified")
X_COLS = ["rc", "fsys", "lanes", "oneway", "log_len", "btw1", "btw5", "ramp_m"]


def step_features():
    import igraph as ig
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    t0 = time.time()
    base = pd.read_parquet(BASE, columns=["urn", "geoid", "tx", "ty", "rc", "length_m"])
    base = base[base.geoid.notna()].reset_index(drop=True)
    net = pd.DataFrame(Q(f"""select s.urn, s.from_node, s.to_node, s.length_m, s.road_classification, coalesce(s.subclass, '')
                             from gkg.road_segment s where s.geofence_id='{G}' and s.length_m > 0
                               and coalesce(s.road_classification,'') <> 'track' and coalesce(s.subclass,'') not in ('driveway','parking_aisle')"""),
                       columns=["urn", "a", "b", "l", "rc", "sub"])
    nodes = pd.unique(pd.concat([net.a, net.b]))
    nid = {u: i for i, u in enumerate(nodes)}
    ea, eb = net.a.map(nid).values, net.b.map(nid).values
    g = ig.Graph(n=len(nodes), edges=list(zip(ea, eb)), directed=False)
    g.es["w"] = net.l.astype(float).tolist()
    tb = time.time()
    btw = {}
    for r in (1000, 5000):
        btw[r] = pd.Series(g.edge_betweenness(directed=False, weights="w", cutoff=r), index=net.urn.values)
    t_btw = time.time() - tb
    ramps = net[(net.rc == "motorway") & (net["sub"] == "link")]
    rnodes = np.unique(np.r_[ramps.a.map(nid).values, ramps.b.map(nid).values])
    m = coo_matrix((np.r_[net.l, net.l].astype(float), (np.r_[ea, eb], np.r_[eb, ea])), shape=(len(nodes), len(nodes))).tocsr()
    d = dijkstra(m, directed=False, indices=rnodes, min_only=True)
    ramp = pd.Series(np.minimum(d[ea], d[eb]), index=net.urn.values)
    lts = pd.DataFrame(Q(f"""select urn, lts_inputs from gkg.road_segment where geofence_id='{G}' and lts_inputs is not null"""),
                       columns=["urn", "inp"])
    lts["lanes"] = [i.get("lanes_total") if i.get("lanes_source") == "OSM lanes tag" else None for i in lts.inp]
    lts["oneway"] = [i.get("oneway") for i in lts.inp]
    fc = pd.DataFrame(Q("select distinct on (urn) urn, f_system from gkg.segment_fc_match order by urn, dist"), columns=["urn", "fsys"])
    lab = pd.DataFrame(Q("""select m.urn, m.sid, h.aadt, h.facility_type, m.oneway from gkg.segment_volume_match m
                            join gkg.hpms_section h on h.sid=m.sid where h.aadt is not null"""),
                       columns=["urn", "sid", "aadt", "ftype", "seg_oneway"])
    dropped = int(((lab.ftype == 1) & (~lab.seg_oneway.fillna(False))).sum())
    lab = lab[~((lab.ftype == 1) & (~lab.seg_oneway.fillna(False)))]
    df = base.merge(lts[["urn", "lanes", "oneway"]], on="urn", how="left").merge(fc, on="urn", how="left") \
             .merge(lab[["urn", "sid", "aadt"]], on="urn", how="left")
    df["btw1"], df["btw5"], df["ramp_m"] = df.urn.map(btw[1000]), df.urn.map(btw[5000]), df.urn.map(ramp)
    df["log_len"] = np.log(df.length_m.astype(float))
    df["oneway"] = df.oneway.map({True: 1.0, False: 0.0})
    df["lanes"] = pd.to_numeric(df.lanes, errors="coerce")
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(FEAT)
    log(step="features", segments=len(df), labeled=int(df.aadt.notna().sum()), sections=int(df.sid.nunique()),
        dropped_directional_unknown=dropped, network_edges=len(net), network_nodes=len(nodes), ramp_nodes=len(rnodes),
        btw_seconds=round(t_btw, 1), missing={c: int(df[c].isna().sum()) for c in ["fsys", "lanes", "oneway", "btw1", "ramp_m"]},
        seconds=round(time.time() - t0, 1))


def folds(df):
    """December 7 baseline folds, then every labeled segment moved to its section's majority fold."""
    from sklearn.cluster import KMeans
    tr = df.groupby("geoid")[["tx", "ty"]].first()
    km = KMeans(n_clusters=20, n_init=10, random_state=BASE_SEED).fit(tr[["tx", "ty"]].to_numpy())
    block = pd.Series(km.labels_, index=tr.index)
    rng = np.random.default_rng(BASE_SEED)
    fold_of_block = dict(zip(range(20), rng.permutation(np.arange(20) % 5)))
    df["fold"] = df.geoid.map(block).map(fold_of_block)
    lab = df[df.aadt.notna()]
    sec_fold = lab.groupby(["sid", "fold"]).length_m.sum().reset_index().sort_values("length_m").groupby("sid").fold.last()
    df["vfold"] = df.fold
    df.loc[df.aadt.notna(), "vfold"] = df.loc[df.aadt.notna(), "sid"].map(sec_fold).values
    return df


def model():
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(loss="squared_error", learning_rate=0.05, max_iter=500, max_leaf_nodes=31,
                                         min_samples_leaf=50, l2_regularization=1.0, early_stopping=True,
                                         validation_fraction=0.10, random_state=SEED, categorical_features=[0, 1])


def design(df, cats):
    X = df[X_COLS].copy()
    X["rc"] = pd.Categorical(X.rc, categories=cats["rc"]).codes.astype(float)
    X["fsys"] = pd.Categorical(X.fsys, categories=cats["fsys"]).codes.astype(float)
    X.loc[X.rc < 0, "rc"] = np.nan; X.loc[X.fsys < 0, "fsys"] = np.nan
    return X.to_numpy(float)


def evaluate(df, fold_ids):
    cats = {"rc": sorted(df.rc.dropna().unique()), "fsys": sorted(df.fsys.dropna().unique())}
    lab = df[df.aadt.notna()].copy()
    lab["y"] = np.log(lab.aadt.astype(float))
    res = []
    for f in fold_ids:
        t0 = time.time()
        tr, te = lab[lab.vfold != f], lab[lab.vfold == f].copy()
        m = model().fit(design(tr, cats), tr.y.values)
        te["p"] = m.predict(design(te, cats))
        # section level
        te["w"] = te.length_m.astype(float)
        sec = te.groupby("sid").apply(lambda s: pd.Series({"p": np.average(s.p, weights=s.w), "y": s.y.iloc[0],
                                                           "rc": s.groupby("rc").w.sum().idxmax()}))
        trsec = tr.groupby("sid").apply(lambda s: pd.Series({"y": s.y.iloc[0], "rc": s.assign(w=s.length_m.astype(float)).groupby("rc").w.sum().idxmax()}))
        med = trsec.groupby("rc").y.median()
        sec["b"] = sec.rc.map(med).fillna(trsec.y.median())
        sec["em"], sec["eb"] = (sec.p - sec.y).abs(), (sec.b - sec.y).abs()
        by = sec.groupby("rc")[["em", "eb"]].mean().round(3)
        by["n"] = sec.groupby("rc").size()
        res.append(dict(fold=int(f), sections=len(sec), segments=len(te), mae_model=round(float(sec.em.mean()), 4),
                        mae_class_median=round(float(sec.eb.mean()), 4), model_wins=bool(sec.em.mean() < sec.eb.mean()),
                        by_class=by.reset_index().values.tolist(), iterations=int(m.n_iter_), seconds=round(time.time() - t0, 1)))
    return res


def step_sample():
    df = folds(pd.read_parquet(FEAT))
    res = evaluate(df, [0])
    log(step="sample", result=res, fold_sizes=df[df.aadt.notna()].groupby("vfold").sid.nunique().to_dict())


def step_cv():
    df = folds(pd.read_parquet(FEAT))
    res = evaluate(df, [0, 1, 2, 3, 4])
    passed = all(r["model_wins"] for r in res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"volume-cv-{TODAY}.json").write_text(json.dumps(dict(result=res, passed=passed), indent=1, default=str))
    log(step="cv", passed=passed, result=res)


STEPS = [("features", step_features), ("sample", step_sample), ("cv", step_cv)]

if __name__ == "__main__":
    want = sys.argv[1:] or ["sample"]
    for name, fn in STEPS:
        if name in want:
            t = time.time()
            log(step=name, status="start")
            fn()
            log(step=name, status="done", seconds=round(time.time() - t, 1))
