"""The two secondary label-free scores declared on Dec 22 (test plan change log, Dec 22 row, items b and c; register
v25), computed after training from a saved checkpoint or from the untrained encoder of a seed.

python -I secondary_scores.py GRAPH (CKPT.pt | untrained:SEED) --fold F --fold-file FILE --fold-sha SHA [--out JSON]

1. Local-pool Recall@10: for each type with at least 1,000 positioned validation entities (validation group 0), up to
   1,000 query entities drawn with seed 20261222; each query's candidate pool is its own positive plus up to 999 other
   validation entities of the same type within 2 km, drawn with the same seed; queries with fewer than 49 such
   candidates are skipped; the score is the mean over types of the share of queries whose positive ranks in the top
   10. Views are the two-view augmentations of train.recall10 (relation drop, edge drop, group masks).
2. Form-to-function Recall@10 for curb types (Teacher graph only): for curb zones and Digital Curb zones in validation
   group 0, a fixed pool of 1,000 entities (seed 20261222); each entity's form-view vector (function groups hidden)
   is matched against the pool's function-view vectors (form groups and shape hidden); the score is the share whose
   own function-view vector ranks in the top 10, averaged over the two types.
Uses train.py's own setup, encoder, sampler and views, so the inputs match training exactly.
"""
import argparse, json, os, sys
import numpy as np
import torch
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train as TR
import fastmodel as FM
import sampler_model as SM
import views as VW

SEED = 20261222
CURB_TYPES = ("aux/curb_zone", "aux/dc_curb_zone")


@torch.no_grad()
def two_views(G, enc, ix, kidx, dev, dt, seed, chunk=1000):
    """View-A and view-B relational vectors for entities ix, as recall10 builds them, in fixed chunks."""
    A, B = [], []
    for c in range(0, len(ix), chunk):
        part = ix[c:c + chunk]
        rng = np.random.default_rng([seed, c])
        vs = []
        for _ in range(2):
            nodes, hops, ncum = SM.sample_fast(G, part, TR.CONFIG["fanouts"], rng)
            HB = FM.HostBatch(G, nodes, hops, dev, ncum)
            v = FM.make_view(HB, kidx, rng, TR.CONFIG["p_drop_rel"], TR.CONFIG["p_drop_edge"], dtype=dt, anchors_only=len(part))
            m = VW.mask_vectors(G, VW.random_mask(G, rng, TR.CONFIG["p_mask_group"]), dev, dt)
            vs.append(enc(v, m)[0][:len(part)])
        A.append(vs[0]); B.append(vs[1])
    return torch.cat(A), torch.cat(B)


@torch.no_grad()
def ff_views(G, enc, ix, kidx, dev, dt, roles):
    """Form-view and function-view vectors (no drops), the form-versus-function pair of training."""
    nodes, hops, ncum = SM.sample_fast(G, ix, TR.CONFIG["fanouts"], np.random.default_rng(SEED))
    HB = FM.HostBatch(G, nodes, hops, dev, ncum)
    fa, fb = VW.ff_masks(G, roles)
    out = []
    for msk in (fa, fb):
        v = FM.make_view(HB, kidx, None, dtype=dt, anchors_only=len(ix))
        out.append(enc(v, VW.mask_vectors(G, msk, dev, dt))[0][:len(ix)])
    return out


def local_pool(G, enc, cvg, kidx, dev, dt, group):
    at = TR.anchor_types(G)
    res = {}
    for ti, t in enumerate(G.type_names):
        ix = np.where((cvg == group) & (G.ntype == ti) & at & np.isfinite(G.xy[:, 0]))[0]
        if len(ix) < TR.RECALL_POOL:
            continue
        rng = np.random.default_rng(SEED)
        q = np.sort(rng.choice(len(ix), min(1000, len(ix)), replace=False))
        tree = cKDTree(G.xy[ix])
        pools, keepq = [], []
        for qi in q:
            nb = np.array([j for j in tree.query_ball_point(G.xy[ix[qi]], 2000.0) if j != qi])
            if len(nb) < 49:
                continue
            if len(nb) > 999:
                nb = rng.choice(nb, 999, replace=False)
            pools.append(nb); keepq.append(qi)
        if not keepq:
            continue
        need = np.unique(np.concatenate([np.array(keepq)] + pools))
        A, B = two_views(G, enc, ix[need], kidx, dev, dt, SEED)
        pos = {int(j): k for k, j in enumerate(need)}
        hit = 0
        for qi, nb in zip(keepq, pools):
            a = A[pos[qi]]
            cand = torch.stack([B[pos[qi]]] + [B[pos[int(j)]] for j in nb])
            s = cand @ a
            hit += int((s[1:] > s[0]).sum() < 10)
        res[t] = {"score": hit / len(keepq), "queries": len(keepq), "skipped": int(len(q) - len(keepq))}
    return {"mean": float(np.mean([r["score"] for r in res.values()])) if res else float("nan"), "by_type": res}


def form_to_function(G, enc, cvg, kidx, dev, dt, roles, group):
    res = {}
    for t in CURB_TYPES:
        if t not in G.type_names:
            continue
        ti = G.type_names.index(t)
        ix = np.where((cvg == group) & (G.ntype == ti))[0]
        if len(ix) < TR.RECALL_POOL:
            res[t] = {"score": None, "pool": int(len(ix))}
            continue
        ix = np.sort(np.random.default_rng(SEED).choice(ix, TR.RECALL_POOL, replace=False))
        Fm, Fn = ff_views(G, enc, ix, kidx, dev, dt, roles)
        S = Fm @ Fn.T
        res[t] = {"score": float(((S > S.diag()[:, None]).sum(1) < 10).float().mean()), "pool": int(len(ix))}
    vals = [r["score"] for r in res.values() if r.get("score") is not None]
    return {"mean": float(np.mean(vals)) if vals else None, "by_type": res}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph"); ap.add_argument("model")
    ap.add_argument("--fold", type=int, required=True); ap.add_argument("--fold-file", required=True)
    ap.add_argument("--fold-sha", required=True); ap.add_argument("--valid-group", type=int, default=0)
    ap.add_argument("--untyped", action="store_true"); ap.add_argument("--out", default="")
    a = ap.parse_args()
    dev, dt = torch.device("cpu"), torch.float32
    seed = int(a.model.split(":")[1]) if a.model.startswith("untrained:") else 0
    torch.manual_seed(seed)            # same order as train.py, so "untrained:S" is seed S's initial encoder
    G, keep, trees, pool, summ, cvg = TR.setup(a)
    roles = VW.roles_for(G)
    names = getattr(G, "key_names_all", G.key_names)
    enc = FM.FastEncoder(G.in_dims, names, layers=TR.CONFIG["layers"], hidden=TR.CONFIG["hidden"], untyped=a.untyped)
    if not a.model.startswith("untrained:"):
        enc.load_state_dict(torch.load(a.model, map_location="cpu", weights_only=False)["model"])
    enc.eval()
    kidx = enc.key_index(G.key_names)
    out = {"model": a.model, "local_pool_recall10": local_pool(G, enc, cvg, kidx, dev, dt, a.valid_group),
           "form_to_function_recall10": form_to_function(G, enc, cvg, kidx, dev, dt, roles, a.valid_group)}
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({"model": a.model, "local_pool": out["local_pool_recall10"]["mean"],
                      "form_to_function": out["form_to_function_recall10"]["mean"]}))


if __name__ == "__main__":
    main()
