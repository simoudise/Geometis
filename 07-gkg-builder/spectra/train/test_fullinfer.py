"""Full-neighborhood inference test: fullinfer.full_embed must equal FastEncoder's forward pass on the complete
three-hop computation tree (sample_fast with take_all), in float64, to 1e-9 relative, for random entities, typed
and untyped, on the unrestricted graph and on a fold-restricted graph; and must not depend on chunk size.

python -I test_fullinfer.py EXPORT_GRAPH_DIR
"""
import os, sys
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import sampler_model as SM
import fastmodel as FM
import fullinfer as FI


def rel(a, b):
    return float((a - b).abs().max() / (b.abs().max() + 1e-30))


def main():
    torch.set_default_dtype(torch.float64)
    dt, dev = torch.float64, torch.device("cpu")
    G = GKGraph(sys.argv[1], verbose=False)
    ok = True
    for case in ("typed", "untyped", "restricted"):
        if case == "restricted":
            keep = np.random.default_rng(3).random(G.N) < 0.6
            G.restrict(keep)
        torch.manual_seed(0)
        names = getattr(G, "key_names_all", G.key_names)
        enc = FM.FastEncoder(G.in_dims, names, layers=3, hidden=16, untyped=(case == "untyped")).to(dt).eval()
        kidx = enc.key_index(G.key_names)
        rng = np.random.default_rng(1)
        pool = np.where(G.kept)[0] if case == "restricted" else np.arange(G.N)
        seeds = rng.choice(pool, 40, replace=False)
        with torch.no_grad():
            nodes, hops, ncum = SM.sample_fast(G, seeds, [1, 1, 1], None, take_all=True)
            r_tree, _ = enc(FM.make_view(FM.HostBatch(G, nodes, hops, dev, ncum), kidx, None, dtype=dt))
        kp = G.kept if case == "restricted" else None
        r_full = FI.full_embed(G, enc, seeds, dev, dt, keep=kp)
        r_full2 = FI.full_embed(G, enc, seeds, dev, dt, keep=kp, edge_budget=5000, max_nodes=700)
        d1, d2 = rel(r_full, r_tree[:len(seeds)]), rel(r_full2, r_full)
        good = d1 < 1e-9 and d2 < 1e-12
        ok &= good
        print(f"{case}: full vs tree {d1:.1e}, chunk sizes {d2:.1e}, tree nodes {len(nodes)}", "ok" if good else "FAIL")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
