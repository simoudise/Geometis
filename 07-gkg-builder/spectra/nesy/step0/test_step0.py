"""Tests on made-up data. Run: python test_step0.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "train")]
import r5_score as S
import r5_units as R
from eval_t1 import b0, capture
from labels_by_type import join
from twins_check import table

rng = np.random.default_rng(1)
n = 6000
U = pd.DataFrame({"urn": [f"u{i}" for i in range(n)], "unit": np.where(np.arange(n) < 4000, "segment", "intersection")})
U["length_m"] = np.where(U.unit == "segment", rng.uniform(30, 300, n), np.nan)
U["b0_cell"] = [f"{a}|{b}" for a, b in zip(rng.choice(["primary", "residential", "trunk"], n, p=[.4, .59, .01]), rng.choice(["low", "high"], n))]
U["block"] = [f"b{i}" for i in rng.integers(0, 150, n)]
code = U.block.str[1:].astype(int)
for f in range(5):
    U[f"role_{f}"] = np.where(code % 5 == f, 2, np.where(code % 5 == (f + 1) % 5, 1, 0)); U[f"cv_{f}"] = (code // 5) % 5
u = U[["urn", "unit"]].assign(ped_group=rng.choice(["austin_full", "austin_part"], n), bike_group="none", bike_f=1.0)
u["ped_f"] = np.where(u.ped_group == "austin_full", rng.choice([1.0, 4.0], n), 1.0)
e = np.where(U.unit == "segment", U.length_m / 1000, .15)
U["y_ped"] = rng.poisson(e * 3 * np.where(u.ped_group == "austin_full", u.ped_f / 2.5, 1))      # both groups have the same mean, as the label assumes
U["y_bike"], U["y_other"] = rng.poisson(e), rng.poisson(e * 4)
U["y"] = U.y_ped + U.y_bike + U.y_other
facts = pd.DataFrame({"rule": "RR-01", "urn": u.urn[(u.ped_f == 4) & (U.unit == "segment")]})
res = S.score(U, [u, u], [facts, facts], b=200)

# 1. B0 here equals eval_t1's B0, fallbacks included; capture equals eval_t1's
seg = U[U.unit == "segment"]; a, b = seg[seg.b0_cell != "trunk|low"], seg
assert np.allclose(S.predict(a, b, False).sum(axis=1), b0(a, b))
mu = rng.random(len(seg)) * seg.length_m.to_numpy(); assert np.isclose(S.capture(seg, seg.y.to_numpy(float), mu), capture(seg.y.to_numpy(float), mu, seg.length_m.to_numpy()))
S.check_b0(U)
k = seg.reset_index(drop=True); o = rng.permutation(len(k)); m = S.predict(k, k, False).sum(axis=1).to_numpy()      # ties: the row order must not matter
assert np.isclose(S.capture(k, k.y.to_numpy(float), m), S.capture(k.iloc[o], k.y.to_numpy(float)[o], m[o]))
# 2. the label keeps every cell's total on the units that set the rates
D = U.merge(u, on=["urn", "unit"]); d = D[D.unit == "segment"]
p = S.predict(d, d, True).ped.to_numpy(); e = pd.DataFrame({"c": d.b0_cell.to_numpy(), "g": d.ped_group.to_numpy(), "p": p, "q": S.predict(d, d, False).ped.to_numpy()}).groupby(["c", "g"]).sum()
assert np.allclose(e.p, e.q)
# 3. where the rule is right, the label beats B0 and its ratio is near 1, while B0's is far above 1
s = pd.DataFrame(res["scores"]).groupby(["type", "label"]).deviance.sum()
assert s["ped", "R5"] < s["ped", "B0"] and s["all", "R5"] < s["all", "B0"] and np.isclose(s["other", "R5"], s["other", "B0"])
o = res["observed_over_expected"]; assert abs(o["RR-01 fires R5"]["ratio"] - 1) < .1 < o["RR-01 fires B0"]["ratio"] - 1
# 4. the labels of a fold's held-out and buffer units do not change its scores
V = U.copy(); m = V.role_0 != 0; V.loc[m, ["y_ped", "y_bike", "y_other", "y"]] = 999
x, z = S.cross_fit(U.merge(u), 0), S.cross_fit(V.merge(u), 0); assert x.equals(z)
# 5. groups and values
st = pd.DataFrame({"eid": range(6), "lanes": [2, np.nan, 2, 4, np.nan, 1], "oneway": pd.array([True, True, False, None, False, False], dtype="boolean")})
nd = pd.DataFrame({"eid": [10, 11, 12, 13], "legs": [4, 3, 2, 3], "major_lanes": [2, 1, 2, np.nan], "hsm": [True, False, False, False]})
fx = pd.DataFrame([("RR-04", 0, .24), ("RR-02", 0, 1.91), ("RR-09", 0, .4), ("RR-11", 0, 1.26), ("RR-01", 2, 1.51), ("RR-10", 2, 1.36), ("RR-01m", 3, 3.43), ("RR-02", 3, 1.91), ("RC-01", 10, 4.15), ("RC-02", 10, 1.35), ("RR-05", 10, 1.45), ("RR-05", 12, 1.45)], columns=["rule", "eid", "value"])
g = R.values(R.groups(st, nd), fx).set_index("eid")
assert g.ped_group.tolist() == ["austin_full", "austin_full", "austin_full", "austin_part", "austin_part", "austin_full", "hsm", "austin_node", "none", "none"]
assert g.bike_group.tolist() == ["one_way", "none", "two_lane"] + ["none"] * 7
assert np.allclose(g.ped_f, [.24 * 1.91, 1, 1.51, 1.91, 1, 1, 4.15 * 1.35, 1, 1, 1]) and np.allclose(g.bike_f, [.4 * 1.26, 1, 1.36] + [1] * 7)
# 6. crash types must add up; twins
t = join(pd.DataFrame({"urn": ["a", "b"], "unit": ["segment", "intersection"], "y": [3, 0]}), pd.DataFrame({"urn": ["a"], "at_node": [False], "y_ped": [1], "y_bike": [1], "y_other": [1]}))
assert t[["y_ped", "y_bike", "y_other"]].to_numpy().tolist() == [[1, 1, 1], [0, 0, 0]]
try:
    join(pd.DataFrame({"urn": ["a"], "unit": ["segment"], "y": [4]}), pd.DataFrame({"urn": ["a"], "at_node": [False], "y_ped": [1], "y_bike": [1], "y_other": [1]})); raise AssertionError("no stop")
except SystemExit:
    pass
w = table(pd.DataFrame({"rule": ["RR-01m"] * 3, "urn": ["a", "b", "c"]}), pd.DataFrame({"urn": ["a", "b", "c"], "oneway": [True, False, None]}))
assert w["RR-01m"] == {"units": 3, "one-way": 1, "two-way": 1, "no tag there either": 1}
full = pd.concat([pd.DataFrame({"rule": x, "urn": U.urn[:5]}) for gs in R.GROUPS.values() for rs in gs.values() for x in rs])
S.check_units(U, [u], [full])
for bad_u, bad_f in ((u.assign(ped_group="austin"), full), (u, full[full.rule != "RR-05"]), (u, full.assign(urn="zz")), (u.iloc[1:], full)):
    try:
        S.check_units(U, [bad_u], [bad_f]); raise AssertionError("no stop")
    except SystemExit:
        pass
print("all tests pass")
