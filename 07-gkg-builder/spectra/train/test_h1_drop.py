"""Checks the H1 removal switch --h1-drop-curb (register v27 screen).

python -I test_h1_drop.py EXPORT_DIR OLD_CODE_DIR WORK_DIR
1. Masks: with the switch, every group of the six curb-regulation types is hidden in both views of a
   form-versus-function pair; every other type keeps exactly its old masks.
2. Without the switch, the final model is bit-identical to the old code (commit 887fd95), zero-gradient change off.
3. With the switch, the run finishes, stays finite, and differs from the run without it when the export has curb types.
"""
import os, subprocess, sys
import torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import views as VW
from gkgraph import GKGraph

E, OLD, W = sys.argv[1:4]
ok = True
G = GKGraph(E, verbose=False)
roles = VW.roles_for(G)
A0, B0 = VW.ff_masks(G, roles); A1, B1 = VW.ff_masks(G, VW.drop_curb_regulations(roles))
curb = [t for t in roles if t in VW.CURB_REGULATION_TYPES]
for t in roles:
    if t in VW.CURB_REGULATION_TYPES:
        good = set(roles[t]) <= A1[t] and set(roles[t]) <= B1[t]
    else:
        good = A1[t] == A0[t] and B1[t] == B0[t]
    if not good:
        ok = False; print("FAIL masks", t)
print("mask check:", "PASS" if ok else "FAIL", "curb types in export:", curb)


def run(code, out, extra=()):
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", SPECTRA_TEST_NO_ZERO_GRAD="1")
    r = subprocess.run([sys.executable, "-I", os.path.join(code, "train.py"), E, out, "--fold", "-1", "--seed", "3",
                        "--steps", "6", "--no-embed", "--workers", "0", "--design", "accelerated", *extra],
                       env=env, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(f"FAIL: {code} exit {r.returncode}")
    m = torch.load(os.path.join(out, "final.pt"), map_location="cpu")
    return m["model"] if isinstance(m, dict) and "model" in m else m


def diff(a, b):
    return max(float((a[k].double() - b[k].double()).abs().max()) for k in a)


# Register v30 unit checks: meter statistics are found by their variable column; single-entity drops zero only the
# flagged rows' feature columns, keep the shape block, and leave the batch they came from unchanged.
import numpy as np, types as _T
fakeG = _T.SimpleNamespace(N=6, feat={"value/place_statistic": (np.array([1, 2, 4]),
          np.array([[0.5, 1, 0, 0], [0.7, 0, 1, 0], [0.9, 0, 0, 1], [0, 0, 0, 0]], np.float32))},   # last row: gkgraph's padding row
          feature_manifest={"value/place_statistic": {"value_and_variable": ["VAR_A", "VAR_METERED_CURB_SHARE",
                                                                             "VAR_MEDIAN_WEEKDAY_NOON_METER_RATE"]}},
          group_slices={"value/place_statistic": {"value": (0, 1), "variable": (1, 4)}}, shape=np.zeros((6, 2), np.float32))
d = VW.meter_statistic_entities(fakeG)
okm = d.tolist() == [False, False, True, False, True, False]
x = torch.arange(12, dtype=torch.float32).reshape(3, 4) + 1      # 2 feature columns + 2 shape columns
HBf = _T.SimpleNamespace(nodes=np.array([2, 3, 4]), types={"value/place_statistic": (torch.tensor([0, 1, 2]), x)})
z = VW.drop_entity_features(HBf, fakeG, d)["value/place_statistic"][1]
want = x.clone(); want[[0, 2], :2] = 0
okz = torch.equal(z, want) and torch.equal(HBf.types["value/place_statistic"][1], torch.arange(12, dtype=torch.float32).reshape(3, 4) + 1)
print("meter unit checks:", "PASS" if okm and okz else "FAIL")
ok = ok and okm and okz

old = run(OLD, f"{W}/old"); off = run(HERE, f"{W}/off"); on = run(HERE, f"{W}/on", ["--h1-drop-curb"])
onm = run(HERE, f"{W}/onm", ["--h1-drop-curb", "--h1-drop-meters"])
meters = any(t in roles for t in VW.METER_TYPES) or VW.meter_statistic_entities(G).any()
dm = diff(on, onm)
print(f"meters on vs curb only: {dm:.3g} (want 0 when the export has no meter entities, > 0 otherwise; meters present: {meters})")
ok = ok and ((dm > 0) if meters else (dm == 0.0))
d0, d1 = diff(old, off), diff(off, on)
fin = all(torch.isfinite(v).all() for v in on.values() if v.is_floating_point())
print(f"switch off vs old code: {d0:.3g} (want 0)"); print(f"switch on vs off: {d1:.3g} (want > 0 when curb types exist)")
ok = ok and d0 == 0.0 and fin and (d1 > 0 or not curb)
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
