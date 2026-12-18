"""Full-neighborhood inference for SPECTRA (decision register version 18, change 2; settles code review defect 6).

Each layer is computed once for every entity over every incoming edge of the (fold-restricted) graph, in chunks of
destinations. An entity's final vector is then the exact result of the encoder on its full three-hop neighborhood:
it does not depend on sampling, batch order or batch mates. The function is FastEncoder.layer, the same code that
training runs, so the only difference from a sampled forward pass is that every neighbor enters each mean.

full_embed holds two N x hidden state matrices on the device (about 4.3 GB each in float32 for 4.2 million
entities at width 256).
"""
import numpy as np
import torch
import torch.nn.functional as F

from sampler_model import edge_feats


@torch.no_grad()
def input_states(G, enc, dev, dt):
    h = torch.zeros(G.N, enc.hidden, device=dev, dtype=dt)
    for ti, t in enumerate(G.type_names):
        ix = np.where(G.ntype == ti)[0]
        for a in range(0, len(ix), 262144):
            b = ix[a:a + 262144]
            x = torch.from_numpy(np.c_[G.feat[t][1][G.row[b]], G.shape[b]]).to(dev, dt)
            h[torch.from_numpy(b).to(dev)] = enc.enc[enc._k(t)](x)
    return h


def layer_view(G, lo, hi, kidx, dev, dt):
    """Every edge into destinations lo..hi-1, as one layer of a view over local nodes [lo..hi-1, sources...]."""
    S, D, K, V = [], [], [], []
    for name in G.key_names:
        Kk = G.keys[name]
        p0, p1 = np.searchsorted(Kk["dst"], [lo, hi])
        if p0 == p1:
            continue
        e0, e1 = Kk["indptr"][p0], Kk["indptr"][p1]
        S.append(Kk["src"][e0:e1].astype(np.int64))
        D.append(np.repeat(Kk["dst"][p0:p1].astype(np.int64), np.diff(Kk["indptr"][p0:p1 + 1])))
        V.append(Kk["val"][e0:e1]); K.append(np.full(e1 - e0, kidx[name], np.int64))
    n = hi - lo
    if not S:
        return np.zeros(0, np.int64), None
    s, d, kk, v = np.concatenate(S), np.concatenate(D), np.concatenate(K), np.concatenate(V)
    ef = edge_feats(G, s, d, v)
    usrc, sl = np.unique(s, return_inverse=True)
    sl = sl + n
    dl = d - lo
    code = kk * n + dl
    pcode, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
    pkey, pdst = pcode // n, pcode % n
    nk = max(kidx.values()) + 1
    bounds = np.searchsorted(pkey, np.arange(nk + 1))
    T = lambda a, t=torch.long: torch.from_numpy(np.ascontiguousarray(a)).to(dev, t)
    A = torch.sparse_coo_tensor(np.vstack([inv, sl]), 1.0 / cnt[inv], (len(pcode), n + len(usrc))).coalesce()
    return usrc, {"A": A.to(dev, dt), "inv": T(inv), "ef": T(ef, dt), "cnt": T(cnt, dt), "pkey": T(pkey),
                  "pdst": T(pdst), "bounds": bounds.tolist(), "P": len(pcode)}


@torch.no_grad()
def full_embed(G, enc, out_nodes, dev, dt=torch.float32, chunk=65536):
    """Relational block (unit length) of out_nodes from their full neighborhoods."""
    was = enc.training
    enc.eval()
    kidx = enc.key_index(G.key_names)
    h = input_states(G, enc, dev, dt)
    for l in range(enc.layers):
        hn = torch.empty_like(h)
        for lo in range(0, G.N, chunk):
            hi = min(lo + chunk, G.N)
            usrc, S = layer_view(G, lo, hi, kidx, dev, dt)
            loc = np.arange(lo, hi)
            t = G.ntype[loc]
            types = {G.type_names[ti]: (torch.from_numpy(np.where(t == ti)[0]).to(dev), None) for ti in np.unique(t)}
            hl = h[torch.from_numpy(np.r_[loc, usrc]).to(dev)]
            hn[lo:hi] = enc.layer(l, hl, hi - lo, S, types)[0]
        h = hn
    idx = torch.from_numpy(np.asarray(out_nodes, np.int64)).to(dev)
    r = F.normalize(enc.out(h[idx]), dim=1)
    enc.train(was)
    return r
