"""match.py test on a small synthetic pair of exports (no real data): segments match on GERS id and fractions
within 1 m, intersections on connector id or a single node within 1 m, other types on URN and class, pedestrian
entities left out. python -I test_match.py"""
import os, sys, json, subprocess
import numpy as np, pandas as pd, shapely
H = os.path.dirname(os.path.abspath(__file__))
base, out = "/tmp/test-match", "/tmp/test-match-out"
subprocess.run(["rm", "-rf", base, out])
for g, off in (("teacher", 0), ("common", 100000)):
    A = f"{base}/{g}/attributes"; os.makedirs(A)
    seg = pd.DataFrame({"eid": np.arange(10) + off, "gers_id": [f"g{i//2}" for i in range(10)],
                        "gers_from_frac": [0, 0.5] * 5, "gers_to_frac": [0.5, 1.0] * 5, "length_m": 100.0})
    if g == "common":
        seg.loc[3, "gers_from_frac"] = 0.6            # 10 m off: must not match
    seg.to_parquet(f"{A}/road_segment.parquet")
    pts = shapely.points(np.c_[-122.4 + np.arange(6) * 0.001, np.full(6, 37.77)])
    pd.DataFrame({"eid": np.arange(20, 26) + off, "connector_id": ["c0", "c1", "c2", None, None, "c5"],
                  "geom_wkb_hex": shapely.to_wkb(pts, hex=True)}).to_parquet(f"{A}/intersection_node.parquet")
    pd.DataFrame({"eid": [30 + off, 31 + off]}).to_parquet(f"{A}/pedestrian_edge.parquet")
    pd.DataFrame({"eid": list(seg.eid) + list(np.arange(20, 26) + off) + [30 + off, 31 + off, 40 + off, 41 + off],
                  "uko_class": ["uko:RoadSegment"] * 10 + ["uko:IntersectionNode"] * 6 + ["uko:PedestrianEdge"] * 2 + ["uko:Place"] * 2,
                  "src": None, "urn": [f"s{i}" for i in range(10)] + [f"n{i}" for i in range(6)] +
                  ["p0", "p1", "pl0", "pl1" if g == "teacher" else "plX"]}).to_parquet(f"{base}/{g}/nodes.parquet")
subprocess.run([sys.executable, "-I", os.path.join(H, "match.py"), base, out], check=True, capture_output=True)
r = json.load(open(f"{out}/match-report.json"))
ok = (r["road_segment"]["matched"] == 9 and r["intersection_node"]["matched"] == 6 and r["uko:Place"]["matched"] == 1
      and r["pedestrian_left_out"] == 2 and "uko:PedestrianEdge" not in r)
print(json.dumps(r)); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
