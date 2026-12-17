"""Plan step 3: compute estimate for every run the evaluation rules require (corrections 1 and 2).

python estimate.py SPECTRA_TIMING_JSON OSMGC_TIMING_JSON OUT_JSON [--device cpu]

Counts (docs/three-model-evaluation-rules-2026-12-12.md, revision 4; register section 7):
- 5 spatial folds; 5 seeds per network; 8 tuning trials per learned encoder per fold (label-free criterion);
- Teacher (T), Common (C), Distilled (D) at weight 1.0, control (Ctl: Common distilled from Common seed k+5, its own
  8 trials), 5 extra Common seeds k+5 per fold (the control's teachers);
- distillation sensitivity: D at weights 0.3 and 3.0, 5 seeds each (verdict never changes; config of D at 1.0);
- Teacher without the crash-responsive inputs (R-H2 crash proxies), 5 seeds (config of T);
- H1: Teacher with two-view pairs only, and Teacher without the curb regulations in the function view;
  H3: Teacher with merged relations (v20 B6); H4: Teacher with location fed into the encoder.
  Each ablation is counted as its own learned encoder with its own 8 trials, as Test 2 tuned S-pub-untyped.
- GraphSAGE on the Teacher graph and on the Common graph (comparison set), 8 trials and 5 seeds each;
- east-west split (R-EW): both directions, with the size-matched random-block control (two splits), for the
  models H2 and H4 need there: T, C (plus the k+5 seeds), D, Ctl, H4 variant; 8 trials and 5 seeds per split;
  training set about 45 percent of the city instead of about 80 percent;
- every trained run (trials and seeds) embeds every entity once (inference), for the selection criterion, the
  diagnostic and the heads;
- OSMGraphCLIP: published checkpoint, no training; one embedding pass over every segment and intersection;
- heads, probes and bootstrap: measured head fit time times the number of head fits (listed below).
Training budget per run (not fixed by any rule; the run plan, step 4, fixes it): two cases are computed.
- "full": one epoch = every training entity is an anchor once; 20 epochs for seed runs, 15 on average for trials
  (Test 2's tuning space draws 10 or 20 epochs).
- "test2": Test 2's budget of steps (one step per 2 km tile per epoch), which visits a small share of the entities.
"""
import argparse, json, math

FOLDS, SEEDS, TRIALS = 5, 5, 8
TRAIN_SHARE_FOLD, TRAIN_SHARE_EW = 0.80, 0.45


def runs():
    """List of (name, graph, step kind, trials per split, seed runs per split, split set)."""
    R = []
    add = lambda *a: R.append(a)
    # graph: teacher|common. kind: spectra|distill|sage. splits: folds|ew
    add("Teacher T", "teacher", "spectra", TRIALS, SEEDS, "folds")
    add("Common C (seeds 1-5 and k+5)", "common", "spectra", TRIALS, 2 * SEEDS, "folds")
    add("Distilled D, weight 1.0", "common", "distill", TRIALS, SEEDS, "folds")
    add("Control Ctl (C distilled from C seed k+5)", "common", "distill", TRIALS, SEEDS, "folds")
    add("D at weights 0.3 and 3.0 (sensitivity)", "common", "distill", 0, 2 * SEEDS, "folds")
    add("T without crash-responsive inputs", "teacher", "spectra", 0, SEEDS, "folds")
    add("H1: T two-view pairs only", "teacher", "spectra", TRIALS, SEEDS, "folds")
    add("H1: T without curb regulations", "teacher", "spectra", TRIALS, SEEDS, "folds")
    add("H3: T merged relations", "teacher", "spectra", TRIALS, SEEDS, "folds")
    add("H4: T with location in the encoder", "teacher", "spectra", TRIALS, SEEDS, "folds")
    add("GraphSAGE on the Teacher graph", "teacher", "sage", TRIALS, SEEDS, "folds")
    add("GraphSAGE on the Common graph", "common", "sage", TRIALS, SEEDS, "folds")
    add("East-west: T", "teacher", "spectra", TRIALS, SEEDS, "ew")
    add("East-west: C (seeds 1-5 and k+5)", "common", "spectra", TRIALS, 2 * SEEDS, "ew")
    add("East-west: D", "common", "distill", TRIALS, SEEDS, "ew")
    add("East-west: Ctl", "common", "distill", TRIALS, SEEDS, "ew")
    add("East-west: H4 variant", "teacher", "spectra", TRIALS, SEEDS, "ew")
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spectra"); ap.add_argument("osmgc"); ap.add_argument("out")
    ap.add_argument("--device", default="cpu"); ap.add_argument("--tiles", type=int, required=True,
                                                                    help="2 km tiles of San Francisco holding at least 16 entities (Test 2 step budget)")
    ap.add_argument("--head-fits", type=int, default=0)
    a = ap.parse_args()
    T = json.load(open(a.spectra)); O = json.load(open(a.osmgc)) if a.osmgc != "-" else {}
    g = T["graphs"]; dev = a.device
    def step_s(graph, kind):
        key = {"spectra": "spectra_L3", "distill": "distill_L3", "sage": "merged_sage_L3"}[kind] + "@" + dev
        r = g[graph]["runs"][key]
        return r["total_s"]["mean"]
    def infer_s(graph):
        r = g[graph]["runs"]["infer_L3@" + dev]
        return r["total_s"]["mean"] / r["seeds"]["mean"] * g[graph]["nodes"]
    anchors = T["cfg"]["anchors"]
    splits = {"folds": FOLDS, "ew": 4}          # east-west: 2 directions + 2 size-matched control splits
    share = {"folds": TRAIN_SHARE_FOLD, "ew": TRAIN_SHARE_EW}
    out = {"device": dev, "assumptions": {"folds": FOLDS, "seeds": SEEDS, "trials": TRIALS, "ew_splits": 4,
                                         "train_share_fold": TRAIN_SHARE_FOLD, "train_share_ew": TRAIN_SHARE_EW,
                                         "epochs_seed_run": 20, "epochs_trial_mean": 15, "anchors_per_step": anchors,
                                         "tiles_test2": a.tiles}, "rows": [], "totals": {}}
    for budget in ("full", "test2"):
        tot_runs = tot_h = 0.0
        rows = []
        for name, graph, kind, trials, seeds, sp in runs():
            n_split = splits[sp]
            if budget == "full":
                steps_epoch = share[sp] * g[graph]["nodes"] / anchors
            else:
                steps_epoch = a.tiles * share[sp]
            st = step_s(graph, kind)
            train_h = n_split * (trials * 15 + seeds * 20) * steps_epoch * st / 3600
            inf_h = n_split * (trials + seeds) * infer_s(graph) / 3600
            nrun = n_split * (trials + seeds)
            rows.append({"run": name, "graph": graph, "splits": n_split, "trial_runs": n_split * trials,
                         "seed_runs": n_split * seeds, "step_s": round(st, 2), "steps_per_epoch": round(steps_epoch),
                         "train_h": round(train_h, 1), "inference_h": round(inf_h, 1)})
            tot_runs += nrun; tot_h += train_h + inf_h
        osm = O.get("all_locations_h", 0.0) + O.get("location_encoder_all_s", 0.0) / 3600
        head_h = a.head_fits * T["head"]["fit_s"] / 3600
        out["rows_" + budget] = rows
        out["totals"][budget] = {"runs": int(tot_runs), "spectra_and_sage_h": round(tot_h), "osmgraphclip_h": round(osm, 1),
                                 "heads_h": round(head_h, 1), "total_h": round(tot_h + osm + head_h),
                                 "total_days": round((tot_h + osm + head_h) / 24, 1)}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out["totals"], indent=1))


if __name__ == "__main__":
    main()
