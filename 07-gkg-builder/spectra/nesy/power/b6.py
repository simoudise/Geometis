"""Item B6: margins for claims C2 and C4 and power estimates (docs/power-b6-specification-2026-12-31.md). READS T1 LABELS, held-out ones included, for table baselines only. Trains no model of the neurosymbolic design.

  python -I b6.py fit   <labels> <features dir> <city m2.parquet> <OUTDIR>      baselines with a validation area, 90% intervals
  python -I b6.py score <labels> <eval-t1> <eval-t1-city> <expert facts.parquet> <low nodes.parquet> <teacher nodes.parquet> <OUTDIR>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent.parent / "train")]
from eval_t1 import b0, configs, deviance, exposure, fit_predict

SEEDS, FOLDS, KINDS = range(1, 6), range(5), ("segment", "intersection")
SPLIT, BOOT, B, SHARE = 20261227, 20261218, 9999, 0.15


def validation_area(src, fold, seed):
    """Compact validation area: a random 1 km source block and the blocks nearest to it until they hold 15% of the source units.
    Half of its blocks, drawn at random, chooses settings ('choose'); the other half calibrates ('calibrate'). Source units in the ring of
    blocks around the area leave ('ring'), so training units lie at least 1 km away. Uses no label."""
    ij = src.block.drop_duplicates().sort_values()
    c = pd.DataFrame([list(map(int, b.split("_"))) for b in ij], index=ij.to_numpy())
    n = src.groupby("block").size()
    rng = np.random.default_rng([SPLIT, fold, seed])
    o = ((c - c.iloc[rng.integers(len(c))]) ** 2).sum(axis=1).sort_values(kind="stable").index
    v = list(o[:int(np.searchsorted(n.loc[o].cumsum(), SHARE * len(src))) + 1])
    half = [v[i] for i in rng.permutation(len(v))]
    choose = set(half[:len(v) // 2])
    near = {(a + x, d + y) for a, d in c.loc[v].to_numpy() for x in (-1, 0, 1) for y in (-1, 0, 1)}
    ring = {b for b in c.index if tuple(c.loc[b]) in near} - set(v)
    return src.block.map(lambda b: "choose" if b in choose else "calibrate" if b in v else "ring" if b in ring else "train").to_numpy()


def dispersion(y, mu):
    """Maximum-likelihood a of a negative binomial with variance mu + a mu^2, the mean given."""
    mu = np.clip(mu, 1e-9, None)
    f = lambda t: -stats.nbinom.logpmf(y, np.exp(-t), 1 / (1 + np.exp(t) * mu)).sum()
    return float(np.exp(optimize.minimize_scalar(f, bounds=(np.log(1e-6), np.log(1e3)), method="bounded").x))


def cdf(y, mu, a):
    mu = np.clip(mu, 1e-9, None)
    return np.where(y < 0, 0.0, stats.nbinom.cdf(y, 1 / a, 1 / (1 + a * mu)))


def cutoff(y, mu, a):
    s = np.sort(np.minimum(cdf(y, mu, a), 1 - cdf(y - 1, mu, a)))
    k = int(np.floor(0.1 * (len(s) + 1)))
    return min(float(s[k - 1]), 0.5) if k >= 1 else 0.0


def interval(mu, a, q):
    """Every count whose score min(F(y), 1 - F(y-1)) is at least q; the set has no gaps because F rises."""
    top = 1
    while (cdf(np.full(len(mu), top), mu, a) <= 1 - q).any():
        top *= 2
        if top > 1e6:
            raise SystemExit("an interval has no upper end")
    lo, hi = np.full(len(mu), -1), np.zeros(len(mu), int)
    for y in range(top + 1):
        up, down = cdf(np.full(len(mu), y), mu, a), 1 - cdf(np.full(len(mu), y - 1), mu, a)
        lo[(lo < 0) & (up >= q)] = y
        hi[down >= q] = y
    if (lo < 0).any() or (hi < lo).any():
        raise SystemExit("an empty interval")
    return lo, hi


def interval_score(y, lo, hi):
    return (hi - lo) + 20.0 * (np.maximum(lo - y, 0) + np.maximum(y - hi, 0))


def fit(labels, features, city_m2, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    U = pd.read_parquet(labels)
    tables = {"B0": None, "m2": Path(city_m2), "m2-common": Path(features) / "t1-m2-common.parquet", "teacher": Path(features) / "t1-teacher.parquet", "common-full": Path(features) / "t1-common-full.parquet"}
    for name, path in tables.items():
        X = None
        if path is not None:
            F = pd.read_parquet(path); cols = [c for c in F.columns if c != "eid"]
            if any("crash" in c or c in ("y", "y_past") for c in cols):
                raise SystemExit("a crash column among the features")
            X = U[["eid"]].merge(F, on="eid", how="left", validate="one_to_one")[cols].to_numpy(float)
        for fold in FOLDS:
            for seed in SEEDS:
                file = out / f"{name}-f{fold}-s{seed}.parquet"
                if file.exists():
                    continue
                parts = []
                role = U[f"role_{fold}"].to_numpy()
                area = np.full(len(U), "", object); area[role == 0] = validation_area(U[role == 0], fold, seed)
                for kind in KINDS:
                    k = U.unit.to_numpy() == kind
                    i = {a: np.flatnonzero(k & (area == a)) for a in ("train", "choose", "calibrate")}; i["held"] = np.flatnonzero(k & (role == 2))
                    d = {a: U.iloc[j].reset_index(drop=True) for a, j in i.items()}
                    if X is None:
                        mu = {a: b0(d["train"], d[a]) for a in ("train", "calibrate", "held")}
                    else:
                        keep = ~np.isnan(X[i["train"]]).all(axis=0); e = {a: exposure(d[a]) for a in d}
                        x = {a: X[j][:, keep] for a, j in i.items()}; rate = d["train"].y.to_numpy() / e["train"]
                        dev = [deviance(d["choose"].y.to_numpy(float), fit_predict(c, x["train"], rate, e["train"], x["choose"], seed) * e["choose"]).sum() for c in configs(8, seed)]
                        c = configs(8, seed)[int(np.argmin(dev))]
                        p = np.split(fit_predict(c, x["train"], rate, e["train"], np.vstack([x[a] for a in ("train", "calibrate", "held")]), seed), np.cumsum([len(i["train"]), len(i["calibrate"])]))
                        mu = {a: v * e[a] for a, v in zip(("train", "calibrate", "held"), p)}
                    a = dispersion(d["train"].y.to_numpy(), mu["train"]); q = cutoff(d["calibrate"].y.to_numpy(), mu["calibrate"], a)
                    lo, hi = interval(mu["held"], a, q)
                    parts.append(pd.DataFrame({"eid": d["held"].eid, "mu": mu["held"], "lo": lo, "hi": hi, "a": a, "q": q, "n_train": len(i["train"]), "n_calibrate": len(i["calibrate"])}))
                pd.concat(parts, ignore_index=True).to_parquet(str(file) + ".tmp", index=False); Path(str(file) + ".tmp").rename(file)
        print("fitted", name, flush=True)


def gain(num, den, seeds):
    """num: fold, block, seed, v (gain of the first model over the second, per block). den: fold, block, w, or None for a plain sum.
    Value, standard error (blocks resampled within folds, plus seed variance), as in teacher_check_t1.py."""
    t = num.pivot_table(index=["fold", "block"], columns="seed", values="v", aggfunc="sum", fill_value=0.0)
    w = None if den is None else den.groupby(["fold", "block"]).w.sum().reindex(t.index).fillna(0.0)
    tot = 1.0 if w is None else w.sum()
    value = float(t.to_numpy().mean(axis=1).sum() / tot)
    vs = sum(t.loc[f].sum().var(ddof=1) for f in t.index.unique("fold")) / len(seeds) / tot ** 2 if len(seeds) > 1 else 0.0
    rng = np.random.default_rng(BOOT); top, bottom = np.zeros(B), np.zeros(B)
    for f in t.index.unique("fold"):
        g = t.loc[f].to_numpy().mean(axis=1); j = rng.integers(0, len(g), (B, len(g))); top += g[j].sum(axis=1)
        if w is not None:
            bottom += w.loc[f].to_numpy()[j].sum(axis=1)
    vb = float((top if w is None else top / bottom).var(ddof=1))
    return value, float(np.sqrt(vb + vs))


def power(margin, se, true):
    """Chance that an estimate with this standard error passes the v44 rule, if the true gain is `true` (normal approximation)."""
    bar = max(margin + 1.959964 * se, 2 * se)
    return float(stats.norm.sf((bar - true) / se)), float(bar + 0.841621 * se)


def captured(d, share=0.10):
    """Weight of each unit inside the top 10% of held-out length within its road class; ties share evenly."""
    out = np.zeros(len(d))
    for _, g in d.groupby("rc"):
        w = np.maximum(g.length_m.to_numpy(), 1e-6)
        r = np.array([float(f"{x:.9g}") for x in g["rate"].to_numpy()])
        t = pd.DataFrame({"r": r, "w": w}).groupby("r").w.sum().sort_index(ascending=False)
        part = ((share * w.sum() - (t.cumsum() - t)) / t).clip(0, 1)
        out[d.index.get_indexer(g.index)] = part.loc[r].to_numpy()
    return out


def score(labels, old, city, expert, low_nodes, teacher_nodes, out):
    out = Path(out); U = pd.read_parquet(labels).set_index("eid"); res = {}
    held = pd.concat([pd.DataFrame({"eid": U.index[U[f"role_{f}"] == 2], "fold": f}) for f in FOLDS])
    H = held.join(U[["unit", "rc", "length_m", "block", "y", "y_past", "b0_cell"]], on="eid").reset_index(drop=True)
    def saved(folder, name):
        s = [0] if name == "B0" else SEEDS
        p = pd.concat([pd.read_parquet(Path(folder) / name / f"f{f}-s{k}-pred.parquet").assign(fold=f, seed=k) for f in FOLDS for k in s])
        p = H.merge(p[["eid", "fold", "seed", "mu"]], on=["eid", "fold"], how="left")
        if p.mu.isna().any():
            raise SystemExit(f"{name}: a held-out unit has no prediction")
        if name == "B0":
            p = pd.concat([p.assign(seed=k) for k in SEEDS])
        return p.sort_values(["seed", "fold", "eid"]).reset_index(drop=True)
    P = {"B0": saved(city, "B0"), "M2": saved(city, "m2")} | {f"old {n}": saved(old, n) for n in ("m2", "m2-common", "teacher", "common-full")}
    I = {n: pd.concat([pd.read_parquet(out / f"{n}-f{f}-s{k}.parquet").assign(fold=f, seed=k) for f in FOLDS for k in SEEDS]).merge(H, on=["eid", "fold"], validate="many_to_one").sort_values(["seed", "fold", "eid"]).reset_index(drop=True) for n in ("B0", "m2", "m2-common", "teacher", "common-full")}
    for p in I.values():
        assert len(p) == len(H) * 5
    pairs = [("old teacher", "old common-full"), ("old teacher", "old m2-common"), ("old m2", "old m2-common")]

    def line(title, base, best, loss, which, proxies, mask=None):
        """Margin from base against best; standard errors from the stand-in pairs."""
        L = {n: loss(which[n]) for n in {base, best, *[x for p in proxies for x in p]}}
        def g(a, b):
            d = which[a][["fold", "block", "seed"]].assign(v=L[b][0] - L[a][0])
            return gain(d if mask is None else d[mask(which[a])], None if L[a][1] is None else which[a][which[a].seed == 1][["fold", "block"]].assign(w=L[a][1][(which[a].seed == 1).to_numpy()]), SEEDS)
        val = {n: (float(L[n][0][slice(None) if mask is None else mask(which[n]).to_numpy()].sum()) / 5) / (1 if L[n][1] is None else L[n][1].sum() / 5) for n in (base, best)}
        gap, se0 = g(best, base); m = 0.1 * gap
        res[title] = {base: val[base], best: val[best], "gap": gap, "gap_se": se0, "margin": m, "pairs": {}}
        print(f"\n{title}: {base} {val[base]:.5g}, {best} {val[best]:.5g}, gap {gap:.5g} (SE {se0:.3g}), margin {m:.5g}" + ("" if gap > 0 else "; M2 does not beat B0: descriptive only"))
        for a, b in proxies:
            x, se = g(a, b); pw, need = power(m, se, 2 * m) if m > 0 else (np.nan, np.nan)
            res[title]["pairs"][f"{a} over {b}"] = {"gain": x, "se": se, "power_at_twice_margin": pw, "true_gain_for_80_percent": need}
            print(f"   stand-in {a} over {b}: gain {x:.5g}, SE {se:.4g}; power at twice the margin {pw:.2f}; true gain needed for 80% power {need:.5g} = {need / m if m > 0 else np.nan:.1f} margins")

    dev = lambda p: (deviance(p.y.to_numpy(float), p.mu.to_numpy()), None)
    line("Deviance, all units (gate, C1, C4a)", "B0", "M2", dev, P, pairs)
    iscore = lambda p: (interval_score(p.y.to_numpy(), p.lo.to_numpy(), p.hi.to_numpy()), None)
    line("Interval score (C2)", "B0", "m2", iscore, I, [("teacher", "common-full"), ("teacher", "m2-common"), ("m2", "m2-common")])
    for n, p in I.items():
        w, y = p.hi - p.lo, p.y; t = interval_score(y, p.lo, p.hi)
        r = {k: {"coverage": float(((y >= p.lo) & (y <= p.hi))[p.unit == k].mean()), "width_zero": float((w == 0)[p.unit == k].mean()), "mean_width": float(w[p.unit == k].mean()), "miss_share_of_score": float(1 - w[p.unit == k].sum() / t[p.unit == k].sum()), "cutoff_at_half": float((p.q >= 0.5)[p.unit == k].mean())} for k in KINDS}
        r["coverage"] = float(((y >= p.lo) & (y <= p.hi)).mean()); r["coverage_with_a_crash"] = float(((y >= p.lo) & (y <= p.hi))[y > 0].mean()); r["deviance"] = float(deviance(y.to_numpy(float), p.mu.to_numpy()).sum() / 5)
        res.setdefault("intervals", {})[n] = r; print("intervals", n, json.dumps(r, default=lambda x: round(x, 4)))
    # C4, part (b): streets without a crash in 2022-2023, ranked within road class
    sub = lambda p: p[(p.unit == "segment") & (p.y_past == 0)].reset_index(drop=True)
    Q = {n: sub(p) for n, p in P.items()}; eb = Q["B0"].copy(); eb["mu"] = np.nan
    for f in FOLDS:
        s = U[(U[f"role_{f}"] == 0) & (U.unit == "segment")]
        for c in eb.rc.unique():
            t = s[s.rc == c] if (s.rc == c).any() else s; L = t.length_m.to_numpy() / 1000; m = t.y_past.sum() / L.sum(); phi = 1 / dispersion(t.y_past.to_numpy(), m * L)
            k = (eb.fold == f) & (eb.rc == c); l = eb.length_m[k] / 1000; eb.loc[k, "mu"] = m * phi / (phi + m * l) * l
    Q["EB"] = eb
    def cap(p):
        d = p.assign(rate=p.mu / np.maximum(p.length_m, 1e-6)); part = np.concatenate([captured(g) for _, g in d.groupby(["seed", "fold"], sort=False)])
        return -part * p.y.to_numpy(), p.y.to_numpy(float)
    line("Capture on quiet streets (C4b), E2 against E1", "B0", "M2", cap, Q, pairs)
    line("Capture on quiet streets (C4b), E2 against the empirical-Bayes rate", "B0", "M2", cap, Q, [("M2", "EB"), ("old teacher", "EB")])
    print("quiet streets:", int(len(Q["B0"]) / 5), "of", int((P["B0"].unit == "segment").sum() / 5), "held-out streets; share of all held-out street crashes", round(float(Q["B0"].y.sum() / P["B0"].y[P["B0"].unit == "segment"].sum()), 3), "; capture of the empirical-Bayes rate", round(float(-cap(eb)[0].sum() / eb.y.sum()), 4))
    # context groups: the frozen expert rules on Low
    u = pd.read_parquet(low_nodes, columns=["eid", "urn"]).set_index("eid").urn; e = pd.read_parquet(teacher_nodes, columns=["eid", "urn"]).drop_duplicates("urn").set_index("urn").eid
    X = pd.read_parquet(expert); X["t"] = X.eid.map(u).map(e)
    for r in sorted(X.rule.unique()):
        ids = set(X.t[X.rule == r]) & set(U.index)
        if len(ids) != (X.rule == r).sum():
            raise SystemExit(f"{r}: {len(ids)} of {(X.rule == r).sum()} units found")
        print(f"\ncontext group {r}: {len(ids)} units", end=""); line(f"Deviance where {r} fires", "B0", "M2", dev, P, pairs, lambda p, ids=ids: p.eid.isin(ids))
    json.dump(res, open(out / "b6.json", "w"), indent=1)


if __name__ == "__main__":
    {"fit": fit, "score": score}[sys.argv[1]](*sys.argv[2:])
