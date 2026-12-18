"""Faster execution of the OSMGraphCLIP map-data stage with the same output (authors' code at commit 7c28143).

Job 549's profile found three slow steps in the authors' Python code, all row by row through pandas:
1. postgis_downloader._rows_to_gdf builds a GeoDataFrame from a list of per-row dictionaries;
2. band_extractor._extract_all_features calls _describe_row and _assign_category through DataFrame.apply;
3. the authors' ThreadPoolExecutor runs locations in threads, so pure-Python work never uses a second processor.

This module replaces 1 and 2 with column-wise code that applies the authors' own rules (_is_missing, _clean,
_DESC_PRIORITY, _DESCRIPTION_TEMPLATES, _SEMANTIC_CATEGORIES) in the same order, and leaves every other step
untouched. Point 3 is handled outside: run_shards.sh starts one process per shard of the locations file.
4. (Register version 21, answer 7.) The authors' capped queries (50,000 rows per table) have no ORDER BY, so two runs
   of the same location keep different subsets (job 558). install() appends ORDER BY osm_id, which keeps the cap
   and makes every run return the same rows.
check_same.py compares the band features this code writes with the authors' output for the same locations.

Use: python osmgc_run.py create_multiscale_dataset.py ARGS...  (osmgc_run.py imports this module first).
"""
import json

import numpy as np
import geopandas as gpd
import shapely
from shapely.geometry import shape

import osmgraphclip.band_extractor as BE
import osmgraphclip.postgis_downloader as PD


def _rows_to_gdf_fast(rows):
    """Same result as postgis_downloader._rows_to_gdf: one feature per row with a parseable geometry; hstore tags
    merged first, native tag columns taking precedence; columns in order of first appearance."""
    if not rows:
        return None
    geoms, recs = [], []
    for row in rows:
        gj = row[-1]
        if gj is None:
            continue
        try:
            g = shape(json.loads(gj))
        except Exception:
            continue
        extra = json.loads(row[-2]) if row[-2] else {}
        props = {**extra, **dict(zip(PD._TAG_COLS, row[1:-2]))}
        geoms.append(g); recs.append(props)
    if not recs:
        return None
    order, seen = [], set()
    for r in recs:
        for k in r:
            if k not in seen:
                seen.add(k); order.append(k)
    cols = {k: [r.get(k, np.nan) for r in recs] for k in order}
    import pandas as pd
    df = pd.DataFrame(cols)
    # The authors' list-of-dicts constructor puts "geometry" first; keep that order.
    df.insert(0, "geometry", geoms)
    return gpd.GeoDataFrame(df, geometry="geometry", crs="EPSG:4326")


def _describe_vec(gdf):
    n = len(gdf)
    out = [None] * n
    todo = np.arange(n)
    cols = set(gdf.columns)
    for tag in BE._DESC_PRIORITY:
        if tag not in cols or len(todo) == 0:
            continue
        vals = gdf[tag].to_numpy(object)
        tmpl = BE._DESCRIPTION_TEMPLATES.get(tag, f"a {{value}} {tag}")
        keep = []
        for i in todo:
            v = vals[i]
            if BE._is_missing(v):
                keep.append(i)
            else:
                out[i] = tmpl.format(value=BE._clean(str(v)))
        todo = np.array(keep, dtype=np.int64)
    for i in todo:
        out[i] = "an unclassified feature"
    return out


def _category_vec(gdf):
    n = len(gdf)
    out = [""] * n
    done = np.zeros(n, bool)
    cols = set(gdf.columns)
    for cat, conditions in BE._SEMANTIC_CATEGORIES.items():
        for key, allowed in conditions:
            if key not in cols:
                continue
            vals = gdf[key].to_numpy(object)
            for i in np.where(~done)[0]:
                v = vals[i]
                if BE._is_missing(v):
                    continue
                if allowed is None or str(v).strip() in allowed:
                    out[i] = cat; done[i] = True
    return out


class _Fast:
    """Stand-in for gdf.apply(f, axis=1) inside _extract_all_features, for the two row functions it replaces."""


_orig_apply = gpd.GeoDataFrame.apply


def _apply(self, func, axis=0, *a, **k):
    if axis == 1 and func is BE._describe_row:
        import pandas as pd
        return pd.Series(_describe_vec(self), index=self.index)
    if axis == 1 and getattr(func, "__name__", "") == "<lambda>" and func.__code__.co_names[:1] == ("_assign_category",):
        import pandas as pd
        return pd.Series(_category_vec(self), index=self.index)
    return _orig_apply(self, func, axis, *a, **k)


ORDERED_SQL = " ORDER BY osm_id"


def install(ordered=True):
    """ordered=True (register version 21, answer 7): the capped queries return rows ordered by OpenStreetMap id, so
    the 50,000-row cap keeps the same subset on every run. The cap itself stays as the authors published it."""
    PD._rows_to_gdf = _rows_to_gdf_fast
    gpd.GeoDataFrame.apply = _apply
    if ordered and not PD._SQL.endswith(ORDERED_SQL):
        PD._SQL = PD._SQL + ORDERED_SQL
