"""Fit and score models M0 to M3 for the San Francisco tile-embedding baseline.

Pre-registration: docs/baseline-tile-embeddings-sf.md (branch ontology-audit). Reads the feature table
written by features.py and writes aggregate metrics only (metrics.json). Runs on the Mac mini.
"""
import os
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingRegressor

OUT = os.path.expanduser("~/geometis-data/gkg/exports/baseline-sf")
SEED = 20261207

EXPOSURE = ["log_len", "log_aadt", "aadt_missing", "rc_code"]
STRUCT = ["speed_limit_mph", "city_speed_limit_mph", "school_zone", "grade", "max_abs_grade", "is_bridge",
          "is_tunnel", "lts_low", "lts_high", "pci", "n_bikeway", "max_degree", "any_signal", "any_ped_signal",
          "n_stops", "n_loading_zones", "cites_2018_2021", "pop_density", "job_density", "zero_vehicle_share",
          "median_household_income"]


def deviance(y, mu):
    mu = np.clip(mu, 1e-9, None)
    t = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0.0)
    return 2.0 * np.sum(t - (y - mu))


def score(y, mu, len_m, base_rate):
    null = base_rate * len_m
    d2 = 1.0 - deviance(y, mu) / deviance(y, null)
    k = max(1, int(round(0.10 * len(y))))
    top = np.argsort(-mu)[:k]
    capture = y[top].sum() / max(y.sum(), 1)
    rho = spearmanr(mu, y).correlation
    return {"d2": float(d2), "top10_capture": float(capture), "spearman": float(rho)}


def fit_predict(Xtr, ytr, Xte):
    m = HistGradientBoostingRegressor(loss="poisson", learning_rate=0.05, max_iter=500, max_leaf_nodes=31,
                                      min_samples_leaf=50, l2_regularization=1.0, early_stopping=True,
                                      validation_fraction=0.10, random_state=SEED)
    m.fit(Xtr, ytr)
    return m.predict(Xte), m.n_iter_


def main():
    df = pd.read_parquet(os.path.join(OUT, "features.parquet"))
    df = df[df.geoid.notna()].reset_index(drop=True)
    df["rc_code"] = df.rc.astype("category").cat.codes
    ae = sorted(c for c in df.columns if c.startswith("ae") and c[2:].isdigit()) + ["ae_coverage"]
    curb = sorted(c for c in df.columns if c.startswith("curb_"))
    sets = {"M0": EXPOSURE, "M1": EXPOSURE + ae, "M2": EXPOSURE + STRUCT + curb, "M3": EXPOSURE + STRUCT + curb + ae}

    tr = df.groupby("geoid")[["tx", "ty"]].first()
    km = KMeans(n_clusters=20, n_init=10, random_state=SEED).fit(tr[["tx", "ty"]].to_numpy())
    block = pd.Series(km.labels_, index=tr.index)
    rng = np.random.default_rng(SEED)
    fold_of_block = dict(zip(range(20), rng.permutation(np.arange(20) % 5)))
    df["fold"] = df.geoid.map(block).map(fold_of_block)
    east = tr.tx > tr.tx.median()
    df["east"] = df.geoid.map(east)

    y = df.crashes.to_numpy().astype(float)
    L = df.length_m.to_numpy()
    out = {"n_segments": int(len(df)), "n_crashes": int(y.sum()), "features": {k: len(v) for k, v in sets.items()},
           "cv": {}, "transfer": {}}
    for name, cols in sets.items():
        X = df[cols].to_numpy(dtype=float)
        folds = []
        for f in range(5):
            te = df.fold.to_numpy() == f
            mu, it = fit_predict(X[~te], y[~te], X[te])
            s = score(y[te], mu, L[te], y[~te].sum() / L[~te].sum())
            s.update(fold=f, n_test=int(te.sum()), crashes_test=int(y[te].sum()), iterations=int(it))
            folds.append(s)
        out["cv"][name] = {"folds": folds, **{f"{k}_mean": float(np.mean([s[k] for s in folds])) for k in ("d2", "top10_capture", "spearman")},
                           **{f"{k}_sd": float(np.std([s[k] for s in folds], ddof=1)) for k in ("d2", "top10_capture", "spearman")}}
        tr_res = {}
        for label, train_east in (("train_east_test_west", True), ("train_west_test_east", False)):
            trm = (df.east == train_east).to_numpy()
            mu, it = fit_predict(X[trm], y[trm], X[~trm])
            tr_res[label] = score(y[~trm], mu, L[~trm], y[trm].sum() / L[trm].sum())
        out["transfer"][name] = tr_res
        print(name, json.dumps({k: v for k, v in out["cv"][name].items() if k != "folds"}), json.dumps(tr_res))
    with open(os.path.join(OUT, "metrics.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
