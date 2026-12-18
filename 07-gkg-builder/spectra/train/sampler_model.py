"""Neighborhood sampler, SPECTRA encoder and losses for training on the full exported graph in mini-batches.

The design follows the Test 2 encoder (09-demo/test2/spectra.py; v20 section 9.5 with the v19 review edits M1-M4,
M9, M12-M14) and changes only what the graph's size forces:
- Test 2 encoded whole 2 km tiles. On the full GKG a downtown tile holds hundreds of thousands of entities and tens of
  millions of edges (uko:near alone gives about 500 neighbors per place, stop or intersection), so each step now
  samples a neighborhood around its seed entities, as the export specification (section 6) foresaw.
- Typed sampling: at each hop every destination node draws up to `fanout` neighbors in total, shared among the
  relation keys that reach it (at least one per key), so rare relations are not crowded out by uko:near.
  Sampling is with replacement; repeated draws average in the mean message.
- Messages: m = W_r h_src + U_r e, the same function as Test 2's Linear(hidden + edge features) split in two, so that
  W_r h is computed once per distinct source node and relation rather than once per edge.
- Relation gating: softmax over the relation keys that reach a node (v20 learned per-relation gating), with the
  gate-entropy regularizer of Test 2.
- untyped=True gives one shared message function (the merged-relation ablation of H3, v20 baseline B6, and the
  GraphSAGE mean aggregator).
"""
import math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

EDGE_DIM = 4


def sample_fast(G, seeds, fanouts, rng, drop_keys=()):
    """Same as sample(), with array-based local indexing (a dense map of size N, reset after use)."""
    if not hasattr(G, "_map"):
        G._map = np.full(G.N, -1, np.int64)
    M = G._map
    nodes = np.unique(np.asarray(seeds, np.int64))
    order = np.asarray(seeds, np.int64)
    assert len(nodes) == len(order), "seeds must be distinct"
    nodes = np.concatenate([order, np.setdiff1d(nodes, order)])  # seeds first, in order (seeds are distinct)
    M[nodes] = np.arange(len(nodes))
    frontier = order
    hops = []
    ncum = [len(nodes)]          # ncum[j]: number of nodes within j hops of the seeds (nodes are stored in hop order)
    try:
        for k in fanouts:
            hop, nxt = [], []
            share = np.maximum(1, k // np.maximum(G.nkeys[frontier], 1))
            for name in G.key_names:
                if name in drop_keys:
                    continue
                K = G.keys[name]
                p = np.searchsorted(K["dst"], frontier)
                p = np.minimum(p, len(K["dst"]) - 1)
                hit = K["dst"][p] == frontier
                if not hit.any():
                    continue
                fi = np.where(hit)[0]
                lo, hi = K["indptr"][p[fi]], K["indptr"][p[fi] + 1]
                m = np.minimum(hi - lo, share[fi])
                rep = np.repeat(np.arange(len(fi)), m)
                off = lo[rep] + (rng.random(len(rep)) * (hi - lo)[rep]).astype(np.int64)
                src = K["src"][off].astype(np.int64)
                hop.append((name, src, frontier[fi[rep]], K["val"][off]))
                nxt.append(src)
            hops.append(hop)
            if not nxt:          # keep one (empty) hop per layer, so every batch runs every layer (code review 7)
                frontier = np.zeros(0, np.int64)
                ncum.append(len(nodes))
                continue
            cand = np.unique(np.concatenate(nxt))
            new = cand[M[cand] < 0]
            M[new] = np.arange(len(nodes), len(nodes) + len(new))
            nodes = np.concatenate([nodes, new])
            ncum.append(len(nodes))
            frontier = new
        out = [[(name, M[s], M[d], v) for name, s, d, v in hop] for hop in hops]
    finally:
        M[nodes] = -1
    while len(ncum) < len(out) + 1:
        ncum.append(len(nodes))
    return nodes, out, ncum


def edge_feats(G, s_glob, d_glob, val):
    d = G.xy[s_glob] - G.xy[d_glob]
    d = np.nan_to_num(d)
    dist = np.hypot(d[:, 0], d[:, 1]); th = np.arctan2(d[:, 1], d[:, 0])
    v = np.where(val >= 0, np.log1p(np.maximum(val, 0)) / 8, -0.1)
    return np.c_[np.log1p(dist) / 8, np.sin(th), np.cos(th), v].astype(np.float32)


class Batch:
    """Tensors of one sampled neighborhood."""
    def __init__(self, G, nodes, hops, device, ncum=None):
        self.n = len(nodes)
        self.ncum = ncum if ncum is not None else [len(nodes)] * (len(hops) + 1)
        self.nodes = nodes
        t = G.ntype[nodes]
        self.types = {}
        for ti in np.unique(t):
            name = G.type_names[ti]
            loc = np.where(t == ti)[0]
            fx = G.feat[name][1][G.row[nodes[loc]]]
            self.types[name] = (torch.from_numpy(loc).to(device),
                                torch.from_numpy(np.c_[fx, G.shape[nodes[loc]]]).to(device))
        L = len(hops)
        self.layers = []   # layers[l] = dict key -> (src, dst, ef); layer l uses hops 0..L-1-l
        merged = {}
        for j in range(L):
            for name, s, d, v in hops[j]:
                merged.setdefault(j, []).append((name, s, d, v))
        self.hop_edges = []
        for j in range(L):
            per = {}
            for name, s, d, v in merged.get(j, []):
                ef = edge_feats(G, nodes[s], nodes[d], v)
                per[name] = (torch.from_numpy(s).to(device), torch.from_numpy(d).to(device), torch.from_numpy(ef).to(device))
            self.hop_edges.append(per)
        self.L = L


class Encoder(nn.Module):
    def __init__(self, in_dims, key_names, layers=3, hidden=256, untyped=False):
        super().__init__()
        self.untyped, self.layers, self.hidden = untyped, layers, hidden
        self.enc = nn.ModuleDict({self._k(t): nn.Sequential(nn.Linear(d, hidden), nn.ReLU(), nn.Linear(hidden, hidden))
                                  for t, d in in_dims.items()})
        keys = ["all"] if untyped else [self._k(k) for k in key_names]
        self.W = nn.ModuleList([nn.ModuleDict({k: nn.Linear(hidden, hidden) for k in keys}) for _ in range(layers)])
        self.U = nn.ModuleList([nn.ModuleDict({k: nn.Linear(EDGE_DIM, hidden, bias=False) for k in keys}) for _ in range(layers)])
        self.gate = None if untyped else nn.ModuleList([nn.ModuleDict({k: nn.Linear(hidden, 1) for k in keys}) for _ in range(layers)])
        self.self_lin = nn.ModuleList([nn.Linear(hidden, hidden) for _ in range(layers)])
        self.norm = nn.ModuleList([nn.LayerNorm(hidden) for _ in range(layers)])
        self.out = nn.Linear(hidden, hidden)

    @staticmethod
    def _k(name):
        return name.replace(".", "_").replace(":", "_")

    def forward(self, B, mask_types=None):
        dev = next(self.parameters()).device
        h = torch.zeros(B.n, self.hidden, device=dev)
        for t, (loc, x) in B.types.items():
            if mask_types and t in mask_types:
                x = x * mask_types[t]
            h = h.index_copy(0, loc, self.enc[self._k(t)](x))
        ents = []
        L = B.L
        assert L == self.layers, f"batch sampled {L} hops for a {self.layers}-layer encoder"
        for l in range(L):
            # Layer l updates only the nodes within L-1-l hops of the seeds (sources lie within L-l hops), as in
            # layer-wise trimmed neighbor sampling; nodes further out serve only as message sources.
            n_dst = B.ncum[L - 1 - l]
            edges = {}
            for j in range(L - l):
                for name, e in B.hop_edges[j].items():
                    edges.setdefault(name, []).append(e)
            msgs, gl, dsts = [], [], []
            for name, lst in edges.items():
                s = torch.cat([e[0] for e in lst]); d = torch.cat([e[1] for e in lst]); ef = torch.cat([e[2] for e in lst])
                if len(s) == 0:      # a relation with no edges in this view sends nothing and gets no gradient
                    continue
                k = "all" if self.untyped else self._k(name)
                us, inv = torch.unique(s, return_inverse=True)
                m = self.W[l][k](h[us])[inv] + self.U[l][k](ef)
                if self.untyped:
                    msgs.append(m); dsts.append(d)
                    continue
                ud, dinv = torch.unique(d, return_inverse=True)
                M = torch.zeros(len(ud), self.hidden, device=dev).index_add_(0, dinv, m)
                c = torch.zeros(len(ud), device=dev).index_add_(0, dinv, torch.ones_like(dinv, dtype=m.dtype))
                M = M / c[:, None]
                msgs.append(M); dsts.append(ud); gl.append(self.gate[l][k](h[ud]).squeeze(1))
            hd = h[:n_dst]
            upd = self.self_lin[l](hd)
            if msgs:
                D = torch.cat(dsts); Mm = torch.cat(msgs)
                if self.untyped:
                    agg = torch.zeros_like(hd).index_add_(0, D, Mm)
                    cnt = torch.zeros(n_dst, device=dev).index_add_(0, D, torch.ones_like(D, dtype=Mm.dtype))
                    upd = upd + agg / cnt.clamp(min=1)[:, None]
                else:
                    g = torch.cat(gl)
                    gmax = torch.full((n_dst,), -1e9, device=dev).scatter_reduce(0, D, g.detach(), "amax", include_self=True)
                    w = torch.exp(g - gmax[D])
                    z = torch.zeros(n_dst, device=dev).index_add_(0, D, w)
                    w = w / z[D]
                    upd = upd + torch.zeros_like(hd).index_add_(0, D, Mm * w[:, None])
                    p = w.clamp_min(1e-8)
                    ent = torch.zeros(n_dst, device=dev).index_add_(0, D, -(p * p.log()))
                    if bool((z > 0).any()):
                        ents.append(ent[z > 0].mean())
            h = F.relu(self.norm[l](hd + upd))
        r = F.normalize(self.out(h), dim=1)
        gent = torch.stack(ents).mean() if ents else torch.zeros((), device=dev)
        return r, gent


def info_nce(a, p, dm_neg, valid, tau=0.15, tau_plus=0.05):
    """Test 2's loss: debiased in-batch negatives (Chuang et al. 2020) plus distance-matched negatives."""
    n = a.shape[0]
    pos = torch.exp((a * p).sum(1) / tau)
    sim = torch.exp(a @ p.T / tau)
    off = sim.masked_fill(torch.eye(n, dtype=torch.bool, device=a.device), 0)
    N = max(n - 1, 1)
    ng = (off.sum(1) / N - tau_plus * pos) / (1 - tau_plus)
    ng = torch.clamp(ng, min=math.exp(-1 / tau)) * N
    denom = pos + ng
    if dm_neg is not None and dm_neg.shape[1] > 0:
        denom = denom + (torch.exp((dm_neg * a[:, None, :]).sum(2) / tau) * valid).sum(1)
    return -(torch.log(pos / denom)).mean()


def distance_matched(G, trees, anchors, k, band, rng):
    """For each anchor, k entities of the same type at a straight-line distance inside the band: a random point at a
    uniform distance and bearing inside the band, then its nearest same-type entity (kept if inside the band).
    Returns (n, k) global indices, -1 where none was found."""
    out = -np.ones((len(anchors), k), np.int64)
    t = G.ntype[anchors]
    for ti in np.unique(t):
        if ti not in trees:
            continue
        tree, ids = trees[ti]
        rows = np.where(t == ti)[0]
        xy = G.xy[anchors[rows]]
        ok = np.isfinite(xy[:, 0])
        rows, xy = rows[ok], xy[ok]
        if len(rows) == 0:
            continue
        r = rng.uniform(band[0], band[1], (len(rows), k)); th = rng.uniform(0, 2 * np.pi, (len(rows), k))
        q = xy[:, None, :] + np.stack([r * np.cos(th), r * np.sin(th)], 2)
        _, j = tree.query(q.reshape(-1, 2), k=1)
        cand = ids[j].reshape(len(rows), k)
        dd = np.hypot(*(G.xy[cand] - xy[:, None, :]).transpose(2, 0, 1))
        good = (dd >= band[0]) & (dd <= band[1]) & (cand != anchors[rows][:, None])
        out[rows] = np.where(good, cand, -1)
    return out


def type_trees(G, min_n=32):
    from scipy.spatial import cKDTree
    trees = {}
    for ti in range(len(G.type_names)):
        ids = np.where((G.ntype == ti) & np.isfinite(G.xy[:, 0]))[0]
        if len(ids) >= min_n:
            trees[ti] = (cKDTree(G.xy[ids]), ids)
    return trees
