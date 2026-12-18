"""Prefetch test: training with 0 and with 2 batch-building processes gives the same model, bit for bit, with one
arithmetic thread (so that parallel sums cannot reorder). Also checks that a resume reproduces an uninterrupted run.

python -I test_prefetch.py EXPORT_GRAPH_DIR SCRATCH_DIR
"""
import os, subprocess, sys
import torch
H = os.path.dirname(os.path.abspath(__file__))
g, w = sys.argv[1], sys.argv[2]
wrap = os.path.join(w, "one_thread.py")
os.makedirs(w, exist_ok=True)
open(wrap, "w").write("import sys, runpy, torch\ntorch.set_num_threads(1)\nsys.argv = sys.argv[1:]\n"
                      "runpy.run_path(sys.argv[0], run_name='__main__')\n")
def run(out, *extra, timeout=None):
    cmd = [sys.executable, wrap, os.path.join(H, "train.py"), g, out, "--fold", "-1", "--seed", "3", "--steps", "16",
           "--no-embed", *extra]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        pass
for d in ("p0", "p2", "pr"):
    subprocess.run(["rm", "-rf", os.path.join(w, d)])
run(os.path.join(w, "p0"), "--workers", "0")
run(os.path.join(w, "p2"), "--workers", "2")
run(os.path.join(w, "pr"), "--workers", "2", "--ckpt-minutes", "0", timeout=12)
run(os.path.join(w, "pr"), "--workers", "2", "--ckpt-minutes", "0")
ld = lambda d: torch.load(os.path.join(w, d, "final.pt"), weights_only=False)["model"]
a, b, c = ld("p0"), ld("p2"), ld("pr")
d1 = max(float((a[k] - b[k]).abs().max()) for k in a)
d2 = max(float((a[k] - c[k]).abs().max()) for k in a)
import json
res = json.load(open(os.path.join(w, "pr", "run.json"))).get("resumed_at")
print(f"workers 0 vs 2: {d1}; resumed run (resumed at {res}) vs uninterrupted: {d2}")
print("PASS" if d1 == 0 and d2 == 0 and res else "FAIL")
