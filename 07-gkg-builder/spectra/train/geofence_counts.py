"""Candidate geofences for a district-scale SPECTRA pilot: counts only, for Evangelos's choice (Dec 21 request).

python -I geofence_counts.py EXPORT_DIR FOLD_FILE LABELS_PARQUET MATCH_PARQUET OUT_JSON
Runs on the Mac mini (the crash labels are Tier R and stay there). Writes counts only.

A candidate is a longitude-latitude rectangle. Its geofence is the union of the census tracts whose centroid falls
inside the rectangle, so every tract keeps its fold from the fold file (folds are dealt by tract). For each
candidate and for the whole city the script counts: tracts per fold and area; positioned entities in the Teacher and
Common graphs, by type; 1 km blocks and 2 km squares (the accelerated design takes one step per 2 km square per
epoch, so the 2 km squares set the cost of an epoch); injury crashes 2024-2025 and 2022-2023 on scored segments and
intersections, by fold and stratum; Teacher entities with a Common match, by kind.
Rectangles are a first cut for comparison; the chosen geofence can follow neighborhood boundaries instead.
"""
import json, os, sys
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import folds as FD

CANDIDATES = {   # (west, south, east, north), degrees
    "A_financial_district": (-122.4060, 37.7880, -122.3900, 37.7990),
    "B_downtown": (-122.4250, 37.7700, -122.3870, 37.8000),
    "C_northeast": (-122.4300, 37.7480, -122.3800, 37.8120),
    "D_eastern_half": (-122.4400, 37.7000, -122.3500, 37.8200),
}


def main():
    export, fold_file, labels, match, out = sys.argv[1:6]
    fo = pd.read_csv(fold_file, dtype={"geoid": str})
    fold_of = dict(zip(fo.geoid, fo.fold.astype(int)))
    tracts, _ = FD.load_tracts(os.path.join(export, "teacher"))
    gids = np.array(sorted(tracts)); polys = np.array([tracts[g] for g in gids], dtype=object)
    cx, cy = Transformer.from_crs(3310, 4326, always_xy=True).transform(
        shapely.get_x(shapely.centroid(polys)), shapely.get_y(shapely.centroid(polys)))
    sel = {"city": np.ones(len(gids), bool)}
    for c, (w, s, e, n) in CANDIDATES.items():
        sel[c] = (cx >= w) & (cx <= e) & (cy >= s) & (cy <= n)
    tfold = np.array([fold_of.get(g, -1) for g in gids])
    res = {c: {"tracts": int(m.sum()),
               "tracts_by_fold": {str(f): int((m & (tfold == f)).sum()) for f in range(-1, 5)},
               "area_km2": round(float(sum(p.area for p in polys[m])) / 1e6, 2)} for c, m in sel.items()}
    tree = shapely.STRtree(list(polys))

    def tract_index(G):
        ok = np.where(np.isfinite(G.xy[:, 0]))[0]
        q = tree.query(shapely.points(G.xy[ok]), predicate="within")
        t = np.full(G.N, -1, np.int64); t[ok[q[0]]] = q[1]
        return t

    for gname in ("teacher", "common"):
        G = GKGraph(os.path.join(export, gname), verbose=False)
        t = tract_index(G)
        names = np.array(G.type_names, dtype=object)
        for c, m in sel.items():
            inside = (t >= 0) & m[np.maximum(t, 0)]
            ty = pd.Series(names[G.ntype[inside]]).value_counts()
            r = res[c].setdefault(gname, {})
            r["positioned_entities"] = int(inside.sum())
            r["blocks_1km"] = int(len(np.unique(np.floor(G.xy[inside] / 1000).astype(np.int64), axis=0)))
            r["squares_2km"] = int(len(np.unique(np.floor(G.xy[inside] / 2000).astype(np.int64), axis=0)))
            r["by_type"] = {k: int(v) for k, v in ty.items()}
            if c == "city":
                r["all_entities"] = int(G.N)
                r["positionless_entities"] = int((~np.isfinite(G.xy[:, 0])).sum())
                r["outside_every_tract"] = int((np.isfinite(G.xy[:, 0]) & (t < 0)).sum())
        if gname == "teacher":
            L = pd.read_parquet(labels, columns=["eid", "unit", "stratum", "y", "y_past"])
            lt = t[G.lookup[L.eid.to_numpy()]]
            L["fold"] = np.where(lt >= 0, tfold[np.maximum(lt, 0)], -2)
            M = pd.read_parquet(match, columns=["teacher_eid", "kind"])
            mt = t[G.lookup[M.teacher_eid.to_numpy()]]
            for c, m in sel.items():
                li = (lt >= 0) & m[np.maximum(lt, 0)]
                Li = L[li]
                res[c]["crashes"] = {
                    "units": {k: int(v) for k, v in Li.unit.value_counts().items()},
                    "y_2024_2025": int(Li.y.sum()), "y_2022_2023": int(Li.y_past.sum()),
                    "y_2024_2025_by_fold": {str(k): int(v) for k, v in Li.groupby("fold").y.sum().items()},
                    "y_2024_2025_by_stratum": {k: int(v) for k, v in Li.groupby("stratum").y.sum().items()}}
                mi = (mt >= 0) & m[np.maximum(mt, 0)]
                res[c]["matched_teacher_entities_by_kind"] = {k: int(v) for k, v in M[mi].kind.value_counts().items()}
        del G
    json.dump({"candidates": CANDIDATES, "results": res}, open(out, "w"), indent=1)
    for c, r in res.items():
        T, C, K = r["teacher"], r["common"], r["crashes"]
        print(json.dumps({"candidate": c, "tracts": r["tracts"], "tracts_by_fold": r["tracts_by_fold"],
                          "area_km2": r["area_km2"], "teacher_entities": T["positioned_entities"],
                          "common_entities": C["positioned_entities"], "squares_2km": T["squares_2km"],
                          "blocks_1km": T["blocks_1km"], "crashes_2024_2025": K["y_2024_2025"],
                          "crashes_by_fold": K["y_2024_2025_by_fold"],
                          "curb": {k: v for k, v in T["by_type"].items() if "curb" in k},
                          "matched": sum(r["matched_teacher_entities_by_kind"].values())}))


if __name__ == "__main__":
    main()
