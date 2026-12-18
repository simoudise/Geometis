"""Plan step 3: timing run on a sample of training steps over the full exported graphs (Mac mini).

python -I timing.py EXPORTDIR OUTJSON [--graphs teacher,common] [--devices cpu,mps] [--steps 10] [--warmup 3]

Loads each full graph (correction 3: the graph is never reduced; only the number of steps is a sample), then times:
- SPECTRA training steps (two views, distance-matched negatives, typed gated relations), 3 layers and 2 layers
  (the two depths of Test 2's tuning space);
- the same step with the distillation term (Distilled Model and control);
- the merged-relation encoder (H3 ablation; also the GraphSAGE aggregator) with the GraphSAGE loss;
- deterministic inference (embedding every entity once);
- one Poisson gradient-boosted head on 61,175 segments with 264 numbers each (timing only: random inputs and
  random counts, no label is read).
Reads no label and writes timings only. Seeds are drawn uniformly from all entities.
"""
import argparse, json, os, sys, time
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph, log, rss_gb
import sampler_model as SM
import fastmodel as FM

CFG = {"hidden": 256, "anchors": 512, "dm_k": 16, "dm_band_m": [50.0, 1000.0], "tau": 0.15, "tau_plus": 0.05,
       "p_drop_key": 0.2, "p_drop_edge": 0.1, "p_mask_type": 0.2, "lambda_gatereg": 0.01, "lr": 1e-3,
       "fanouts": {3: [15, 10, 5], 2: [15, 10]}, "sage_neg": 5, "infer_batch": 4096}


FAST = False


def drop_view(B, rng, p_key, p_edge, device):
    """Second view: drop whole relation keys and single edges (Test 2's two-view augmentation)."""
    out = []
    for per in B.hop_edges:
        q = {}
        for k, (s, d, ef) in per.items():
            if rng.random() < p_key:
                continue
            keep = torch.from_numpy(rng.random(len(s)) >= p_edge).to(device)
            q[k] = (s[keep], d[keep], ef[keep])
        out.append(q)
    return out


def type_mask(B, rng, p, device):
    return {t: torch.zeros(1, x.shape[1], device=device) for t, (_, x) in B.types.items() if rng.random() < p}


class View:
    def __init__(self, B, hop_edges):
        self.n, self.types, self.hop_edges, self.L, self.ncum = B.n, B.types, hop_edges, B.L, B.ncum


def spectra_step(G, enc, opt, trees, rng, device, L, distill=False, teacher_dim=256):
    t0 = time.time()
    N = G.N
    anchors = np.unique(rng.integers(0, N, CFG["anchors"]))
    dm = SM.distance_matched(G, trees, anchors, CFG["dm_k"], CFG["dm_band_m"], rng)
    negs = np.unique(dm[dm >= 0])
    seeds = np.concatenate([anchors, np.setdiff1d(negs, anchors)])
    nodes, hops, ncum = SM.sample_fast(G, seeds, CFG["fanouts"][L], rng)
    t1 = time.time()
    if FAST:
        B = FM.HostBatch(G, nodes, hops, device, ncum)
        kidx = enc.key_index(G.key_names)
        v1 = FM.make_view(B, kidx, rng, CFG["p_drop_key"], CFG["p_drop_edge"])
        v2 = FM.make_view(B, kidx, rng, CFG["p_drop_key"], CFG["p_drop_edge"])
        t2 = time.time()
    else:
        B = SM.Batch(G, nodes, hops, device, ncum)
        t2 = time.time()
        v1 = View(B, drop_view(B, rng, CFG["p_drop_key"], CFG["p_drop_edge"], device))
        v2 = View(B, drop_view(B, rng, CFG["p_drop_key"], CFG["p_drop_edge"], device))
    enc.train()
    r1, g1 = enc(v1, type_mask(B, rng, CFG["p_mask_type"], device))
    r2, g2 = enc(v2, type_mask(B, rng, CFG["p_mask_type"], device))
    na = len(anchors)
    pos = {int(x): i for i, x in enumerate(seeds)}
    idx = np.array([[pos.get(int(x), 0) for x in row] for row in dm])
    valid = torch.from_numpy(dm >= 0).float().to(device)
    A, P = r1[:na], r2[:na]
    Nn = r2[torch.from_numpy(idx).to(device)]
    loss = SM.info_nce(A, P, Nn, valid, CFG["tau"], CFG["tau_plus"]) - CFG["lambda_gatereg"] * (g1 + g2) / 2
    if distill:   # cosine distance to the paired teacher's relational block (random stand-in for timing)
        tgt = F.normalize(torch.randn(na, teacher_dim, device=device), dim=1)
        loss = loss + 1.0 * (1 - (A * tgt).sum(1)).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()
    t3 = time.time()
    nedges = sum(len(e[0]) for per in (B.hops if FAST else B.hop_edges) for e in per.values())
    return {"sample_s": t1 - t0, "batch_s": t2 - t1, "train_s": t3 - t2, "total_s": t3 - t0,
            "seeds": int(len(seeds)), "nodes": int(B.n), "edges": int(nedges), "loss": float(loss.detach())}


def sage_step(G, enc, opt, rng, device, L):
    """GraphSAGE loss (Hamilton et al. 2017): a sampled neighbor is the positive, random entities the negatives."""
    t0 = time.time()
    anchors = np.unique(rng.integers(0, G.N, CFG["anchors"]))
    keys = [k for k in G.key_names]
    posn = np.full(len(anchors), -1, np.int64)
    for i, a in enumerate(anchors):   # one random neighbor per anchor
        for k in rng.permutation(len(keys))[:8]:
            K = G.keys[keys[k]]; p = np.searchsorted(K["dst"], a)
            if p < len(K["dst"]) and K["dst"][p] == a:
                lo, hi = K["indptr"][p], K["indptr"][p + 1]; posn[i] = K["src"][rng.integers(lo, hi)]; break
    ok = posn >= 0
    anchors, posn = anchors[ok], posn[ok]
    neg = rng.integers(0, G.N, (len(anchors), CFG["sage_neg"]))
    seeds = np.unique(np.concatenate([anchors, posn, neg.ravel()]))
    nodes, hops, ncum = SM.sample_fast(G, seeds, CFG["fanouts"][L], rng)
    t1 = time.time()
    if FAST:
        B = FM.HostBatch(G, nodes, hops, device, ncum); BV = FM.make_view(B, enc.key_index(G.key_names))
    else:
        B = SM.Batch(G, nodes, hops, device, ncum); BV = B
    t2 = time.time()
    enc.train()
    z, _ = enc(BV)
    m = {int(x): i for i, x in enumerate(seeds)}
    ia = torch.tensor([m[int(x)] for x in anchors], device=device)
    ip = torch.tensor([m[int(x)] for x in posn], device=device)
    ineg = torch.tensor([[m[int(x)] for x in r] for r in neg], device=device)
    za, zp, zn = z[ia], z[ip], z[ineg]
    loss = -F.logsigmoid((za * zp).sum(1) / 0.15).mean() - F.logsigmoid(-(zn * za[:, None]).sum(2) / 0.15).sum(1).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()
    t3 = time.time()
    nedges = sum(len(e[0]) for per in (B.hops if FAST else B.hop_edges) for e in per.values())
    return {"sample_s": t1 - t0, "batch_s": t2 - t1, "train_s": t3 - t2, "total_s": t3 - t0,
            "seeds": int(len(seeds)), "nodes": int(B.n), "edges": int(nedges), "loss": float(loss.detach())}


def infer_step(G, enc, rng, device, L):
    t0 = time.time()
    seeds = np.unique(rng.integers(0, G.N, CFG["infer_batch"]))
    nodes, hops, ncum = SM.sample_fast(G, seeds, CFG["fanouts"][L], rng)
    if FAST:
        B = FM.HostBatch(G, nodes, hops, device, ncum); BV = FM.make_view(B, enc.key_index(G.key_names))
    else:
        B = SM.Batch(G, nodes, hops, device, ncum); BV = B
    enc.eval()
    with torch.no_grad():
        r, _ = enc(BV)
        _ = r[:len(seeds)].cpu()
    return {"total_s": time.time() - t0, "seeds": int(len(seeds)), "nodes": int(B.n)}


def summarize(rows, warmup):
    r = rows[warmup:]
    keys = [k for k in r[0] if isinstance(r[0][k], (int, float)) and k != "loss"]
    return {k: {"mean": float(np.mean([x[k] for x in r])), "p90": float(np.percentile([x[k] for x in r], 90)),
                "max": float(np.max([x[k] for x in r]))} for k in keys} | {"n": len(r)}


def run_config(G, trees, device, name, L, kind, steps, warmup, seed=0, max_s=1200):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    E = FM.FastEncoder if FAST else SM.Encoder
    enc = E(G.in_dims, G.key_names, layers=L, hidden=CFG["hidden"], untyped=(kind == "sage")).to(device)
    opt = torch.optim.AdamW(enc.parameters(), lr=CFG["lr"], weight_decay=1e-4)
    rows = []
    t0 = time.time()
    for i in range(steps + warmup):
        if kind == "sage":
            rows.append(sage_step(G, enc, opt, rng, device, L))
        elif kind == "infer":
            rows.append(infer_step(G, enc, rng, device, L))
        else:
            rows.append(spectra_step(G, enc, opt, trees, rng, device, L, distill=(kind == "distill")))
        log(config=name, device=str(device), step=i, **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in rows[-1].items()},
            rss_gb=rss_gb())
        if time.time() - t0 > max_s and i >= warmup + 1:   # time cap per configuration; the steps done are kept
            break
    out = summarize(rows, min(warmup, len(rows) - 1))
    out["capped"] = len(rows) < steps + warmup
    out["params"] = int(sum(p.numel() for p in enc.parameters()))
    out["wall_s"] = time.time() - t0
    del enc, opt
    if device.type == "mps":
        torch.mps.empty_cache()
    return out


def head_timing():
    from sklearn.ensemble import HistGradientBoostingRegressor
    rng = np.random.default_rng(0)
    X = rng.standard_normal((61175, 264)).astype(np.float32); y = rng.poisson(0.3, 61175).astype(float)
    t0 = time.time()
    HistGradientBoostingRegressor(loss="poisson", learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50,
                                  l2_regularization=1.0, max_iter=300, early_stopping=False, random_state=0).fit(X, y)
    return {"segments": 61175, "dims": 264, "fit_s": time.time() - t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exportdir"); ap.add_argument("outjson")
    ap.add_argument("--graphs", default="teacher,common"); ap.add_argument("--devices", default="cpu,mps")
    ap.add_argument("--steps", type=int, default=10); ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--max-config-s", type=int, default=1200)
    ap.add_argument("--fast", action="store_true", help="use fastmodel.FastEncoder (same function, stage 1)")
    ap.add_argument("--configs", default="", help="comma list of configuration names to run (default all)")
    a = ap.parse_args()
    global FAST
    FAST = a.fast
    if a.threads:
        torch.set_num_threads(a.threads)
    res = {"fast": FAST, "cfg": CFG, "torch": torch.__version__, "threads": torch.get_num_threads(), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "graphs": {}}
    res["head"] = head_timing(); log(head=res["head"])
    for g in a.graphs.split(","):
        t0 = time.time()
        G = GKGraph(os.path.join(a.exportdir, g))
        trees = SM.type_trees(G)
        R = {"load_s": time.time() - t0, "rss_after_load_gb": rss_gb(), "nodes": G.N,
             "edges_directed": int(sum(len(k["src"]) for k in G.keys.values())), "keys": len(G.key_names),
             "types": len(G.type_names), "with_xy": int(np.isfinite(G.xy[:, 0]).sum()), "runs": {}}
        for dname in a.devices.split(","):
            if (dname == "mps" and not torch.backends.mps.is_available()) or (dname == "cuda" and not torch.cuda.is_available()):
                continue
            dev = torch.device(dname)
            confs = [("spectra_L3", 3, "spectra"), ("spectra_L2", 2, "spectra"), ("merged_sage_L3", 3, "sage"), ("infer_L3", 3, "infer")]
            if g == "common":    # the Distilled Model and the control train on the Common graph
                confs.insert(2, ("distill_L3", 3, "distill"))
            for name, L, kind in confs:
                if a.configs and name not in a.configs.split(","):
                    continue
                key = f"{name}@{dname}"
                try:
                    R["runs"][key] = run_config(G, trees, dev, name, L, kind, a.steps, a.warmup, max_s=a.max_config_s)
                except Exception as e:   # recorded, not hidden; other configurations still run
                    R["runs"][key] = {"error": f"{type(e).__name__}: {e}"[:500]}
                    log(config=key, error=R["runs"][key]["error"])
                R["peak_rss_gb"] = rss_gb()
                res["graphs"][g] = R
                json.dump(res, open(a.outjson, "w"), indent=1)
        del G, trees
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    json.dump(res, open(a.outjson, "w"), indent=1)
    log(done=a.outjson)


if __name__ == "__main__":
    main()
