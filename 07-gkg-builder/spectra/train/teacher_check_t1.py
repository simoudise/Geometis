"""Transfer plan step 3, task T1: the teacher check (transfer plan section 5; register v43).

python -I teacher_check_t1.py EVAL_DIR FROZEN.json OUT.json --rule lower_bound|point --common-full decides|reported
The two options are Evangelos's decisions (review of Dec 25, items 3-4), recorded in the test plan change log before
any teacher result is read; the script computes every reading and names the deciding one from the options.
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
- --rule point: the check PASSES when gain >= MG; --rule lower_bound: it PASSES when the lower end of the gain's 95
  percent interval exceeds MG part (b) (the form of the plan's other pass rules) and gain >= MG;
- --common-full decides: the same rule must also hold for the teacher against the teacher recipe run on the Common
  export (common-full); --common-full reported: that comparison is reported without a pass role;
- otherwise D is untestable on T1 (transfer plan section 5).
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
    if abs(sum(out.values()) - run["total_raw_deviance"]) > 1e-6 * max(1.0, run["total_raw_deviance"]):
        raise SystemExit("per-block deviance does not sum to the run's total")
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
    lo = gain - t * se
    return {"passes_lower_bound": bool(lo > mg_b and gain >= mg),"seeds": seeds, "gain_per_seed": per_seed, "gain": gain, "block_var": vb, "seed_var": vs, "se": se,
            "df": df, "ci95": [gain - t * se, gain + t * se], "MG": mg, "MG_part_b": mg_b, "passes_gain_ge_MG": gain >= mg}


def main():
    ev, frozen, out = sys.argv[1:4]
    a = sys.argv[4:]
    rule = a[a.index("--rule") + 1]; cfull = a[a.index("--common-full") + 1]
    if rule not in ("lower_bound", "point") or cfull not in ("decides", "reported"):
        raise SystemExit("--rule lower_bound|point and --common-full decides|reported are required")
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
    key = "passes_lower_bound" if rule == "lower_bound" else "passes_gain_ge_MG"
    if cfull == "decides" and len(sets["common-full"]) < 5:
        raise SystemExit("common-full decides but its runs are incomplete")
    verdict = res["checks"]["teacher_vs_m2_common (decides)"][key]
    if cfull == "decides":
        verdict = verdict and res["checks"]["teacher_vs_common_full (reported, no pass role)"][key]
        res["checks"]["teacher_vs_common_full (decides)"] = res["checks"].pop("teacher_vs_common_full (reported, no pass role)")
    res["options"] = {"rule": rule, "common_full": cfull}
    res["verdict"] = "PASS: D is testable on T1" if verdict else "FAIL: D is untestable on T1"
    json.dump(res, open(out, "w"), indent=1, default=float)
    print(res["verdict"])
    print(json.dumps({k: {kk: (round(v, 1) if isinstance(v, float) else v) for kk, v in c.items() if kk != "gain_per_seed"}
                      for k, c in res["checks"].items()}, indent=1, default=float))
    print(json.dumps(res["pooled"], indent=1))


if __name__ == "__main__":
    main()
