"""Per-fold training areas for SPECTRA (code review defect 2; evaluation rules of December 12, 2026: "All three
models ... train per fold on source entities only, with the 1 km buffer and the crossing edges cut").

Folds are the five spatial folds of the December 7, 2026 San Francisco baseline (analysis/baseline_sf/models.py on
branch ontology-audit): tracts are clustered into 20 blocks by k-means on their centroids (seed 20261207), and the
blocks are dealt to 5 folds by rng.permutation(np.arange(20) % 5) with the same seed. make_fold_file() reruns that
code once on the Mac mini and writes geoid -> block -> fold; every later step reads that file, and its SHA-256 goes
into the test plan change log before any training (stage 0).

Entity roles in fold f:
- held: the entity's position (centroid, EPSG:3310) lies inside a census tract of fold f;
- buffer: not held, and within buffer_m (1,000 m) of the union of fold f's tracts;
- source: everything else, including entities with no position (individuals, routes, agencies, calendars).
Training keeps source entities only and cuts every edge that touches a held or buffer entity (GKGraph.restrict).

Known gaps, flagged for the verification chat rather than papered over:
- Entities without a position stay in the source set. Their attributes are city-wide aggregates (for example a
  route's trips per service day counts trips through the held-out area). Their edges into the held-out area are cut.
- Area entities (tracts, walksheds, neighborhoods) are placed by their centroid.
"""
import hashlib
import os

import numpy as np
import pandas as pd

SEED = 20261207
SOURCE, BUFFER, HELD = 0, 1, 2


def make_fold_file(features_parquet, out_csv):
    """Rerun the December 7 fold assignment (same code as analysis/baseline_sf/models.py) and write it."""
    from sklearn.cluster import KMeans
    df = pd.read_parquet(features_parquet, columns=["geoid", "tx", "ty"])
    df = df[df.geoid.notna()].reset_index(drop=True)
    tr = df.groupby("geoid")[["tx", "ty"]].first()
    km = KMeans(n_clusters=20, n_init=10, random_state=SEED).fit(tr[["tx", "ty"]].to_numpy())
    rng = np.random.default_rng(SEED)
    fold_of_block = dict(zip(range(20), rng.permutation(np.arange(20) % 5)))
    out = pd.DataFrame({"geoid": tr.index.astype(str), "block": km.labels_})
    out["fold"] = out.block.map(fold_of_block)
    out.sort_values("geoid").to_csv(out_csv, index=False)
    return hashlib.sha256(open(out_csv, "rb").read()).hexdigest()


def load_tracts(export_dir):
    """geoid -> tract polygon in EPSG:3310, from the export's census_tract attribute table."""
    import pyarrow.parquet as pq
    import shapely
    from pyproj import Transformer
    t = pq.read_table(os.path.join(export_dir, "attributes", "census_tract.parquet")).to_pandas()
    geo = next(c for c in t.columns if c.endswith("_wkb_hex"))
    g = shapely.from_wkb(t[geo].to_numpy(object))
    x = shapely.get_x(shapely.centroid(g))
    if np.nanmax(np.abs(x)) <= 180:
        tf = Transformer.from_crs(4326, 3310, always_xy=True)
        g = shapely.transform(g, lambda a: np.c_[tf.transform(a[:, 0], a[:, 1])])
    return dict(zip(t.geoid.astype(str), g))


def roles(xy, tracts, fold_of_geoid, f, buffer_m=1000.0):
    """Role (SOURCE, BUFFER, HELD) of every entity in fold f. xy: (N, 2) EPSG:3310, NaN where unknown."""
    import shapely
    held_polys = [p for gid, p in tracts.items() if fold_of_geoid.get(gid) == f]
    if not held_polys:
        raise ValueError(f"fold {f}: no tract of the fold is in the export")
    U = shapely.union_all(held_polys)
    shapely.prepare(U)
    out = np.full(len(xy), SOURCE, np.int8)
    ok = np.isfinite(xy[:, 0])
    pts = shapely.points(xy[ok])
    inside = shapely.contains_xy(U, xy[ok, 0], xy[ok, 1])
    near = shapely.dwithin(U, pts, buffer_m)
    r = np.where(inside, HELD, np.where(near, BUFFER, SOURCE)).astype(np.int8)
    out[ok] = r
    return out


def restrict_to_source(G, role):
    """Keep source entities only and cut crossing edges. Returns a summary for the run log (counts only)."""
    keep = role == SOURCE
    removed = G.restrict(keep)
    return {"source": int(keep.sum()), "buffer": int((role == BUFFER).sum()), "held": int((role == HELD).sum()),
            "edges_removed": removed, "keys_left": len(G.key_names)}
