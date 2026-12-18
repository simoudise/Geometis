"""Compare two OSMGraphCLIP dataset folders file by file: every .npz array (exact equality and largest absolute
difference) and every other file's bytes. python check_same.py AUTHORS_DIR FAST_DIR"""
import hashlib, os, sys
import numpy as np
a, b = sys.argv[1], sys.argv[2]
fa = sorted(os.path.relpath(os.path.join(r, f), a) for r, _, fs in os.walk(a) for f in fs)
fb = sorted(os.path.relpath(os.path.join(r, f), b) for r, _, fs in os.walk(b) for f in fs)
print("files only in authors' output:", sorted(set(fa) - set(fb))[:10])
print("files only in fast output:", sorted(set(fb) - set(fa))[:10])
worst, unequal = 0.0, []
for f in sorted(set(fa) & set(fb)):
    pa, pb = os.path.join(a, f), os.path.join(b, f)
    if f.endswith(".npz"):
        za, zb = np.load(pa, allow_pickle=True), np.load(pb, allow_pickle=True)
        for k in za.files:
            x, y = za[k], zb[k] if k in zb.files else None
            if y is None or x.shape != y.shape:
                unequal.append(f"{f}:{k} shape"); continue
            if x.dtype.kind in "fc":
                d = float(np.nanmax(np.abs(x - y))) if x.size else 0.0
                worst = max(worst, d)
                if not np.array_equal(x, y, equal_nan=True):
                    unequal.append(f"{f}:{k} max diff {d:.2e}")
            elif not np.array_equal(x, y):
                unequal.append(f"{f}:{k} values")
    elif hashlib.md5(open(pa, "rb").read()).digest() != hashlib.md5(open(pb, "rb").read()).digest():
        unequal.append(f"{f} bytes")
print("compared", len(set(fa) & set(fb)), "files; unequal:", len(unequal), "; largest float difference", worst)
for u in unequal[:30]:
    print("  ", u)
