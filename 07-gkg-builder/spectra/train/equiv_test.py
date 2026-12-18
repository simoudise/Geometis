"""Stage 1 equivalence test: FastEncoder must give the same embeddings, gate entropy, loss and gradients as
Encoder (sampler_model.py) on the same batch and the same view, in float64, to a relative tolerance of 1e-6.
python -I equiv_test.py EXPORTDIR/teacher [--batches 3] [--untyped]"""
import argparse, sys, os, time
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import sampler_model as SM, fastmodel as FM
from timing import drop_view, View, CFG


def rel(a, b):
    return float((a - b).abs().max() / (b.abs().max() + 1e-30))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("graph"); ap.add_argument("--batches", type=int, default=3)
    ap.add_argument("--untyped", action="store_true"); ap.add_argument("--layers", type=int, default=3)
    a = ap.parse_args()
    torch.set_default_dtype(torch.float64)
    G = GKGraph(a.graph, verbose=False)
    dev = torch.device("cpu")
    torch.manual_seed(0)
    old = SM.Encoder(G.in_dims, G.key_names, layers=a.layers, hidden=64, untyped=a.untyped).double()
    new = FM.FastEncoder(G.in_dims, G.key_names, layers=a.layers, hidden=64, untyped=a.untyped).double()
    new.load_state_dict(old.state_dict())
    kidx = new.key_index(G.key_names)
    worst = 0.0; t_old = t_new = 0.0
    for b in range(a.batches):
        rng = np.random.default_rng(100 + b)
        seeds = np.unique(rng.integers(0, G.N, 256))
        nodes, hops, ncum = SM.sample_fast(G, seeds, CFG["fanouts"][a.layers], rng)
        B = SM.Batch(G, nodes, hops, dev, ncum)
        B.types = {t: (loc, x.double()) for t, (loc, x) in B.types.items()}
        B.hop_edges = [{k: (s_, d_, e_.double()) for k, (s_, d_, e_) in per.items()} for per in B.hop_edges]
        HB = FM.HostBatch(G, nodes, hops, dev, ncum)
        for vseed in (1, 2):
            r1 = np.random.default_rng(1000 * b + vseed); r2 = np.random.default_rng(1000 * b + vseed)
            Vo = View(B, drop_view(B, r1, 0.2, 0.1, dev))
            Vn = FM.make_view(HB, kidx, r2, 0.2, 0.1, dtype=torch.float64)
            for m in (old, new):
                m.zero_grad()
            t0 = time.time(); ro, go = old(Vo); lo = (ro[:len(seeds)] ** 2).sum() * 0 + ro.sum() * 0.37 - go * 0.01 + (ro[:64] @ ro[64:128].T).sum(); lo.backward(); t_old += time.time() - t0
            t0 = time.time(); rn, gn = new(Vn); ln = (rn[:len(seeds)] ** 2).sum() * 0 + rn.sum() * 0.37 - gn * 0.01 + (rn[:64] @ rn[64:128].T).sum(); ln.backward(); t_new += time.time() - t0
            d = {"embed": rel(rn, ro), "gate_entropy": rel(gn.reshape(1), go.reshape(1)), "loss": rel(ln.reshape(1), lo.reshape(1))}
            gd = 0.0
            po = dict(old.named_parameters())
            for nm, p in new.named_parameters():
                q = po[nm]
                if q.grad is None and p.grad is None:
                    continue
                gq = q.grad if q.grad is not None else torch.zeros_like(q)
                gp = p.grad if p.grad is not None else torch.zeros_like(p)
                if gq.abs().max() > 0 or gp.abs().max() > 0:
                    gd = max(gd, rel(gp, gq))
            d["grad"] = gd
            worst = max(worst, *d.values())
            print(f"batch {b} view {vseed}: nodes {B.n}", {k: f"{v:.2e}" for k, v in d.items()}, flush=True)
    print(f"worst relative difference {worst:.2e}; forward+backward time old {t_old:.2f}s new {t_new:.2f}s")
    print("PASS" if worst < 1e-6 else "FAIL")
    sys.exit(0 if worst < 1e-6 else 1)


if __name__ == "__main__":
    main()
