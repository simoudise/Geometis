"""SPECTRA training on the full GKG, one fold, one seed (Teacher, Common or Distilled Model).

python -I train.py EXPORT_GRAPH_DIR OUT_DIR --fold F --fold-file folds-2026-12-07.csv --seed S --steps N
       [--checkpoints 1000,2000,4000] [--distill PAIRS.npz --distill-weight 1.0] [--untyped] [--device cuda]

What one step does (Test 2's procedure, 09-demo/test2/train_spectra.py, ported to the full graph; code review of
December 18, 2026, defects 2, 3 and 6):
1. Draw 512 anchors from one 2 km square of the fold's source entities, visiting every square once per epoch, as
   in Test 2 (register version 18, change 3).
2. Draw 16 distance-matched negatives per anchor (same type, 50-1,000 m, near-duplicates removed, uniform without
   replacement) from the fold's source entities.
3. Sample a three-hop typed neighborhood (view 1 then keeps only what the anchors' outputs depend on; register
   version 18, change 1) of anchors and negatives on the restricted graph (crossing edges cut).
4. With probability 0.5 make a two-view pair (relation drop 0.2, edge drop 0.1, feature-group masks 0.2 per group,
   independently per view); otherwise a form-versus-function pair (no drops; view A hides function groups, view B
   hides form groups and the shape block).
5. Loss: debiased in-batch InfoNCE plus distance-matched negatives (temperature 0.15), minus 0.01 times the mean gate
   entropy; the Distilled Model adds weight times the cosine distance between its relational block and the Teacher
   seed's block, over anchors matched to a Teacher entity, averaged over the two views.
AdamW, learning rate 1e-3, weight decay 1e-4, as in Test 2.

Inference: every source entity's 256-dimension relational block from its full three-hop neighborhood on the
restricted graph, with no masks (fullinfer.py; register version 18, change 2), so the vector does not depend on
sampling, batch order or batch mates (v20 M14).

Writes only to OUT_DIR: run.json (settings, counts, losses), checkpoints, and embeddings of the fold's source
entities. Nothing here reads client data.
"""
import argparse, json, os, sys, time
import numpy as np
import torch
import torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph, rss_gb
import sampler_model as SM
import fastmodel as FM
import folds as FD
import views as VW
import fullinfer as FI

CONFIG = {"hidden": 256, "layers": 3, "fanouts": [15, 10, 5], "anchors": 512, "tau": 0.15, "tau_plus": 0.05,
          "lr": 1e-3, "weight_decay": 1e-4, "lambda_gatereg": 0.01, **VW.CONFIG}


def setup(a):
    G = GKGraph(a.graph, verbose=True)
    if a.fold < 0:     # smoke tests on the fake export only: no fold, every entity is a source entity
        keep = np.ones(G.N, bool); trees = SM.type_trees(G)
        return G, keep, trees, np.where(np.isin(G.ntype, list(trees)))[0], {"fold": "none (smoke test)"}
    fo = __import__("pandas").read_csv(a.fold_file, dtype={"geoid": str})
    tracts, tract_eid = FD.load_tracts(a.graph)
    role = FD.roles(G, tracts, dict(zip(fo.geoid, fo.fold)), a.fold, tract_eid)
    summ = {**FD.restrict_to_source(G, role), **FD.roles.last_stats}
    keep = role == FD.SOURCE
    trees = SM.type_trees(G, allowed=keep)
    pool = np.where(keep & np.isin(G.ntype, list(trees)))[0]
    return G, keep, trees, pool, summ


class Tiles:
    """Test 2's anchor rule (register version 18, change 3): the source entities with a position are cut into
    2 km by 2 km squares (EPSG:3310); each epoch visits every square with at least 16 such entities once, in a
    shuffled order, and each step draws its anchors from one square."""
    def __init__(self, G, pool, rng, size=2000.0, min_n=16):
        xy = G.xy[pool]
        key = np.floor(xy / size).astype(np.int64)
        code = key[:, 0] * 1_000_003 + key[:, 1]
        u, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
        o = np.argsort(inv, kind="stable")
        groups = np.split(pool[o], np.cumsum(np.bincount(inv))[:-1])
        self.tiles = [g for g, c in zip(groups, cnt) if c >= min_n]
        self.rng, self.queue, self.epoch = rng, [], 0

    def next(self):
        if not self.queue:
            self.queue = list(self.rng.permutation(len(self.tiles))); self.epoch += 1
        return self.tiles[self.queue.pop()]


def step_batch(G, trees, tiles, roles, rng, dev, kidx, dt):
    na = CONFIG["anchors"]
    core = tiles.next()
    anchors = rng.choice(core, size=min(na, len(core)), replace=False)
    dm = SM.distance_matched(G, trees, anchors, CONFIG["dm_k"], CONFIG["dm_band_m"], rng, CONFIG["dup_cos"])
    negs = np.unique(dm[dm >= 0])
    seeds = np.concatenate([anchors, np.setdiff1d(negs, anchors)])
    nodes, hops, ncum = SM.sample_fast(G, seeds, CONFIG["fanouts"], rng)
    HB = FM.HostBatch(G, nodes, hops, dev, ncum)
    na = len(anchors)
    # View 1 keeps only what the anchors' outputs depend on (register version 18, change 1): the loss reads view 1
    # at the anchors only.
    if rng.random() < CONFIG["p_two_view"]:
        v1 = FM.make_view(HB, kidx, rng, CONFIG["p_drop_rel"], CONFIG["p_drop_edge"], dtype=dt, anchors_only=na)
        v2 = FM.make_view(HB, kidx, rng, CONFIG["p_drop_rel"], CONFIG["p_drop_edge"], dtype=dt)
        m1 = VW.mask_vectors(G, VW.random_mask(G, rng, CONFIG["p_mask_group"]), dev, dt)
        m2 = VW.mask_vectors(G, VW.random_mask(G, rng, CONFIG["p_mask_group"]), dev, dt)
        kind = "two_view"
    else:
        v1 = FM.make_view(HB, kidx, None, dtype=dt, anchors_only=na)
        v2 = FM.make_view(HB, kidx, None, dtype=dt)
        fa, fb = VW.ff_masks(G, roles)
        m1, m2 = VW.mask_vectors(G, fa, dev, dt), VW.mask_vectors(G, fb, dev, dt)
        kind = "form_function"
    pos = np.full(G.N, 0, np.int64); pos[seeds] = np.arange(len(seeds))
    idx = torch.from_numpy(pos[np.where(dm >= 0, dm, seeds[0])]).to(dev)
    valid = torch.from_numpy(dm >= 0).to(dev, dt)
    return anchors, v1, v2, m1, m2, idx, valid, kind


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph"); ap.add_argument("out")
    ap.add_argument("--fold", type=int, required=True); ap.add_argument("--fold-file", default="")
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--steps", type=int, required=True)
    ap.add_argument("--checkpoints", default=""); ap.add_argument("--untyped", action="store_true")
    ap.add_argument("--distill"); ap.add_argument("--distill-weight", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=CONFIG["lr"]); ap.add_argument("--device", default="cpu")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--ckpt-minutes", type=float, default=10.0)   # Spot machines (register version 18, change 4)
    a = ap.parse_args()
    CONFIG["lr"] = a.lr
    os.makedirs(a.out, exist_ok=True)
    dev, dt = torch.device(a.device), torch.float32
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    G, keep, trees, pool, summ = setup(a)
    roles = VW.roles_for(G)
    names = getattr(G, "key_names_all", G.key_names)
    enc = FM.FastEncoder(G.in_dims, names, layers=CONFIG["layers"], hidden=CONFIG["hidden"], untyped=a.untyped).to(dev)
    kidx = enc.key_index(G.key_names)
    opt = torch.optim.AdamW(enc.parameters(), lr=CONFIG["lr"], weight_decay=CONFIG["weight_decay"])
    T = None
    if a.distill:
        z = np.load(a.distill)            # pairs: common-graph node index -> Teacher seed's relational block
        T = np.full(G.N, -1, np.int64); T[z["node"]] = np.arange(len(z["node"]))
        Tvec = torch.from_numpy(z["vec"]).to(dev, dt)
    tiles = Tiles(G, pool[np.isfinite(G.xy[pool, 0])], rng)
    cps = sorted(int(x) for x in a.checkpoints.split(",") if x)
    log = {"config": CONFIG, "args": vars(a), "fold_summary": summ, "pool": int(len(pool)), "tiles": len(tiles.tiles),
           "steps": []}
    t0 = time.time()
    start, last_ck = 1, time.time()
    resume = os.path.join(a.out, "resume.pt")
    if os.path.exists(resume):
        # A Spot machine was stopped: continue from the last checkpoint with the same random state, so the run
        # gives the same result as an uninterrupted one.
        ck = torch.load(resume, map_location=dev, weights_only=False)
        enc.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
        rng.bit_generator.state = ck["rng"]; torch.set_rng_state(ck["torch_rng"])
        tiles.queue, tiles.epoch, tiles.rng.bit_generator.state = ck["tiles"]
        log = ck["log"]; start = ck["step"] + 1
        log.setdefault("resumed_at", []).append(ck["step"])
    for step in range(start, a.steps + 1):
        anchors, v1, v2, m1, m2, idx, valid, kind = step_batch(G, trees, tiles, roles, rng, dev, kidx, dt)
        na = len(anchors)
        r1, g1 = enc(v1, m1); r2, g2 = enc(v2, m2)
        loss_c = SM.info_nce(r1[:na], r2[:na], r2[idx], valid, CONFIG["tau"], CONFIG["tau_plus"])
        loss = loss_c - CONFIG["lambda_gatereg"] * (g1 + g2) / 2
        ld = torch.zeros((), device=dev)
        if T is not None:
            m = T[anchors] >= 0
            if m.any():
                mi = torch.from_numpy(np.where(m)[0]).to(dev); tv = Tvec[torch.from_numpy(T[anchors][m]).to(dev)]
                ld = ((1 - F.cosine_similarity(r1[mi], tv)).mean() + (1 - F.cosine_similarity(r2[mi], tv)).mean()) / 2
                loss = loss + a.distill_weight * ld
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 50 == 0 or step == 1:
            rec = {"step": step, "epoch": tiles.epoch, "kind": kind, "loss": float(loss), "contrastive": float(loss_c),
                   "distill": float(ld), "gate_entropy": float((g1 + g2) / 2), "s": round(time.time() - t0, 1),
                   "rss_gb": rss_gb()}
            log["steps"].append(rec); print(json.dumps(rec), flush=True)
        if not np.isfinite(float(loss)):
            log["stopped"] = f"non-finite loss at step {step}"; break
        if time.time() - last_ck > a.ckpt_minutes * 60 and step < a.steps:
            torch.save({"step": step, "model": enc.state_dict(), "opt": opt.state_dict(), "rng": rng.bit_generator.state,
                        "torch_rng": torch.get_rng_state(), "tiles": (tiles.queue, tiles.epoch, tiles.rng.bit_generator.state),
                        "log": log}, resume + ".tmp")
            os.replace(resume + ".tmp", resume)
            last_ck = time.time()
        if step in cps:
            torch.save({"step": step, "model": enc.state_dict(), "opt": opt.state_dict(), "rng": rng.bit_generator.state},
                       os.path.join(a.out, f"ckpt-{step}.pt"))
    log["seconds"] = round(time.time() - t0, 1)
    torch.save({"step": a.steps, "model": enc.state_dict()}, os.path.join(a.out, "final.pt"))
    if not a.no_embed:
        src = np.where(keep)[0]
        np.save(os.path.join(a.out, "embed-source.npy"), FI.full_embed(G, enc, src, dev, dt).float().cpu().numpy())
        np.save(os.path.join(a.out, "embed-source-nodes.npy"), src)
    json.dump(log, open(os.path.join(a.out, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
