"""The parts of San Francisco's low-fidelity graph that the other cities' first builds left out (found January 1, 2027, job 713ac).

python -m relations.city_parts STEP     (from the city builder; GEOMETIS_PG_DSN, GEOMETIS_GEOFENCES, GEOMETIS_SOURCE_SET=common, GEOMETIS_PBF, GEOMETIS_PBF_DATE, PLACE_GEOID)
Steps: fetch stage grade load edges lts stats check      and, read only, compare-sf
The rules and most of the code are those of relations/comfort.py (common mode) and relations/stats_build.py, which built the same parts in geometis_common.
- Walkway and street slope (signed and maximum), surface, lighting; seating and seatingNear; building entrances and entranceOf; level of traffic stress;
  population, households and land area per tract and for the city as place statistics.
- Left out: shade, because it needs tree cover (register v91); road noise (v91).
- One difference from San Francisco: the ground elevation is the USGS 3DEP 1 m elevation model (made from the lidar ground returns), not a model computed
  again from the raw lidar points, which would take days for nine cities. compare-sf measures the effect on San Francisco without writing anything.
- City totals are the ACS values published for the city itself (tracts cross city limits, so their sum is wrong by up to 9%); San Francisco's totals sum the tracts of its county, which is the city.
"""
import json, math, os, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

os.environ.setdefault("GEOMETIS_SOURCE_SET", "common")
from relations import build as B, comfort as K, stats_build as S
from relations.build import X, Q, log, edges

G = os.environ["GEOMETIS_GEOFENCES"]; CITY = G.removeprefix("us-ca-"); ROOT = Path.home() / "geometis-data/gkg/public/2027-01-01-city-parts"; D = ROOT / CITY; TILES = ROOT / "dem1m"
if not K.COMMON: raise SystemExit("run with GEOMETIS_SOURCE_SET=common")
PBF, PBF_DATE = os.environ.get("GEOMETIS_PBF", ""), os.environ.get("GEOMETIS_PBF_DATE", "")
K.G, K.DIR, K.W = G, str(D), "gkg_partswork"
for m in (K.VAR, K.UNIT, K.PROC, K.DERIV, K.SOURCE): m.pop("shade", None); m.pop("noise", None)
DEM_KEY, OSM_KEY = "usgs-3dep-1m", f"osm-geofabrik-{PBF_DATE}"
K.DS = {DEM_KEY: ("USGS 3DEP 1 m elevation model", "https://prd-tnm.s3.amazonaws.com/index.html?prefix=StagedProducts/Elevation/1m/", "public domain (USGS)", None, 1.0),
        OSM_KEY: (f"OpenStreetMap, Geofabrik extract of {PBF_DATE}", "https://download.geofabrik.de/north-america/us/california.html", "ODbL 1.0", PBF_DATE or None, None),
        "overture-transportation": K.DS["overture-transportation"]}
K.SOURCE.update(grade=DEM_KEY, maxgrade=DEM_KEY, lit=OSM_KEY)
K.EDGE_SRC = "Comfort attributes, city build: USGS 3DEP 1 m, Overture, OpenStreetMap"; K.EDGE_METH = "relations/city_parts.py (rules of relations/comfort.py)"


def box():
    x0, y0, x1, y1 = Q("select ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e) from (select ST_Extent(geom) e from gkg.road_segment where geofence_id=%(g)s) q", {"g": G})[0]
    return float(x0), float(y0), float(x1), float(y1)


def zone():
    x0, _, x1, _ = box(); return 26910 if (x0 + x1) / 2 < -120 else 26911


K.EPSG = zone()


def _catalog(bb):
    items, off = [], 0
    while True:
        u = "https://tnmaccess.nationalmap.gov/api/v1/products?" + urllib.parse.urlencode({"datasets": "Digital Elevation Model (DEM) 1 meter", "bbox": bb, "prodFormats": "GeoTIFF", "max": 200, "offset": off})
        for k in range(3):
            try: r = json.load(urllib.request.urlopen(u, timeout=90)); break
            except Exception:
                if k == 2: raise
                time.sleep(20 * (k + 1))
        items += r["items"]; off += 200
        if off >= r["total"] or not r["items"]: break
    if not items: raise RuntimeError("the catalog lists no tile")
    return {i["downloadURL"]: (i.get("publicationDate") or "", i["title"], i.get("sizeInBytes") or 0) for i in items}


def _bucket(b):
    """The same tiles without the catalog: every California project in the USGS bucket, tiles picked by the 10 km grid square in their names (x = west edge, y = north edge, in 10 km)."""
    import re, xml.etree.ElementTree as ET
    from pyproj import Transformer
    H, N = "https://prd-tnm.s3.amazonaws.com/", "{http://s3.amazonaws.com/doc/2006-03-01/}"
    def ls(prefix, delim=""):
        tok, keys, dirs = None, [], []
        while True:
            q = {"list-type": 2, "prefix": prefix} | ({"delimiter": delim} if delim else {}) | ({"continuation-token": tok} if tok else {}); t = ET.fromstring(urllib.request.urlopen(H + "?" + urllib.parse.urlencode(q), timeout=120).read())
            keys += [(c.find(N + "Key").text, c.find(N + "LastModified").text[:10], int(c.find(N + "Size").text)) for c in t.iter(N + "Contents")]; dirs += [c.find(N + "Prefix").text for c in t.iter(N + "CommonPrefixes")]; tok = t.findtext(N + "NextContinuationToken")
            if not tok: return keys, dirs
    f = Transformer.from_crs(4326, K.EPSG, always_xy=True).transform; c = [f(x, y) for x in (b[0], b[2]) for y in (b[1], b[3])]; xs, ys = [q[0] for q in c], [q[1] for q in c]
    want = {(x, y) for x in range(int(min(xs) // 10000), int(max(xs) // 10000) + 1) for y in range(int(min(ys) // 10000) + 1, int(max(ys) // 10000) + 2)}; use = {}
    for p in ls("StagedProducts/Elevation/1m/Projects/", "/")[1]:
        if not p.split("/")[-2].upper().startswith("CA_"): continue
        for k, d, n in ls(p + "TIFF/")[0]:
            m = re.search(r"x(\d{2})y(\d{3})", k.rsplit("/", 1)[1]); z = re.search(r"USGS_1M_(\d{2})_", k)
            if k.endswith(".tif") and m and (int(m[1]), int(m[2])) in want and (not z or int(z[1]) == K.EPSG - 26900): use[H + k] = (d, k.rsplit("/", 1)[1], n)
    return use


def step_fetch():
    """City cut of OpenStreetMap, and the 1 m elevation tiles that touch the city (newest survey on top)."""
    D.mkdir(parents=True, exist_ok=True); TILES.mkdir(parents=True, exist_ok=True); b = box(); bb = ",".join(f"{v:.5f}" for v in b)
    cut = D / "city.osm.pbf"; subprocess.run(["osmium", "extract", "-b", bb, "--overwrite", "-o", str(cut), os.path.realpath(PBF)], check=True)
    subprocess.run(["osmium", "export", "-f", "geojsonseq", "-a", "type,id", "--overwrite", "-o", str(D / "sf-osm.geojsonseq"), str(cut)], check=True)
    try: use, way = _catalog(bb), "USGS catalog"
    except Exception as e: print("the USGS catalog does not answer:", repr(e)[:200], flush=True); use, way = _bucket(b), "USGS file storage, tiles picked by their grid names"
    log(step="fetch", source=way, bbox=bb, tiles=len(use), gigabytes=round(sum(v[2] for v in use.values()) / 1e9, 1), projects=sorted({u.split("/Projects/")[-1].split("/")[0] for u in use}))
    if not use: raise SystemExit("the US Geological Survey lists no 1 m tile for this city")
    got = []
    for u, v in sorted(use.items(), key=lambda q: q[1][0]):
        f = TILES / u.rsplit("/", 1)[1]
        if not f.exists(): subprocess.run(["curl", "-fsSL", "--retry", "5", "-o", str(f) + ".part", u], check=True); os.rename(str(f) + ".part", f)
        got.append(f)
    import rasterio
    keep = [str(f) for f in got if f"zone {K.EPSG - 26900}n" in rasterio.open(f).crs.to_wkt().lower()]
    if not keep: raise SystemExit(f"no tile in zone {K.EPSG - 26900}; first tile: {rasterio.open(got[0]).crs.to_wkt()[:200]}")
    (D / "tiles.txt").write_text("\n".join(keep)); subprocess.run(["gdalbuildvrt", "-q", "-overwrite", "-input_file_list", str(D / "tiles.txt"), str(D / "dem.vrt")], check=True)
    log(step="fetch", tiles_used=len(keep), other_zone=len(got) - len(keep))


def profile(feats, dem):
    """Signed and maximum grade by the rule of comfort.step_samples; features are read block by block."""
    import numpy as np, rasterio
    from rasterio.windows import Window
    from scipy.ndimage import map_coordinates
    from shapely import wkb
    from shapely.ops import linemerge
    L = {}
    for eid, t, g, skip in feats:
        if skip: continue
        line = wkb.loads(bytes(g))
        if line.geom_type == "MultiLineString":
            line = linemerge(line)
            if line.geom_type != "LineString": continue
        if line.length > 0: x, y = line.centroid.coords[0]; L.setdefault((int(x // 2000), int(y // 2000)), []).append((eid, line))
    out, blank = [], 0
    with rasterio.open(dem) as r:
        tr, nod = r.transform, r.nodata
        for k, v in L.items():
            b = np.array([q[1].bounds for q in v]); c0 = int((b[:, 0].min() - tr.c) / tr.a) - 3; c1 = int((b[:, 2].max() - tr.c) / tr.a) + 4; r0 = int((tr.f - b[:, 3].max()) / -tr.e) - 3; r1 = int((tr.f - b[:, 1].min()) / -tr.e) + 4
            z0 = r.read(1, window=Window(c0, r0, c1 - c0, r1 - r0), boundless=True, fill_value=nod if nod is not None else -999999).astype("float32")
            z0[(z0 < -500) | (z0 > 9000)] = np.nan
            if nod is not None: z0[z0 == nod] = np.nan
            for eid, line in v:
                d, xy = K._points(line, K.GRADE_STEP_M); z = map_coordinates(z0, [(tr.f - xy[:, 1]) / -tr.e - 0.5 - r0, (xy[:, 0] - tr.c) / tr.a - 0.5 - c0], order=1, mode="nearest")
                if np.isnan(z).any(): blank += 1; continue
                s = float((z[-1] - z[0]) / line.length * 100)
                if line.length <= K.GRADE_WINDOW_M: mg = abs(z[-1] - z[0]) / line.length * 100
                else: n = max(1, int(round(K.GRADE_WINDOW_M / (d[1] - d[0])))); mg = float(np.max(np.abs(z[n:] - z[:-n]) / (d[n:] - d[:-n])) * 100)
                out.append((eid, s, float(mg)))
    return out, blank


def step_grade():
    f = K._features(); out, blank = profile(f, D / "dem.vrt"); W = K.W
    X(f"drop table if exists {W}.sample; create table {W}.sample (feature_eid bigint, var text, ref_date date, local_hour smallint, value double precision)")
    with B.conn.cursor().copy(f"copy {W}.sample from stdin") as cp:
        for e, s, m in out: cp.write_row((e, "grade", None, None, s)); cp.write_row((e, "maxgrade", None, None, m))
    n = sum(1 for q in f if not q[3]); log(step="grade", features=n, with_grade=len(out), without_elevation=blank)
    if len(out) < 0.95 * n: raise SystemExit("fewer than 95% of the features have an elevation")


def _place(table, geoid):
    """One city's row of an ACS 2020-2024 table, from the same summary files as the tracts."""
    import requests
    from gkg.stage2_demographics import SF_URL
    f = ROOT / f"{table}-places06.dat"; ROOT.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        with requests.get(SF_URL.format(y=S.ACS_YEAR, t=table), stream=True, timeout=600) as q:
            q.raise_for_status(); q.encoding = "utf-8"; L = q.iter_lines(decode_unicode=True); h = next(L); k = [h] + [x for x in L if x.startswith("1600000US06")]
        f.write_text("\n".join(k) + "\n")
    L = f.read_text().splitlines(); h = L[0].split("|"); return next(dict(zip(h, x.split("|"))) for x in L[1:] if x.split("|")[0] == "1600000US" + geoid)


def step_stats():
    import geopandas as gpd
    S.SOURCES = {k: v for k, v in S.SOURCES.items() if k in ("acs5y2024", "tiger2024")}; S.step_individuals(); S.drop_src("stat:tract")
    acs = {}
    for t in ("b01003", "b19001"):
        for g, d in S._acs(t).items(): acs.setdefault(g, {}).update(d)
    a = gpd.read_file(f"zip://{S.DATA}/tiger/2024/tl_2024_06_tract.zip", ignore_geometry=True); land = dict(zip(a.GEOID, a.ALAND)); geoid = os.environ["PLACE_GEOID"]
    p = gpd.read_file(f"zip://{S.DATA}/tiger/2024/tl_2024_06_place.zip", ignore_geometry=True); pl = float(p.loc[p.GEOID == geoid, "ALAND"].iloc[0]) / 1e6
    T = Q("select t.geoid, e.eid, t.population, t.households, t.acs5_end_year, t.share_in_core from gkg.census_tract t join gkg.entity e on e.geofence_id=t.geofence_id and e.urn=t.urn where t.geofence_id=%(g)s", {"g": G})
    if any(r[4] != S.ACS_YEAR for r in T): raise SystemExit("the tracts are not ACS 2020-2024")
    c = Q("select eid, urn from gkg.entity where geofence_id=%(g)s and uko_class='uko:City' and urn like %(u)s", {"g": G, "u": "%" + geoid})
    if len(c) != 1: raise SystemExit(f"expected one City entity for {geoid}, found {c}")
    sa, st = S.src_eid("acs5y2024"), S.src_eid("tiger2024"); rows = []; n_in = 0
    U = lambda g, v: S.murn("PlaceStatistic", G, g, v, S.ACS_YEAR); base = dict(p0=S.ACS_PERIOD[0], p1=S.ACS_PERIOD[1], moe_level=0.90, source=sa, cls="uko:PlaceStatistic"); tl = dict(cls="uko:PlaceStatistic", variable="VAR_LAND_AREA_KM2", unit="square kilometers", p0=S.TIGER_PERIOD[0], p1=S.TIGER_PERIOD[1], proc="PROC_TIGER_LAND_AREA", source=st)
    for g, f, pop, hh, _, core in T:
        m = lambda v: S._n(acs.get(g, {}).get(v))
        rows += [dict(base, feature=f, urn=U(g, "pop"), variable="VAR_POPULATION", value=pop, unit="persons", moe=m("B01003_M001"), proc="PROC_ACS_5YR", table="B01003"),
                 dict(base, feature=f, urn=U(g, "hh"), variable="VAR_HOUSEHOLDS", value=hh, unit="households", moe=m("B19001_M001"), proc="PROC_ACS_5YR", table="B19001"),
                 dict(tl, feature=f, urn=U(g, "land"), value=land[g] / 1e6, table="tl_2024_06_tract ALAND")]
        n_in += (core or 0) >= 0.5
    city = {}
    for k, v, u, t in (("pop", "VAR_POPULATION", "persons", "B01003"), ("hh", "VAR_HOUSEHOLDS", "households", "B19001")):
        q = _place(t.lower(), geoid); city[k] = S._n(q[t + "_E001"]); rows.append(dict(base, feature=c[0][0], urn=U(geoid, k), variable=v, value=city[k], unit=u, moe=S._n(q[t + "_M001"]), proc="PROC_ACS_5YR", table=f"{t}, place {geoid}"))
    rows.append(dict(tl, feature=c[0][0], urn=U(geoid, "land"), value=pl, table=f"tl_2024_06_place ALAND (GEOID {geoid})"))
    S.add_values("place_statistic", "stat:tract", [r for r in rows if r["value"] is not None])
    src, me = "GKG place statistics, city build (relations/city_parts.py)", "measured values in gkg.measured_value"; j = "join gkg.entity i on i.geofence_id='" + G + "' and i.urn='urn:urban-kg:'||v."
    for r in ("uko:hasPlaceStatistic", "sosa:observedProperty", "uko:valueSource", "sosa:usedProcedure"): K.C.reset_source(r, src, me)
    w = "where v.kind='place_statistic'"
    edges("uko:hasPlaceStatistic", src, me, f"select v.feature_eid, v.eid, null::real from gkg.measured_value v {w}"); edges("uko:valueSource", src, me, f"select v.eid, v.source_eid, null::real from gkg.measured_value v {w}")
    edges("sosa:observedProperty", src, me, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}variable {w}"); edges("sosa:usedProcedure", src, me, f"select v.eid, i.eid, null::real from gkg.measured_value v {j}procedure {w}")
    log(step="stats", tracts=len(T), tracts_in_city=n_in, city=city, values=Q("select variable, count(*) from gkg.measured_value where kind='place_statistic' group by 1"))


def step_check():
    log(step="check", values=Q("select kind, variable, count(*), round(min(value)::numeric,2), round(percentile_cont(0.5) within group (order by value)::numeric,2), round(max(value)::numeric,2) from gkg.measured_value where kind in ('comfort','place_statistic') group by 1,2 order by 1,2"),
        street_slope_against_10m_model=Q("""select count(*), round(corr(v.value, s.max_abs_grade * 100)::numeric, 3), round(percentile_cont(0.5) within group (order by abs(v.value))::numeric, 2), round(percentile_cont(0.5) within group (order by s.max_abs_grade * 100)::numeric, 2)
          from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid join gkg.road_segment s on s.geofence_id=e.geofence_id and s.urn=e.urn where v.variable='uko:VAR_MAX_GRADE_PCT' and v.value is not null and s.max_abs_grade is not null"""),
        edges=Q("""select r.curie, p.source, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p using (pid) where p.source in (%(a)s, %(b)s) group by 1,2 order by 1,2""", {"a": K.EDGE_SRC, "b": "GKG place statistics, city build (relations/city_parts.py)"}),
        stress=Q("select level_of_traffic_stress, count(*) from gkg.road_segment where lts_inputs is not null group by 1 order by 1"))


def compare_sf():
    """Read only: this module's slopes for San Francisco from the USGS 1 m model against the values stored in geometis_common."""
    import numpy as np, pandas as pd
    if G != "us-ca-san-francisco": raise SystemExit("compare-sf needs San Francisco")
    f = K._features(); o = pd.DataFrame(profile(f, Path.home() / "geometis-data/gkg/public/2026-12-06-comfort/dem_1m.vrt")[0], columns=["eid", "s", "m"]).set_index("eid")
    q = pd.DataFrame(Q("select feature_eid, variable, value from gkg.measured_value where kind='comfort' and variable in ('uko:VAR_SIGNED_GRADE_PCT','uko:VAR_MAX_GRADE_PCT')"), columns=["eid", "v", "x"]).pivot(index="eid", columns="v", values="x").join(o, how="inner")
    for a, b in (("uko:VAR_SIGNED_GRADE_PCT", "s"), ("uko:VAR_MAX_GRADE_PCT", "m")):
        z = q[[a, b]].dropna().astype(float); e = (z[a] - z[b]).abs(); print(b, "features", len(z), "correlation", round(z[a].corr(z[b]), 4), "median", round(z[a].median(), 2), round(z[b].median(), 2), "absolute difference, median and 95th percentile", round(e.median(), 3), round(e.quantile(0.95), 3))


STEPS = {"fetch": step_fetch, "stage": K.step_stage, "grade": step_grade, "load": K.step_load, "edges": K.step_edges, "lts": K.step_lts, "stats": step_stats, "check": step_check, "compare-sf": compare_sf}
if __name__ == "__main__":
    for s in sys.argv[1:]: t0 = time.time(); STEPS[s](); log(step=s, status="done", seconds=round(time.time() - t0, 1))
