"""Row 8 (docs/fingerprint-prediction-design-2027-01-01.md): predict new cities from the five known cities, guided by the fingerprint.

python predict8.py freeze KNOWN_TABLES FIVE.json FP_KNOWN FROZEN_DIR        before any new city has a crash table: five source models, pooled rates, fingerprint scaling, city F
python predict8.py score FROZEN_DIR NEW_TABLES FP_NEW OUT.json CITY...      the new cities (short names, e.g. san-jose)
Each source city's model (24 settings of transfer.py, chosen inside the source city) scores the new city's units; each score is scaled to the same total
per unit kind, and the prediction is their weighted mean. Predictions:
  A fingerprint weights 1/d^2    B equal weights    C 1/km^2    D simple crash rates pooled from the five known cities
  E the new city's own simple rates (held-out blocks; uses its records)    F the known city with the lowest mean loss over the other four known cities
d: each fingerprint value as a z-score with the mean and standard deviation of the FIVE KNOWN cities (frozen), root mean square difference within each
factor, mean over the factors; values missing in any known or new city are left out for all; a lost factor stops the run unless --accept-lost.
No crash record of the new city enters A, B, C, D or F; its total only scales the scores. Measure: Poisson deviance; 95% intervals over 1 km blocks.
Verdict (five new cities): SUPPORT if A has a lower deviance than B and than F in all five, and than D in at least four; the note "not separable from
geographic closeness" is added unless A also beats C in all five. AGAINST if A's mean loss (percent above the new city's own model) is equal to or higher
than B's or F's. Otherwise UNDECIDED.
"""
import hashlib, json, os, pickle, sys
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor
import transfer as T
import transfer5 as T5

KNOWN = ["san-francisco", "oakland", "sacramento", "fresno", "riverside"]
FACTORS = {"FACTOR_01", "FACTOR_03", "FACTOR_04", "FACTOR_05", "FACTOR_06", "FACTOR_07", "FACTOR_08", "FACTOR_09", "FACTOR_13", "FACTOR_17"}
XY = {"san-francisco": (37.76, -122.44), "oakland": (37.80, -122.22), "sacramento": (38.57, -121.47), "fresno": (36.78, -119.79), "riverside": (33.94, -117.39),
      "san-jose": (37.30, -121.87), "san-diego": (32.81, -117.13), "long-beach": (33.80, -118.17), "stockton": (37.98, -121.30), "bakersfield": (35.35, -119.04)}
DROP = {"urn", "unit", "block", "y", "cell", "cell_band", "cls", "e", "length_m"}


def km(a, b):
    a, b = np.radians(XY[a]), np.radians(XY[b]); return 6371 * float(np.arccos(min(1, np.sin(a[0]) * np.sin(b[0]) + np.cos(a[0]) * np.cos(b[0]) * np.cos(a[1] - b[1]))))


def table(d, c):
    t = pd.read_parquet(f"{d}/us-ca-{c}-x.parquet").merge(pd.read_parquet(f"{d}/us-ca-{c}-y.parquet"), on="urn", validate="1:1")
    return t.assign(cls=t.cell.str.split("|").str[0], e=np.where(t.unit == "segment", t.length_m.clip(lower=1) / 1000, 1.0))


def model(tr, cols):
    """The choice and the fit of transfer.trees, with the fitted model kept."""
    X, e, y = tr[cols].to_numpy(float), tr.e.to_numpy(), tr.y.to_numpy(float); k = ~np.isnan(X).all(0); X = X[:, k]; g = T.groups(tr, 7)
    r = np.random.default_rng(1); cs = [{q: v[r.integers(len(v))] for q, v in T.SPACE.items()} for _ in range(T.TRIALS)] + T.SMALL
    out = Parallel(n_jobs=6)(delayed(T.fit_predict)(c, X[g != h], y[g != h] / e[g != h], e[g != h], X[g == h]) for c in cs for h in range(5))
    sc = [sum(T.dev(y[g == h], out[n * 5 + h] * e[g == h]).sum() for h in range(5)) for n in range(len(cs))]; b = int(np.argmin(sc))
    m = HistGradientBoostingRegressor(loss="poisson", random_state=0, early_stopping=False, **cs[b]).fit(X, y / e, sample_weight=e)
    print(len(tr), "units, setting", b, flush=True); return {"model": m, "columns": [c for c, q in zip(cols, k) if q], "setting": b}


def raw_fp(folder, cities):
    V = {}
    for c in cities:
        for x in json.load(open(f"{folder}/cityfp-{c}.json"))["components"]:
            if not x["factor"].endswith("_OLD"): V.setdefault((x["factor"], x["component"]), {})[c] = x["value"]
    return pd.DataFrame(V).T.reindex(columns=cities).astype(float)


def logs(F):
    F = F.copy()
    for i in F.index:
        if i[1].startswith(T5.LOG):
            if not (F.loc[i].dropna() > 0).all(): raise SystemExit(f"{i} holds a zero or a negative value and cannot enter as a logarithm")
            F.loc[i] = np.log(F.loc[i])
    return F


def freeze(tables, five, fp, out):
    os.makedirs(out, exist_ok=False); D = {c: table(tables, c) for c in KNOWN}; cols = [c for c in D[KNOWN[0]] if c not in DROP]
    if "d_station" in cols: raise SystemExit("the station attribute must not be here")
    M = {(c, u): model(D[c][D[c].unit == u].reset_index(drop=True), cols) for c in KNOWN for u in ("segment", "intersection")}
    pool = pd.concat(D.values(), ignore_index=True)[["unit", "y", "e", "cls", "cell", "cell_band"]]
    five = json.load(open(five)); dv = five["deviance_scaled"]
    if any(int(D[c].y[D[c].unit == u].sum()) != five["crashes"][c][u] for c in KNOWN for u in ("segment", "intersection")): raise SystemExit("FIVE.json was made from other crash tables")
    loss = {s: float(np.mean([100 * (dv[t][f"model:{s}"] / dv[t]["model_own"] - 1) for t in KNOWN if t != s])) for s in KNOWN}
    F = raw_fp(fp, KNOWN); best = min(loss, key=loss.get)
    pickle.dump({"models": M, "pool": pool, "fingerprints": F, "loss": loss, "best": best}, open(f"{out}/frozen.pkl", "wb"))
    R = {"best general source": best, "mean loss over the other four known cities": {k: round(v, 2) for k, v in loss.items()}, "settings": {f"{c} {u}": m["setting"] for (c, u), m in M.items()},
         "sha256": hashlib.sha256(open(f"{out}/frozen.pkl", "rb").read()).hexdigest(), "code": {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in ("predict8.py", "transfer.py", "transfer5.py", "units.py")}}
    json.dump(R, open(f"{out}/frozen.json", "w"), indent=1); print(json.dumps(R, indent=1))


def distances(F0, fp, new, accept):
    N = raw_fp(fp, new); F = pd.concat([F0, N.reindex(F0.index)], axis=1); gone = F.index[F.isna().any(axis=1)]; F = logs(F.drop(gone)); K = F[KNOWN]
    flat = K.index[K.std(axis=1, ddof=0) < 1e-12]; F, K = F.drop(flat), K.drop(flat); Z = F.sub(K.mean(axis=1), axis=0).div(K.std(axis=1, ddof=0), axis=0)
    lost = FACTORS - set(F.index.get_level_values(0))
    print("left out:", [" | ".join(i) for i in [*gone, *flat]], "| factors lost:", sorted(lost) or "none")
    if lost and not accept: raise SystemExit("a whole factor is missing; accept its loss in writing first")
    return pd.DataFrame({t: {s: float((((Z[t] - Z[s]) ** 2).groupby(level=0).mean() ** 0.5).mean()) for s in KNOWN} for t in new}), Z


def score(frozen, tables, fp, out, cities):
    cities = [c for c in cities if not c.startswith("--")]; W = pickle.load(open(f"{frozen}/frozen.pkl", "rb")); J = json.load(open(f"{frozen}/frozen.json"))
    if hashlib.sha256(open(f"{frozen}/frozen.pkl", "rb").read()).hexdigest() != J["sha256"]: raise SystemExit("the frozen models changed")
    if any(hashlib.sha256(open(f, "rb").read()).hexdigest() != h for f, h in J["code"].items()): raise SystemExit("the code changed after the freeze")
    d, Z = distances(W["fingerprints"], fp, cities, "--accept-lost" in sys.argv); best = W["best"]; norm = lambda w: w / w.sum(); res = {"best general source": best, "cities": {}}
    for t in cities:
        X = table(tables, t); near = d[t].idxmin(); g = pd.Series({s: km(s, t) for s in KNOWN}); one = lambda c: pd.Series({s: float(s == c) for s in KNOWN})
        w = {"A": norm(1 / d[t] ** 2), "B": norm(pd.Series(1.0, KNOWN)), "C": norm(1 / g ** 2), "F": one(best), "A, 1/d": norm(1 / d[t]), "A, 1/d^4": norm(1 / d[t] ** 4), "nearest fingerprint": one(near)}
        w |= {f"only {s}": one(s) for s in KNOWN}; L = []
        for u in ("segment", "intersection"):
            x = X[X.unit == u].reset_index(drop=True); y = x.y.to_numpy(float); e = x.e.to_numpy(); S = {}
            for s in KNOWN: m = W["models"][(s, u)]; p = m["model"].predict(x[m["columns"]].to_numpy(float)) * e; S[s] = p / p.sum()
            P = {k: sum(v[s] * S[s] for s in KNOWN) for k, v in w.items()}; P["D"] = T.rates(W["pool"][W["pool"].unit == u], x, "cell_band")
            P["E"] = T.heldout(lambda a, b: T.rates(a, b, "cell_band"), x); cols = [c for c in x if c not in DROP]; P["own model"] = T.heldout(lambda a, b: T.trees(a, b, cols), x)
            P["mean"] = e; L.append(pd.DataFrame({k: T.dev(y, p * y.sum() / p.sum()) for k, p in P.items()}).assign(block=x.block, unit=u))
        L = pd.concat(L); B = L.drop(columns="unit").groupby("block").sum(); dv = B.sum(); q = {k: T.boot(B, "A", k) for k in "BCDEF"}
        res["cities"][t] = {"crashes": X.groupby("unit").y.sum().to_dict(), "distance": d[t].round(3).to_dict(), "km": g.round(0).to_dict(), "weights": {k: w[k].round(3).to_dict() for k in "ABC"}, "nearest": near,
            "deviance": dv.round(6).to_dict(), "loss_pct": {k: round(float(100 * (dv[k] / dv["own model"] - 1)), 8) for k in dv.index}, "A vs": q,
            "A vs, by kind": {u: {k: T.boot(L[L.unit == u].drop(columns="unit").groupby("block").sum(), "A", k) for k in "BDF"} for u in ("segment", "intersection")}, "F vs D": T.boot(B, "F", "D"), "own model vs E": T.boot(B, "own model", "E")}
    C = res["cities"]; win = {k: sum(c["deviance"]["A"] < c["deviance"][k] for c in C.values()) for k in "BCDEF"}; mean = {k: float(np.mean([c["loss_pct"][k] for c in C.values()])) for k in ["A", "B", "C", "D", "E", "F", "A, 1/d", "A, 1/d^4", "nearest fingerprint"]}
    n = len(C)
    if n != 5: v = f"no verdict: {n} of 5 cities"
    elif win["B"] == 5 and win["F"] == 5 and win["D"] >= 4: v = "SUPPORTS hypothesis 1" + ("" if win["C"] == 5 else ", not separable from geographic closeness")
    elif mean["A"] >= mean["B"] or mean["A"] >= mean["F"]: v = "AGAINST hypothesis 1"
    else: v = "UNDECIDED"
    res |= {"cities in which A beats": win, "mean loss percent": {k: round(x, 2) for k, x in mean.items()}, "verdict": v}; json.dump(res, open(out, "w"), indent=1, default=float); print(json.dumps(res, indent=1, default=float)); print(Z.round(2).to_string())


if __name__ == "__main__":
    freeze(*sys.argv[2:6]) if sys.argv[1] == "freeze" else score(*sys.argv[2:6], sys.argv[6:])
