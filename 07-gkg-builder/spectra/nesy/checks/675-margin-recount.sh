#!/bin/bash
# Job 675 (independent checker): recount of job 671's margins and check of job 670's inputs, with separate code. Read-only: prints aggregates, writes no file, trains nothing. Reads the T1 labels.
S=~/geometis-data/stage0; C=~/Geometis-mini/work/spectra/r670; P=~/geometis-venv/bin/python
[ -f $S/frozen-t1-city-2026-12-31.json ] || { echo "job 671 has not finished: the margin file is missing"; exit 1; }
shasum -a 256 $S/frozen-t1-city-2026-12-31.json $S/city/*.parquet $C/eval_t1.py $C/freeze_t1.py $C/features_m2.py || exit 1
$P -I - <<'Q' || exit 1
import hashlib, json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def hook(t, v, tb):   # an uncaught error could quote a row, so only its type and place are printed
    line = 0
    while tb:
        line, tb = (tb.tb_lineno if tb.tb_frame.f_code.co_filename == "<stdin>" else line), tb.tb_next
    print("STOPPED:", t.__name__, "at line", line, "of the Python part"); sys.stdout.flush()


sys.excepthook = hook
S = os.path.expanduser("~/geometis-data/stage0/")
T = os.path.expanduser("~/geometis-data/spectra-export/2026-12-17-r2/teacher/")
W = os.path.expanduser("~/Geometis-mini/work/spectra/r670/")
E, KIND = S + "eval-t1-city/", ("segment", "intersection")
N_ALL, N_KIND = 52118, {"segment": 35478, "intersection": 16640}
HASH = {"eval_t1.py": "f3dd68749fba74064d06afb4d1558f9d9060a9d4524298aa52eccd86daff4be9",
        "freeze_t1.py": "744a3ab161180800d80c7b1da066eda0cf39556572626ca19615c441e30ecbb2"}
TOL, BAD = 1e-7, []


def stop(msg):
    print("STOPPED:", msg); sys.stdout.flush(); sys.exit(1)


def check(ok, what):
    print("  ok  " if ok else "  FAIL", what)
    if not ok:
        BAD.append(what)


def table(path, need, cols=None):
    if not os.path.exists(path):
        stop("missing file " + path)
    have = pq.read_schema(path).names
    if not set(need) <= set(have):
        stop(f"{path} lacks {sorted(set(need) - set(have))}; its columns are {have}")
    return pd.read_parquet(path, columns=cols)


def num(s):
    return pd.to_numeric(s).to_numpy(dtype=float, na_value=np.nan)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def rel(a, b):
    a, b = float(a), float(b)
    return 0.0 if a == b else abs(a - b) / max(abs(a), abs(b))


# ---------------------------------------------------------------- 1. job 670's inputs
print("== 1. Units and label table")
LC = ["eid", "unit", "stratum", "length_m", "y", "y_past", "block", "b0_cell"] + [f"{k}_{f}" for f in range(5) for k in ("role", "cv")]
new, old = table(S + "city/t1-crash-b0.parquet", LC), table(S + "features/t1-crash-b0.parquet", LC)
check(len(new) == N_ALL and new.eid.is_unique, f"{len(new)} units, each once (expected {N_ALL})")
kinds = {k: int(v) for k, v in new.unit.value_counts().items()}
check(kinds == N_KIND, f"units by kind {kinds}")
seg = table(T + "attributes/road_segment.parquet", ["eid", "urn", "in_core", "from_node", "to_node", "lts_low", "lts_high"],
            ["eid", "urn", "in_core", "from_node", "to_node", "lts_low", "lts_high"])
nod = table(T + "attributes/intersection_node.parquet", ["eid", "urn", "in_core"], ["eid", "urn", "in_core"])
names = table(T + "nodes.parquet", ["eid", "urn"], ["eid", "urn"]).drop_duplicates("eid").set_index("eid").urn
core = {}
for k, a in (("segment", seg), ("intersection", nod)):
    if not a.eid.is_unique:
        stop("an entity number repeats in the export table of kind " + k)
    core[k] = set(a.eid[a.in_core.eq(True).fillna(False).to_numpy(bool)])
    u = new.eid[new.unit == k]
    check(set(u) <= core[k], f"every {k} unit is in_core in the export")
    check(set(old.eid[(old.unit == k)]) & core[k] == set(u), f"no in_core {k} unit of the old table is missing")
    check(bool((u.map(a.set_index("eid").urn).to_numpy() == u.map(names).to_numpy()).all()), f"{k} units carry the same name in nodes.parquet")
check(old.eid.is_unique and list(new.columns) == list(old.columns), f"old table ({len(old)} units) has the same {len(new.columns)} columns")
o = old.set_index("eid").reindex(new.eid).reset_index()
diff = {}
for c in new.columns.intersection(old.columns):
    a, b = new[c], o[c]
    same = (a.eq(b).fillna(False).to_numpy(bool)) | (a.isna().to_numpy() & b.isna().to_numpy())
    if not same.all():
        diff[c] = int((~same).sum())
check(not diff, f"label table equals the old one on these units in every column (units that differ by column: {diff})")
times = sum((new[f"role_{f}"] == 2).astype(int) for f in range(5))
print("  held out in 0, 1, more folds:", [int((times == 0).sum()), int((times == 1).sum()), int((times > 1).sum())])

print("== 2. The hand-chosen table M2")
m, mo = table(S + "city/t1-m2.parquet", ["eid", "lts_low", "lts_high"]), table(S + "features/t1-m2.parquet", ["eid", "lts_low", "lts_high"])
st = table(S + "city/stress.parquet", ["eid", "lts_low", "lts_high"])
check(m.eid.is_unique and set(m.eid) == set(new.eid), "new M2 covers exactly the units")
check(list(m.columns) == list(mo.columns), f"old and new M2 have the same {len(m.columns) - 1} feature columns")
check(not [c for c in m.columns if "crash" in c or c in ("y", "y_past")], "no crash column among them")
check(st.eid.is_unique and set(st.eid) == set(seg.eid), "stress.parquet covers every segment of the export once")
m = m.set_index("eid").reindex(new.eid); mo = mo.set_index("eid").reindex(new.eid)
isseg = (new.unit == "segment").to_numpy()
STRESS = [p + c for c in ("lts_low", "lts_high") for p in ("", "inc_mean_", "inc_max_")]
if not set(STRESS) <= set(m.columns):
    stop(f"M2 lacks stress columns; its columns are {list(m.columns)}")
differ, tiny = {}, 0
for c in m.columns.intersection(mo.columns):
    a, b = num(m[c]), num(mo[c]); same = (a == b) | (np.isnan(a) & np.isnan(b)); close = same | (np.abs(a - b) <= 1e-9 * np.maximum(np.abs(a), np.abs(b)))
    tiny += int((close & ~same).sum())
    if not close.all():
        differ[c] = ~close
print("  units that differ by column:", {c: int(v.sum()) for c, v in differ.items()}, "; differences below 1e-9 (rounding):", tiny)
check(set(differ) <= set(STRESS), "only traffic-stress columns differ")
after = st.set_index("eid").reindex(seg.eid)
chg = np.zeros(len(seg), bool)
for c in ("lts_low", "lts_high"):
    a, b = num(after[c]), num(seg[c]); chg |= ~((a == b) | (np.isnan(a) & np.isnan(b)))
hit = set(seg.eid[chg]); ends = set(seg.from_node[chg].dropna()) | set(seg.to_node[chg].dropna())
related = np.where(isseg, new.eid.isin(hit), new.eid.map(names).isin(ends)).astype(bool)
moved = np.logical_or.reduce(list(differ.values())) if differ else np.zeros(len(new), bool)
print(f"  segments whose stress changed: {int(chg.sum())} in the export, {int((related & isseg).sum())} among the units; intersection units at their ends: {int((related & ~isseg).sum())}")
check(not (moved & ~related).any(), f"every unit that differs ({int(moved.sum())}) is such a segment or an end of one")
check(bool(moved[related & isseg].all()), "every unit segment with changed stress differs in M2")
# The stress columns rebuilt from the source values, old and new.
inc = np.concatenate([seg.from_node.to_numpy(object), seg.to_node.to_numpy(object)]); row = np.tile(np.arange(len(seg)), 2)
code, uni = pd.factorize(inc); place = pd.Series(np.arange(len(uni)), index=uni)
at = new.eid.map(names).map(place).to_numpy(float); segrow = new.eid.map(pd.Series(np.arange(len(seg)), index=seg.eid.to_numpy())).to_numpy(float)
for label, tab, src in (("old", mo, seg), ("new", m, after)):
    bad = 0
    for c in ("lts_low", "lts_high"):
        v = num(src[c]); x = v[row]; k = (code >= 0) & ~np.isnan(x)
        n = np.bincount(code[k], minlength=len(uni)).astype(float); s = np.bincount(code[k], weights=x[k], minlength=len(uni))
        top = np.full(len(uni), -np.inf); np.maximum.at(top, code[k], x[k])
        mean = np.divide(s, n, out=np.full(len(uni), np.nan), where=n > 0); top[n == 0] = np.nan
        want = {c: np.full(len(new), np.nan), "inc_mean_" + c: np.full(len(new), np.nan), "inc_max_" + c: np.full(len(new), np.nan)}
        i = isseg & ~np.isnan(segrow); want[c][i] = v[segrow[i].astype(int)]
        i = ~isseg & ~np.isnan(at); want["inc_mean_" + c][i] = mean[at[i].astype(int)]; want["inc_max_" + c][i] = top[at[i].astype(int)]
        for q, w in want.items():
            g = num(tab[q]); bad += int((~(np.isclose(g, w, rtol=1e-9, atol=0) | (np.isnan(g) & np.isnan(w)))).sum())
    check(bad == 0, f"{label} M2's six stress columns rebuilt from {'the export' if label == 'old' else 'stress.parquet'}: {bad} values differ")
ca = T + "attributes/segment_city_attr.parquet"
if os.path.exists(ca) and {"speed_limit_mtab_date", "city_speed_limit_mph"} <= set(pq.read_schema(ca).names):
    d = pd.read_parquet(ca, columns=["speed_limit_mtab_date", "city_speed_limit_mph"])
    k = d.speed_limit_mtab_date.astype("string").str[:4].isin(["2024", "2025"]).fillna(False).to_numpy(bool)
    print("  city speed limits dated 2024-2025 that M2 could still read as a value:", int((k & d.city_speed_limit_mph.notna().to_numpy()).sum()))

# ---------------------------------------------------------------- 3. the baselines
print("== 3. Predictions and runs")
for f, h in HASH.items():
    check(os.path.exists(W + f) and sha(W + f) == h, f"{f} in r670 has the registered hash")
frozen = json.load(open(S + "frozen-t1-city-2026-12-31.json"))
if not {"frozen", "sets", "script_sha256"} <= set(frozen):
    stop(f"the margin file has the keys {sorted(frozen)}")
check(frozen["script_sha256"] == HASH["freeze_t1.py"], "the margin file names the registered freeze script")
check(set(frozen["sets"]) == {"B0", "m2"} and frozen["sets"]["B0"]["seeds"] == [0] and frozen["sets"]["m2"]["seeds"] == [1, 2, 3, 4, 5],
      "the margin file rests on B0 (one run) and M2 (seeds 1 to 5) only")
y, L, unit = new.y.to_numpy(float), new.length_m.to_numpy(float), new.unit.to_numpy()
expo = np.where(isseg, L / 1000, 1.0); cell = new.b0_cell.astype(str).to_numpy(); cls = np.array([c.split("|")[0] for c in cell])
check(not np.isnan(L[isseg]).any() and bool((L[isseg] > 0).all()), "every segment has a positive length")


def loss(obs, mu):
    mu = np.maximum(mu, 1e-9); t = np.zeros(len(obs)); k = obs > 0
    t[k] = obs[k] * (np.log(obs[k]) - np.log(mu[k]))
    return 2 * (t - obs + mu)


def caught(obs, rate, w, share):
    """Crashes on the top share of w. Units whose rates agree to about 9 digits form one group and share the rest evenly."""
    o = np.argsort(-rate, kind="stable"); r, w, c = rate[o], w[o], obs[o]
    first = np.r_[True, (r[:-1] - r[1:]) > 2e-9 * np.abs(r[:-1])]; a = np.flatnonzero(first)
    gw, gc = np.add.reduceat(w, a), np.add.reduceat(c, a)
    room, got = share * w.sum(), 0.0
    for wi, ci in zip(gw, gc):
        if room <= 0:
            break
        got += ci * min(1.0, room / wi); room -= wi
    return got


def cellrates(kind, f):
    """Source rate of each cell; without source units the rate of the class, then the overall rate."""
    src = (unit == kind) & (new[f"role_{f}"].to_numpy() == 0); out = {}
    dst = np.flatnonzero((unit == kind) & (new[f"role_{f}"].to_numpy() == 2))
    for c in set(cell[dst]):
        for k in (src & (cell == c), src & (cls == c.split("|")[0]), src):
            if k.any():
                out[c] = y[k].sum() / expo[k].sum(); break
    return dst, np.array([out[c] for c in cell[dst]])


pos = pd.Series(np.arange(len(new)), index=new.eid.to_numpy()); m2hash = sha(S + "city/t1-m2.parquet")
NAMES = ["deviance", "deviance_refit", "capture10_segment", "capture5_segment", "capture10_intersection", "capture5_intersection"]
runs = {("B0", 0): "B0/f{}-s0", **{("m2", s): "m2/f{}-s" + str(s) for s in range(1, 6)}}
mine, gapB0, unitdev, worst, hashes, choice, zero = {}, 0.0, {}, {}, True, True, 0.0
for (name, s), pat in runs.items():
    tot = dict.fromkeys(NAMES, 0.0); held = dict.fromkeys(KIND, 0.0); dev = np.zeros(len(new))
    for f in range(5):
        base = E + pat.format(f); p = table(base + "-pred.parquet", ["eid", "unit", "mu"]); j = json.load(open(base + ".json"))
        if not {"heads", "total_raw_deviance", "fold", "seed", "features_sha256"} <= set(j) or not set(KIND) <= set(j["heads"]):
            stop(f"{pat.format(f)}.json has the keys {sorted(j)}")
        if (j["fold"], j["seed"]) != (f, s):
            stop(f"{pat.format(f)}.json holds another fold or seed")
        hashes &= j["features_sha256"] == ("B0" if name == "B0" else m2hash)
        for k in KIND:
            q = p[p.unit == k]; dst, rate = cellrates(k, f)
            if not q.eid.is_unique or set(q.eid) != set(new.eid.to_numpy()[dst]) or q.mu.isna().any():
                stop(f"{pat.format(f)}: the predictions do not cover the held-out {k} units once each")
            mu = q.mu.to_numpy(float); i = pos[q.eid.to_numpy()].to_numpy()
            if name == "B0":
                own = pd.Series(rate * expo[dst], index=dst)[i].to_numpy()
                gapB0 = max(gapB0, float(np.max(np.abs(own - mu) / np.maximum(np.maximum(own, mu), 1e-300))) if len(i) else 0.0)
                mu, i, r = rate * expo[dst], dst, rate
            else:
                r = mu / expo[i]
            w = np.maximum(L[i], 1e-6) if k == "segment" else np.ones(len(i)); obs = y[i]
            d = loss(obs, mu); dev[i] += d; ref = loss(obs, mu * obs.sum() / max(mu.sum(), 1e-9)).sum()
            if name == "B0":
                zero += float(d[mu <= 1e-9].sum())
            c10, c5 = caught(obs, r, w, 0.10), caught(obs, r, w, 0.05); n = max(obs.sum(), 1); h = j["heads"][k]
            tot["deviance"] += d.sum(); tot["deviance_refit"] += ref; tot["capture10_" + k] += c10; tot["capture5_" + k] += c5; held[k] += obs.sum()
            for key, v in (("n", len(i)), ("crashes", obs.sum()), ("sum_raw_deviance", d.sum()), ("sum_deviance_refit_intercept", ref),
                           ("capture10", c10 / n), ("capture5", c5 / n)):
                worst[key] = max(worst.get(key, 0.0), rel(v, h[key]))
            if name != "B0":
                t = [z["cv_mean_deviance"] for z in h["tuning"]]
                choice &= len(t) == 8 and h["best_config"] == h["tuning"][int(np.argmin(t))]["config"]
    for k in KIND:
        for q in ("capture10_", "capture5_"):
            tot[q + k] /= held[k]
    mine[(name, s)] = tot; unitdev[(name, s)] = dev
check(gapB0 <= TOL, f"B0's predictions from scratch equal the saved ones (largest relative difference {gapB0:.1e})")
check(hashes, "all 25 M2 runs read the present city/t1-m2.parquet (by hash)")
check(choice, "every M2 head kept the best of its eight configurations by source cross-validation")
check(max(worst.values()) <= TOL, "each run's own figures, largest relative difference over 30 runs and both kinds: " + ", ".join(f"{k} {v:.1e}" for k, v in worst.items()))

print("== 4. Margins, value by value: ours, theirs, relative difference")
b0 = mine[("B0", 0)]; m2 = {k: float(np.mean([mine[("m2", s)][k] for s in range(1, 6)])) for k in NAMES}
check(set(frozen["frozen"]) == set(NAMES), f"the margin file holds the measures {sorted(frozen['frozen'])}")
for k in NAMES:
    gap = b0[k] - m2[k] if k.startswith("deviance") else m2[k] - b0[k]
    want = {"B0": b0[k], "M2": m2[k], "gap": gap, "MG_part_b": gap / 10, "E": max(gap / 20, abs(b0[k]) / 100)}; got = frozen["frozen"].get(k, {})
    for q, v in want.items():
        t = got.get(q, float("nan")); r = rel(v, t); print(f"  {k:24s}{q:10s}{v:18.8f}{t:18.8f}  {r:.1e}")
        if not r <= TOL:
            BAD.append(f"{k} {q}")
    if got.get("usable_for_ablations") != (gap > 0):
        BAD.append(k + " usable mark")
    print(f"  {k:24s}gap positive: {gap > 0}; the 1 percent term of E is the larger: {abs(b0[k]) / 100 > gap / 20}")
r = max(rel(mine[(n, s)][k], frozen["sets"][n]["per_seed"][str(s)][k]) for n, s in mine for k in NAMES)
check(r <= TOL, f"the 36 values per seed, largest relative difference {r:.1e}")

print("== 5. Not in the margin file (own figures)")
print(f"  part of B0's deviance on units where B0 predicts zero (its cell had no source crash; the 1e-9 floor sets the loss): {zero:.2f}, {100 * zero / b0['deviance']:.2f}%")
print("  M2, standard deviation over five seeds:", {k: float(f"{np.std([mine[('m2', s)][k] for s in range(1, 6)], ddof=1):.5g}") for k in NAMES})
g = np.array([unitdev[("B0", 0)] - unitdev[("m2", s)] for s in range(1, 6)]); block = new.block.astype(str).to_numpy(); vs = exact = 0.0
draws, rng = np.zeros(9999), np.random.default_rng(20261218)
for f in range(5):
    k = new[f"role_{f}"].to_numpy() == 2; vs += g[:, k].sum(1).var(ddof=1) / 5   # valid when no unit is held out in two folds
    q = pd.Series(g[:, k].mean(0)).groupby(block[k]).sum().to_numpy(); exact += len(q) * q.var()
    draws += rng.multinomial(len(q), np.full(len(q), 1 / len(q)), size=9999) @ q
if (times > 1).any():
    print("  standard error of the gap: not computed, because some units are held out in two folds")
else:
    vb = draws.var(ddof=1); se = float(np.sqrt(vb + vs))
    print(f"  deviance gap {b0['deviance'] - m2['deviance']:.2f}, standard error {se:.2f} (blocks {np.sqrt(vb):.2f}, by formula {np.sqrt(exact):.2f}; seeds {np.sqrt(vs):.2f}); the margin's own standard error is a tenth: {se / 10:.2f}")
print("RESULT:", "all checks passed" if not BAD else f"{len(BAD)} FAILED: {BAD}"); sys.exit(1 if BAD else 0)
Q
