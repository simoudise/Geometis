"""Distillation fidelity of a saved checkpoint, measured after training (stage 2 check 3 needs it for the Common
Model, which trains before the Teacher's pairs exist).

python -I fidelity_post.py COMMON_GRAPH CKPT.pt PAIRS.npz --fold F --fold-file FILE --fold-sha SHA [--seed S]
Uses train.py's own setup (fold restriction, validation group) and fidelity() function, so the number is computed
exactly as during the Distilled Model's training: mean cosine similarity between the checkpoint's relational block
and the Teacher's, on up to 5,000 matched validation entities drawn with seed 5.
"""
import argparse, json, os, sys
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train as TR
import fastmodel as FM


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph"); ap.add_argument("ckpt"); ap.add_argument("pairs")
    ap.add_argument("--fold", type=int, required=True); ap.add_argument("--fold-file", required=True)
    ap.add_argument("--fold-sha", required=True); ap.add_argument("--valid-group", type=int, default=0)
    ap.add_argument("--untyped", action="store_true")
    a = ap.parse_args()
    dev, dt = torch.device("cpu"), torch.float32
    G, keep, trees, pool, summ, cvg = TR.setup(a)
    names = getattr(G, "key_names_all", G.key_names)
    enc = FM.FastEncoder(G.in_dims, names, layers=TR.CONFIG["layers"], hidden=TR.CONFIG["hidden"], untyped=a.untyped)
    enc.load_state_dict(torch.load(a.ckpt, map_location="cpu", weights_only=False)["model"])
    kidx = enc.key_index(G.key_names)
    z = np.load(a.pairs)
    e = z["common_eid"]
    node = np.where((e >= 0) & (e < len(G.lookup)), G.lookup[np.clip(e, 0, len(G.lookup) - 1)], -1)
    sel = np.where((node >= 0) & (cvg[np.maximum(node, 0)] == a.valid_group))[0]
    sel = np.random.default_rng(5).choice(sel, min(5000, len(sel)), replace=False)
    f = TR.fidelity(G, enc, node[sel], torch.from_numpy(z["vec"][sel]).to(dev, dt), kidx, dev, dt)
    print(json.dumps({"ckpt": a.ckpt, "pairs": a.pairs, "entities": int(len(sel)), "fidelity": f}))


if __name__ == "__main__":
    main()
