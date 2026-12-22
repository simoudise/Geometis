"""Checks the Dec 22 design switches against the code before them (commit 887fd95).

python -I test_design_switch.py EXPORT_DIR OLD_CODE_DIR WORK_DIR
1. With the zero-gradient change turned off (SPECTRA_TEST_NO_ZERO_GRAD=1), --design original and --design accelerated
   give bit-identical final models to the old code: the two switches reproduce the two old designs.
2. With the change on, the accelerated model differs (the change has an effect) and stays finite.
3. --design anchors-only and --design tile-only run and differ from both presets.
PASS: all three hold. Uses the smoke-test fold (-1), 6 steps, 0 workers, seed 3.
"""
import os, subprocess, sys
import torch

E, OLD, W = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))


def run(code, design, out, env_extra=None):
    # One arithmetic thread: multithreaded sums on the processor are not bit-reproducible (as in test_prefetch.py).
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", **(env_extra or {}))
    r = subprocess.run([sys.executable, "-I", os.path.join(code, "train.py"), E, out, "--fold", "-1", "--seed", "3",
                        "--steps", "6", "--no-embed", "--workers", "0", "--design", design],
                       env=env, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(f"FAIL: {code} {design} exit {r.returncode}")
    return torch.load(os.path.join(out, "final.pt"), map_location="cpu")


def sd(m):
    return m["model"] if isinstance(m, dict) and "model" in m else m


def diff(a, b):
    a, b = sd(a), sd(b)
    return max(float((a[k].double() - b[k].double()).abs().max()) for k in a)


ok = True
off = {"SPECTRA_TEST_NO_ZERO_GRAD": "1"}
for d in ("original", "accelerated"):
    x = diff(run(OLD, d, f"{W}/old-{d}"), run(HERE, d, f"{W}/new-{d}", off))
    print(f"{d}: old code vs switches (zero-gradient change off): {x}"); ok &= x == 0.0
acc_on = run(HERE, "accelerated", f"{W}/new-acc-on")
x = diff(acc_on, run(HERE, "accelerated", f"{W}/new-acc-off2", off))
fin = all(torch.isfinite(v).all() for v in sd(acc_on).values() if v.is_floating_point())
print(f"accelerated: zero-gradient change on vs off: {x}; finite: {fin}"); ok &= x > 0 and fin
for d in ("anchors-only", "tile-only"):
    m = run(HERE, d, f"{W}/new-{d}")
    a, b = diff(m, run(HERE, "original", f"{W}/new-orig-on")), diff(m, acc_on)
    print(f"{d}: vs original {a}, vs accelerated {b}"); ok &= a > 0 and b > 0
print("PASS" if ok else "FAIL")
