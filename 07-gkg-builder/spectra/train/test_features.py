"""Feature checks (code review defect 1; v20 M3: position never enters the encoder).

python -I test_features.py EXPORT_GRAPH_DIR SPEC_MD [OUT_JSON]

1. ENTER in gkgraph.py equals the "enter" lists of the export specification, appendix C, minus the columns that
   Evangelos later removed (gkgraph.REMOVED_BY_DECISION; register version 19) (geom excluded; it enters
   as the shape block, which carries no absolute position).
2. No auxiliary property key that was read matches a coordinate, identifier or date pattern.
3. No input column is a stand-in for position: for every entity type, every input column's absolute correlation with
   the entity's x and with its y (EPSG:3310) must stay below 0.9. A column above 0.9 fails the test and is listed.
Writes the feature manifest (what entered, per type) to OUT_JSON for the verification chat.
"""
import json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gkgraph as GG


def spec_enter(spec_path):
    s = open(spec_path).read()
    c = s[s.index("## Appendix C"):]
    out = {}
    for m in re.finditer(r"^- \*\*([a-z_]+)\*\*: (.*)$", c, re.M):
        e = re.search(r"enter: ([^.]*)\.", m.group(2))
        if e:
            out[m.group(1)] = [x.strip() for x in e.group(1).split(",") if x.strip() and x.strip() != "geom"]
    return out


def main():
    graph, spec = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None
    fails = []
    se = spec_enter(spec)
    for t, cols in se.items():
        cols = [c for c in cols if c not in GG.REMOVED_BY_DECISION]
        if t in GG.ENTER and sorted(GG.ENTER[t]) != sorted(cols):
            fails.append(f"ENTER[{t}] differs from the specification: code {sorted(GG.ENTER[t])} spec {sorted(cols)}")
    G = GG.GKGraph(graph, verbose=False)
    for t, m in G.feature_manifest.items():
        for k, c in m.get("props", {}).items():
            if GG.DENY_KEY.search(str(k)) and not c.startswith("denied"):
                fails.append(f"{t}: denied key read: {k}")
    # Every property key that the manifest says entered must carry information in the matrix (job 552 found keys
    # classified as entering whose columns came out empty because of an index mismatch).
    for t, m in G.feature_manifest.items():
        if "props" not in m or t not in G.group_slices:
            continue
        ix, mat = G.feat[t]
        for k, c in m["props"].items():
            if c in ("numeric", "categorical", "time of day (hours)"):
                a, b = G.group_slices[t].get(k, (0, 0))
                if b <= a or not np.any(mat[:len(ix), a:b]):
                    fails.append(f"{t}: key {k} ({c}) entered but its columns are empty")
    worst = []
    for t, (ix, mat) in G.feat.items():
        ok = np.isfinite(G.xy[ix, 0])
        if ok.sum() < 30 or mat.shape[1] == 0:
            continue
        X = mat[:len(ix)][ok]
        for axis in (0, 1):
            p = G.xy[ix[ok], axis]
            sd = X.std(0)
            good = sd > 0
            if not good.any():
                continue
            if not np.isfinite(X).all():
                fails.append(f"{t}: non-finite input values")
                break
            with np.errstate(invalid="ignore", divide="ignore"):
                r = np.abs(np.corrcoef(np.c_[X[:, good], p].T)[-1, :-1])
            if not np.isfinite(r).any():
                continue            # every position value equal (for example all weather values at one station)
            j = int(np.nanargmax(r)); rmax = float(np.nanmax(r))
            worst.append((rmax, t, "xy"[axis], int(np.where(good)[0][j])))
            if rmax >= 0.9:
                fails.append(f"{t}: input column {int(np.where(good)[0][j])} correlates with {'xy'[axis]} at {rmax:.3f}")
    worst.sort(reverse=True)
    res = {"fails": fails, "top_position_correlations": worst[:15], "manifest": G.feature_manifest}
    if out:
        json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps({"fails": fails, "top_position_correlations": worst[:8]}, default=str, indent=1))
    print("PASS" if not fails else "FAIL")
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
