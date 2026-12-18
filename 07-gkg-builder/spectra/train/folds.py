"""Per-fold training areas for SPECTRA (code review defect 2; evaluation rules of December 12, 2026: "All three
models ... train per fold on source entities only, with the 1 km buffer and the crossing edges cut").

Folds are the five spatial folds of the December 7, 2026 San Francisco baseline (analysis/baseline_sf/models.py on
branch ontology-audit): tracts are clustered into 20 blocks by k-means on their centroids (seed 20261207), and the
blocks are dealt to 5 folds by rng.permutation(np.arange(20) % 5) with the same seed. make_fold_file() reruns that
code once on the Mac mini and writes geoid -> block -> fold; every later step reads that file, and its SHA-256 goes
into the test plan change log before any training (stage 0).

Entity roles in fold f (see roles()): positioned entities by their centroid (EPSG:3310) against fold f's tracts
and the 1,000 m buffer; census tracts by the fold file; entities without a position by what they attach to; city-wide
types always source. Training keeps source entities only and cuts every edge that touches a held or buffer entity
(GKGraph.restrict).

Known limit (register version 19, 3a; stated in the report): city-wide entities (routes, trips, agencies,
calendars) stay in training, and some of their attributes, such as a route's trips per day, count service in the
held-out area. Area entities other than tracts (walksheds, neighborhoods) are placed by their centroid; the
verification chat found no rule against that.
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
    """(geoid -> tract polygon in EPSG:3310, tract eid -> geoid), from the export's census_tract attribute table."""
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
    gid = t.geoid.astype(str).to_numpy()
    return dict(zip(gid, g)), dict(zip(t.eid.to_numpy(np.int64), gid))


# Types whose entities have no place of their own and describe the whole city (register version 19, 3a; list approved
# in version 21, answer 3): they stay
# in training in every fold, with their edges into held-out and buffer entities cut. Routes, trips, agencies and
# calendars run through every part of the city; the City and County are the whole area; ontology individuals and
# data sources are vocabulary. Their city-wide attributes (for example a route's trips per day) still count service
# in the held-out area; the report states that limit.
CITYWIDE = {"transit_route", "transit_agency", "service_calendar", "aux/trip", "aux/service_exception",
            "aux/fare_product", "aux/gbfs_system", "aux/data_source", "aux/organization", "aux/city", "aux/county",
            "uko_individual", "reo_individual"}


def roles(G, tracts, fold_of_geoid, f, tract_eid=None, buffer_m=1000.0, rounds=4):
    """Role (SOURCE, BUFFER, HELD) of every entity of G in fold f.
    - Positioned entities: HELD inside a fold-f tract, BUFFER within buffer_m of the fold area, else SOURCE.
    - Census tracts take their role from the fold file, not from their centroid (verification chat, Dec 17): HELD
      if the tract is in fold f, else BUFFER if its polygon lies within buffer_m of the fold area, else SOURCE.
    - Entities without a position take the strictest role among what they attach to (register version 21, answer 2):
      HELD if any attached entity is held, else BUFFER if any is in the buffer, else SOURCE; recomputed until stable
      so chains (a curb rule -> its policy -> its curb zones) resolve the same way in any order. City-wide types
      (CITYWIDE, approved in version 21, answer 3) stay SOURCE. An entity that reaches no positioned entity is an
      error."""
    import shapely
    held_polys = [p for gid, p in tracts.items() if fold_of_geoid.get(gid) == f]
    if not held_polys:
        raise ValueError(f"fold {f}: no tract of the fold is in the export")
    U = shapely.union_all(held_polys)
    shapely.prepare(U)
    xy = G.xy
    UNK = 9
    out = np.full(G.N, UNK, np.int8)
    ok = np.isfinite(xy[:, 0])
    inside = shapely.contains_xy(U, xy[ok, 0], xy[ok, 1])
    near = shapely.dwithin(U, shapely.points(xy[ok]), buffer_m)
    out[ok] = np.where(inside, HELD, np.where(near, BUFFER, SOURCE))
    stats = {"tracts_by_fold_file": 0, "citywide": 0, "by_attachment": 0, "unresolved": 0}
    if tract_eid:
        for e, gid in tract_eid.items():
            i = G.lookup[e] if 0 <= e < len(G.lookup) else -1
            if i < 0:
                continue
            if fold_of_geoid.get(gid) == f:
                out[i] = HELD
            else:
                out[i] = BUFFER if shapely.dwithin(U, tracts[gid], buffer_m) else SOURCE
            stats["tracts_by_fold_file"] += 1
    names = np.array(G.type_names, dtype=object)
    cw = np.isin(names[G.ntype], list(CITYWIDE))
    out[cw] = SOURCE
    stats["citywide"] = int(cw.sum())
    # Entities without a position take the strictest role among what they attach to (register version 21, answer
    # 2): HELD if any attachment is held out, else BUFFER if any is in the buffer, else SOURCE. Roles are recomputed
    # from every resolved neighbor until nothing changes, so the result does not depend on the order of the chain.
    pl = (out == UNK)
    for _ in range(rounds * 4):
        best = np.full(G.N, -1, np.int8)
        for K in G.keys.values():
            d = np.repeat(K["dst"], np.diff(K["indptr"]))
            m = pl[d] & (out[K["src"]] != UNK) & ~cw[K["src"]]   # city-wide entities do not pass a role on
            np.maximum.at(best, d[m], out[K["src"]][m])
        upd = pl & (best >= 0) & ((out == UNK) | (best > out))
        if not upd.any():
            break
        out[upd] = best[upd]
    stats["by_attachment"] = int((pl & (out != UNK)).sum())
    stats["unresolved"] = int((out == UNK).sum())
    if stats["unresolved"]:
        names_u = pd.Series(names[G.ntype[out == UNK]]).value_counts().head(10).to_dict()
        raise ValueError(f"fold {f}: {stats['unresolved']} entities without a position reach no positioned entity: "
                         f"{names_u}; add their types to CITYWIDE only with Evangelos's approval")
    roles.last_stats = stats
    return out


def restrict_to_source(G, role):
    """Keep source entities only and cut crossing edges. Returns a summary for the run log (counts only)."""
    keep = role == SOURCE
    removed = G.restrict(keep)
    return {"source": int(keep.sum()), "buffer": int((role == BUFFER).sum()), "held": int((role == HELD).sum()),
            "edges_removed": removed, "keys_left": len(G.key_names)}


def cv_groups(G, role, f, block_m=1000.0, groups=5, seed=SEED):
    """Test 2's tuning groups inside the source area (09-demo/test2/folds.py): 1 km blocks (EPSG:3310) of source
    entities, dealt at random with seed (SEED, fold) to 5 groups. Entities without a position, and every non-source
    entity, get -1."""
    out = np.full(G.N, -1, np.int8)
    ok = (role == SOURCE) & np.isfinite(G.xy[:, 0])
    b = np.floor(G.xy[ok] / block_m).astype(np.int64)
    code = b[:, 0] * 1_000_003 + b[:, 1]
    blocks = np.unique(code)
    rng = np.random.default_rng([seed, f])
    grp = dict(zip(blocks[rng.permutation(len(blocks))], np.arange(len(blocks)) % groups))
    out[ok] = np.array([grp[c] for c in code], np.int8)
    return out
