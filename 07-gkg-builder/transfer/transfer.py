"""Transfer test, hypothesis 1, first pair: does a crash model trained in one city predict crashes in another?

python -I transfer.py DIR CITY_A CITY_B OUT.json      (reads the tables of units.py; aggregates only in OUT.json)
For each direction (source -> target), five predictions of every target unit's 2024-2025 injury crashes:
  rate_source  simple crash rate per road class x tract density x length band (streets) or number of legs (intersections), from the source city
  rate_target  the same rates from the target city itself, 5 groups of 1 km blocks held out in turn
  (the _plain versions leave out length and legs: the older baseline B0)
  model_source gradient-boosted trees trained on the source city only (A2; A1, the street's own attributes, as a secondary run)
  model_target the same trees trained on the target city, same 5 held-out groups (the best that this recipe can do with local crashes)
  mean         the target's average rate (segments per km, intersections each)
Reading, written before any model ran (December 31, 2026):
  1. Headroom: model_target must beat rate_target (interval above zero), otherwise the recipe learns nothing even at home and the pair decides nothing.
  2. Transfer works for the pair if model_source beats rate_source (interval above zero) in both directions; in one direction only it is mixed.
  3. A pass says that one city's model ranks the other city's streets better than simple rates do. It says nothing yet about the fingerprint.
Scaling uses the target's own crash total; the unscaled scores stand beside it.
Settings are chosen inside the training data only. Every prediction is scored twice: as it is, and after one scaling factor per unit kind
makes its total equal to the target's crash total. Main measure: Poisson deviance after scaling. Intervals: 2,000 resamples of 1 km blocks.
"""
import json, os, sys, time
os.environ["OMP_NUM_THREADS"] = "1"   # one thread per fit, several fits at once: the threads of one fit mostly waited for each other (job 691)
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor

SPACE = {"learning_rate": [0.03, 0.05, 0.1], "max_leaf_nodes": [15, 31, 63], "min_samples_leaf": [20, 50, 100], "l2_regularization": [0.0, 1.0, 10.0], "max_iter": [300, 600]}
TRIALS = 16
# Small trees, added on December 31, 2026 after job 691b: an independent recount (jobs 695, 695b) showed that the 16 drawn settings held only trees that
# overfit. The choice still uses the training city alone. The change came after the first result for San Francisco and Oakland was seen, so this pair
# no longer counts as a clean test of it; the next cities do, with these 24 settings unchanged.
SMALL = [dict(learning_rate=a, max_leaf_nodes=b, min_samples_leaf=c, l2_regularization=1.0, max_iter=d) for a, b, c, d in ((0.05, 3, 50, 300), (0.05, 4, 50, 300),
         (0.05, 7, 50, 150), (0.05, 7, 50, 300), (0.05, 7, 100, 300), (0.03, 7, 50, 300), (0.05, 15, 50, 100), (0.05, 15, 50, 300))]
A1 = ["log_len", "rc", "speed", "grade", "max_grade", "bridge", "tunnel", "max_degree", "stops", "pop_density"]


def dev(y, m):
    m = np.clip(m, 1e-9, None)
    with np.errstate(divide="ignore", invalid="ignore"): t = np.where(y > 0, y * np.log(y / m), 0.0)
    return 2 * (t - y + m)


def groups(d, seed=20261231):
    b = np.sort(d.block.unique()); r = np.random.default_rng(seed).permutation(len(b)) % 5
    return d.block.map(dict(zip(b, r))).to_numpy()


def trees(tr, te, cols):
    """Trees with the best of 24 settings, chosen by held-out blocks of the training data (the fit itself has no randomness)."""
    X, Z, e, y = tr[cols].to_numpy(float), te[cols].to_numpy(float), tr.e.to_numpy(), tr.y.to_numpy(float); k = ~np.isnan(X).all(0); X, Z = X[:, k], Z[:, k]; g = groups(tr, 7)
    r = np.random.default_rng(1); cs = [{k: v[r.integers(len(v))] for k, v in SPACE.items()} for _ in range(TRIALS)] + SMALL; t = time.time()
    out = Parallel(n_jobs=6)(delayed(fit_predict)(c, X[g != h], y[g != h] / e[g != h], e[g != h], X[g == h]) for c in cs for h in range(5))
    sc = [sum(dev(y[g == h], out[n * 5 + h] * e[g == h]).sum() for h in range(5)) for n in range(len(cs))]
    print(f"{len(y)} training units, {X.shape[1]} attributes, setting {int(np.argmin(sc))}, {time.time() - t:.0f} s", flush=True)
    return fit_predict(cs[int(np.argmin(sc))], X, y / e, e, Z) * te.e.to_numpy()


def fit_predict(c, X, y, w, Z):
    return HistGradientBoostingRegressor(loss="poisson", random_state=0, early_stopping=False, **c).fit(X, y, sample_weight=w).predict(Z)


def rates(tr, te, cell="cell"):
    """Crash rate per cell; half a crash is added at the class's rate so that no cell predicts zero."""
    allr = tr.y.sum() / tr.e.sum(); c = tr.groupby("cls")[["y", "e"]].sum(); c = (c.y + 0.5) / (c.e + 0.5 / allr)
    q = tr.groupby(cell)[["y", "e"]].sum(); b = q.index.str.split("|").str[0].map(c); r = (q.y + 0.5) / (q.e + 0.5 / b)
    return (te[cell].map(r).fillna(te.cls.map(c)).fillna(allr) * te.e).to_numpy()


def heldout(f, d):
    g = groups(d); o = np.zeros(len(d))
    for h in range(5): o[g == h] = f(d[g != h].reset_index(drop=True), d[g == h].reset_index(drop=True))
    return o


def capture(y, m, w, share=0.1):
    t = pd.DataFrame({"r": [float(f"{v:.9g}") for v in m / w], "w": w, "y": y}).groupby("r")[["w", "y"]].sum().sort_index(ascending=False)
    return float((t.y * ((share * w.sum() - (t.w.cumsum() - t.w)) / t.w).clip(0, 1)).sum() / y.sum())


PAIRS = (("model_target", "rate_target"), ("model_source", "rate_source"), ("model_source", "rate_target"), ("model_target", "model_source"), ("model_source", "rate_source_plain"),
         ("model_source", "rate_target_plain"), ("model_source", "model_source_street_only"), ("rate_source", "mean"), ("model_source", "mean"), ("model_target", "mean"))


def boot(B, m, k):
    """Percent by which m's deviance lies below k's, with a 95% interval over 2,000 resamples of the target's blocks."""
    V = B[[m, k]].to_numpy(); b = V[np.random.default_rng(1).integers(len(V), size=(2000, len(V)))].sum(1)
    return [round(float(100 * (1 - V[:, 0].sum() / V[:, 1].sum())), 2)] + np.percentile(100 * (1 - b[:, 0] / b[:, 1]), [2.5, 97.5]).round(2).tolist()


def main():
    d, a, b, out = sys.argv[1:5]; D = {}
    for c in (a, b):
        t = pd.read_parquet(f"{d}/{c}-x.parquet").merge(pd.read_parquet(f"{d}/{c}-y.parquet"), on="urn", validate="1:1")
        D[c] = t.assign(cls=t.cell.str.split("|").str[0], e=np.where(t.unit == "segment", t.length_m.clip(lower=1) / 1000, 1.0))
    drop = {"urn", "unit", "block", "y", "cell", "cell_band", "cls", "e", "length_m"}; full = [c for c in D[a] if c not in drop]; res = {}
    for s, t in ((a, b), (b, a)):
        P, tgt = [], []
        for u in ("segment", "intersection"):
            S, T = (D[c][D[c].unit == u].reset_index(drop=True) for c in (s, t)); a1 = [c for c in full if c in A1 or c.startswith(("mean_", "max_")) or c in ("degree", "top_class")]
            P.append(pd.DataFrame({"rate_source": rates(S, T, "cell_band"), "rate_target": heldout(lambda x, z: rates(x, z, "cell_band"), T), "rate_source_plain": rates(S, T), "rate_target_plain": heldout(rates, T), "model_source": trees(S, T, full), "model_source_street_only": trees(S, T, a1),
                "model_target": heldout(lambda x, z: trees(x, z, full), T), "mean": T.y.sum() / T.e.sum() * T.e})); tgt.append(T)
        r = {"crashes": {}, "unscaled": {}, "scaled": {}, "capture10": {}, "total_ratio": {}}; L = []
        for p, T in zip(P, tgt):
            u, y = T.unit[0], T.y.to_numpy(float); r["crashes"][u] = int(y.sum()); q = p * (y.sum() / p.sum())
            r["total_ratio"][u] = (p.sum() / y.sum()).round(3).to_dict(); r["unscaled"][u] = {c: float(dev(y, p[c]).sum()) for c in p}
            r["scaled"][u] = {c: float(dev(y, q[c]).sum()) for c in p}; r["capture10"][u] = {c: capture(y, p[c].to_numpy(), T.e.to_numpy()) for c in p}
            L.append(pd.DataFrame({c: dev(y, q[c]) for c in p}).assign(block=T.block))
            r.setdefault("by_unit_model_vs_rate_source", {})[u] = boot(L[-1].groupby("block").sum(), "model_source", "rate_source")
        B = pd.concat(L).groupby("block").sum(); r["total_scaled"] = B.sum().to_dict()
        r["reduction_pct"] = {f"{m} vs {k}": boot(B, m, k) for m, k in PAIRS}
        res[f"{s} -> {t}"] = r
    json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
