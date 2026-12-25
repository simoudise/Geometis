"""Transfer plan step 3, task T1: the teacher check (transfer plan section 5; register v43).

python -I teacher_check_t1.py EVAL_DIR FROZEN.json OUT.json
Reads EVAL_DIR/{teacher,m2-common,teacher-nocm,common-full,m2}/f{fold}-s{seed}.json written by eval_t1.py and the
frozen margins (frozen-t1-2026-12-23.json). Writes aggregates only.

Rule (fixed before any teacher result is read):
- gain = pooled deviance of M2-common minus pooled deviance of the teacher (each the mean over head seeds 1-5 of the
  deviance summed over the five folds; lower deviance is better);
- SE of the gain = square root of (block component + seed component), as in the evaluation rules' Intervals:
  block component = variance of the seed-averaged gain over B = 9,999 block-bootstrap draws, 1 km blocks resampled
  within each fold, seed 20261218; seed component = sum over folds of the within-fold variance across the five seeds
  of the fold's gain, divided by 5;
- MG = the larger of 2 x SE and MG part (b) for deviance (frozen, 1,461.4);
- the teacher check PASSES when gain >= MG; otherwise D is untestable on T1 (transfer plan section 5).
Reported beside it, without a pass role: the 95 percent interval of the gain (t at the Welch-Satterthwaite degrees of
freedom, the bootstrap component taken as having infinite degrees of freedom and the seed component 20); top-10
percent capture for segments and intersections; the same comparison for the teacher without countermeasures
(crash-proxy report, section 11 item 3c) and for the teacher recipe on the Common export (common-full); and M2 for
reference.
"""
import glob, hashlib, json, os, re, sys
from collections import defaultdict
import numpy as np
from scipy import stats

B, BOOT_SEED = 9999, 20261218


def load(ev, name):
    by = defaultdict(dict)
    for p in glob.glob(os.path.join(ev, name, "f*-s*.json")):
        f, s = map(int, re.match(r"f(\d)-s(\d)\.json", os.path.basename(p)).groups())
        by[s][f] = json.load(open(p))
    return {s: d for s, d in by.items() if len(d) == 5}


def blocks(run):
    """Per-block deviance summed over the two heads: {block: deviance}."""
    out = defaultdict(float)
    for h in run["heads"].values():
        for b, d, _y, _n in h["by_block"]:
            out[b] += d
    return out


def capture(runs, unit):
    tot = sum(r["heads"][unit]["crashes"] for r in runs.values())
    return sum(r["heads"][unit]["capture10"] * r["heads"][unit]["crashes"] for r in runs.values()) / tot


def compare(A, Bset, mg_b, rng_seed=BOOT_SEED):
    """Gain of set A over set Bset (Bset deviance minus A deviance), seeds paired by index."""
    seeds = sorted(set(A) & set(Bset))
    if len(seeds) < 5:
        raise SystemExit(f"need five complete seeds for both sets; have {seeds}")
    per_seed = {s: sum(Bset[s][f]["total_raw_deviance"] - A[s][f]["total_raw_deviance"] for f in range(5)) for s in seeds}
    gain = float(np.mean(list(per_seed.values())))
    # Seed component.
    vs = 0.0
    for f in range(5):
        g = np.array([Bset[s][f]["total_raw_deviance"] - A[s][f]["total_raw_deviance"] for s in seeds])
        vs += g.var(ddof=1)
    vs /= len(seeds)
    # Block component: seed-averaged per-block gain, blocks resampled within each fold.
    rng = np.random.default_rng(rng_seed)
    draws = np.zeros(B)
    for f in range(5):
        ba = {s: blocks(A[s][f]) for s in seeds}; bb = {s: blocks(Bset[s][f]) for s in seeds}
        keys = sorted(set().union(*[ba[s].keys() for s in seeds], *[bb[s].keys() for s in seeds]))
        gb = np.array([np.mean([bb[s].get(k, 0.0) - ba[s].get(k, 0.0) for s in seeds]) for k in keys])
        idx = rng.integers(0, len(gb), size=(B, len(gb)))
        draws += gb[idx].sum(axis=1)
    vb = float(draws.var(ddof=1))
    se = float(np.sqrt(vb + vs))
    df = (vb + vs) ** 2 / (vs ** 2 / 20.0) if vs > 0 else float("inf")
    t = float(stats.t.ppf(0.975, df)) if np.isfinite(df) else 1.959964
    mg = max(2 * se, mg_b)
    return {"seeds": seeds, "gain_per_seed": per_seed, "gain": gain, "block_var": vb, "seed_var": vs, "se": se,
            "df": df, "ci95": [gain - t * se, gain + t * se], "MG": mg, "MG_part_b": mg_b, "passes_gain_ge_MG": gain >= mg}


def main():
    ev, frozen, out = sys.argv[1:4]
    fz = json.load(open(frozen))
    mg_b = fz["frozen"]["deviance"]["MG_part_b"]
    sets = {n: load(ev, n) for n in ("teacher", "m2-common", "teacher-nocm", "common-full", "m2")}
    res = {"script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "bootstrap_seed": BOOT_SEED, "B": B,
           "MG_part_b": mg_b, "pooled": {}, "checks": {}}
    for n, r in sets.items():
        if len(r) >= 5:
            res["pooled"][n] = {"deviance": float(np.mean([sum(r[s][f]["total_raw_deviance"] for f in range(5)) for s in r])),
                                "capture10_segment": float(np.mean([capture(r[s], "segment") for s in r])),
                                "capture10_intersection": float(np.mean([capture(r[s], "intersection") for s in r])),
                                "seeds": sorted(r)}
    res["checks"]["teacher_vs_m2_common (decides)"] = compare(sets["teacher"], sets["m2-common"], mg_b)
    for n in ("teacher-nocm", "common-full", "m2"):
        if len(sets[n]) >= 5:
            res["checks"][f"{n}_vs_m2_common (reported, no pass role)"] = compare(sets[n], sets["m2-common"], mg_b)
    if len(sets["common-full"]) >= 5:
        res["checks"]["teacher_vs_common_full (reported, no pass role)"] = compare(sets["teacher"], sets["common-full"], mg_b)
    json.dump(res, open(out, "w"), indent=1, default=float)
    print(json.dumps({k: {kk: (round(v, 1) if isinstance(v, float) else v) for kk, v in c.items() if kk != "gain_per_seed"}
                      for k, c in res["checks"].items()}, indent=1, default=float))
    print(json.dumps(res["pooled"], indent=1))


if __name__ == "__main__":
    main()
