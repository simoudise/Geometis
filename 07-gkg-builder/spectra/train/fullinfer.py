"""Full-neighborhood inference for SPECTRA (decision register version 18, change 2; settles code review defect 6).

Each layer is computed once for every entity over every incoming edge of the (fold-restricted) graph, in chunks of
destinations. An entity's final vector is then the exact result of the encoder on its full three-hop neighborhood:
it does not depend on sampling, batch order or batch mates. The function is FastEncoder.layer, the same code that
training runs, so the only difference from a sampled forward pass is that every neighbor enters each mean.

full_embed holds two N x hidden state matrices on the device (about 4.3 GB each in float32 for 4.2 million
entities at width 256).
"""
import json, time
import numpy as np
import torch
import torch.nn.functional as F

from sampler_model import edge_feats


@torch.no_grad()
def input_states(G, enc, nodes, dev, dt):
    """Input states of the given global nodes, in that order."""
    h = torch.zeros(len(nodes), enc.hidden, device=dev, dtype=dt)
    t_of = G.ntype[nodes]
    for ti, t in enumerate(G.type_names):
        loc = np.where(t_of == ti)[0]
        for a in range(0, len(loc), 262144):
            l = loc[a:a + 262144]; b = nodes[l]
            x = torch.from_numpy(np.c_[G.feat[t][1][G.row[b]], G.shape[b]]).to(dev, dt)
            h[torch.from_numpy(l).to(dev)] = enc.enc[enc._k(t)](x)
    return h


def in_degree(G):
    deg = np.zeros(G.N, np.int64)
    for K in G.keys.values():
        np.add.at(deg, K["dst"], np.diff(K["indptr"]))
    return deg


def layer_view(G, dst, pos, kidx, dev, dt):
    """Every edge into the global nodes dst (sorted), as one layer of a view over local nodes [dst..., sources...].
    pos maps a global node to its row in the compact state matrix (-1 if it has none). Returns (source rows, view)."""
    S, D, K, V = [], [], [], []
    n = len(dst)
    for name in G.key_names:
        Kk = G.keys[name]
        p = np.searchsorted(Kk["dst"], dst)
        p = np.minimum(p, len(Kk["dst"]) - 1)
        hit = Kk["dst"][p] == dst
        if not hit.any():
            continue
        lo, hi = Kk["indptr"][p[hit]], Kk["indptr"][p[hit] + 1]
        m = hi - lo
        off = np.repeat(lo - np.r_[0, np.cumsum(m)[:-1]], m) + np.arange(m.sum())
        S.append(Kk["src"][off].astype(np.int64)); D.append(np.repeat(np.where(hit)[0], m))
        V.append(Kk["val"][off]); K.append(np.full(len(off), kidx[name], np.int64))
    if not S:
        return np.zeros(0, np.int64), None
    s, dl, kk, v = np.concatenate(S), np.concatenate(D), np.concatenate(K), np.concatenate(V)
    ef = edge_feats(G, s, dst[dl], v)
    usrc, sl = np.unique(s, return_inverse=True)
    if (pos[usrc] < 0).any():
        raise ValueError("an edge reaches a node outside the kept set; restrict the graph first")
    sl = sl + n
    code = kk * n + dl
    pcode, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
    pkey, pdst = pcode // n, pcode % n
    nk = max(kidx.values()) + 1
    bounds = np.searchsorted(pkey, np.arange(nk + 1))
    T = lambda a, t=torch.long: torch.from_numpy(np.ascontiguousarray(a)).to(dev, t)
    A = torch.sparse_coo_tensor(np.vstack([inv, sl]), 1.0 / cnt[inv], (len(pcode), n + len(usrc))).coalesce()
    return pos[usrc], {"A": A.to(dev, dt), "inv": T(inv), "ef": T(ef, dt), "cnt": T(cnt, dt), "pkey": T(pkey),
                       "pdst": T(pdst), "bounds": bounds.tolist(), "P": len(pcode)}


@torch.no_grad()
def full_embed(G, enc, out_nodes, dev, dt=torch.float32, keep=None, edge_budget=4_000_000, max_nodes=65536):
    """Relational block (unit length) of out_nodes from their full neighborhoods.
    keep: bool array of the nodes to compute (the fold's source entities after GKGraph.restrict); default all.
    Destinations are processed in chunks of at most max_nodes nodes and about edge_budget incoming edges, so one
    chunk's temporary arrays stay bounded whatever the degree of its nodes (code review 2, defect 7)."""
    was = enc.training
    enc.eval()
    kidx = enc.key_index(G.key_names)
    nodes = np.arange(G.N) if keep is None else np.where(keep)[0]
    pos = np.full(G.N, -1, np.int64); pos[nodes] = np.arange(len(nodes))
    deg = in_degree(G)[nodes]
    cut = [0]
    c = np.cumsum(deg)
    while cut[-1] < len(nodes):
        base = c[cut[-1] - 1] if cut[-1] > 0 else 0
        j = int(np.searchsorted(c, base + edge_budget, side="right"))
        cut.append(min(max(j, cut[-1] + 1), cut[-1] + max_nodes, len(nodes)))
    h = input_states(G, enc, nodes, dev, dt)
    beat = time.time()
    for l in range(enc.layers):
        hn = torch.empty_like(h)
        for a, b in zip(cut[:-1], cut[1:]):
            dst = nodes[a:b]
            srows, S = layer_view(G, dst, pos, kidx, dev, dt)
            t = G.ntype[dst]
            types = {G.type_names[ti]: (torch.from_numpy(np.where(t == ti)[0]).to(dev), None) for ti in np.unique(t)}
            hl = h[torch.from_numpy(np.r_[np.arange(a, b), srows]).to(dev)]
            hn[a:b] = enc.layer(l, hl, b - a, S, types)[0]
            if time.time() - beat > 120:
                # Heartbeat for the run's watchdog (guard.py): the embedding prints nothing else for a long time.
                print(json.dumps({"embed_layer": l, "done": int(b), "of": int(len(nodes))}), flush=True)
                beat = time.time()
        h = hn
    idx = torch.from_numpy(pos[np.asarray(out_nodes, np.int64)]).to(dev)
    if (idx < 0).any():
        raise ValueError("out_nodes outside the kept set")
    r = F.normalize(enc.out(h[idx]), dim=1)
    enc.train(was)
    return r
