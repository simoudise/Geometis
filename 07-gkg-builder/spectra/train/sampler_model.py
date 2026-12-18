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
import zlib
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

EDGE_DIM = 4


def _hash_uniform(a, b, c, d):
    """Uniform [0, 1) numbers from a fixed hash (SplitMix64) of four integer arrays: the same inputs give the same
    numbers in every batch, so inference does not depend on batch order or batch mates (v20 M14)."""
    x = (a.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + b.astype(np.uint64) * np.uint64(0xBF58476D1CE4E5B9)
         + c.astype(np.uint64) * np.uint64(0x94D049BB133111EB) + d.astype(np.uint64))
    with np.errstate(over="ignore"):
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def sample_fast(G, seeds, fanouts, rng, drop_keys=(), det_seed=None, take_all=False):
    """Typed neighbor sampling with array-based local indexing (a dense map of size N, reset after use).
    det_seed: None for training (random draws from rng); an integer for inference, in which case each node's
    neighbor draws depend only on (det_seed, node, relation key, hop, draw number) (code review defect 6).
    take_all: every incoming edge instead of a sample (the full computation tree; used to test fullinfer.py)."""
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
                m = (hi - lo) if take_all else np.minimum(hi - lo, share[fi])
                rep = np.repeat(np.arange(len(fi)), m)
                if take_all:
                    off = lo[rep] + (np.arange(len(rep)) - np.repeat(np.cumsum(m) - m, m))
                    src = K["src"][off].astype(np.int64)
                    hop.append((name, src, frontier[fi[rep]], K["val"][off]))
                    nxt.append(src)
                    continue
                if det_seed is None:
                    u = rng.random(len(rep))
                else:
                    draw = np.arange(len(rep)) - np.repeat(np.cumsum(m) - m, m)
                    u = _hash_uniform(frontier[fi[rep]], np.full(len(rep), zlib.crc32(name.encode())),
                                      np.full(len(rep), det_seed * 8 + len(hops)), draw)
                off = lo[rep] + (u * (hi - lo)[rep]).astype(np.int64)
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
        # One update layer and one normalization layer per node type and layer, as in Test 2 (spectra.py) and v20
        # section 9.5 (code review defect 3).
        # The untyped variant (H3, baseline B6) shares one update and one normalization layer across types, as Test 2's
        # S-pub-untyped did (code review 2, defect 8).
        tkeys = ["all"] if untyped else [self._k(t) for t in in_dims]
        self.self_lin = nn.ModuleList([nn.ModuleDict({k: nn.Linear(hidden, hidden) for k in tkeys}) for _ in range(layers)])
        self.norm = nn.ModuleList([nn.ModuleDict({k: nn.LayerNorm(hidden) for k in tkeys}) for _ in range(layers)])
        self.out = nn.Linear(hidden, hidden)

    @staticmethod
    def _k(name):
        return name.replace(".", "_").replace(":", "_")

    def per_type(self, mods, x, types, n):
        """Apply each node type's own module to that type's rows among the first n rows of x (the shared module in the
        untyped variant)."""
        if self.untyped:
            return mods["all"](x[:n])
        out = torch.empty_like(x[:n])
        for t, (loc, _) in types.items():
            sel = loc[loc < n]
            if len(sel):
                out = out.index_copy(0, sel, mods[self._k(t)](x[sel]))
        return out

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
            upd = self.per_type(self.self_lin[l], hd, B.types, n_dst)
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
            h = F.relu(self.per_type(self.norm[l], hd + upd, B.types, n_dst))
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


class TypeGrid:
    """Square-cell index of one node type's candidate entities (EPSG:3310), sorted by cell, for the
    distance-matched negatives. Replaces a k-d tree ball query, which returned every candidate within 1 km (up to
    about 60,000 downtown) for every anchor (code review 2, defect 6)."""
    def __init__(self, xy, ids, cell=125.0):
        self.cell = cell
        c = np.floor(xy / cell).astype(np.int64)
        self.cx0, self.cy0 = int(c[:, 0].min()), int(c[:, 1].min())
        self.nx = int(c[:, 0].max() - self.cx0 + 1)
        self.ny = int(c[:, 1].max() - self.cy0 + 1)
        code = (c[:, 0] - self.cx0) * self.ny + (c[:, 1] - self.cy0)
        o = np.argsort(code, kind="stable")
        self.ids, self.code = ids[o], code[o]

    def box(self, x, y, r):
        """Global ids of the candidates in the cells that cover the square [x-r, x+r] x [y-r, y+r]."""
        c0 = np.floor((np.array([x, y]) - r) / self.cell).astype(np.int64) - [self.cx0, self.cy0]
        c1 = np.floor((np.array([x, y]) + r) / self.cell).astype(np.int64) - [self.cx0, self.cy0]
        x0, x1 = max(c0[0], 0), min(c1[0], self.nx - 1)
        y0, y1 = max(c0[1], 0), min(c1[1], self.ny - 1)
        if x0 > x1 or y0 > y1:
            return np.zeros(0, np.int64)
        cx = np.arange(x0, x1 + 1)
        lo = np.searchsorted(self.code, cx * self.ny + y0)
        hi = np.searchsorted(self.code, cx * self.ny + y1, side="right")
        return np.concatenate([self.ids[a:b] for a, b in zip(lo, hi)])


def distance_matched(G, trees, anchors, k, band, rng, dup_cos=0.995):
    """Test 2's distance-matched negatives (09-demo/test2/spectra.py, v19 patch M2), on the full graph: for each
    anchor, k entities of the same type drawn uniformly without replacement from those whose straight-line distance
    lies inside the band and whose raw features are not near-duplicates of the anchor's (cosine >= dup_cos).
    The candidate pool is the type's grid (type_trees), so fold-aware training passes grids built on its training
    nodes only. Candidates in the covering cells are visited in a uniformly random order and the first k that pass
    the band, self and duplicate tests are kept, which gives the same distribution as drawing k from all eligible
    candidates. Returns (n, k) global indices, -1 where fewer than k exist."""
    out = -np.ones((len(anchors), k), np.int64)
    for r, a in enumerate(anchors):
        ti = G.ntype[a]
        if ti not in trees or not np.isfinite(G.xy[a, 0]):
            continue
        cand = trees[ti].box(G.xy[a, 0], G.xy[a, 1], band[1])
        M = len(cand)
        if M == 0:
            continue
        t = G.type_names[ti]
        fa = np.r_[G.feat[t][1][G.row[a]], G.shape[a]]
        fa = fa / (np.linalg.norm(fa) + 1e-8)
        got = []
        first = rng.choice(M, size=min(M, 8 * k), replace=False)       # uniformly random order, no repeats
        orders = [first]
        while orders:
            order = orders.pop()
            for c0 in range(0, len(order), 4 * k):
                c = cand[order[c0:c0 + 4 * k]]
                dd = np.hypot(*(G.xy[c] - G.xy[a]).T)
                ok = (dd >= band[0]) & (dd <= band[1]) & (c != a)
                if ok.any():
                    f = np.c_[G.feat[t][1][G.row[c[ok]]], G.shape[c[ok]]]
                    cs = (f @ fa) / (np.linalg.norm(f, axis=1) + 1e-8)
                    got.extend(c[ok][cs < dup_cos].tolist())
                if len(got) >= k:
                    break
            if len(got) < k and order is first and len(first) < M:
                rest = np.setdiff1d(np.arange(M), first, assume_unique=True)
                orders.append(rest[rng.permutation(len(rest))])
        got = got[:k]
        out[r, :len(got)] = got
    return out


def type_trees(G, min_n=32, allowed=None):
    """One grid index per node type over nodes with a position; allowed (bool array over nodes) limits the pool,
    for example to a fold's training nodes."""
    trees = {}
    ok = np.isfinite(G.xy[:, 0]) if allowed is None else (np.isfinite(G.xy[:, 0]) & allowed)
    for ti in range(len(G.type_names)):
        ids = np.where((G.ntype == ti) & ok)[0]
        if len(ids) >= min_n:
            trees[ti] = TypeGrid(G.xy[ids], ids)
    return trees
