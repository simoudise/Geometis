"""Fetch AlphaEarth Foundations annual embeddings for the San Francisco graph window.

Source: Google's AlphaEarth Foundations Satellite Embedding dataset, annual layers, public bucket
gs://alphaearth_foundations (read over HTTPS, CC-BY 4.0). Each 10 m pixel holds 64 signed 8-bit values.
This script stores the raw quantized values, unchanged, for the window that covers every San Francisco
road segment plus a margin. It does not dequantize or pool; aef_pool.py does that.

Window: the extent of gkg.road_segment for us-ca-san-francisco, widened by MARGIN_M meters in UTM 10N.
Years: 2017 to 2025 (the bucket's stated range).

Output: ~/geometis-data/gkg/public/2026-11-29-aef/aef_sf_<year>.tif (int8, 64 bands, nodata -128),
MANIFEST.tsv beside them, and one gkg.download_manifest row per source tile and year.

Usage: python -m aef.fetch_aef [--years 2017-2025]
"""
import hashlib, os, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from pyproj import Transformer

GEOFENCE = "us-ca-san-francisco"
MARGIN_M = 1000
BASE = "https://storage.googleapis.com/alphaearth_foundations/"
INDEX = BASE + "satellite_embedding/v1/annual/aef_index.parquet"
OUT = Path.home() / "geometis-data/gkg/public/2026-11-29-aef"
DSN = "dbname=geometis"
NODATA = -128

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tiff,.tif")
os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
os.environ.setdefault("GDAL_HTTP_MERGE_CONSECUTIVE_RANGES", "YES")
os.environ.setdefault("VSI_CACHE", "TRUE")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def window_bounds(conn):
    """Road-segment extent in EPSG:32610, widened by MARGIN_M and snapped outward to the 10 m grid."""
    r = conn.execute(
        "select ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e) from ("
        " select ST_Extent(ST_Transform(geom, 32610))::geometry e from gkg.road_segment where geofence_id=%s) q",
        (GEOFENCE,)).fetchone()
    x0, y0, x1, y1 = r
    x0, y0 = np.floor((x0 - MARGIN_M) / 10) * 10, np.floor((y0 - MARGIN_M) / 10) * 10
    x1, y1 = np.ceil((x1 + MARGIN_M) / 10) * 10, np.ceil((y1 + MARGIN_M) / 10) * 10
    return float(x0), float(y0), float(x1), float(y1)


def main():
    years = range(2017, 2026)
    if "--years" in sys.argv:
        a, b = sys.argv[sys.argv.index("--years") + 1].split("-")
        years = range(int(a), int(b) + 1)
    OUT.mkdir(parents=True, exist_ok=True)
    conn = psycopg.connect(DSN, autocommit=True, options="-c default_transaction_read_only=off")
    x0, y0, x1, y1 = window_bounds(conn)
    w = int(round((x1 - x0) / 10)); h = int(round((y1 - y0) / 10))
    log("window EPSG:32610", x0, y0, x1, y1, "pixels", w, "x", h)
    tw = Transformer.from_crs(32610, 4326, always_xy=True)
    lons, lats = tw.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    bw, bs, be, bn = min(lons), min(lats), max(lons), max(lats)

    log("reading index", INDEX)
    idx = pd.read_parquet(INDEX, columns=["crs", "path", "year", "utm_zone", "wgs84_west", "wgs84_south",
                                          "wgs84_east", "wgs84_north"])
    sel = idx[(idx.year.isin(list(years))) & (idx.wgs84_west < be) & (idx.wgs84_east > bw)
              & (idx.wgs84_south < bn) & (idx.wgs84_north > bs)].sort_values(["year", "path"])
    log("tiles selected", len(sel), "by year", sel.groupby("year").size().to_dict(), "crs", sel.crs.unique().tolist())
    if len(sel) == 0:
        sys.exit("no tiles")

    manifest = []
    dst_transform = from_origin(x0, y1, 10, 10)
    for yr in years:
        tiles = sel[sel.year == yr]
        if len(tiles) == 0:
            log("year", yr, "NO TILES")
            continue
        mosaic = np.full((64, h, w), NODATA, dtype=np.int8)
        for _, t in tiles.iterrows():
            url = BASE + t.path.replace("gs://alphaearth_foundations/", "")
            with rasterio.open("/vsicurl/" + url) as src:
                if src.crs.to_epsg() != 32610:
                    log("SKIP non-32610 tile", url, src.crs)
                    continue
                if abs(src.transform.a - 10) > 1e-6 or abs(src.transform.e + 10) > 1e-6:
                    sys.exit(f"unexpected pixel size {src.transform}")
                # Our 10 m grid must coincide with the tile grid.
                ox = (src.transform.c - x0) / 10; oy = (y1 - src.transform.f) / 10
                if abs(ox - round(ox)) > 1e-6 or abs(oy - round(oy)) > 1e-6:
                    sys.exit(f"grid offset not integral: {ox} {oy}")
                win = from_bounds(x0, y0, x1, y1, src.transform).round_offsets().round_lengths()
                c0 = max(int(win.col_off), 0); r0 = max(int(win.row_off), 0)
                c1 = min(int(win.col_off + win.width), src.width); r1 = min(int(win.row_off + win.height), src.height)
                if c1 <= c0 or r1 <= r0:
                    continue
                t0 = time.time()
                data = src.read(window=((r0, r1), (c0, c1)))
                # Destination offsets of this block in the mosaic.
                dc = c0 + int(round(ox)); dr = r0 + int(round(oy))
                blk = mosaic[:, dr:dr + (r1 - r0), dc:dc + (c1 - c0)]
                valid = data != NODATA
                blk[valid] = data[valid]
                log("year", yr, "tile", os.path.basename(url), "block", data.shape, f"{time.time() - t0:.1f}s")
                manifest.append((yr, url))
        p = OUT / f"aef_sf_{yr}.tif"
        with rasterio.open(p, "w", driver="GTiff", width=w, height=h, count=64, dtype="int8", nodata=NODATA,
                           crs="EPSG:32610", transform=dst_transform, compress="DEFLATE", tiled=True,
                           blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER") as dst:
            dst.write(mosaic)
        nd = float((mosaic[0] == NODATA).mean())
        digest = sha256(p); size = p.stat().st_size
        log("wrote", p, size, "bytes; share of pixels with no data", round(nd, 4))
        for (y, u) in [m for m in manifest if m[0] == yr]:
            conn.execute("insert into gkg.download_manifest values (%s,%s,now(),%s,%s,%s)",
                         (u, str(p), size, digest,
                          f"AlphaEarth annual {yr}, window of SF road segments + {MARGIN_M} m, EPSG:32610; "
                          f"raw int8 (CC-BY 4.0); no-data share {nd:.4f}"))
        with open(OUT / "MANIFEST.tsv", "a") as f:
            f.write(f"{yr}\t{p.name}\t{size}\t{digest}\t{nd:.4f}\t"
                    + ";".join(u for (y, u) in manifest if y == yr) + "\n")
    log("done")


if __name__ == "__main__":
    main()
