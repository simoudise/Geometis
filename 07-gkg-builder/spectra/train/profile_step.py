"""Profile one full-size Teacher training step (old or fast encoder) on the processor; print the top operations."""
import sys, os, time, numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import sampler_model as SM, fastmodel as FM, timing as TM
G = GKGraph(sys.argv[1], verbose=False); trees = SM.type_trees(G)
TM.FAST = sys.argv[2] == "fast"
E = FM.FastEncoder if TM.FAST else SM.Encoder
enc = E(G.in_dims, G.key_names, layers=3, hidden=256); opt = torch.optim.AdamW(enc.parameters(), lr=1e-3)
rng = np.random.default_rng(0)
TM.spectra_step(G, enc, opt, trees, rng, torch.device("cpu"), 3)
from torch.profiler import profile, ProfilerActivity
with profile(activities=[ProfilerActivity.CPU]) as p:
    r = TM.spectra_step(G, enc, opt, trees, rng, torch.device("cpu"), 3)
print(sys.argv[2], {k: round(v, 2) for k, v in r.items() if k.endswith("_s")})
print(p.key_averages().table(sort_by="self_cpu_time_total", row_limit=14, max_name_column_width=34))
