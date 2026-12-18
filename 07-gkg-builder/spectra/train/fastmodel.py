"""Faster SPECTRA encoder with the same function and the same parameters as sampler_model.Encoder (stage 1 of the
staged plan, decision register version 15).

What changes, and why the function stays the same:
- Aggregate first, transform second. For each (destination, relation key) pair the old encoder averaged the messages
  W_r h_src + U_r e + b_r over the pair's edges. Averaging is linear, so the same value is W_r (mean h_src) +
  U_r (mean e) + b_r. The new encoder averages h_src and e per pair, then applies each relation's weights once to
  its pairs. The result differs from the old one only by floating-point rounding.
- Pair indices are built on the processor (numpy) while the view is made, so the forward pass calls no
  torch.unique (each call made the processor wait for the graphics card).
- The relation gates of all pairs come from one gather-and-sum over the stacked gate weights instead of one small
  linear layer per relation.
- The softmax over relations, the weighted sum and the gate entropy are the same operations as before.
The relation loop that remains does one matrix product per relation and layer on that relation's pairs.
The parameters keep their names, so weights move between Encoder and FastEncoder with load_state_dict.
"""
import numpy as np
import torch
import torch.nn.functional as F

from sampler_model import Encoder, edge_feats


class HostBatch:
    """One sampled neighborhood kept on the host (numpy) until a view is made."""
    def __init__(self, G, nodes, hops, device, ncum):
        self.n, self.nodes, self.ncum, self.L, self.device = len(nodes), nodes, ncum, len(hops), device
        t = G.ntype[nodes]
        self.types = {}
        for ti in np.unique(t):
            name = G.type_names[ti]
            loc = np.where(t == ti)[0]
            fx = G.feat[name][1][G.row[nodes[loc]]]
            self.types[name] = (torch.from_numpy(loc).to(device),
                                torch.from_numpy(np.c_[fx, G.shape[nodes[loc]]]).to(device))
        self.hops = []   # hops[j] = dict key name -> (src, dst, ef) as numpy, in the sampler's key order
        for j in range(self.L):
            per = {}
            for name, s, d, v in hops[j]:
                per[name] = (s, d, edge_feats(G, nodes[s], nodes[d], v))
            self.hops.append(per)


def make_view(B, key_index, rng=None, p_key=0.0, p_edge=0.0, dtype=torch.float32, anchors_only=None):
    """Drop relation keys and edges (rng consumed in the same order as timing.drop_view), then build, for every
    layer, the (destination, key) pairs sorted by key. key_index maps key name -> relation number (all 0 when the
    encoder is untyped). Returns a FastView.

    anchors_only=n (register version 18, change 1): keep only the nodes and edges that the outputs of the first n
    nodes depend on, after the drops, so the drops are the same as for the whole batch. Those n outputs, and the
    gradients that flow from them, are exactly those of the whole view; the gate entropy then averages over the
    kept destinations only."""
    kept = []
    for per in B.hops:
        q = {}
        for k, (s, d, ef) in per.items():
            if rng is None:
                q[k] = (s, d, ef)
                continue
            if rng.random() < p_key:
                continue
            keep = rng.random(len(s)) >= p_edge
            q[k] = (s[keep], d[keep], ef[keep])
        kept.append(q)
    L, dev = B.L, B.device
    # E[l]: layer l's edges as (key, src, dst, ef); layer l uses hops 0..L-1-l.
    E = [[(k, s, d, ef) for j in range(L - l) for k, (s, d, ef) in kept[j].items()] for l in range(L)]
    n, ncum, types = B.n, B.ncum, B.types
    if anchors_only is not None:
        need = np.zeros(B.n, bool); need[:anchors_only] = True
        order = [np.arange(anchors_only)]
        cnt_need = [anchors_only]            # |D_l| for l = L-1, L-2, ..., 0, then the layer-0 sources
        for l in range(L - 1, -1, -1):
            E[l] = [(k, s[need[d]], d[need[d]], ef[need[d]]) for k, s, d, ef in E[l]]
            src = np.unique(np.concatenate([s for _, s, _, _ in E[l]] or [np.zeros(0, np.int64)]))
            new = src[~need[src]]
            need[new] = True
            order.append(new)
            cnt_need.append(cnt_need[-1] + len(new))
        perm = np.concatenate(order)
        remap = np.full(B.n, -1, np.int64); remap[perm] = np.arange(len(perm))
        E = [[(k, remap[s], remap[d], ef) for k, s, d, ef in El] for El in E]
        n = len(perm)
        ncum = cnt_need[:L] + [cnt_need[L]]   # ncum[L-1-l] = destinations of layer l; ncum[L] = all nodes
        types = {}
        for t, (loc, x) in B.types.items():
            ln = loc.cpu().numpy(); r = remap[ln]; m = r >= 0
            if m.any():
                types[t] = (torch.from_numpy(r[m]).to(dev), x[torch.from_numpy(np.where(m)[0]).to(x.device)])
    layers = []
    nk = max(key_index.values()) + 1
    for l in range(L):
        S, D, K, Ef = [], [], [], []
        for k, s, d, ef in E[l]:
            S.append(s); D.append(d); Ef.append(ef); K.append(np.full(len(s), key_index[k], np.int64))
        if not S or sum(len(x) for x in S) == 0:
            layers.append(None)
            continue
        s, d, kk, ef = np.concatenate(S), np.concatenate(D), np.concatenate(K), np.concatenate(Ef)
        code = kk * n + d
        pcode, inv, cnt = np.unique(code, return_inverse=True, return_counts=True)
        pkey, pdst = pcode // n, pcode % n
        bounds = np.searchsorted(pkey, np.arange(nk + 1))
        T = lambda a, dt=torch.long: torch.from_numpy(np.ascontiguousarray(a)).to(dev, dt)
        # Averaging matrix A (pairs x nodes): A[p, v] = (edges of pair p from v) / (edges of pair p), so A @ h is the
        # mean source state of each pair; layer l's sources lie within L-l hops. One sparse product replaces a gather of
        # every edge's state.
        A = torch.sparse_coo_tensor(np.vstack([inv, s]), (1.0 / cnt[inv]), (len(pcode), ncum[L - l])).coalesce()
        layers.append({"A": A.to(dev, dtype), "inv": T(inv), "ef": T(ef, dtype), "cnt": T(cnt, dtype), "pkey": T(pkey),
                       "pdst": T(pdst), "bounds": bounds.tolist(), "P": len(pcode)})
    return FastView(n, types, ncum, L, layers)


class FastView:
    def __init__(self, n, types, ncum, L, layers):
        self.n, self.types, self.ncum, self.L, self.layers = n, types, ncum, L, layers

    def to_host(self):
        """Plain numpy form, cheap to send from a batch-building process (prefetch) to the training process."""
        lay = []
        for S in self.layers:
            if S is None:
                lay.append(None); continue
            A = S["A"].coalesce()
            lay.append({"A": (A.indices().cpu().numpy(), A.values().cpu().numpy(), tuple(A.shape)),
                        **{k: S[k].cpu().numpy() for k in ("inv", "ef", "cnt", "pkey", "pdst")},
                        "bounds": S["bounds"], "P": S["P"]})
        return {"n": self.n, "ncum": self.ncum, "L": self.L, "layers": lay,
                "types": {t: (loc.cpu().numpy(), x.cpu().numpy()) for t, (loc, x) in self.types.items()}}

    @staticmethod
    def from_host(h, dev, dtype):
        T = lambda a, dt=torch.long: torch.from_numpy(a).to(dev, dt)
        lay = []
        for S in h["layers"]:
            if S is None:
                lay.append(None); continue
            i, v, shp = S["A"]
            A = torch.sparse_coo_tensor(torch.from_numpy(i), torch.from_numpy(v), shp, is_coalesced=True)
            lay.append({"A": A.to(dev, dtype), "inv": T(S["inv"]), "ef": T(S["ef"], dtype), "cnt": T(S["cnt"], dtype),
                        "pkey": T(S["pkey"]), "pdst": T(S["pdst"]), "bounds": S["bounds"], "P": S["P"]})
        types = {t: (T(loc), torch.from_numpy(x).to(dev, dtype)) for t, (loc, x) in h["types"].items()}
        return FastView(h["n"], types, h["ncum"], h["L"], lay)


class FastEncoder(Encoder):
    def key_index(self, key_names):
        if self.untyped:
            return {k: 0 for k in key_names}
        order = list(self.W[0].keys())
        pos = {k: i for i, k in enumerate(order)}
        return {k: pos[self._k(k)] for k in key_names}

    def layer(self, l, h, n_dst, S, types):
        """One message-passing layer. h holds destination states in its first n_dst rows and source states in the
        rest; S is one layer of a view (make_view or full_layer_view). Returns the new destination states and the
        mean gate entropy (None if no destination received a message)."""
        dev, dt = h.device, h.dtype
        hd = h[:n_dst]
        upd = self.per_type(self.self_lin[l], hd, types, n_dst)
        ent_out = None
        if S is not None:
            P = S["P"]
            cnt = S["cnt"].to(dt)[:, None]
            ah = torch.sparse.mm(S["A"].to(dt), h)
            ae = torch.zeros(P, S["ef"].shape[1], device=dev, dtype=dt).index_add_(0, S["inv"], S["ef"].to(dt)) / cnt
            names = list(self.W[l].keys())
            b = S["bounds"]
            sizes = [b[i + 1] - b[i] for i in range(len(names))]
            # torch.split, not one slice per relation: the backward pass of 184 separate slices would build a
            # full-size zero gradient for each slice (seen in the s526 profile).
            parts = [self.W[l][k](x) + self.U[l][k](e)
                     for k, x, e, n in zip(names, torch.split(ah, sizes), torch.split(ae, sizes), sizes) if n > 0]
            M = torch.cat(parts)
            Dd = S["pdst"]
            if self.untyped:
                upd = upd + torch.zeros_like(hd).index_add_(0, Dd, M)
            else:
                # Gates only of the relations present in this layer of this view, so that absent relations get
                # no gradient (as in Encoder) and the optimizer leaves them alone (code review defect 4).
                present = [i for i, n in enumerate(sizes) if n > 0]
                Gw = torch.stack([self.gate[l][names[i]].weight[0] for i in present])
                Gb = torch.cat([self.gate[l][names[i]].bias for i in present])
                remap = torch.full((len(names),), -1, dtype=torch.long, device=dev)
                remap[torch.tensor(present, device=dev)] = torch.arange(len(present), device=dev)
                # One product gives every destination's gate logit for every present relation; each pair takes
                # its own.
                g = (hd @ Gw.T + Gb)[Dd, remap[S["pkey"]]]
                gmax = torch.full((n_dst,), -1e9, device=dev, dtype=dt).scatter_reduce(0, Dd, g.detach(), "amax", include_self=True)
                w = torch.exp(g - gmax[Dd])
                z = torch.zeros(n_dst, device=dev, dtype=dt).index_add_(0, Dd, w)
                w = w / z[Dd]
                upd = upd + torch.zeros_like(hd).index_add_(0, Dd, M * w[:, None])
                p = w.clamp_min(1e-8)
                ent = torch.zeros(n_dst, device=dev, dtype=dt).index_add_(0, Dd, -(p * p.log()))
                if bool((z > 0).any()):
                    ent_out = ent[z > 0].mean()
        return F.relu(self.per_type(self.norm[l], hd + upd, types, n_dst)), ent_out

    def forward(self, V, mask_types=None):
        dev = next(self.parameters()).device
        dt = next(self.parameters()).dtype
        H = self.hidden
        h = torch.zeros(V.n, H, device=dev, dtype=dt)
        for t, (loc, x) in V.types.items():
            x = x.to(dt)
            if mask_types and t in mask_types:
                x = x * mask_types[t].to(dt)
            h = h.index_copy(0, loc, self.enc[self._k(t)](x))
        ents = []
        L = V.L
        assert L == self.layers, f"batch sampled {L} hops for a {self.layers}-layer encoder"
        for l in range(L):
            n_dst = V.ncum[L - 1 - l]
            h, ent = self.layer(l, h, n_dst, V.layers[l], V.types)
            if ent is not None:
                ents.append(ent)
        r = F.normalize(self.out(h), dim=1)
        gent = torch.stack(ents).mean() if ents else torch.zeros((), device=dev, dtype=dt)
        return r, gent
