"""Stage 0, task T1: B0 cells and random-embedding feature sets (no decision pending for either).

python -I features_t1_base.py EXPORT_DIR LABELS.parquet OUT_DIR
Runs on the Mac mini. Reads the public Teacher export and the T1 label table; writes
- OUT_DIR/t1-crash-b0.parquet: the label table plus b0_cell (Test 2's rule, 09-demo/test2/features.py): a segment's
  road class, or an intersection's highest incident street class, joined with the area type of the containing
  tract by population density, with Test 2's fixed cut points (under 1,000, 1,000 to 5,000, over 5,000 people per
  square kilometer). Tract population and area come from the export's census_tract table (population is an input,
  not a task variable).
- OUT_DIR/random-s{1..5}.parquet: eid plus 256 values from a standard normal distribution per unit, one draw per
  seed. The random baseline carries no information, so it shows the head's floor.
Writes no label into any feature file.
"""
import json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

CLASS_RANK = {c: i for i, c in enumerate(["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
                                          "residential", "living_street", "service", "track", "unknown"])}
CUTS = (1000.0, 5000.0)


def to3310(g):
    x = shapely.get_x(shapely.centroid(g))
    if np.nanmax(np.abs(x)) <= 180:
        tf = Transformer.from_crs(4326, 3310, always_xy=True)
        g = shapely.transform(g, lambda a: np.c_[tf.transform(a[:, 0], a[:, 1])])
    return g


def main():
    export, labels, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    T = os.path.join(export, "teacher")
    U = pd.read_parquet(labels)
    nodes = pq.read_table(os.path.join(T, "nodes.parquet"), columns=["eid", "urn"]).to_pandas()
    U = U.merge(nodes, on="eid", how="left")
    seg = pq.read_table(os.path.join(T, "attributes", "road_segment.parquet"),
                        columns=["urn", "road_classification", "from_node", "to_node", "geom_wkb_hex"]).to_pandas()
    nod = pq.read_table(os.path.join(T, "attributes", "intersection_node.parquet"), columns=["urn", "geom_wkb_hex"]).to_pandas()
    tr = pq.read_table(os.path.join(T, "attributes", "census_tract.parquet"), columns=["population", "geom_wkb_hex"]).to_pandas()
    tg = to3310(shapely.from_wkb(tr.geom_wkb_hex.to_numpy(object)))
    dens = tr.population.astype(float).to_numpy() / (shapely.area(tg) / 1e6)
    # Containing tract of each unit's centroid (segments) or point (intersections).
    geo = pd.concat([seg[["urn", "geom_wkb_hex"]], nod[["urn", "geom_wkb_hex"]]]).drop_duplicates("urn").set_index("urn")
    g = to3310(shapely.from_wkb(geo.loc[U.urn, "geom_wkb_hex"].to_numpy(object)))
    pts = shapely.centroid(g)
    tree = shapely.STRtree(tg)
    pi, ti = tree.query(pts, predicate="within")
    d = np.full(len(U), np.nan); d[pi] = dens[ti]
    area = np.where(np.isnan(d), "unknown", np.where(d < CUTS[0], "low", np.where(d < CUTS[1], "mid", "high")))
    # Class: a segment's own road class; an intersection's highest incident class (lowest rank).
    cls_of = seg.set_index("urn").road_classification.fillna("unknown")
    inc = pd.concat([seg[["urn", "from_node"]].rename(columns={"from_node": "node"}),
                     seg[["urn", "to_node"]].rename(columns={"to_node": "node"})])
    inc["r"] = inc.urn.map(cls_of).map(CLASS_RANK).fillna(CLASS_RANK["unknown"])
    top = inc.groupby("node").r.min().map({v: k for k, v in CLASS_RANK.items()})
    cls = np.where(U.unit.values == "segment", U.urn.map(cls_of).fillna("unknown").values,
                   U.urn.map(top).fillna("unknown").values)
    U["b0_cell"] = pd.Series(cls).astype(str).values + "|" + area
    U.drop(columns=["urn"]).to_parquet(os.path.join(out, "t1-crash-b0.parquet"), index=False)
    for s in range(1, 6):
        r = np.random.default_rng([20261218, s]).standard_normal((len(U), 256)).astype(np.float32)
        f = pd.DataFrame(r, columns=[f"r{i}" for i in range(256)]); f.insert(0, "eid", U.eid.values)
        f.to_parquet(os.path.join(out, f"random-s{s}.parquet"), index=False)
    print(json.dumps({"units": int(len(U)), "area_type": pd.Series(area).value_counts().to_dict(),
                      "b0_cells": int(U.b0_cell.nunique()), "top_cells": U.b0_cell.value_counts().head(12).to_dict()}))


if __name__ == "__main__":
    main()
