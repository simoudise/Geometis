"""Shade spot-check (comfort brief, validation): NAIP aerial image beside the modeled shadow for three 400 m squares,
and a numeric check of the canopy input against the DataSF street-tree inventory. Public data only.
Run: ~/geometis-venv/bin/python -I shade_spotcheck.py OUTDIR
"""
import json, math, sys, urllib.request
import numpy as np, rasterio
from pyproj import Transformer

sys.path.insert(0, sys.argv[2])            # 07-gkg-builder, for the sun-position function
from relations.comfort import sun, local_to_utc

D = "/Users/katevan/geometis-data/gkg/public/2026-12-06-comfort"
OUT = sys.argv[1]
SITES = {"dolores-park": (37.7596, -122.4269), "financial-district": (37.7925, -122.4010), "inner-sunset": (37.7625, -122.4660)}
HALF = 200
tf = Transformer.from_crs(4326, 26910, always_xy=True)
dem = rasterio.open(f"{D}/dem_grid.tif"); dsm = rasterio.open(f"{D}/dsm_1m.tif"); obj = rasterio.open(f"{D}/obj_1m.tif")
res = {}
for name, (lat, lon) in SITES.items():
    x, y = tf.transform(lon, lat)
    x0, y0 = round(x) - HALF, round(y) - HALF
    url = ("https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage?"
           f"bbox={x0},{y0},{x0+2*HALF},{y0+2*HALF}&bboxSR=26910&imageSR=26910&size=800,800&format=png&f=image")
    try:
        urllib.request.urlretrieve(url, f"{OUT}/naip-{name}.png"); res.setdefault(name, {})["naip"] = "ok"
    except Exception as e:
        res.setdefault(name, {})["naip"] = repr(e)
    pad = 400
    win = rasterio.windows.from_bounds(x0 - pad, y0 - pad, x0 + 2 * HALF + pad, y0 + 2 * HALF + pad, dsm.transform)
    S = np.nan_to_num(dsm.read(1, window=win), nan=-1e4); Z = dem.read(1, window=win); O = obj.read(1, window=win)
    n = S.shape[0]
    for dd, hh in (("2026-06-21", 12), ("2026-09-22", 15)):
        alt, az = sun(lat, lon, local_to_utc(dd, hh))
        dx, dy, tn = math.sin(math.radians(az)), math.cos(math.radians(az)), math.tan(math.radians(alt))
        z0 = np.nan_to_num(Z, nan=1e4) + 0.1
        shade = O > 2.5
        rr, cc = np.mgrid[0:n, 0:n]
        for s in np.arange(1, pad, 1.0):
            r2 = (rr - dy * s).round().astype(int); c2 = (cc + dx * s).round().astype(int)
            ok = (r2 >= 0) & (r2 < n) & (c2 >= 0) & (c2 < n)
            hit = np.zeros_like(shade)
            hit[ok] = S[r2[ok], c2[ok]] > z0[ok] + s * tn
            shade |= hit
        core = shade[pad:pad + 2 * HALF, pad:pad + 2 * HALF]
        img = np.where(core, 60, 235).astype("uint8")
        img[(O[pad:pad + 2 * HALF, pad:pad + 2 * HALF] > 2.5)] = 120
        import PIL.Image
        PIL.Image.fromarray(img).resize((800, 800), PIL.Image.NEAREST).save(f"{OUT}/shade-{name}-{dd}-{hh}h.png")
        res[name][f"{dd} {hh}:00"] = {"sun_alt": round(alt, 1), "sun_az": round(az, 1), "shaded_share": round(float(core.mean()), 3)}
# canopy input against the street-tree inventory
trees = json.load(open(f"{D}/raw/datasf_tkzw-k3nq.geojson"))["features"]
pts, dbh = [], []
for f in trees:
    p = f["properties"]
    try:
        d, lo, la = float(p.get("mapdbh")), float(p.get("longitude")), float(p.get("latitude"))
    except (TypeError, ValueError):
        continue
    if (p.get("planttype") or "").lower() == "tree" and d > 0 and -123 < lo < -122 and 37 < la < 38:
        pts.append(tf.transform(lo, la)); dbh.append(d)
pts, dbh = np.array(pts), np.array(dbh)
r, c = rasterio.transform.rowcol(obj.transform, pts[:, 0], pts[:, 1])
r, c = np.array(r), np.array(c)
ok = (r >= 0) & (r < obj.height) & (c >= 0) & (c < obj.width)
A = obj.read(1)
# max canopy height within 2 m of the mapped tree
h = np.full(len(pts), np.nan)
idx = np.where(ok)[0]
best = np.zeros(len(idx))
for dr in range(-2, 3):
    for dc in range(-2, 3):
        rr = np.clip(r[idx] + dr, 0, obj.height - 1); cc = np.clip(c[idx] + dc, 0, obj.width - 1)
        best = np.maximum(best, A[rr, cc])
h[idx] = best
bins = [(0, 6), (6, 12), (12, 24), (24, 1000)]
res["street_trees"] = {"trees_with_dbh": int(len(pts)), "by_dbh_inches": [
    {"dbh": f"{a}-{b}", "n": int(((dbh >= a) & (dbh < b)).sum()),
     "share_canopy_over_2_5m_within_2m": round(float(np.nanmean(h[(dbh >= a) & (dbh < b)] > 2.5)), 3),
     "median_height_m": round(float(np.nanmedian(h[(dbh >= a) & (dbh < b)])), 1)} for a, b in bins]}
json.dump(res, open(f"{OUT}/shade-spotcheck.json", "w"), indent=1)
print(json.dumps(res, indent=1))
