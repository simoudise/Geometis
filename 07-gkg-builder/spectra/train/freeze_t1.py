"""Stage 0, task T1: compute the frozen margins from the B0 and M2 baselines (rules R-MG; stage 0 plan step 3).

python -I freeze_t1.py EVAL_DIR OUT.json
Reads EVAL_DIR/{B0,m2,m2-common,past,alphaearth,random}/f{fold}-s{seed}.json written by eval_t1.py and writes
OUT.json (aggregates only). Refuses to run unless B0 has all five folds and M2 has all 25 fold-seed outputs.

Measures (R-TC):
- deviance: raw Poisson deviance summed over the segment and intersection heads and over the five folds (primary);
- deviance_refit: the same after refitting one intercept per held-out area (sensitivity);
- capture10_segment, capture10_intersection (and capture5): pooled over folds as crashes captured in every fold
  divided by all held-out crashes, which weights each fold's capture by its crash count (PROPOSED, for the
  verification chat; the rules define capture within one held-out area only).
A feature set's value is the mean over its head seeds of the pooled value.

Frozen values per measure (rules R-MG and the ablation margin):
- gap = B0 minus M2 for deviance (lower is better), M2 minus B0 for capture (higher is better);
- MG part (b) = 0.10 x gap;
- E = the larger of 0.05 x gap and 0.01 x B0's value on that measure (the rules state the 1 percent term for
  deviance; this script applies it to capture the same way and flags it);
- a measure whose gap is not positive is marked unusable for ablations.
"""
import glob, hashlib, json, os, re, sys
from collections import defaultdict

SETS = ["B0", "m2", "m2-common", "past", "alphaearth", "random"]
BOOTSTRAP_SEED = 20261218
FOLD_SHA = "736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882"


def pooled(runs):
    """runs: the five fold outputs of one seed. Returns the pooled measures."""
    dev = sum(r["total_raw_deviance"] for r in runs)
    ref = sum(h["sum_deviance_refit_intercept"] for r in runs for h in r["heads"].values())
    out = {"deviance": dev, "deviance_refit": ref}
    for unit in ("segment", "intersection"):
        tot = sum(r["heads"][unit]["crashes"] for r in runs)
        for k in ("capture10", "capture5"):
            got = sum(r["heads"][unit][k] * r["heads"][unit]["crashes"] for r in runs)
            out[f"{k}_{unit}"] = got / tot if tot else float("nan")
    return out


def load(ev, name):
    by_seed = defaultdict(dict)
    for p in glob.glob(os.path.join(ev, name, "f*-s*.json")):
        f, s = map(int, re.match(r"f(\d)-s(\d)\.json", os.path.basename(p)).groups())
        by_seed[s][f] = json.load(open(p))
    complete = {s: [d[f] for f in range(5)] for s, d in by_seed.items() if len(d) == 5}
    return complete


def main():
    ev, out = sys.argv[1:3]
    res = {"script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(), "fold_file_sha256": FOLD_SHA,
           "bootstrap_seed": BOOTSTRAP_SEED, "sets": {}}
    for name in SETS:
        runs = load(ev, name)
        if not runs:
            continue
        per_seed = {s: pooled(r) for s, r in sorted(runs.items())}
        keys = next(iter(per_seed.values())).keys()
        res["sets"][name] = {"seeds": sorted(per_seed), "mean": {k: sum(v[k] for v in per_seed.values()) / len(per_seed) for k in keys},
                             "per_seed": per_seed}
    if len(res["sets"].get("B0", {}).get("seeds", [])) < 1 or len(res["sets"].get("m2", {}).get("seeds", [])) < 5:
        raise SystemExit("B0 needs its five folds and M2 needs five seeds on five folds before the margins can be frozen")
    b0, m2 = res["sets"]["B0"]["mean"], res["sets"]["m2"]["mean"]
    frozen = {}
    for k in b0:
        gap = (b0[k] - m2[k]) if k.startswith("deviance") else (m2[k] - b0[k])
        frozen[k] = {"B0": b0[k], "M2": m2[k], "gap": gap, "MG_part_b": 0.10 * gap,
                     "E": max(0.05 * gap, 0.01 * abs(b0[k])), "usable_for_ablations": gap > 0,
                     "E_one_percent_term_extended_from_deviance": not k.startswith("deviance")}
    res["frozen"] = frozen
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({k: {kk: round(v[kk], 5) if isinstance(v[kk], float) else v[kk] for kk in v} for k, v in frozen.items()}, indent=1))
    print(json.dumps({n: {k: round(x, 5) for k, x in s["mean"].items()} for n, s in res["sets"].items()}, indent=1))


if __name__ == "__main__":
    main()
