"""Hypothesis 1 with five cities: every city's crash model in every other city (20 directed pairs), then transfer loss against fingerprint distance.

python -I transfer5.py crashes DIR OUT.json CITY [CITY ...]        models and scores, with the functions and the 24 settings of transfer.py unchanged
python -I transfer5.py distance OUT.json FP_DIR RESULT.json        fingerprint distances and the test; runs after "crashes"
The reading is fixed in docs/five-city-test-2026-12-31.md.
"""
import itertools, json, sys
from pathlib import Path
import transfer as T
import numpy as np, pandas as pd

SHORT = lambda g: g.replace("us-ca-", "")
LOG = ("population", "urbanized land", "jobs reachable", "median household income", "enplanements", "lodging", "bridges", "tunnels")   # right-skewed amounts: logarithm first


def crashes(d, out, cities):
    D = {}
    for c in cities:
        t = pd.read_parquet(f"{d}/{c}-x.parquet").merge(pd.read_parquet(f"{d}/{c}-y.parquet"), on="urn", validate="1:1")
        D[c] = t.assign(cls=t.cell.str.split("|").str[0], e=np.where(t.unit == "segment", t.length_m.clip(lower=1) / 1000, 1.0))
    drop = {"urn", "unit", "block", "y", "cell", "cell_band", "cls", "e", "length_m"}; full = [c for c in D[cities[0]] if c not in drop]
    a1 = [c for c in full if c in T.A1 or c.startswith(("mean_", "max_")) or c in ("degree", "top_class")]
    L = {}; R = {"capture10": {}, "total_ratio": {}, "crashes": {}}
    def score(t, u, name, p, X):
        y = X.y.to_numpy(float); q = p * y.sum() / p.sum()
        L.setdefault((t, name), []).append(pd.DataFrame({"dev": T.dev(y, q), "raw": T.dev(y, p), "block": X.block}))
        R["capture10"].setdefault(SHORT(t), {}).setdefault(u, {})[name] = T.capture(y, p, X.e.to_numpy()); R["total_ratio"].setdefault(SHORT(t), {}).setdefault(u, {})[name] = float(p.sum() / y.sum())
    for u in ("segment", "intersection"):
        U = {c: D[c][D[c].unit == u].reset_index(drop=True) for c in cities}
        for t in cities:
            X = U[t]; R["crashes"].setdefault(SHORT(t), {})[u] = int(X.y.sum())
            score(t, u, "mean", (X.y.sum() / X.e.sum() * X.e).to_numpy(), X)
            score(t, u, "rate_own", T.heldout(lambda x, z: T.rates(x, z, "cell_band"), X), X)
            score(t, u, "model_own", T.heldout(lambda x, z: T.trees(x, z, full), X), X)
        for s in cities:
            others = [c for c in cities if c != s]; Z = pd.concat([U[c] for c in others], keys=others)
            pf, ps, pr = T.trees(U[s], Z, full), T.trees(U[s], Z, a1), T.rates(U[s], Z, "cell_band"); k = Z.index.get_level_values(0)
            for t in others:
                for n, p in (("model", pf), ("street", ps), ("rate", pr)): score(t, u, f"{n}:{SHORT(s)}", np.asarray(p)[k == t], U[t])
    S = {k: pd.concat(v) for k, v in L.items()}; dv, pct, raw = {}, {}, {}
    for t in cities:
        B = pd.DataFrame({n: x.groupby("block").dev.sum() for (c, n), x in S.items() if c == t}); dv[SHORT(t)] = B.sum().to_dict()
        raw[SHORT(t)] = {n: float(x.raw.sum()) for (c, n), x in S.items() if c == t}; g = pct[SHORT(t)] = {"model_own vs rate_own": T.boot(B, "model_own", "rate_own")}
        for s in cities:
            if s == t: continue
            s_ = SHORT(s); g[f"model:{s_} vs rate:{s_}"] = T.boot(B, f"model:{s_}", f"rate:{s_}"); g[f"model:{s_} vs rate_own"] = T.boot(B, f"model:{s_}", "rate_own")
            g[f"model:{s_} vs street:{s_}"] = T.boot(B, f"model:{s_}", f"street:{s_}"); g[f"model:{s_} vs mean"] = T.boot(B, f"model:{s_}", "mean")
    R |= {"cities": [SHORT(c) for c in cities], "deviance_scaled": dv, "deviance_unscaled": raw, "reduction_pct": pct}
    json.dump(R, open(out, "w"), indent=1); print(json.dumps(R, indent=1))


def load_fp(folder, cities):
    V = {}
    for c in cities:
        for x in json.load(open(Path(folder) / f"cityfp-{c}.json"))["components"]:
            if not x["factor"].endswith("_OLD"): V.setdefault((x["factor"], x["component"]), {})[c] = x["value"]
    F = pd.DataFrame(V).T.reindex(columns=cities).astype(float); left_out = F.index[F.isna().any(axis=1)].tolist(); F = F.dropna()
    for i in F.index:
        if i[1].startswith(LOG) or any(w in i[1] for w in ("enplanements",)): F.loc[i] = np.log(F.loc[i].clip(lower=1e-6)) if (F.loc[i] > 0).all() else F.loc[i]
    same = F.index[F.std(axis=1) < 1e-12].tolist()
    return F.drop(same), left_out + same


def distance(F):
    """Values as z-scores over the cities; root mean square difference within each factor; mean over the factors."""
    Z = F.sub(F.mean(axis=1), axis=0).div(F.std(axis=1, ddof=0), axis=0); c = list(F.columns); M = pd.DataFrame(0.0, c, c); parts = {}
    for a, b in itertools.combinations(c, 2):
        f = ((Z[a] - Z[b]) ** 2).groupby(level=0).mean() ** 0.5; M.loc[a, b] = M.loc[b, a] = f.mean(); parts[f"{a}-{b}"] = f.round(3).to_dict()
    return M, parts


def spearman(a, b): return float(pd.Series(a).rank().corr(pd.Series(b).rank()))


def test(M, loss, cities):
    """Spearman correlation over unordered pairs of distance with transfer loss (mean of both directions); every relabeling of the cities gives the null."""
    pr = list(itertools.combinations(cities, 2)); y = [(loss[a][b] + loss[b][a]) / 2 for a, b in pr]
    rho = lambda q: spearman([M.loc[q[a], q[b]] for a, b in pr], y)
    obs = rho({c: c for c in cities}); null = [rho(dict(zip(cities, q))) for q in itertools.permutations(cities)]
    nearest = {t: {"nearest": min((M.loc[t, s], s) for s in cities if s != t)[1], "best": min((loss[s][t], s) for s in cities if s != t)[1],
                   "rank_of_nearest": 1 + sum(loss[s][t] < loss[min((M.loc[t, x], x) for x in cities if x != t)[1]][t] for s in cities if s != t)} for t in cities}
    return {"spearman": round(obs, 3), "p_one_sided": round(float(np.mean([n >= obs - 1e-12 for n in null])), 4), "relabelings": len(null), "nearest_city": nearest}


def distances(out, fp, result):
    R = json.load(open(out)); cities = R["cities"]; d = R["deviance_scaled"]
    loss = {s: {t: 100 * (d[t][f"model:{s}"] / d[t]["model_own"] - 1) for t in cities if t != s} for s in cities}
    street = {s: {t: 100 * (d[t][f"street:{s}"] / d[t]["model_own"] - 1) for t in cities if t != s} for s in cities}
    F, left = load_fp(fp, cities); M, parts = distance(F)
    xy = {"san-francisco": (37.76, -122.44), "oakland": (37.80, -122.22), "sacramento": (38.57, -121.47), "fresno": (36.78, -119.79), "riverside": (33.94, -117.39)}
    km = lambda a, b: 6371 * np.arccos(min(1, np.sin(np.radians(a[0])) * np.sin(np.radians(b[0])) + np.cos(np.radians(a[0])) * np.cos(np.radians(b[0])) * np.cos(np.radians(a[1] - b[1]))))
    K = pd.DataFrame({a: {b: 0.0 if a == b else float(np.log(km(xy[a], xy[b]))) for b in cities} for a in cities})
    metro = F.index.get_level_values(0) == "FACTOR_17"; air = F.index.get_level_values(1).str.contains("enplanements"); overture = F.index.get_level_values(0).isin(["FACTOR_01"]) | F.index.get_level_values(1).str.contains("lodging|bridges|tunnels")
    res = {"loss_pct": loss, "distance": M.round(3).to_dict(), "by_factor": parts, "values_used": [" | ".join(i) for i in F.index], "left_out": [" | ".join(i) for i in left],
           "test": {"fingerprint": test(M, loss, cities), "geographic distance": test(K, loss, cities), "fingerprint, street-only models": test(M, street, cities),
                    "fingerprint without metro-wide values": test(distance(F[~(metro | air)])[0], loss, cities), "fingerprint without map-dependent values": test(distance(F[~overture])[0], loss, cities)}}
    res["leave_one_factor_out"] = {f: test(distance(F[F.index.get_level_values(0) != f])[0], loss, cities)["spearman"] for f in sorted(set(F.index.get_level_values(0)))}
    json.dump(res, open(result, "w"), indent=1); print(json.dumps(res, indent=1)); print(F.round(3).to_string())


if __name__ == "__main__":
    sys.argv[1] == "crashes" and crashes(sys.argv[2], sys.argv[3], sys.argv[4:]); sys.argv[1] == "distance" and distances(*sys.argv[2:5])
