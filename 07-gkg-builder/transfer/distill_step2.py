"""Row 6, step 2 (docs/distillation-design-2027-01-01.md, register v94 and v95): does distillation from the high-fidelity San Francisco teacher improve Oakland's low-fidelity crash model?

python distill_step2.py prepare TABLES EVAL_DIR OUT_DIR        San Francisco's scores for Oakland's units: two bridges (as in step 1) and the direct model
python distill_step2.py draw TABLES OUT_DIR SHARE K            one draw (K = 1 to 10) at a share of crash records (10, 25 or 100); at 100 only K = 1 exists
python distill_step2.py read OUT_DIR SHARE                     the comparison at one share, and the reading once its draws are complete
Mac mini only; the parquet files stay there; aggregates are printed.

Student city: Oakland, crashes of 2023 and 2024. A draw keeps every unit and keeps each crash with the probability SHARE; all models share the draw.
Five outer folds of 1 km blocks, the same for streets and intersections. Inside an outer training part, five inner folds choose the setting (24 of transfer.py)
and the weight of the mix (0, 0.25, 0.5, 0.75) together, by Poisson deviance against the kept crash records only. Target = (1 - weight) x kept crashes + weight x scores,
the scores scaled to the kept crash total of the same training part and unit kind.
  student       scores = bridge from the high-fidelity teacher
  low teacher   scores = bridge from the same recipe on the low-fidelity San Francisco graph
  self          scores = predictions of Oakland's own plain model, each from a model that did not see the unit's block nor, while choosing, the inner held-out fold
  plain         weight 0
  bridge alone  the high-fidelity bridge, no Oakland record      sf model   San Francisco's low-fidelity model learned from crashes, no Oakland record (v95)
  simple rates  Oakland's rates per class x density x length band or legs, from the kept crashes of the training part
The sf model trains on all San Francisco units (step 1: only those with teacher scores). The self-teacher's setting is chosen with all inner folds, which can only favor that rival.
San Francisco's side (both teachers and the sf model) learned from crashes of 2024 and 2025, because job 596 ran before register v94.
Scoring: the five held-out parts together, each unit kind scaled to Oakland's full crash total, against ALL recorded crashes; the deviance per block is averaged over the
draws; 95% interval over 2,000 resamples of blocks. Reading, in the order 10, 25, 100, stopping at the first share that is not supported:
  SUPPORTED: the student beats all six rivals, each interval above zero.   HIGH FIDELITY NOT NEEDED: it beats plain but not the low teacher.
  NOT SUPPORTED: at 10%, the whole interval against plain lies below 1%.   Otherwise UNDECIDED.
"""
import glob, json, os, sys, time
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import transfer as T
import distill_check as C
import fastfit as FF

WEIGHTS = (0.0, 0.25, 0.5, 0.75); RIVALS = ("plain", "low teacher", "self", "bridge alone", "simple rates", "sf model"); JOBS = 7
DROP = {"urn", "unit", "block", "y", "cell", "cell_band", "cls", "e", "length_m"}
_r = np.random.default_rng(1); SETTINGS = [{k: v[_r.integers(len(v))] for k, v in T.SPACE.items()} for _ in range(T.TRIALS)] + T.SMALL


def table(d, c, labels="y"):
    t = pd.read_parquet(f"{d}/{c}-x.parquet").merge(pd.read_parquet(f"{d}/{c}-{labels}.parquet"), on="urn", validate="1:1")
    return t.assign(cls=t.cell.str.split("|").str[0], e=np.where(t.unit == "segment", t.length_m.clip(lower=1) / 1000, 1.0))


def teacher_scores(d, ev):
    """The unit sums of step 1 (distill_check.main), mean over the five seeds."""
    eid, length = C.urns(); P = pd.read_parquet(f"{d}/{C.SF}-pieces.parquet"); P["len"] = P.piece.map(length); share = P[P.kind == "dropped_junction"].groupby("piece").unit.transform("count"); G = {}
    for n in ("teacher", "common-full"):
        q = P.join(C.scores(ev, n, eid).mean(axis=1).rename("mu"), on="piece"); s = q[q.kind == "segment"]; cov = (s.len * s.mu.notna()).groupby(s.unit).sum() / s.len.groupby(s.unit).sum()
        seg = s.groupby("unit").mu.sum(min_count=1) / cov; j = q[q.kind == "dropped_junction"]; seg = seg.add((j.mu / share).groupby(j.unit).sum().reindex(seg.index).fillna(0))
        G[n] = pd.concat([seg[cov >= 0.5], q[q.kind == "intersection"].set_index("unit").mu.dropna()])
    return G


def prepare(d, ev, out):
    os.makedirs(out, exist_ok=True); X, Z = table(d, C.SF, "y2425"), table(d, C.OAK); G = teacher_scores(d, ev); both = G["teacher"].index.intersection(G["common-full"].index); cols = [c for c in X if c not in DROP]; R = []
    for u in ("segment", "intersection"):
        S, z = X[X.unit == u].reset_index(drop=True), Z[Z.unit == u].reset_index(drop=True); D = S[S.urn.isin(both)].reset_index(drop=True)
        p = {k: T.trees(D.assign(y=G[n].loc[D.urn].to_numpy()), z, cols) for k, n in (("high", "teacher"), ("low", "common-full"))}; p["direct"] = T.trees(S, z, cols); R.append(pd.DataFrame(p).assign(urn=z.urn))
    R = pd.concat(R, ignore_index=True); R.to_parquet(f"{out}/scores.parquet", index=False); a = R.merge(Z, on="urn", validate="1:1"); V = []
    for u in ("segment", "intersection"): q = a[a.unit == u]; y = q.y.to_numpy(float); V.append(pd.DataFrame({k: T.dev(y, q[k] * y.sum() / q[k].sum()) for k in ("high", "low", "direct")}).assign(block=q.block.to_numpy()))
    B = pd.concat(V).groupby("block").sum(); print("check against step 1, high against low bridge (2.26, 0.92, 3.85):", T.boot(B, "high", "low"), B.sum().round(1).to_dict())


def cross(Xa, r, e, g, setting):
    """Rate of every unit from a model that did not see its group."""
    o = np.zeros(len(r))
    for h, p in zip(np.unique(g), Parallel(n_jobs=JOBS)(delayed(T.fit_predict)(setting, Xa[g != h], r[g != h], e[g != h], Xa[g == h]) for h in np.unique(g))): o[g == h] = p
    return o


def mix(y, s, w):
    return (1 - w) * y + w * s * (y.sum() / s.sum()) if w else y


def part(tr, te, cols, S, Ste):
    """All models of one outer fold and unit kind. S: San Francisco's scores of the training units (high, low)."""
    Xa, Za = tr[cols].to_numpy(float), te[cols].to_numpy(float); k = ~np.isnan(Xa).all(0); Xa, Za = Xa[:, k], Za[:, k]; e, y = tr.e.to_numpy(), tr.y.to_numpy(float); g = T.groups(tr, 7); F = range(5)
    if y.sum() == 0 or any(y[g != h].sum() == 0 for h in F): raise SystemExit("a training part holds no crash")
    def choose(targets, weights):   # targets[h]: scores of the units outside inner fold h, full length
        c = [(w, n) for w in weights for n in range(len(SETTINGS))]
        J = [(w, h, G) for h in F for w in weights for G in FF.groups(SETTINGS)]; o = {}
        for (w, h, _), r in zip(J, Parallel(n_jobs=JOBS)(delayed(FF.fit_group)(*G, Xa[g != h], mix(y[g != h], targets[h][g != h], w) / e[g != h], e[g != h], Xa[g == h]) for w, h, G in J)): o.update({(w, n, h): p for n, p in r.items()})
        return {(w, n): sum(T.dev(y[g == h], o[w, n, h] * e[g == h]).sum() for h in F) for w, n in c}
    zero = choose({h: y for h in F}, (0.0,)); best0 = SETTINGS[min(zero, key=zero.get)[1]]; out, pick = {}, {}
    own = {h: np.zeros(len(y)) for h in F}   # the self-teacher inside each inner split: four groups, the held-out fold never seen
    for h in F: m = g != h; own[h][m] = cross(Xa[m], y[m] / e[m], e[m], g[m], best0) * e[m]
    full = cross(Xa, y / e, e, g, best0) * e
    for name, t, final in (("plain", None, None), ("student", {h: S["high"] for h in F}, S["high"]), ("low teacher", {h: S["low"] for h in F}, S["low"]), ("self", own, full)):
        sc = zero if t is None else zero | choose(t, WEIGHTS[1:]); w, n = min(sc, key=sc.get); pick[name] = [w, n]
        out[name] = T.fit_predict(SETTINGS[n], Xa, (y if t is None else mix(y, final, w)) / e, e, Za) * te.e.to_numpy()
    out["simple rates"] = T.rates(tr, te, "cell_band"); out["bridge alone"], out["sf model"] = Ste["high"], Ste["direct"]
    return out, pick


def gate(out, share, k=1):
    if share not in (10, 25, 100) or not 1 <= k <= (1 if share == 100 else 10): raise SystemExit("no such draw")
    p = {25: 10, 100: 25}.get(share); f = f"{out}/s{p}.json"
    if p and not (os.path.exists(f) and json.load(open(f))["reading"].startswith("SUPPORTED")): raise SystemExit(f"stop: the {p}% share is not supported or not read")


def same(d):
    """Stops unless fastfit gives exactly the predictions of transfer.fit_predict on Oakland's tables (all 24 settings, both unit kinds)."""
    A = table(d, C.OAK); cols = [c for c in A if c not in DROP]; t = [0.0, 0.0]
    for u in ("segment", "intersection"):
        q = A[A.unit == u].reset_index(drop=True); X, e = q[cols].to_numpy(float), q.e.to_numpy(); X = X[:, ~np.isnan(X).all(0)]; r = q.y.to_numpy(float) / e; g = T.groups(q, 7); m = g != 0
        a = time.time(); slow = Parallel(n_jobs=JOBS)(delayed(T.fit_predict)(c, X[m], r[m], e[m], X[~m]) for c in SETTINGS); b = time.time(); fast = {}
        for o in Parallel(n_jobs=JOBS)(delayed(FF.fit_group)(*G, X[m], r[m], e[m], X[~m]) for G in FF.groups(SETTINGS)): fast.update(o)
        t[0] += b - a; t[1] += time.time() - b
        if any(not np.array_equal(slow[i], fast[i]) for i in range(len(SETTINGS))): raise SystemExit(f"{u}: the fast fits differ")
    print("fast fits equal the plain ones; seconds", round(t[0], 1), "against", round(t[1], 1), flush=True)


def draw(d, out, share, k):
    gate(out, share, k)
    f = f"{out}/s{share}-d{k}.parquet"; t0 = time.time()
    if os.path.exists(f): print(f, "exists"); return
    A = table(d, C.OAK).merge(pd.read_parquet(f"{out}/scores.parquet"), on="urn", validate="1:1"); cols = [c for c in A if c not in DROP and c not in ("high", "low", "direct")]; truth = A.y.to_numpy(float)
    if share < 100: A["y"] = np.random.default_rng(1000 * share + k).binomial(A.y.to_numpy(), share / 100)
    elif k != 1: raise SystemExit("at 100% one draw exists")
    g = T.groups(A); V, picks = [], {}
    for u in ("segment", "intersection"):
        m = (A.unit == u).to_numpy(); q = A[m].reset_index(drop=True); gg = g[m]; y = truth[m]; P = pd.DataFrame(index=q.index, columns=["student", *RIVALS], dtype=float)
        for h in range(5):
            a, b = gg != h, gg == h; tr, te = q[a].reset_index(drop=True), q[b].reset_index(drop=True); col = lambda x: {c: x[c].to_numpy(float) for c in ("high", "low", "direct")}
            o, pick = part(tr, te, cols, col(tr), col(te)); picks[f"{u} {h}"] = pick
            for c, v in o.items(): P.loc[b, c] = v
            print(share, k, u, "fold", h, pick, f"{time.time() - t0:.0f} s", flush=True)
        if P.isna().any().any(): raise SystemExit("a prediction is missing")
        V.append(pd.DataFrame({c: T.dev(y, P[c].to_numpy() * y.sum() / P[c].sum()) for c in P}).assign(block=q.block, unit=u))
    B = pd.concat(V).groupby(["block", "unit"]).sum().reset_index(); B.to_parquet(f + ".part", index=False)
    with open(f.replace(".parquet", ".json"), "w") as j: json.dump({"kept": int(A.y.sum()), "picks": picks}, j)
    os.rename(f + ".part", f); print("kept crashes", int(A.y.sum()), B.drop(columns=["block", "unit"]).sum().round(0).to_dict())


def read(out, share):
    gate(out, share)
    fs = sorted(glob.glob(f"{out}/s{share}-d*.parquet")); need = 1 if share == 100 else 10
    if len(fs) != need: raise SystemExit(f"{len(fs)} of {need} draws; nothing is compared before all are there")
    D = [pd.read_parquet(f).set_index(["block", "unit"]) for f in fs]; M = sum(D) / len(D); B = M.groupby("block").sum()
    R = {"share": share, "draws": len(fs), "kept crashes": [json.load(open(f.replace(".parquet", ".json")))["kept"] for f in fs], "deviance": B.sum().round(1).to_dict(), "student vs": {r: T.boot(B, "student", r) for r in RIVALS}, "low teacher vs plain": T.boot(B, "low teacher", "plain"),
         "by kind": {u: {r: T.boot(M.xs(u, level="unit"), "student", r) for r in RIVALS} for u in ("segment", "intersection")},
         "student vs plain by draw": [round(float(100 * (1 - x.student.sum() / x.plain.sum())), 2) for x in D], "student vs low teacher by draw": [round(float(100 * (1 - x.student.sum() / x["low teacher"].sum())), 2) for x in D]}
    W = [json.load(open(f.replace(".parquet", ".json")))["picks"] for f in fs]; R["mean weight chosen"] = {m: round(float(np.mean([v[m][0] for w in W for v in w.values()])), 2) for m in ("student", "low teacher", "self")}
    s = R["student vs"]; win = {r: s[r][1] > 0 for r in RIVALS}
    R["reading"] = (f"incomplete: {len(fs)} of {need} draws" if len(fs) != need else "SUPPORTED at this share" if all(win.values()) else "HIGH FIDELITY NOT NEEDED" if win["plain"] and not win["low teacher"]
                    else "NOT SUPPORTED" if share == 10 and s["plain"][2] < 1 else "UNDECIDED")
    json.dump(R, open(f"{out}/s{share}.json", "w"), indent=1); print(json.dumps(R, indent=1))


if __name__ == "__main__":
    a = sys.argv
    {"prepare": lambda: prepare(*a[2:5]), "draw": lambda: draw(a[2], a[3], int(a[4]), int(a[5])), "read": lambda: read(a[2], int(a[3])), "same": lambda: same(a[2])}[a[1]]()
