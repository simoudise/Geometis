"""Row-level check: osmgc_fast's description and category code equals the authors' row functions on random tag
tables (missing values as None, NaN, '', 'nan', 'None', whitespace; allowed and disallowed values)."""
import sys, os, random
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osmgraphclip.band_extractor as BE
import osmgc_fast as F

random.seed(0)
tags = list(dict.fromkeys(list(BE._DESC_PRIORITY) + [k for c in BE._SEMANTIC_CATEGORIES.values() for k, _ in c]))
pool = [None, np.nan, "", "nan", "None", "  ", "yes", "school", "hospital", "forest", "residential", "Some_Value", " park "]
for a in BE._SEMANTIC_CATEGORIES.values():
    for _, allowed in a:
        if allowed: pool += list(allowed)[:3]
ok = True
for trial in range(20):
    n = 400
    cols = random.sample(tags, k=random.randint(3, len(tags)))
    df = pd.DataFrame({c: [random.choice(pool) for _ in range(n)] for c in cols})
    g = gpd.GeoDataFrame(df, geometry=[Point(0, 0)] * n, crs="EPSG:4326")
    a = F._orig_apply(g, BE._describe_row, axis=1).tolist()
    b = F._describe_vec(g)
    c1 = F._orig_apply(g, lambda r: BE._assign_category(r) or "", axis=1).tolist()
    c2 = F._category_vec(g)
    ok &= (a == b) and (c1 == c2)
print("PASS" if ok else "FAIL")
