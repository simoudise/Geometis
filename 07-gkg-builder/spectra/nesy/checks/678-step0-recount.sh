#!/bin/bash
# Job 678 (independent checker): recount of Step 0 (job 674) with separate code written from docs/step0-specification-2026-12-31.md, sections 3 and 4. It imports no repository script.
# READS CRASH LABELS already scored by job 674. Read-only: it writes no file and trains nothing. It prints aggregates only and no crash count by rule, block or unit.
# The bootstrap uses its own seed. An interval end agrees if it lies within four standard errors of the simulation. Any disagreement ends the job with exit code 1.
~/geometis-venv/bin/python -I - <<'PY' || exit 1
import hashlib, json, os
import numpy as np, pandas as pd

H = os.path.expanduser("~"); S = H + "/geometis-data/stage0/step0/"; R = H + "/Geometis-mini/work/spectra/r665/"
LOG_SHA = "1ff0063816d55967cf21fb97a56b543590f6794287a1c1c2c5326c5a0d0af572"      # r5-score.json as printed in log 674
B, SEED, WEIGHT = 9999, 678, 5.0
KINDS = ("segment", "intersection"); T = ("ped", "bike", "other"); ALL = ("all",) + T
RULES = {"ped": {"austin_full": ["RR-01", "RR-02", "RR-03", "RR-04"], "austin_part": ["RR-02", "RR-03"], "hsm": ["RC-01", "RC-02", "RC-03"], "austin_node": ["RR-05"], "none": []},
         "bike": {"one_way": ["RR-09", "RR-11"], "two_lane": ["RR-10"], "none": []}}
bad = []
def check(name, ok):
    print(("ok        " if ok else "DISAGREES ") + name)
    if not ok: bad.append(name)
def same(a, b, tol=1e-8): return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

files = [S + "t1-by-type.parquet"] + [f"{R}{k}-draw{d}.parquet" for k in ("r5-units", "facts") for d in (1, 2)]
J = json.load(open(S + "r5-score.json"))
check("r5-score.json is the file of log 674", sha(S + "r5-score.json") == LOG_SHA)
check("the five inputs have the hashes that r5-score.json records", all(J["sha256"].get(os.path.basename(p)) == sha(p) for p in files))

L = pd.read_parquet(files[0]).sort_values(["unit", "urn"], kind="stable").reset_index(drop=True); N = len(L)
seg = (L.unit == "segment").to_numpy()
print("units", N, "segments", int(seg.sum()), "intersections", int((~seg).sum()), "blocks", L.block.nunique())
check("one row for each unit; segments and intersections only; every segment has a length", L.urn.is_unique and set(L.unit) == set(KINDS) and bool((L.length_m[seg] > 0).all()))
Y = {t: L["y_" + t].to_numpy(float) for t in T}; Y["all"] = L.y.to_numpy(float)
check("the three crash types add up to y for every unit", bool((Y["ped"] + Y["bike"] + Y["other"] == Y["all"]).all()) and min(v.min() for v in Y.values()) >= 0)
E = np.where(seg, L.length_m.to_numpy(float) / 1000, 1.0)
cell, cells = pd.factorize(L.b0_cell); cls, _ = pd.factorize(L.b0_cell.str.partition("|")[0]); blk, blocks = pd.factorize(L.block)
assert min(cell.min(), cls.min(), blk.min()) >= 0

F, G, ON = {}, {}, {}
for d in (1, 2):
    u = pd.read_parquet(f"{R}r5-units-draw{d}.parquet"); f = pd.read_parquet(f"{R}facts-draw{d}.parquet")
    check(f"draw {d}: labels and rule values cover the same units", len(u) == N and u.urn.is_unique and set(zip(u.urn, u.unit)) == set(zip(L.urn, L.unit)))
    u = u.set_index("urn").loc[L.urn]
    for t in ("ped", "bike"):
        G[d, t] = u[t + "_group"].to_numpy(object); F[d, t] = u[t + "_f"].to_numpy(float)
        assert set(G[d, t]) <= set(RULES[t]), "unknown group"
        own = np.ones(N)
        for r in sorted({r for rs in RULES[t].values() for r in rs}):
            v = f[f.rule == r].set_index("urn").value; assert v.index.is_unique and len(v)
            ON[d, r] = L.urn.isin(v.index).to_numpy()
            can = np.isin(G[d, t], [g for g, rs in RULES[t].items() if r in rs])
            own = own * np.where(can & ON[d, r], L.urn.map(v).fillna(1.0).to_numpy(float), 1.0)
        check(f"draw {d}: F for {t} equals the product of the values that fire in the group", np.allclose(own, F[d, t], rtol=1e-9))

def pooled(key, num, den, src, dst):
    """num / den summed by key over src, read off at dst; not a number where src has no such key."""
    n = int(key.max()) + 1; a = np.bincount(key[src], num[src], n); b = np.bincount(key[src], den[src], n)
    with np.errstate(invalid="ignore", divide="ignore"): return (a / b)[key[dst]]
def rate(y, src, dst, pull):
    m = y[src].sum() / E[src].sum(); assert m > 0
    n1, n2 = int(cls.max()) + 1, int(cell.max()) + 1
    y1, e1 = np.bincount(cls[src], y[src], n1), np.bincount(cls[src], E[src], n1)
    y2, e2 = np.bincount(cell[src], y[src], n2), np.bincount(cell[src], E[src], n2)
    up = np.zeros(n2, int); up[cell] = cls                                     # the road class of each cell
    w = WEIGHT if pull else 0.0
    with np.errstate(invalid="ignore", divide="ignore"):
        r1 = np.where(e1 > 0, (y1 + w) / (e1 + w / m), m)                      # class without source units: overall rate
        r2 = np.where(e2 > 0, (y2 + w) / (e2 + (w / r1[up] if pull else 0.0)), r1[up])
    return r2[cell[dst]]
def mean_factor(d, t, src, dst):
    g, _ = pd.factorize(G[d, t]); k = int(g.max()) + 1; f = F[d, t] * E; out = np.full(len(dst), np.nan)
    for key in (cell * k + g, cls * k + g, g):
        out = np.where(np.isnan(out), pooled(key, f, E, src, dst), out)
    return np.where(np.isnan(out), 1.0, out)

def dev(y, m):
    m = np.maximum(m, 1e-9); z = np.zeros(len(y)); p = y > 0; z[p] = y[p] * np.log(y[p] / m[p]); return 2 * (z - y + m)
def top10(y, m, w):
    r = m / w; o = np.argsort(-r); r, y, w = r[o], y[o], w[o]
    tie = np.r_[0, np.cumsum((r[:-1] - r[1:]) > 2e-9 * r[:-1])]                 # equal rates up to rounding form one tie
    ty, tw = np.bincount(tie, y), np.bincount(tie, w); left = .1 * w.sum(); got = 0.0
    for a, b in zip(ty, tw):
        if left <= 0: break
        got += a * min(1.0, left / b); left -= b
    return got / y.sum()

# predictions: MU[draw, fold, label, type] over all units, a number only for source units of the fold
MU, SRC = {}, {}; flat = 0.0
for fo in range(5):
    role, cv = L[f"role_{fo}"].to_numpy(), L[f"cv_{fo}"].to_numpy(); SRC[fo] = role == 0
    for d in (1, 2):
        for nm in ("B0", "R5"):
            for t in ALL: MU[d, fo, nm, t] = np.full(N, np.nan)
    for kind in (seg, ~seg):
        for g in range(5):
            src, dst = np.flatnonzero(SRC[fo] & kind & (cv != g)), np.flatnonzero(SRC[fo] & kind & (cv == g))
            assert len(src) and len(dst)
            for d in (1, 2):
                for nm in ("B0", "R5"):
                    tot = np.zeros(len(dst))
                    for t in T:
                        fac = F[d, t][dst] / mean_factor(d, t, src, dst) if nm == "R5" and t != "other" else 1.0
                        MU[d, fo, nm, t][dst] = rate(Y[t], src, dst, True) * E[dst] * fac
                        tot += rate(Y[t], src, dst, False) * E[dst] * fac
                    MU[d, fo, nm, "all"][dst] = tot
                    if nm == "B0": flat = max(flat, np.abs(tot - rate(Y["all"], src, dst, False) * E[dst]).max())
check("B0 as the sum of the three types equals the plain crash rate of all types", flat < 1e-9)
check("every source unit has one prediction, and no other unit has any", all((np.isfinite(m) == SRC[k[1]]).all() for k, m in MU.items()))

# 1. deviance and capture, value by value
rows, worst, seen = [], {"deviance": 0.0, "capture10": 0.0}, set(); fails = []
JS = {(s["draw"], s["fold"], s["unit"], s["label"], s["type"]): s for s in J["scores"]}
for (d, fo, nm, t), m in MU.items():
    for kn, kind in zip(KINDS, (seg, ~seg)):
        i = SRC[fo] & kind; y = Y[t][i]; a = {"deviance": dev(y, m[i]).sum(), "capture10": top10(y, m[i], L.length_m.to_numpy(float)[i] if kn == "segment" else np.ones(i.sum())), "units": int(i.sum()), "crashes": int(y.sum())}
        k = (d, fo, kn, nm, t); s = JS.get(k); seen.add(k); rows.append((t, kn, nm, d, a["deviance"], a["capture10"]))
        if s is None: fails.append(k); continue
        for c in worst: worst[c] = max(worst[c], abs(a[c] - s[c]) / max(1.0, abs(s[c])))
        if not (same(a["deviance"], s["deviance"]) and same(a["capture10"], s["capture10"], 1e-6) and a["units"] == s["units"] and a["crashes"] == s["crashes"]): fails.append(k)
print("values compared: deviance, capture, units and crash totals of", len(seen), "fold scores; largest differences", {k: float(f"{v:.1e}") for k, v in worst.items()})
if fails: print("scores that differ (draw, fold, unit, label, type), first ten of", len(fails), fails[:10])
check("every fold score equals r5-score.json", not fails and seen == set(JS) and len(J["scores"]) == len(JS))
Q = pd.DataFrame(rows, columns=["type", "unit", "label", "draw", "deviance", "capture10"]).groupby(["type", "unit", "label", "draw"])
print("recomputed: deviance summed over the five folds; capture averaged over them")
print(Q.deviance.sum().to_frame().join(Q.capture10.mean()).round(3).to_string())

# 2. observed over expected; a block's folds and draws stay together
src_any = np.any([SRC[f] for f in range(5)], axis=0); use = np.unique(blk[src_any]); nb = len(blocks)
print("blocks of the city", nb, "of which source blocks in some fold", len(use))
rng = np.random.default_rng(SEED); W = np.zeros((B, nb)); W[:, use] = rng.multinomial(len(use), np.full(len(use), 1 / len(use)), size=B)
SPAN = 4 * np.sqrt(2 * B * .025 * .975)                                        # ranks: four standard errors of the difference of two simulations
rf, ends, names, table = [], [], set(), []
for t in ("ped", "bike"):
    for r in sorted({r for rs in RULES[t].values() for r in rs}):
        for where in ("fires", "silent"):
            for nm in ("R5", "B0"):
                o, e = np.zeros(nb), np.zeros(nb); any_unit = False
                for d in (1, 2):
                    can = np.isin(G[d, t], [g for g, rs in RULES[t].items() if r in rs]) & (ON[d, r] == (where == "fires"))
                    for fo in range(5):
                        i = can & SRC[fo]; any_unit |= bool(i.any()); o += np.bincount(blk[i], Y[t][i], nb); e += np.bincount(blk[i], MU[d, fo, nm, t][i], nb)
                key = f"{r} {where} {nm}"; names.add(key); j = J["observed_over_expected"].get(key)
                if not any_unit or e.sum() == 0:
                    if j is not None: rf.append(key)
                    continue
                if j is None: rf.append(key); continue
                we = W @ e; z = np.sort((W @ o)[we > 0] / we[we > 0]); lo, hi = np.quantile(z, [.025, .975])
                if not (same(o.sum() / e.sum(), j["ratio"]) and int((e > 0).sum()) == j["blocks"] and same(o.sum() / 10, j["observed_mean_per_fold_and_draw"]) and same(e.sum() / 10, j["expected_mean_per_fold_and_draw"])): rf.append(key)
                near = []
                for q, v in ((.025, j["low"]), (.975, j["high"])):
                    c = q * (len(z) - 1); near.append(z[int(max(0, np.floor(c - SPAN)))] - 1e-9 <= v <= z[int(min(len(z) - 1, np.ceil(c + SPAN)))] + 1e-9)
                if not all(near): ends.append(key)
                table.append((r, where, nm, o.sum() / e.sum(), lo, hi, j["low"], j["high"], int((e > 0).sum())))
print("observed over expected, recomputed; low and high with this job's seed, then those of job 674")
print(pd.DataFrame(table, columns=["rule", "where", "label", "ratio", "low", "high", "low674", "high674", "blocks"]).round(3).to_string(index=False))
if rf or ends: print("point values or blocks that differ", rf, "interval ends that differ", ends)
check(f"point values, means and blocks of all {len(names)} ratios equal r5-score.json", not rf and names == set(J["observed_over_expected"]))
check("both ends of every interval agree within the simulation error", not ends)

# 3. R5 minus B0, segments and intersections together; descriptive, not in the specification
print("deviance of R5 minus B0, summed over the five folds (below zero: R5 is better); 95% interval from the block bootstrap, descriptive only")
print("a unit counts once for each fold in which it is a source unit, so the sums are not those of one city-wide test")
for t in ("all", "ped"):
    for d in (1, 2):
        for kn, kind in (("both", seg | ~seg), ("segment", seg), ("intersection", ~seg)):
            by, b0 = np.zeros(nb), 0.0
            for fo in range(5):
                i = SRC[fo] & kind; x, z = dev(Y[t][i], MU[d, fo, "R5", t][i]), dev(Y[t][i], MU[d, fo, "B0", t][i]); by += np.bincount(blk[i], x - z, nb); b0 += z.sum()
            lo, hi = np.quantile(W @ by, [.025, .975])
            print(f"{t:4} draw {d} {kn:12} B0 {b0:10.1f}  R5 {b0 + by.sum():10.1f}  difference {by.sum():8.1f} [{lo:8.1f}, {hi:8.1f}]  percent of B0 {100 * by.sum() / b0:6.2f} [{100 * lo / b0:6.2f}, {100 * hi / b0:6.2f}]")
print("RESULT:", "every value agrees" if not bad else f"{len(bad)} checks disagree: {bad}")
raise SystemExit(1 if bad else 0)
PY
