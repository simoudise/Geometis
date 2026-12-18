"""Fold restriction test (code review defect 2).

python -I test_folds.py EXPORT_GRAPH_DIR

Builds synthetic square "tracts" over the graph's extent (the fake export has no tract table), deals them to five
folds, and for each fold checks that
1. every held entity lies in a fold tract, every buffer entity within 1,000 m of the fold area but outside it, and
   every positioned source entity more than 1,000 m away;
2. after restriction no edge touches a held or buffer entity, and every source-to-source edge survives
   (compared with a brute-force count on the unrestricted graph);
3. sampling three hops from 500 random source seeds reaches source entities only, in training and inference modes.
"""
import os, sys
import numpy as np
import shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import folds as FD
import sampler_model as SM


def main():
    path = sys.argv[1]
    ok = True
    G0 = GKGraph(path, verbose=False)
    xy = G0.xy
    fin = np.isfinite(xy[:, 0])
    x0, y0 = np.nanmin(xy[fin], 0) - 1; x1, y1 = np.nanmax(xy[fin], 0) + 1
    n = 6
    xs, ys = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, n + 1)
    tracts = {f"t{i}_{j}": shapely.box(xs[i], ys[j], xs[i + 1], ys[j + 1]) for i in range(n) for j in range(n)}
    rng = np.random.default_rng(1)
    fold_of = {g: int(f) for g, f in zip(tracts, rng.permutation(np.arange(len(tracts)) % 5))}
    # brute-force edge list of the unrestricted graph
    allE = {k: (np.repeat(K["dst"], np.diff(K["indptr"])), K["src"]) for k, K in G0.keys.items()}
    for f in range(5):
        G = GKGraph(path, verbose=False)
        # Make 5% of entities position-less, to exercise the attachment rule (register version 19, 3a).
        G.xy[np.random.default_rng(f).random(G.N) < 0.05] = np.nan
        fin = np.isfinite(G.xy[:, 0])
        # Pretend 40 entities are census tracts with a deliberately wrong centroid: their role must follow the fold file.
        tn = np.random.default_rng(100 + f).choice(np.where(fin)[0], 40, replace=False)
        gids = list(tracts)
        teid = {int(G.eid[i]): gids[k % len(gids)] for k, i in enumerate(tn)}
        role = FD.roles(G, tracts, fold_of, f, teid)
        Uf = shapely.union_all([p for g, p in tracts.items() if fold_of[g] == f])
        want_t = np.array([FD.HELD if fold_of[g] == f else (FD.BUFFER if shapely.dwithin(Uf, tracts[g], 1000) else FD.SOURCE)
                           for g in teid.values()])
        ctract = bool((role[tn] == want_t).all())
        istract = np.zeros(G.N, bool); istract[tn] = True   # checked here, not by the rules below
        U = shapely.union_all([p for g, p in tracts.items() if fold_of[g] == f])
        P = shapely.points(np.nan_to_num(G.xy))
        dist = shapely.distance(U, P)
        pos = fin & ~istract & ~np.isin(np.array(G.type_names, dtype=object)[G.ntype], list(FD.CITYWIDE))
        c1 = bool((dist[(role == FD.HELD) & pos] == 0).all() and (dist[(role == FD.BUFFER) & pos] > 0).all()
                  and (dist[(role == FD.BUFFER) & pos] <= 1000).all() and (dist[(role == FD.SOURCE) & pos] > 1000).all())
        # entities without a position (register version 21, answer 2): role is the strictest role among their
        # neighbors; it is at least the strictest positioned neighbor's role, and equal to it when every neighbor
        # has a position
        nopos = ~fin & ~istract
        cwm = np.isin(np.array(G.type_names, dtype=object)[G.ntype], list(FD.CITYWIDE))
        if nopos.any():
            worst = np.full(G.N, -1, np.int8); has_pl = np.zeros(G.N, bool)
            for d, s_ in allE.values():
                m = nopos[d] & fin[s_] & ~istract[s_] & ~cwm[s_]
                np.maximum.at(worst, d[m], role[s_][m])
                has_pl[d[nopos[d] & ~fin[s_] & ~cwm[s_]]] = True
            chk = nopos & (worst >= 0) & ~cwm
            c1 &= bool((role[chk] >= worst[chk]).all())
            c1 &= bool((role[chk & ~has_pl] == worst[chk & ~has_pl]).all())
        summ = FD.restrict_to_source(G, role)
        keep = role == FD.SOURCE
        touch = sum(int((~keep[np.repeat(K["dst"], np.diff(K["indptr"]))] | ~keep[K["src"]]).sum()) for K in G.keys.values())
        want = sum(int((keep[d] & keep[s]).sum()) for d, s in allE.values())
        have = sum(len(K["src"]) for K in G.keys.values())
        c2 = touch == 0 and want == have
        src_ix = np.where(keep)[0]
        seeds = rng.choice(src_ix, size=min(500, len(src_ix)), replace=False)
        c3 = True
        for det in (None, 5):
            nodes, hops, _ = SM.sample_fast(G, seeds, [15, 10, 5], rng, det_seed=det)
            c3 &= bool(keep[nodes].all())
        good = c1 and c2 and c3 and ctract
        ok &= good
        summ.update(FD.roles.last_stats)
        print(f"fold {f}: {summ} areas {c1} tracts {ctract} edges {c2} (kept {have} of {want} expected) sampling {c3}",
              "ok" if good else "FAIL", flush=True)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
