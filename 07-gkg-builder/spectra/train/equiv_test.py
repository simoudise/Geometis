"""Equivalence test: FastEncoder (fastmodel.py) must compute and train exactly as Encoder (sampler_model.py).

python -I equiv_test.py EXPORT_GRAPH_DIR [--hidden 32] [--quick]

For each case the two encoders get the same weights, the same sampled batch, the same two dropped views and the
same type masks, and the real loss (debiased in-batch InfoNCE plus distance-matched negatives, minus the gate-entropy
term). The test fails when, in float64,
- embeddings, gate entropy, loss or any gradient differ by more than 1e-6 (relative), or
- a parameter has a gradient in one encoder and none in the other (an optimizer would then move it in one only).
Cases (code review of December 18, 2026, defects 4, 5 and 7): typed and untyped; 2 and 3 layers; type masks on and
off; light and heavy dropping; every edge dropped (empty layers); one float32 case reported for information.
"""
import argparse, os, sys
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import sampler_model as SM
import fastmodel as FM
from timing import drop_view, View, CFG


def rel(a, b):
    return float((a - b).abs().max() / (b.abs().max() + 1e-30))


def run_case(G, trees, layers, untyped, p_key, p_edge, mask, seed, dt, hidden):
    dev = torch.device("cpu")
    torch.set_default_dtype(dt)      # Encoder builds its working tensors in the default dtype
    torch.manual_seed(0)
    old = SM.Encoder(G.in_dims, G.key_names, layers=layers, hidden=hidden, untyped=untyped).to(dt)
    new = FM.FastEncoder(G.in_dims, G.key_names, layers=layers, hidden=hidden, untyped=untyped).to(dt)
    new.load_state_dict(old.state_dict())
    kidx = new.key_index(G.key_names)
    rng = np.random.default_rng(seed)
    anchors = np.unique(rng.integers(0, G.N, 128))
    dm = SM.distance_matched(G, trees, anchors, 8, [50.0, 1000.0], rng)
    negs = np.unique(dm[dm >= 0])
    seeds = np.concatenate([anchors, np.setdiff1d(negs, anchors)])
    nodes, hops, ncum = SM.sample_fast(G, seeds, CFG["fanouts"][layers], rng)
    B = SM.Batch(G, nodes, hops, dev, ncum)
    B.types = {t: (l, x.to(dt)) for t, (l, x) in B.types.items()}
    B.hop_edges = [{k: (a, b, e.to(dt)) for k, (a, b, e) in per.items()} for per in B.hop_edges]
    HB = FM.HostBatch(G, nodes, hops, dev, ncum)
    res = []
    for model, kind in ((old, "old"), (new, "new")):
        r = np.random.default_rng(seed + 7)
        model.zero_grad()
        if kind == "old":
            v1 = View(B, drop_view(B, r, p_key, p_edge, dev)); v2 = View(B, drop_view(B, r, p_key, p_edge, dev))
        else:
            v1 = FM.make_view(HB, kidx, r, p_key, p_edge, dtype=dt); v2 = FM.make_view(HB, kidx, r, p_key, p_edge, dtype=dt)
        mt = lambda: ({t: torch.zeros(1, x.shape[1], dtype=dt) for t, (_, x) in B.types.items() if r.random() < 0.5}
                      if mask else None)
        r1, g1 = model(v1, mt()); r2, g2 = model(v2, mt())
        na = len(anchors)
        pos = {int(x): i for i, x in enumerate(seeds)}
        idx = torch.from_numpy(np.array([[pos.get(int(x), 0) for x in row] for row in dm]))
        valid = torch.from_numpy(dm >= 0).to(dt)
        loss = SM.info_nce(r1[:na], r2[:na], r2[idx], valid) - 0.01 * (g1 + g2) / 2
        loss.backward()
        res.append((r1.detach(), g1.detach(), loss.detach(),
                    {k: (p.grad.clone() if p.grad is not None else None) for k, p in model.named_parameters()}))
    (ro, go, lo, gro), (rn, gn, ln, grn) = res
    d = {"embed": rel(rn, ro), "gate_entropy": rel(gn.reshape(1), go.reshape(1)), "loss": rel(ln.reshape(1), lo.reshape(1))}
    gmax, mismatch = 0.0, []
    for k in gro:
        a, b = gro[k], grn[k]
        if (a is None) != (b is None):
            mismatch.append(k)
            continue
        if a is not None and (a.abs().max() > 0 or b.abs().max() > 0):
            gmax = max(gmax, rel(b, a))
    d["grad"] = gmax
    return d, mismatch, int(B.n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph"); ap.add_argument("--hidden", type=int, default=32); ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    G = GKGraph(a.graph, verbose=False)
    trees = SM.type_trees(G)
    cases = [(3, False, 0.2, 0.1, True, 1), (2, False, 0.2, 0.1, True, 2), (3, True, 0.2, 0.1, True, 3),
             (3, False, 0.9, 0.5, False, 4), (3, False, 0.0, 1.0, False, 5), (2, True, 0.0, 1.0, True, 6)]
    if a.quick:
        cases = cases[:2]
    ok = True
    for layers, untyped, pk, pe, mask, seed in cases:
        d, mismatch, n = run_case(G, trees, layers, untyped, pk, pe, mask, seed, torch.float64, a.hidden)
        bad = max(d.values()) > 1e-6 or bool(mismatch) or any(np.isnan(v) for v in d.values())
        ok &= not bad
        print(f"layers {layers} untyped {untyped} p_key {pk} p_edge {pe} mask {mask}: nodes {n}",
              {k: f"{v:.1e}" for k, v in d.items()}, "gradient present in one only:", mismatch or "none",
              "FAIL" if bad else "ok", flush=True)
    d, mismatch, n = run_case(G, trees, 3, False, 0.2, 0.1, True, 1, torch.float32, a.hidden)
    print("float32 (information only):", {k: f"{v:.1e}" for k, v in d.items()}, "mismatch:", mismatch or "none")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
