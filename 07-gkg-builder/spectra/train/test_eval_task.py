"""Synthetic test of eval_task.py for t2 (squared error) and t5 (Poisson) with B0 and a feature set."""
import json, os, subprocess, sys, tempfile
import numpy as np
import pandas as pd

def run(task, feats, d, L):
    out = os.path.join(d, f"{task}-{os.path.basename(feats)}.json")
    r = subprocess.run([sys.executable, "eval_task.py", task, L, feats, out, "--fold", "0", "--seed", "1", "--trials", "2"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    again = subprocess.run([sys.executable, "eval_task.py", task, L, feats, out, "--fold", "0", "--seed", "1"], capture_output=True, text=True)
    assert again.returncode != 0          # held-out labels are read once
    return json.load(open(out))

def main():
    rng = np.random.default_rng(0); d = tempfile.mkdtemp(); n = 1500
    x = rng.normal(size=n); blk = rng.integers(0, 30, n)
    base = pd.DataFrame({"block": blk.astype(str), "role_0": np.where(blk % 5 == 0, 2, np.where(blk % 7 == 0, -2, 0)),
                         "cv_0": np.where(blk % 5 == 0, -1, blk % 5)})
    base.loc[base.role_0 != 0, "cv_0"] = -1
    t2 = base.assign(y=2 + x + rng.normal(scale=0.3, size=n), b0_cell="a"); t2.to_parquet(f"{d}/t2.parquet")
    t5 = base.assign(y=rng.poisson(np.exp(0.5 * x)), log_dist_m=rng.uniform(4, 8, n)); t5.to_parquet(f"{d}/t5.parquet")
    F = pd.DataFrame({"row_id": np.arange(n), "f": x}); F.to_parquet(f"{d}/f.parquet")
    for task in ("t2", "t5"):
        b = run(task, "B0", d, f"{d}/{task}.parquet"); m = run(task, f"{d}/f.parquet", d, f"{d}/{task}.parquet")
        assert m["sum_loss"] < b["sum_loss"], (task, m["sum_loss"], b["sum_loss"])
        assert b["n_held"] == int((base.role_0 == 2).sum())
    print("test_eval_task PASS")

if __name__ == "__main__":
    main()
