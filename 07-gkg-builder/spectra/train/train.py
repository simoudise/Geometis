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
import argparse, hashlib, json, os, sys, time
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
        keep = np.ones(G.N, bool)
        cvg = FD.cv_groups(G, np.zeros(G.N, np.int8), 0)
        train_ok = keep & (cvg != a.valid_group) if a.valid_group >= 0 else keep
        trees = SM.type_trees(G, allowed=train_ok)
        pool = np.where(train_ok & np.isin(G.ntype, list(trees)) & anchor_types(G))[0]
        return G, keep, trees, pool, {"fold": "none (smoke test)"}, cvg
    fo = __import__("pandas").read_csv(a.fold_file, dtype={"geoid": str})
    tracts, tract_eid = FD.load_tracts(a.graph)
    role = FD.roles(G, tracts, dict(zip(fo.geoid, fo.fold)), a.fold, tract_eid)
    summ = {**FD.restrict_to_source(G, role), **FD.roles.last_stats}
    keep = role == FD.SOURCE
    cvg = FD.cv_groups(G, role, a.fold)
    # The validation group's entities stay in the graph as neighbors but are never anchors or negatives, so the
    # label-free trial criterion (cross-view Recall@10) is measured on entities the loss never scored.
    train_ok = keep & (cvg != a.valid_group) if a.valid_group >= 0 else keep
    trees = SM.type_trees(G, allowed=train_ok)
    pool = np.where(train_ok & np.isin(G.ntype, list(trees)) & anchor_types(G))[0]
    summ["anchor_types"] = sorted(set(np.array(G.type_names, dtype=object)[G.ntype[pool]]))
    summ["valid_group"] = a.valid_group
    summ["valid_entities"] = int((cvg == a.valid_group).sum()) if a.valid_group >= 0 else 0
    return G, keep, trees, pool, summ, cvg


def anchor_types(G):
    """Register version 21, answer 1 (option c): anchors come only from entities with a place of their own.
    Measured values (value/* types) and the city-wide types, which include the ontology individuals, stay in the
    graph as neighbors and inputs but are never anchors (and so never get distance-matched negatives)."""
    names = np.array(G.type_names, dtype=object)
    ok = np.array([not (t.startswith("value/") or t in FD.CITYWIDE) for t in names])
    return ok[G.ntype]


class Tiles:
    """Test 2's anchor rule (register version 18, change 3): the source entities with a position are cut into
    2 km by 2 km squares (EPSG:3310); each epoch visits every square with at least 16 such entities once, in a
    shuffled order, and each step draws its anchors from one square. The order of epoch e is a fixed function of
    (seed, e), so step s always uses the same square, whichever process builds it (prefetch) and after a resume."""
    def __init__(self, G, pool, seed, size=2000.0, min_n=16):
        xy = G.xy[pool]
        key = np.floor(xy / size).astype(np.int64)
        code = key[:, 0] * 1_000_003 + key[:, 1]
        u, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
        o = np.argsort(inv, kind="stable")
        groups = np.split(pool[o], np.cumsum(np.bincount(inv))[:-1])
        self.tiles = [g for g, c in zip(groups, cnt) if c >= min_n]
        self.seed = seed
        self.pool = pool

    def epoch_of(self, step):
        return (step - 1) // len(self.tiles) + 1

    def for_step(self, step):
        e, i = self.epoch_of(step), (step - 1) % len(self.tiles)
        return self.tiles[np.random.default_rng([self.seed, e, 1]).permutation(len(self.tiles))[i]]


# Two switches (design finalization plan, Dec 22, phase 0.3): where each step's anchors come from (one 2 km square,
# register v18 change 3, or the whole training pool) and whether view 1 encodes only what the anchors need (change 1).
DESIGN = {"tile_anchors": True, "anchors_only": True}
DESIGNS = {"accelerated": (True, True), "original": (False, False),
           "anchors-only": (False, True),   # change 1 alone: citywide anchors, anchors-only view 1
           "tile-only": (True, False)}      # change 3 alone: anchors from one 2 km square, full view 1


def step_batch(G, trees, tiles, roles, rng, dev, kidx, dt, untyped=False, step=None, drop_ent=None):
    na = CONFIG["anchors"]
    # Register v18: the accelerated design takes anchors from one 2 km square and encodes only what the anchors need
    # in view 1; design "original" (kept behind this switch for stage 2 check 5) draws anchors from the whole
    # training pool and encodes the full first view.
    core = tiles.for_step(step) if DESIGN["tile_anchors"] else tiles.pool
    anchors = rng.choice(core, size=min(na, len(core)), replace=False)
    dm = SM.distance_matched(G, trees, anchors, CONFIG["dm_k"], CONFIG["dm_band_m"], rng, CONFIG["dup_cos"])
    negs = np.unique(dm[dm >= 0])
    seeds = np.concatenate([anchors, np.setdiff1d(negs, anchors)])
    nodes, hops, ncum = SM.sample_fast(G, seeds, CONFIG["fanouts"], rng)
    HB = FM.HostBatch(G, nodes, hops, dev, ncum)
    na = len(anchors)
    # View 1 keeps only what the anchors' outputs depend on (register version 18, change 1): the loss reads view 1
    # at the anchors only.
    pk, pe = CONFIG["p_drop_rel"], CONFIG["p_drop_edge"]
    if untyped:
        # Test 2's S-pub-untyped (train_spectra.py): one relation remains, so relation dropping becomes extra edge
        # dropping at the same overall rate (code review 2, defect 8).
        pk, pe = 0.0, 1 - (1 - CONFIG["p_drop_rel"]) * (1 - CONFIG["p_drop_edge"])
    if rng.random() < CONFIG["p_two_view"]:
        v1 = FM.make_view(HB, kidx, rng, pk, pe, dtype=dt, anchors_only=na if DESIGN["anchors_only"] else None)
        v2 = FM.make_view(HB, kidx, rng, pk, pe, dtype=dt)
        m1 = VW.mask_vectors(G, VW.random_mask(G, rng, CONFIG["p_mask_group"]), dev, dt)
        m2 = VW.mask_vectors(G, VW.random_mask(G, rng, CONFIG["p_mask_group"]), dev, dt)
        kind = "two_view"
    else:
        if drop_ent is not None:        # register v30: single dropped entities, form-versus-function pairs only
            HB.types = VW.drop_entity_features(HB, G, drop_ent)
        v1 = FM.make_view(HB, kidx, None, dtype=dt, anchors_only=na if DESIGN["anchors_only"] else None)
        v2 = FM.make_view(HB, kidx, None, dtype=dt)
        fa, fb = VW.ff_masks(G, roles)
        m1, m2 = VW.mask_vectors(G, fa, dev, dt), VW.mask_vectors(G, fb, dev, dt)
        kind = "form_function"
    pos = np.full(G.N, 0, np.int64); pos[seeds] = np.arange(len(seeds))
    idx = torch.from_numpy(pos[np.where(dm >= 0, dm, seeds[0])]).to(dev)
    valid = torch.from_numpy(dm >= 0).to(dev, dt)
    return anchors, v1, v2, m1, m2, idx, valid, kind


# Prefetch (execution only): worker processes build step s's batch from a random generator seeded by (seed, s),
# so the batches, and the trained model, do not depend on how many workers run (tested in test_prefetch.py).
_W = {}


def host_batch(step):
    w = _W
    rng = np.random.default_rng([w["seed"], step, 2])
    anchors, v1, v2, m1, m2, idx, valid, kind = step_batch(w["G"], w["trees"], w["tiles"], w["roles"], rng,
                                                           torch.device("cpu"), w["kidx"], w["dt"], w["untyped"], step, w.get("drop_ent"))
    mh = lambda m: {t: v.numpy() for t, v in m.items()} if m else m
    return step, anchors, v1.to_host(), v2.to_host(), mh(m1), mh(m2), idx.numpy(), valid.numpy(), kind


def device_batch(b, dev, dt):
    step, anchors, v1, v2, m1, m2, idx, valid, kind = b
    md = lambda m: {t: torch.from_numpy(v).to(dev, dt) for t, v in m.items()} if m else m
    return (anchors, FM.FastView.from_host(v1, dev, dt), FM.FastView.from_host(v2, dev, dt), md(m1), md(m2),
            torch.from_numpy(idx).to(dev), torch.from_numpy(valid).to(dev, dt), kind)


def batches(start, stop, workers):
    """Yield host batches for steps start..stop-1 in order, built in `workers` processes (0: in this process)."""
    if workers <= 0:
        for s in range(start, stop):
            yield host_batch(s)
        return
    import multiprocessing as mp
    # Each worker uses one arithmetic thread. A forked worker that inherits the main process's OpenMP thread pool
    # hangs on its first multithreaded PyTorch call; that hang stopped every stage 2 pilot run of December 18-19
    # after step 0 (test_fork_safety.py reproduces it).
    # At most 2 x workers batches wait at any time. Pool.imap queues every step at once and keeps every finished
    # batch until the training loop takes it, so when the loop is slower than the workers (the original design,
    # 50 s per step on the Mac mini) finished batches pile up without limit; that pile-up made macOS kill the
    # December 22 original-design run for low swap (job 574). test_prefetch_bound.py checks the limit.
    ahead = 2 * workers
    with mp.get_context("fork").Pool(workers, initializer=torch.set_num_threads, initargs=(1,)) as pool:
        from collections import deque
        q, nxt = deque(), start
        while nxt < stop and len(q) < ahead:
            q.append(pool.apply_async(host_batch, (nxt,))); nxt += 1
        while q:
            # A worker that dies (the out-of-memory killer, for example) would leave .get() waiting for ever (cost
            # review, Dec 22, finding 1); after 15 minutes the run stops with an error instead.
            r = q.popleft().get(timeout=900)
            if nxt < stop:
                q.append(pool.apply_async(host_batch, (nxt,))); nxt += 1
            yield r


RECALL_POOL = 1000


def recall_pools(G, cvg, group, seed=20261207):
    """Fixed candidate pools for the label-free criterion (rules, tuning criterion): for every type with at least
    1,000 positioned validation entities, 1,000 of them drawn with a fixed seed."""
    rng = np.random.default_rng(seed)
    out = {}
    at = anchor_types(G)
    for ti, t in enumerate(G.type_names):
        ix = np.where((cvg == group) & (G.ntype == ti) & at)[0]
        if len(ix) >= RECALL_POOL:
            out[t] = np.sort(rng.choice(ix, RECALL_POOL, replace=False))
    return out


@torch.no_grad()
def recall10(G, enc, pools, kidx, dev, dt, roles, seed=7):
    """Cross-view Recall@10 on the 256-dimension relational block: each pool entity's view-A vector must rank its
    own view-B vector among the 10 nearest of the pool's 1,000 view-B vectors. Views are two-view augmentations
    (relation drop, edge drop, group masks) drawn with a fixed seed, so every checkpoint sees the same views.
    Returns the mean over types and the value per type."""
    was = enc.training; enc.eval()
    res, Z, P = {}, [], []
    for t, ix in pools.items():
        rng = np.random.default_rng(seed)
        vs = []
        for _ in range(2):
            nodes, hops, ncum = SM.sample_fast(G, ix, CONFIG["fanouts"], rng)
            HB = FM.HostBatch(G, nodes, hops, dev, ncum)
            v = FM.make_view(HB, kidx, rng, CONFIG["p_drop_rel"], CONFIG["p_drop_edge"], dtype=dt, anchors_only=len(ix))
            m = VW.mask_vectors(G, VW.random_mask(G, rng, CONFIG["p_mask_group"]), dev, dt)
            vs.append(enc(v, m)[0][:len(ix)])
        S = vs[0] @ vs[1].T
        rank = (S > S.diag()[:, None]).sum(1)
        res[t] = float((rank < 10).float().mean())
        Z.append(vs[0].double().cpu().numpy()); P.append(G.xy[ix])
    enc.train(was)
    out = {"mean": float(np.mean(list(res.values()))) if res else float("nan"), "by_type": res}
    if Z:
        out["position_r2"] = position_probe(np.concatenate(Z), np.concatenate(P))
    return out


def position_probe(Z, xy, lam=1.0, k=5, seed=0):
    """H4's position probe (v20 M13, as in Test 2): 5-fold cross-validated R-squared of a ridge regression from the
    relational block to x and y (EPSG:3310), averaged over the two coordinates."""
    rng = np.random.default_rng(seed)
    g = rng.permutation(len(Z)) % k
    r2 = []
    for c in range(2):
        y = xy[:, c] - xy[:, c].mean()
        pred = np.zeros(len(y))
        for f in range(k):
            tr, te = g != f, g == f
            A = np.c_[Z[tr], np.ones(tr.sum())]
            w = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ y[tr])
            pred[te] = np.c_[Z[te], np.ones(te.sum())] @ w
        r2.append(1 - ((y - pred) ** 2).sum() / (y ** 2).sum())
    return float(np.mean(r2))


@torch.no_grad()
def fidelity(G, enc, nodes, tvec, kidx, dev, dt):
    """Distillation fidelity: mean cosine similarity between this encoder's relational block (no drops, no masks)
    and the Teacher's block, for matched validation entities."""
    was = enc.training; enc.eval()
    n, hops, ncum = SM.sample_fast(G, nodes, CONFIG["fanouts"], np.random.default_rng(11))
    r, _ = enc(FM.make_view(FM.HostBatch(G, n, hops, dev, ncum), kidx, None, dtype=dt, anchors_only=len(nodes)))
    enc.train(was)
    return float(F.cosine_similarity(r[:len(nodes)], tvec).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph"); ap.add_argument("out")
    ap.add_argument("--fold", type=int, required=True); ap.add_argument("--fold-file", default="")
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--steps", type=int, default=0)
    # Stage 2 (register v15): budgets in epochs of Test 2's rule (one step per 2 km square per epoch). With
    # --epochs 20,40,80 the run trains 80 epochs and checkpoints and scores Recall@10 at 20, 40 and 80.
    ap.add_argument("--epochs", default="")
    ap.add_argument("--design", default="accelerated", choices=sorted(DESIGNS))
    ap.add_argument("--checkpoints", default=""); ap.add_argument("--untyped", action="store_true")
    ap.add_argument("--distill"); ap.add_argument("--distill-weight", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=CONFIG["lr"]); ap.add_argument("--device", default="cpu")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--valid-group", type=int, default=0)   # source CV group kept out of the loss (-1: none)
    ap.add_argument("--recall-at", default="")               # steps at which to log cross-view Recall@10
    ap.add_argument("--fidelity-pairs", default="")          # pairs file to measure fidelity against (no training use)
    ap.add_argument("--ckpt-minutes", type=float, default=10.0)   # Spot machines (register version 18, change 4)
    ap.add_argument("--fold-sha", default="")                # required SHA-256 of the fold file when --fold >= 0
    ap.add_argument("--distill-seed", type=int, default=None)  # Teacher seed the pairs must come from (default: --seed)
    ap.add_argument("--embed-only", default="")              # final.pt of a finished run: embed and exit
    ap.add_argument("--h1-drop-meters", action="store_true")  # register v30: also parking meters and two meter statistics
    ap.add_argument("--h1-drop-curb", action="store_true")    # H1 removal test: curb regulations leave the function view
    ap.add_argument("--workers", type=int, default=0)        # batch-building processes (prefetch); 0 = none
    a = ap.parse_args()
    DESIGN["tile_anchors"], DESIGN["anchors_only"] = DESIGNS[a.design]
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest() if f else ""
    if a.fold >= 0:
        got = sha(a.fold_file)
        if not a.fold_sha or got != a.fold_sha:
            sys.exit(f"fold file SHA-256 {got} does not match --fold-sha {a.fold_sha!r}; stop (code review 2, defect 10)")
    # Everything that defines the run; a resume checkpoint must carry the same values (code review 2, defect 2).
    ident = {"graph": os.path.realpath(a.graph), "fold": a.fold, "fold_sha": sha(a.fold_file), "seed": a.seed,
             "untyped": a.untyped, "lr": a.lr, "steps": a.steps, "epochs": a.epochs, "design": a.design, "h1_drop_curb": a.h1_drop_curb, "h1_drop_meters": a.h1_drop_meters, "valid_group": a.valid_group,
             "commit": os.environ.get("SPECTRA_COMMIT", ""),
             "distill_sha": sha(a.distill), "distill_weight": a.distill_weight if a.distill else None}
    CONFIG["lr"] = a.lr
    os.makedirs(a.out, exist_ok=True)
    dev, dt = torch.device(a.device), torch.float32
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    G, keep, trees, pool, summ, cvg = setup(a)
    roles = VW.roles_for(G)                  # evaluation (Recall@10) always uses the full roles
    train_roles = VW.drop_curb_regulations(roles) if a.h1_drop_curb else roles
    if a.h1_drop_meters and not a.h1_drop_curb:
        sys.exit("--h1-drop-meters extends --h1-drop-curb; give both")
    drop_ent = None
    if a.h1_drop_meters:
        train_roles = VW.drop_meters(train_roles)
        drop_ent = VW.meter_statistic_entities(G)
        print(json.dumps({"h1_drop_meters": {"meter_statistic_entities": int(drop_ent.sum())}}), flush=True)
    names = getattr(G, "key_names_all", G.key_names)
    enc = FM.FastEncoder(G.in_dims, names, layers=CONFIG["layers"], hidden=CONFIG["hidden"], untyped=a.untyped).to(dev)
    kidx = enc.key_index(G.key_names)
    opt = torch.optim.AdamW(enc.parameters(), lr=CONFIG["lr"], weight_decay=CONFIG["weight_decay"])
    if a.embed_only:
        ck = torch.load(a.embed_only, map_location="cpu", weights_only=False)
        enc.load_state_dict(ck["model"])
        embed_and_save(G, enc, keep, a.out, dev, dt)
        return
    T = None
    if a.distill:
        # Pairs: Common-graph entity id -> the Teacher run's relational block (match.py --pairs). Rule [5]: the Teacher
        # run must be the same fold and seed k (or the control's Teacher, seed k+5, given by --distill-seed).
        z = np.load(a.distill)
        want_seed = a.seed if a.distill_seed is None else a.distill_seed
        if int(z["fold"]) != a.fold or int(z["seed"]) != want_seed:
            sys.exit(f"distillation pairs are fold {int(z['fold'])} seed {int(z['seed'])}; expected fold {a.fold} seed {want_seed}")
        e = z["common_eid"]
        ix = np.where((e >= 0) & (e < len(G.lookup)), G.lookup[np.clip(e, 0, len(G.lookup) - 1)], -1)
        ok = (ix >= 0) & keep[np.maximum(ix, 0)]
        T = np.full(G.N, -1, np.int64); T[ix[ok]] = np.where(ok)[0]
        Tvec = torch.from_numpy(z["vec"]).to(dev, dt)
        summ["distill_pairs"] = {"in_file": int(len(e)), "training_entities": int(ok.sum())}
    tiles = Tiles(G, pool[np.isfinite(G.xy[pool, 0])], a.seed)
    if a.epochs:
        ep = sorted(int(x) for x in a.epochs.split(","))
        st = [e * len(tiles.tiles) for e in ep]
        a.steps = st[-1]
        a.checkpoints = ",".join(map(str, st)); a.recall_at = ",".join(map(str, st))
        summ["epoch_steps"] = dict(zip(map(str, ep), st))
    if a.steps <= 0:
        sys.exit("give --steps or --epochs")
    recall_steps = set(int(x) for x in a.recall_at.split(",") if x)
    val = recall_pools(G, cvg, a.valid_group) if (recall_steps and a.valid_group >= 0) else None
    fid = None
    fp = a.fidelity_pairs or a.distill
    if fp and a.valid_group >= 0:
        z = np.load(fp)
        e = z["common_eid"]
        node = np.where((e >= 0) & (e < len(G.lookup)), G.lookup[np.clip(e, 0, len(G.lookup) - 1)], -1)
        sel = np.where((node >= 0) & (cvg[np.maximum(node, 0)] == a.valid_group))[0]
        sel = np.random.default_rng(5).choice(sel, min(5000, len(sel)), replace=False) if len(sel) else sel
        if len(sel):
            fid = (node[sel], torch.from_numpy(z["vec"][sel]).to(dev, dt))
    if val is not None:
        rec0 = recall10(G, enc, val, kidx, dev, dt, roles)
        if fid is not None:
            rec0["fidelity"] = fidelity(G, enc, fid[0], fid[1], kidx, dev, dt)
        print(json.dumps({"step": 0, "recall10": rec0}), flush=True)
    cps = sorted(int(x) for x in a.checkpoints.split(",") if x)
    log = {"config": CONFIG, "args": vars(a), "fold_summary": summ, "pool": int(len(pool)), "tiles": len(tiles.tiles),
           "steps": []}
    if val is not None:
        log["recall10_untrained"] = rec0
    t0 = time.time()
    start, last_ck = 1, time.time()
    resume = os.path.join(a.out, "resume.pt")
    if os.path.exists(resume):
        # A Spot machine was stopped: continue from the last checkpoint with the same random state, so the run
        # gives the same result as an uninterrupted one.
        # Loaded to the processor: torch.set_rng_state takes a processor tensor; load_state_dict moves the optimizer
        # state to the parameters' device (code review 2, defect 1).
        ck = torch.load(resume, map_location="cpu", weights_only=False)
        if ck.get("ident") != ident:
            sys.exit(f"{resume} belongs to another run ({ck.get('ident')}); remove it or use another folder")
        enc.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
        rng.bit_generator.state = ck["rng"]; torch.set_rng_state(ck["torch_rng"])
        log = ck["log"]; start = ck["step"] + 1
        log.setdefault("resumed_at", []).append(ck["step"])
        log["seconds_before_resume"] = log.get("seconds_before_resume", 0) + ck.get("seconds", 0)
    _W.update(G=G, trees=trees, tiles=tiles, roles=train_roles, kidx=kidx, dt=dt, untyped=a.untyped, seed=a.seed,
              drop_ent=drop_ent)
    for hb in batches(start, a.steps + 1, a.workers):
        step = hb[0]
        anchors, v1, v2, m1, m2, idx, valid, kind = device_batch(hb, dev, dt)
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
        if not torch.isfinite(loss):
            # Stop before the update, keep no final model and fail, so no script records this run as a success
            # (code review 2, defect 3).
            log["stopped"] = f"non-finite loss at step {step}"; log["seconds"] = round(time.time() - t0, 1)
            json.dump(log, open(os.path.join(a.out, "run.json"), "w"), indent=1)
            sys.exit(3)
        opt.zero_grad(); loss.backward()
        # Register v25 (2): a parameter that the anchors-only view leaves without a gradient gets a zero gradient,
        # so AdamW still applies weight decay and momentum to it, as in the original design.
        # (test_design_switch.py turns this off to compare the switches with the code before Dec 22.)
        if not os.environ.get("SPECTRA_TEST_NO_ZERO_GRAD"):
            for p_ in enc.parameters():
                if p_.requires_grad and p_.grad is None:
                    p_.grad = torch.zeros_like(p_)
        opt.step()
        if step % 50 == 0 or step == 1:
            rec = {"step": step, "epoch": tiles.epoch_of(step), "kind": kind, "loss": float(loss), "contrastive": float(loss_c),
                   "distill": float(ld), "gate_entropy": float((g1 + g2) / 2), "s": round(time.time() - t0, 1),
                   "rss_gb": rss_gb()}
            if dev.type == "cuda":
                rec["gpu_gb"] = round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)   # smoke-test check 4
            log["steps"].append(rec); print(json.dumps(rec), flush=True)
        if step in recall_steps and val is not None:
            rec = recall10(G, enc, val, kidx, dev, dt, roles)
            if fid is not None:
                rec["fidelity"] = fidelity(G, enc, fid[0], fid[1], kidx, dev, dt)
            log.setdefault("recall10", []).append({"step": step, **rec}); print(json.dumps({"step": step, "recall10": rec}), flush=True)
        if step in cps:
            save_atomic({"step": step, "model": enc.state_dict(), "opt": opt.state_dict(), "rng": rng.bit_generator.state},
                        os.path.join(a.out, f"ckpt-{step}.pt"))
        # The resume file is written after this step's Recall@10 and checkpoint, so a stop between them cannot skip
        # either for good (cost review, Dec 22, finding 9).
        if time.time() - last_ck > a.ckpt_minutes * 60 and step < a.steps:
            save_atomic({"step": step, "model": enc.state_dict(), "opt": opt.state_dict(), "rng": rng.bit_generator.state,
                         "torch_rng": torch.get_rng_state(),
                         "log": log, "ident": ident, "seconds": round(time.time() - t0, 1)}, resume)
            last_ck = time.time()
    log["seconds"] = round(time.time() - t0, 1)
    log["ident"] = ident
    save_atomic({"step": a.steps, "model": enc.state_dict(), "ident": ident}, os.path.join(a.out, "final.pt"))
    json.dump(log, open(os.path.join(a.out, "run.json"), "w"), indent=1)   # written before the embedding (defect 7)
    if os.path.exists(resume):
        os.remove(resume)
    if not a.no_embed:
        embed_and_save(G, enc, keep, a.out, dev, dt)


def save_atomic(obj, path):
    """Write through a temporary file in the same folder, so an upload or a stop never sees a half-written file."""
    torch.save(obj, path + ".part")
    os.replace(path + ".part", path)


def embed_and_save(G, enc, keep, out, dev, dt):
    src = np.where(keep)[0]
    t0 = time.time()
    np.save(os.path.join(out, "embed-source.npy"), FI.full_embed(G, enc, src, dev, dt, keep=keep).float().cpu().numpy())
    np.save(os.path.join(out, "embed-source-eids.npy"), G.eid[src])
    np.save(os.path.join(out, "embed-source-nodes.npy"), src)
    json.dump({"entities": int(len(src)), "seconds": round(time.time() - t0, 1)}, open(os.path.join(out, "embed.json"), "w"))


if __name__ == "__main__":
    main()
