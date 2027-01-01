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
LOG = ("population", "urbanized land", "jobs reachable", "median household income", "annual airport enplanements", "lodging", "bridges")   # right-skewed amounts: logarithm first; tunnels may be zero and stay as they are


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
    json.dump(R, open(out, "w"), indent=1); print(json.dumps(R, indent=1), flush=True)


def load_fp(folder, cities):
    V = {}
    for c in cities:
        for x in json.load(open(Path(folder) / f"cityfp-{c}.json"))["components"]:
            if not x["factor"].endswith("_OLD"): V.setdefault((x["factor"], x["component"]), {})[c] = x["value"]
    F = pd.DataFrame(V).T.reindex(columns=cities).astype(float); left_out = F.index[F.isna().any(axis=1)].tolist(); F = F.dropna()
    for i in F.index:
        if i[1].startswith(LOG):
            if not (F.loc[i] > 0).all(): raise SystemExit(f"{i} holds a zero or a negative value and cannot enter as a logarithm")
            F.loc[i] = np.log(F.loc[i])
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
    """Deciding test: for each target city, distance and loss of its sources, each minus the target's mean; Spearman over all directed pairs; every
    relabeling of the cities gives the null. Beside it: the same over unordered pairs with the mean loss of both directions."""
    dr = [(s, t) for t in cities for s in cities if s != t]; un = list(itertools.combinations(cities, 2)); g = [t for _, t in dr]
    cen = lambda v: (pd.Series(v) - pd.Series(v).groupby(g).transform("mean")).round(12).tolist()
    yd = cen([loss[s][t] for s, t in dr]); yu = [(loss[a][b] + loss[b][a]) / 2 for a, b in un]
    f1 = lambda q: spearman(cen([M.loc[q[s], q[t]] for s, t in dr]), yd); f2 = lambda q: spearman([M.loc[q[a], q[b]] for a, b in un], yu)
    Q = [dict(zip(cities, q)) for q in itertools.permutations(cities)]; same = {c: c for c in cities}; out = {"cities": list(cities), "relabelings": len(Q)}
    for n, f in (("within_target", f1), ("mean_of_two_directions", f2)):
        obs = f(same)
        if not np.isfinite(obs): raise SystemExit("the correlation cannot be computed")
        out[n] = {"spearman": round(obs, 3), "p_one_sided": round(float(np.mean([f(q) >= obs - 1e-12 for q in Q])), 4)}
    near = {t: min((M.loc[t, s], s) for s in cities if s != t)[1] for t in cities}
    out["nearest_city"] = {t: {"nearest": near[t], "best": min((loss[s][t], s) for s in cities if s != t)[1], "rank_of_nearest": 1 + sum(loss[s][t] < loss[near[t]][t] for s in cities if s != t)} for t in cities}
    return out


def verdicts(R, fp, geo):
    """The reading of docs/five-city-test-2026-12-31.md, counted by the code."""
    P = R["reduction_pct"]; C = R["cities"]; old = {"san-francisco", "oakland"}
    weak = [t for t in C if P[t]["model_own vs rate_own"][1] <= 0]
    pairs = [(s, t) for t in C if t not in weak for s in C if s != t and {s, t} != old]
    won = [(s, t) for s, t in pairs if P[t][f"model:{s} vs rate:{s}"][1] > 0]; n = len(pairs); yes, no = -(-7 * n // 9), n // 2
    A = "yes" if len(won) >= yes else "no" if len(won) <= no else "mixed"
    b = fp["within_target"]; B = "undecided" if len(fp["cities"]) < 4 else "support" if b["p_one_sided"] <= 0.05 else "no sign of a link" if b["spearman"] <= 0 else "undecided"
    if B == "support" and b["spearman"] <= geo["within_target"]["spearman"]: B += ", not separable from geographic closeness"
    return {"A": A, "A_counts": {"pairs": n, "passed": len(won), "yes_from": yes, "no_up_to": no, "targets_not_counted": weak, "not_passed": [f"{s} -> {t}" for s, t in pairs if (s, t) not in won],
            "pairs_that_beat_the_target's_own_rates": sum(P[t][f"model:{s} vs rate_own"][1] > 0 for s, t in pairs)}, "B": B}


def distances(out, fp, result):
    R = json.load(open(out)); every = R["cities"]; cities = [t for t in every if R["reduction_pct"][t]["model_own vs rate_own"][1] > 0]; d = R["deviance_scaled"]
    loss = {s: {t: 100 * (d[t][f"model:{s}"] / d[t]["model_own"] - 1) for t in cities if t != s} for s in cities}
    street = {s: {t: 100 * (d[t][f"street:{s}"] / d[t]["model_own"] - 1) for t in cities if t != s} for s in cities}
    F, left = load_fp(fp, every); M, parts = distance(F)
    xy = {"san-francisco": (37.76, -122.44), "oakland": (37.80, -122.22), "sacramento": (38.57, -121.47), "fresno": (36.78, -119.79), "riverside": (33.94, -117.39)}
    km = lambda a, b: 6371 * np.arccos(min(1, np.sin(np.radians(a[0])) * np.sin(np.radians(b[0])) + np.cos(np.radians(a[0])) * np.cos(np.radians(b[0])) * np.cos(np.radians(a[1] - b[1]))))
    K = pd.DataFrame({a: {b: 0.0 if a == b else float(np.log(km(xy[a], xy[b]))) for b in cities} for a in cities})
    want = {"FACTOR_01", "FACTOR_03", "FACTOR_04", "FACTOR_05", "FACTOR_06", "FACTOR_07", "FACTOR_08", "FACTOR_09", "FACTOR_13", "FACTOR_17"}; lost = want - set(F.index.get_level_values(0))
    print("left out:", left); print("factors lost:", sorted(lost) or "none")
    if lost and "--accept-lost" not in sys.argv: raise SystemExit("a whole factor is missing; accept its loss in writing first")
    metro = F.index.get_level_values(0) == "FACTOR_17"; air = F.index.get_level_values(1).str.contains("enplanements"); overture = F.index.get_level_values(0).isin(["FACTOR_01"]) | F.index.get_level_values(1).str.contains("lodging|bridges|tunnels|by walking|frequent stop|grade above")
    res = {"loss_pct": loss, "distance": M.round(3).to_dict(), "by_factor": parts, "values_used": [" | ".join(i) for i in F.index], "left_out": [" | ".join(i) for i in left],
           "test": {"fingerprint": test(M, loss, cities), "geographic distance": test(K, loss, cities), "fingerprint, street-only models": test(M, street, cities),
                    "fingerprint without metro-wide values": test(distance(F[~(metro | air)])[0], loss, cities), "fingerprint without map-dependent values": test(distance(F[~overture])[0], loss, cities)}}
    res["leave_one_factor_out"] = {f: test(distance(F[F.index.get_level_values(0) != f])[0], loss, cities)["within_target"]["spearman"] for f in sorted(set(F.index.get_level_values(0)))}
    Z = F.sub(F.mean(axis=1), axis=0).div(F.std(axis=1, ddof=0), axis=0); E = pd.DataFrame({a: {b: float(((Z[a] - Z[b]) ** 2).mean() ** 0.5) for b in every} for a in every})
    res["test"]["fingerprint, all values weighted equally"] = test(E, loss, cities); dec = [c for c in cities if c != "san-francisco"]
    if len(dec) >= 3: res["test"]["fingerprint, cities with the December map release only"] = test(M, loss, dec)
    res["verdicts"] = verdicts(R, res["test"]["fingerprint"], res["test"]["geographic distance"])
    json.dump(res, open(result, "w"), indent=1); print(json.dumps(res, indent=1)); print(F.round(3).to_string())


if __name__ == "__main__":
    sys.argv[1] == "crashes" and crashes(sys.argv[2], sys.argv[3], sys.argv[4:]); sys.argv[1] == "distance" and distances(*sys.argv[2:5])
