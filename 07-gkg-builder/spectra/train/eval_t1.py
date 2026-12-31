"""Stage 0 and later: score one feature set on task T1 (injury crashes) in one fold with one head seed.

python -I eval_t1.py LABELS.parquet FEATURES.parquet|B0|PAST OUT.json --fold F --seed S [--trials 8]

Runs on the Mac mini only (labels are Tier R). The head is Test 2's (09-demo/test2/evaluate.py): scikit-learn
histogram gradient boosting with a Poisson loss, 8 configurations drawn from Test 2's space with seed S, chosen by
mean Poisson deviance over the fold's 5 source CV groups (1 km blocks). Segment heads predict crashes per kilometer
with sample weight equal to length (rules, R-TC implementation). Held-out labels are read once, after the choice.

FEATURES.parquet holds one row per scored unit: column eid plus the feature columns (a baseline's attributes or an
embedding). B0 uses the column b0_cell of LABELS (road class or intersection class by area type; source mean rate
per cell, falling back to the class, then to the overall mean, as in Test 2). PAST passes the 2022-2023 counts
through the same head (R-TC, past-crash ranking for deviance); capture for the past-crash ranking needs no model and
is computed by capture_past().

Writes the measures of R-TC: raw Poisson deviance per stratum and in total (primary), deviance after refitting one
intercept for the held-out area (sensitivity), top-10% and top-5% capture for segments (by held-out length) and for
intersections (by count), and per-block sums for the block bootstrap. It also writes each held-out unit's
prediction, so that every later comparison uses exactly these numbers.
"""
import argparse, hashlib, json, os
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

SPACE = {"learning_rate": [0.03, 0.05, 0.1], "max_leaf_nodes": [15, 31, 63], "min_samples_leaf": [20, 50, 100],
         "l2_regularization": [0.0, 1.0, 10.0], "max_iter": [300, 600]}
SOURCE, HELD = 0, 2


def deviance(y, mu):
    mu = np.clip(mu, 1e-9, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(y > 0, y * np.log(y / mu), 0.0)
    return 2 * (t - (y - mu))


def configs(n, seed):
    rng = np.random.default_rng(seed)
    return [{k: v[rng.integers(len(v))] for k, v in SPACE.items()} for _ in range(n)]


def fit_predict(cfg, Xtr, ytr, wtr, Xte, seed):
    m = HistGradientBoostingRegressor(loss="poisson", random_state=seed, early_stopping=False, **cfg)
    m.fit(Xtr, ytr, sample_weight=wtr)
    return m.predict(Xte)


def exposure(d):
    return np.where(d.unit.values == "segment", d.length_m.values / 1000.0, 1.0)


def b0(src, dst):
    s = pd.DataFrame({"cell": src.b0_cell.values, "cls": src.b0_cell.str.split("|").str[0].values,
                      "y": src.y.values, "e": exposure(src)})
    cell = s.groupby("cell").apply(lambda g: g.y.sum() / g.e.sum(), include_groups=False)
    cls = s.groupby("cls").apply(lambda g: g.y.sum() / g.e.sum(), include_groups=False)
    rate = dst.b0_cell.map(cell).fillna(dst.b0_cell.str.split("|").str[0].map(cls)).fillna(s.y.sum() / s.e.sum())
    return rate.values * exposure(dst)


def head(src, dst, X_src, X_dst, cv, trials, seed):
    """Choose a configuration by source CV and predict the held-out units (one head per unit kind)."""
    es, ed = exposure(src), exposure(dst)
    ys = src.y.values / es
    best, best_dev, tuning = None, np.inf, []
    for i, cfg in enumerate(configs(trials, seed)):
        tot = 0.0
        for g in range(5):
            tr, te = cv != g, cv == g
            if te.sum() == 0 or tr.sum() == 0:
                continue
            tot += deviance(src.y.values[te], fit_predict(cfg, X_src[tr], ys[tr], es[tr], X_src[te], seed) * es[te]).sum()
        tuning.append({"trial": i, "config": cfg, "cv_mean_deviance": tot / len(src)})
        if tot < best_dev:
            best, best_dev = cfg, tot
    return fit_predict(best, X_src, ys, es, X_dst, seed) * ed, best, tuning


def capture(y, mu, length=None, share=0.10):
    """Share of crashes on the top `share` of units: by length for segments (ranked by predicted crashes per km), by count for intersections.
    Units with the same predicted rate share the rest of the top `share` evenly, because B0 gives whole cells one rate (register v88, GG).
    Until December 31, 2026, the row order decided such ties; the margins frozen on December 23 used that version."""
    y, w = np.asarray(y, float), np.ones(len(y)) if length is None else np.maximum(np.asarray(length, float), 1e-6)
    t = pd.DataFrame({"r": [float(f"{x:.9g}") for x in np.asarray(mu, float) / w], "w": w, "y": y}).groupby("r")[["w", "y"]].sum().sort_index(ascending=False)
    part = ((share * w.sum() - (t.w.cumsum() - t.w)) / t.w).clip(0, 1)
    return float((t.y * part).sum() / max(y.sum(), 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels"); ap.add_argument("features"); ap.add_argument("out")
    ap.add_argument("--fold", type=int, required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--trials", type=int, default=8)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: held-out labels are read once per feature set, fold and seed")
    U = pd.read_parquet(a.labels)
    role, cv = U[f"role_{a.fold}"].values, U[f"cv_{a.fold}"].values
    if a.features in ("B0", "PAST"):
        X, fname = None, a.features
    else:
        Fz = pd.read_parquet(a.features)
        U = U.merge(Fz, on="eid", how="left")
        fcols = [c for c in Fz.columns if c != "eid"]
        if any("crash" in c or c in ("y", "y_past") for c in fcols):
            raise SystemExit("lineage: a crash column among the features")
        X, fname = U[fcols].to_numpy(np.float64), hashlib.sha256(open(a.features, "rb").read()).hexdigest()
    res = {"fold": a.fold, "seed": a.seed, "features": a.features, "features_sha256": fname, "heads": {}}
    preds = []
    for unit in ("segment", "intersection"):
        m_src = (role == SOURCE) & (U.unit.values == unit)
        m_dst = (role == HELD) & (U.unit.values == unit)
        src, dst = U[m_src].reset_index(drop=True), U[m_dst].reset_index(drop=True)
        if a.features == "B0":
            mu, best, tuning = b0(src, dst), None, []
        else:
            Xs = src[["y_past"]].to_numpy(np.float64) if a.features == "PAST" else X[m_src]
            Xd = dst[["y_past"]].to_numpy(np.float64) if a.features == "PAST" else X[m_dst]
            # A column with no value among this head's source units (an intersection-only column in the segment
            # head, say) carries nothing and breaks scikit-learn's binning, so the head leaves it out.
            keep = ~np.all(np.isnan(Xs), axis=0)
            Xs, Xd = Xs[:, keep], Xd[:, keep]
            res.setdefault("columns_left_out", {})[unit] = int((~keep).sum())
            mu, best, tuning = head(src, dst, Xs, Xd, cv[m_src], a.trials, a.seed)
        # Held-out labels are read from here on.
        y = dst.y.values.astype(float)
        d_raw = deviance(y, mu)
        d_int = deviance(y, mu * (y.sum() / max(mu.sum(), 1e-9)))
        L = dst.length_m.values if unit == "segment" else None
        res["heads"][unit] = {
            "n": int(len(dst)), "crashes": int(y.sum()), "sum_raw_deviance": float(d_raw.sum()),
            "sum_deviance_refit_intercept": float(d_int.sum()), "best_config": best, "tuning": tuning,
            "capture10": capture(y, mu, L, 0.10), "capture5": capture(y, mu, L, 0.05),
            "by_stratum": {s: {"n": int(k.sum()), "crashes": int(y[k].sum()), "sum_raw_deviance": float(d_raw[k].sum())}
                           for s in sorted(dst.stratum.unique()) for k in [dst.stratum.values == s]},
            "by_block": pd.DataFrame({"b": dst.block.values, "d": d_raw, "y": y, "n": 1}).groupby("b").sum()
                          .reset_index().values.tolist()}
        preds.append(pd.DataFrame({"eid": dst.eid.values, "unit": unit, "mu": mu}))
    res["total_raw_deviance"] = sum(h["sum_raw_deviance"] for h in res["heads"].values())
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pd.concat(preds).to_parquet(a.out.replace(".json", "-pred.parquet"), index=False)
    json.dump(res, open(a.out, "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in res.items() if k != "heads"}),
          {u: {k: h[k] for k in ("n", "crashes", "sum_raw_deviance", "capture10")} for u, h in res["heads"].items()})


def capture_past(labels, fold):
    """Capture of the past-crash ranking (2022-2023 counts), which needs no model (R-TC)."""
    U = pd.read_parquet(labels)
    out = {}
    for unit in ("segment", "intersection"):
        d = U[(U[f"role_{fold}"] == HELD) & (U.unit == unit)]
        L = d.length_m.values if unit == "segment" else None
        out[unit] = {"capture10": capture(d.y.values.astype(float), d.y_past.values.astype(float) + 1e-6, L, 0.10)}
    return out


if __name__ == "__main__":
    main()
