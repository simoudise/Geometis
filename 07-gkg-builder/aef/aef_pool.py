"""Pool AlphaEarth Foundations embeddings onto San Francisco road segments and census tracts.

Rules (Evangelos, Nov 29 2026):
- Segment: every pixel whose centre lies within 15 m of the segment's line.
- Tract: every pixel whose centre lies on the tract's land; land = tract polygon minus TIGER/Line 2024 area water
  of the tract's county.
- Tracts that extend past the download window are pooled over the part inside it; coverage records the share of
  the tract's land inside the window.

Pooling follows Google's instructions for the bucket (aef_on_gcs_readme): dequantize each int8 value
v = (q / 127.5)^2 * sign(q), skip no-data (-128), sum the vectors element by element, and rescale the sum to unit
length.

Output table gkg.aef_embedding: one row per (feature, year, unit). The table sits outside the ontology-governed
entity and edge tables: UKO 15.8.1 and MLO 1.8.1 define no class or property for an embedding vector.

MLO 1.9.0 (approved by Evangelos on Nov 29 2026) describes embeddings in the graph. 'register' moves the vectors
into gkg.embedding (pgvector, keyed by each embedding's URN), registers each embedding as an mlo:Embedding entity,
builds mlo:embeddingOf, mlo:embeddingProducedBy and mlo:poolingRule edges, checks their domains and ranges, and
drops the interim table gkg.aef_embedding once the counts match.

Usage: python -m aef.aef_pool load | check | register
"""
import sys, time, zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import psycopg
import rasterio
import shapely
from rasterio import features
from rasterio.windows import Window

GEOFENCE = "us-ca-san-francisco"
SEG_M = 15.0
AEF = Path.home() / "geometis-data/gkg/public/2026-11-29-aef"
YEARS = range(2017, 2026)
NODATA = -128
DSN = "dbname=geometis"
WATER_URL = "https://www2.census.gov/geo/tiger/TIGER2024/AREAWATER/tl_2024_{}_areawater.zip"

DDL = """
CREATE TABLE IF NOT EXISTS gkg.aef_embedding (
  feature_eid bigint NOT NULL, year smallint NOT NULL, unit text NOT NULL,
  n_pixels integer NOT NULL, n_nodata integer NOT NULL, coverage real, vec real[] NOT NULL,
  PRIMARY KEY (feature_eid, year, unit));
COMMENT ON TABLE gkg.aef_embedding IS 'AlphaEarth Foundations annual embeddings (Google DeepMind, CC-BY 4.0), dequantized, '
  'summed and rescaled to unit length per feature. unit segment_15m: pixel centres within 15 m of a road segment. '
  'unit tract_land: pixel centres on tract land (TIGER 2024 area water removed); coverage = share of tract land inside '
  'the download window. Source rows: gkg.download_manifest. Code: 07-gkg-builder/aef/aef_pool.py.';
"""


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def deq(q):
    v = (q.astype(np.float32) / 127.5) ** 2
    return v * np.sign(q).astype(np.float32)


def pool(stack, rows, cols):
    """stack: int8 (64, H, W). Returns (unit vector or None, n_pixels, n_nodata)."""
    if len(rows) == 0:
        return None, 0, 0
    q = stack[:, rows, cols]                       # (64, n)
    ok = q[0] != NODATA
    n_nd = int((~ok).sum())
    if ok.sum() == 0:
        return None, len(rows), n_nd
    s = deq(q[:, ok]).sum(axis=1)
    nrm = float(np.linalg.norm(s))
    return (s / nrm if nrm > 0 else None), len(rows), n_nd


def segment_pixels(conn, transform, H, W):
    seg = gpd.read_postgis(
        "select e.eid, ST_Transform(s.geom, 32610) geom from gkg.road_segment s "
        "join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn where s.geofence_id=%(g)s",
        conn, params={"g": GEOFENCE}, geom_col="geom")
    log("segments", len(seg))
    inv = ~transform
    out = {}
    for eid, g in zip(seg.eid, seg.geometry):
        x0, y0, x1, y1 = g.buffer(SEG_M).bounds
        c0, r0 = inv * (x0, y1); c1, r1 = inv * (x1, y0)
        c0, r0 = max(int(np.floor(c0)), 0), max(int(np.floor(r0)), 0)
        c1, r1 = min(int(np.ceil(c1)), W), min(int(np.ceil(r1)), H)
        if c1 <= c0 or r1 <= r0:
            out[eid] = (np.empty(0, int), np.empty(0, int)); continue
        cc, rr = np.meshgrid(np.arange(c0, c1), np.arange(r0, r1))
        xs, ys = transform * (cc.ravel() + 0.5, rr.ravel() + 0.5)
        d = shapely.distance(shapely.points(xs, ys), g)
        k = d <= SEG_M
        out[eid] = (rr.ravel()[k], cc.ravel()[k])
    return out


def tract_pixels(conn, transform, H, W, window_poly):
    tr = gpd.read_postgis(
        "select e.eid, t.geoid, ST_Transform(t.geom, 32610) geom from gkg.census_tract t "
        "join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn where t.geofence_id=%(g)s",
        conn, params={"g": GEOFENCE}, geom_col="geom")
    counties = sorted({g[:5] for g in tr.geoid})
    log("tracts", len(tr), "counties", counties)
    dl = AEF / "tiger-areawater"; dl.mkdir(exist_ok=True)
    water = []
    for c in counties:
        p = dl / f"tl_2024_{c}_areawater.zip"
        if not p.exists():
            import urllib.request
            urllib.request.urlretrieve(WATER_URL.format(c), p)
            conn.execute("insert into gkg.download_manifest values (%s,%s,now(),%s,null,%s)",
                         (WATER_URL.format(c), str(p), p.stat().st_size,
                          f"TIGER/Line 2024 area water, county {c}, for AlphaEarth tract land pooling"))
        water.append(gpd.read_file(f"zip://{p}").to_crs(32610))
    wu = shapely.union_all(pd.concat(water).geometry.values)
    out, cov = {}, {}
    for eid, g in zip(tr.eid, tr.geometry):
        land = shapely.difference(g, wu)
        la = land.area
        inside = shapely.intersection(land, window_poly)
        cov[eid] = float(inside.area / la) if la > 0 else 0.0
        if inside.is_empty:
            out[eid] = (np.empty(0, int), np.empty(0, int)); continue
        m = features.geometry_mask([inside], out_shape=(H, W), transform=transform, invert=True, all_touched=False)
        rr, cc = np.nonzero(m)
        out[eid] = (rr, cc)
    return out, cov


def load():
    conn = psycopg.connect(DSN, autocommit=True)
    conn.execute(DDL)
    with rasterio.open(AEF / "aef_sf_2025.tif") as r0:
        transform, H, W = r0.transform, r0.height, r0.width
        b = r0.bounds
    window_poly = shapely.box(b.left, b.bottom, b.right, b.top)
    t0 = time.time()
    segpix = segment_pixels(conn, transform, H, W)
    log("segment pixel sets", len(segpix), f"{time.time() - t0:.0f}s")
    trpix, trcov = tract_pixels(conn, transform, H, W, window_poly)
    log("tract pixel sets", len(trpix), "partial (<0.999)", sum(1 for v in trcov.values() if v < 0.999))
    conn.execute("delete from gkg.aef_embedding")
    for yr in YEARS:
        p = AEF / f"aef_sf_{yr}.tif"
        if not p.exists():
            log("year", yr, "MISSING"); continue
        with rasterio.open(p) as r:
            assert r.transform == transform and r.height == H and r.width == W
            stack = r.read()
        rows = []
        for unit, pix, cov in [("segment_15m", segpix, None), ("tract_land", trpix, trcov)]:
            empty = 0
            for eid, (rr, cc) in pix.items():
                v, n, nd = pool(stack, rr, cc)
                if v is None:
                    empty += 1; continue
                rows.append((eid, yr, unit, n, nd, None if cov is None else cov[eid], v.tolist()))
            log("year", yr, unit, "rows", sum(1 for x in rows if x[2] == unit), "no vector", empty)
        with conn.cursor().copy("copy gkg.aef_embedding (feature_eid, year, unit, n_pixels, n_nodata, coverage, vec) "
                                "from stdin") as cp:
            for x in rows:
                cp.write_row(x)
        del stack
    conn.execute("analyze gkg.aef_embedding")
    log("loaded", conn.execute("select unit, year, count(*) from gkg.aef_embedding group by 1,2 order by 1,2").fetchall())


def check():
    """Counts, norms, and a plausibility test: segments that share an end node should be more alike than random pairs."""
    conn = psycopg.connect(DSN, autocommit=True, options="-c default_transaction_read_only=on")
    print(conn.execute("select unit, count(distinct feature_eid), min(year), max(year), "
                       "percentile_cont(array[0.05,0.5,0.95]) within group (order by n_pixels), "
                       "sum((n_nodata>0)::int), min(coverage), avg(coverage) from gkg.aef_embedding group by 1").fetchall())
    df = pd.DataFrame(conn.execute("select feature_eid, vec from gkg.aef_embedding where unit='segment_15m' and year=2024"
                                   ).fetchall(), columns=["eid", "vec"])
    V = np.array(df.vec.tolist(), dtype=np.float32); ix = {e: i for i, e in enumerate(df.eid)}
    print("norm min/max", float(np.linalg.norm(V, axis=1).min()), float(np.linalg.norm(V, axis=1).max()))
    adj = conn.execute(
        "select a.eid, b.eid from gkg.seg_adjacent x join gkg.entity a on a.geofence_id=x.geofence_id and a.urn=x.segment_a "
        "join gkg.entity b on b.geofence_id=x.geofence_id and b.urn=x.segment_b where x.geofence_id=%s", (GEOFENCE,)).fetchall()
    adj = [(ix[a], ix[b]) for a, b in adj if a in ix and b in ix]
    a = np.array(adj); rng = np.random.default_rng(20261129)
    r = rng.integers(0, len(V), size=(len(a), 2))
    ca = (V[a[:, 0]] * V[a[:, 1]]).sum(1); cr = (V[r[:, 0]] * V[r[:, 1]]).sum(1)
    print("cosine adjacent pairs: n", len(ca), "mean", round(float(ca.mean()), 4), "median", round(float(np.median(ca)), 4))
    print("cosine random pairs:   n", len(cr), "mean", round(float(cr.mean()), 4), "median", round(float(np.median(cr)), 4))
    y = pd.DataFrame(conn.execute(
        "select a.feature_eid, a.vec, b.vec from gkg.aef_embedding a join gkg.aef_embedding b on a.feature_eid=b.feature_eid "
        "and a.unit=b.unit where a.unit='segment_15m' and a.year=2017 and b.year=2025").fetchall())
    A = np.array(y[1].tolist()); Bv = np.array(y[2].tolist())
    print("cosine 2017 vs 2025, same segment: median", round(float(np.median((A * Bv).sum(1))), 4))


GF = GEOFENCE
MODEL = "urn:mobility-label-kg:model_alphaearth_annual_v1"
RULES = {"segment_15m": "urn:mobility-label-kg:POOL_PIXELS_WITHIN_15M_OF_LINE",
         "tract_land": "urn:mobility-label-kg:POOL_PIXELS_ON_LAND_IN_POLYGON"}
SUM_RULE = "urn:mobility-label-kg:SUM_THEN_UNIT_LENGTH"
SOURCE = "AlphaEarth Foundations Satellite Embedding V1 annual 2017-2025 (gs://alphaearth_foundations, CC-BY 4.0)"


def register():
    from relations import build as B
    X, Q = B.X, B.Q
    X("create extension if not exists vector")
    X("""create table if not exists gkg.embedding (urn text primary key, feature_eid bigint not null, model text not null,
         year smallint, unit text, support_count integer, nodata_count integer, coverage real, dim smallint not null,
         vec vector not null)""")
    X("""comment on table gkg.embedding is 'Vector store for mlo:Embedding entities (MLO 1.9.0). One row per embedding URN; '
         'the graph holds the embedding entity and its mlo:embeddingOf, mlo:embeddingProducedBy and mlo:poolingRule edges. '
         'Columns map to MLO properties: support_count = mlo:supportCount, nodata_count = mlo:noDataCount, '
         'coverage = mlo:coverageShare, year = mlo:embeddingReferenceYear; vec values are unit length.'""")
    X("create index if not exists embedding_feature on gkg.embedding (feature_eid)")
    X("delete from gkg.embedding where model=%(m)s", {"m": MODEL})
    n = B.conn.execute("""insert into gkg.embedding select 'urn:mobility-label-kg:Embedding:alphaearth-v1:'||a.unit||':'||a.year||':'||e.urn,
         a.feature_eid, %(m)s, a.year, a.unit, a.n_pixels, a.n_nodata, a.coverage, 64, a.vec::vector
         from gkg.aef_embedding a join gkg.entity e on e.eid=a.feature_eid""", {"m": MODEL}).rowcount
    B.log(step="aef_register", vectors=n)
    # entities: the model, the rules, and one mlo:Embedding per vector
    for urn, cls in [(MODEL, "mlo:EmbeddingModel"), (SUM_RULE, "mlo:PoolingRule")] + [(u, "mlo:PoolingRule") for u in RULES.values()]:
        X("insert into gkg.entity (urn, geofence_id, uko_class, src) values (%(u)s,%(g)s,%(c)s,'mlo_individual') "
          "on conflict (geofence_id, urn) do update set uko_class=excluded.uko_class", {"u": urn, "g": GF, "c": cls})
    for c in ["mlo:embeddingOf", "mlo:embeddingProducedBy", "mlo:poolingRule"]:
        B.reset(c)      # these three relations hold embedding edges only
    X("delete from gkg.entity where src='embedding' and urn like %(p)s", {"p": "urn:mobility-label-kg:Embedding:alphaearth-v1:%"})
    n = B.conn.execute("""insert into gkg.entity (urn, geofence_id, uko_class, src)
         select urn, %(g)s, 'mlo:Embedding', 'embedding' from gkg.embedding where model=%(m)s""", {"g": GF, "m": MODEL}).rowcount
    B.log(step="aef_register", embedding_entities=n)
    j = "join gkg.entity s on s.geofence_id=%s and s.urn=v.urn" % ("'" + GF + "'")
    B.edges("mlo:embeddingOf", SOURCE, "pixel pooling per aef/aef_pool.py; feature = gkg.embedding.feature_eid",
            f"select s.eid, v.feature_eid, null::real from gkg.embedding v {j} where v.model='{MODEL}'")
    B.edges("mlo:embeddingProducedBy", SOURCE, "every AlphaEarth embedding to the model individual",
            f"select s.eid, m.eid, null::real from gkg.embedding v {j} join gkg.entity m on m.geofence_id='{GF}' "
            f"and m.urn='{MODEL}' where v.model='{MODEL}'")
    B.edges("mlo:poolingRule", SOURCE, "spatial rule by unit, plus the sum-then-unit-length rule",
            f"select s.eid, r.eid, null::real from gkg.embedding v {j} join gkg.entity r on r.geofence_id='{GF}' and "
            f"r.urn = case v.unit when 'segment_15m' then '{RULES['segment_15m']}' else '{RULES['tract_land']}' end "
            f"where v.model='{MODEL}' union all select s.eid, r.eid, null::real from gkg.embedding v {j} "
            f"join gkg.entity r on r.geofence_id='{GF}' and r.urn='{SUM_RULE}' where v.model='{MODEL}'")
    checks = {"mlo:embeddingOf": ("mlo:Embedding", "uko:SpatialEntity"),
              "mlo:embeddingProducedBy": ("mlo:Embedding", "mlo:EmbeddingModel"),
              "mlo:poolingRule": ("mlo:Embedding", "mlo:PoolingRule")}
    for c, (d, rg) in checks.items():
        r = B.rid(c)
        for side, cls in (("subj", d), ("obj", rg)):
            bad = B.conn.execute(f"""delete from gkg.edge x where x.rid=%(r)s and not exists (select 1 from gkg.entity e
                     join gkg.class_closure k on k.uko_class=e.uko_class where e.eid=x.{side} and k.ancestor=%(c)s)""",
                                 {"r": r, "c": cls}).rowcount
            if bad:
                X("insert into gkg.edge_rejected (rid, reason, n) values (%(r)s, %(w)s, %(n)s)",
                  {"r": r, "w": ("domain" if side == "subj" else "range") + " not " + cls, "n": bad})
            B.log(step="aef_register", relation=c, check=side, removed=bad)
    cnt = {c: Q("select count(*) from gkg.edge where rid=%(r)s", {"r": B.rid(c)})[0][0] for c in checks}
    nv = Q("select count(*) from gkg.embedding where model=%(m)s", {"m": MODEL})[0][0]
    na = Q("select count(*) from gkg.aef_embedding")[0][0]
    B.log(step="aef_register", edges=cnt, vectors=nv, interim_rows=na)
    if nv == na and cnt["mlo:embeddingOf"] == nv and cnt["mlo:embeddingProducedBy"] == nv and cnt["mlo:poolingRule"] == 2 * nv:
        X("drop table gkg.aef_embedding")
        B.log(step="aef_register", dropped="gkg.aef_embedding")
    else:
        raise SystemExit("counts do not match; gkg.aef_embedding kept")


if __name__ == "__main__":
    {"load": load, "check": check, "register": register}[sys.argv[1]]()
