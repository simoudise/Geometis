"""Walking and cycling comfort attributes for San Francisco (Evangelos's comfort brief, 2026-12-06).

python -m relations.comfort STEP     (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: stage rasters samples load edges lts check export spectra

Public data only; nothing here reads trip tables. Release 2026-12-06 (UKO 15.13.0, MLO 1.10.0) holds the terms.

Sources (downloaded by jobs 413 and 415 into ~/geometis-data/gkg/public/2026-12-06-comfort, MANIFEST.tsv beside them):
- USGS 3DEP 1 m DEM, project CA_SanFrancisco_B23 (2023 lidar), tiles x54y418, x54y419, x55y418, x55y419; public domain.
- Meta and WRI High Resolution Canopy Height Maps, California edition (alsgedi_ca_v5_float), values in centimeters
  (file metadata UNITS=CENTIMETERS), warped to EPSG:26910 at 1 m; CC BY 4.0; imagery 2018-2020 (Maxar).
- Overture building heights already in gkg.building; the buildings theme is ODbL 1.0 because it includes OSM.
- BTS National Transportation Noise Map, road noise, 2022 release (2023 road volumes), California raster, 30 m,
  LAeq,24 in dBA, cells below 45 dBA left out by BTS; public domain; downloaded by Evangelos on 2026-12-06.
- DataSF Sidewalk Widths (2014), 4g86-grxu; Curb Ramps, ch9w-7kih; PDDL 1.0.
- OpenStreetMap, Geofabrik Northern California extract of 2026-10-21 cut to San Francisco (sf.osm.pbf); ODbL 1.0.
  Overture transportation segments, which carry the surface tag, are themselves ODbL.

Rules (set by this loader; every rule is stated in the report):
- Features: road segments and pedestrian edges inside the San Francisco core. Bridges and tunnels get no grade or shade,
  because the DEM gives the ground under a bridge and above a tunnel.
- Grade: elevation sampled bilinearly every 2 m along the feature. Signed grade = (last - first) / length * 100,
  positive when the feature climbs in its stored direction. Maximum grade = largest absolute rise over any 10 m window
  (the whole feature when shorter than 10 m).
- Shade: surface heights = DEM + the 2023 lidar surface (highest non-noise return per 1 m cell, after a 3x3 minimum
  filter that removes wires and poles) where the lidar has a value, else DEM + max(canopy height, building height). A point every 5 m along the feature, 0.1 m above
  the ground, is shaded when the canopy or a building at the point is taller than 2.5 m, or when the surface along the
  ray toward the sun rises above the ray within 1,500 m. Shade fraction = shaded points / points. Reference dates
  2026-06-21, 2026-09-22, 2026-12-21; local clock hours 8, 10, 12, 14, 16, 18; plus 2026-06-21 15:00 (fingerprint factor
  18); positions with the sun lower than 2
  degrees get no value. Buildings without a height do not cast shadows (count reported).
- Noise: the 30 m cell under each point every 5 m; the value is the energy mean 10*log10(mean(10^(L/10))) of the
  points that have a value, kept only when at least half of the points have one.
- Lit: OSM lit tag of the ways that make up the feature (gkg.osm_crosswalk), length-weighted; 1 for yes, 0 for no;
  other values and untagged ways give nothing.
- Surface: the feature's surface_type from the Overture build (an OSM tag), as categoryValue.
- Sidewalk width: DataSF sidewalk_f (feet, positive values only; the dataset says negative means varies and 0 is mostly
  unknown) converted to meters, on the road segments that share the CNN (gkg.cnn_segment_map). Side 'Both' gives one
  value with no street side; N, S, E and W give left or right of the segment's stored direction.
- Curb ramps: DataSF rows with crexist = 1 become uko:CurbRamp; uko:curbRampAt goes to the intersection node mapped to
  the row's CNN (gkg.cnn_node_map), else the nearest node within 30 m. conditionscore 1-100 becomes a comfort
  observation; 0 and negative scores are codes the dataset does not document and are kept only as properties.
- Seating: OSM nodes amenity=bench, and leisure=picnic_table; uko:seatingNear from every feature within 100 m, edge
  value = distance in meters, so a query can apply any threshold up to 100 m.
- Entrances: OSM nodes with an entrance tag, except railway=subway_entrance; uko:stepFreeAccess from the wheelchair tag
  (yes, limited, no) where present; uko:entranceOf only when the entrance lies within 1 m of exactly one building that
  holds exactly one place (gkg.place_building), because uko:entranceOf is functional.
- Level of traffic stress (Evangelos, 2026-12-06 13:35, option 1): the contracted uko:levelOfTrafficStress on
  gkg.road_segment, by Mekuria, Furth and Nixon (2012), MTI Report 11-19, Tables 2-4, from posted speed, OSM lanes and the
  SFMTA bikeway class. A value is written only when the inputs fix it; otherwise lts_low and lts_high bound it.
  Motorways (bicycles prohibited), tracks, parking aisles and driveways get none. Residential and living streets without
  an OSM lanes tag get 2 lanes, or 1 when the way is tagged one-way (Evangelos, 2026-12-07 12:56).
"""
import json, math, os, sys, time
from datetime import date, datetime, timedelta, timezone

from relations import build as B
from relations.build import X, Q, log, edges
from relations import curbs as C

G = "us-ca-san-francisco"
W = "gkg_comfortwork"
U = "urn:urban-kg:"
DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-06-comfort")
KIND = "comfort"
SRC = "comfort"
TODAY = date.today().isoformat()
EPSG = 26910
X0, Y0, X1, Y1 = 540000, 4170000, 560000, 4190000
DATES = ["2026-06-21", "2026-09-22", "2026-12-21"]
HOURS = [8, 10, 12, 14, 16, 18]
# Extra sun positions beyond DATES x HOURS. 2026-06-21 15:00 feeds the summer-shade component of fingerprint factor 18
# (walking comfort), which Evangelos approved on 2026-12-07 at 18:20.
EXTRA_POSITIONS = [("2026-06-21", 15)]
GRADE_UNRELIABLE = "not reliable: the line crosses a structure edge that the elevation model does not resolve"
POSITIONS = [(d, h) for d in DATES for h in HOURS] + EXTRA_POSITIONS
SAMPLE_M, GRADE_STEP_M, GRADE_WINDOW_M = 5.0, 2.0, 10.0
OVERHEAD_M, EYE_M, RAY_MAX_M, MIN_ALT = 2.5, 0.1, 1500.0, 2.0
SEAT_NEAR_M = 100.0

DS = {  # data sources: urn suffix -> (name, url, licence, source date, resolution m)
    "usgs-3dep-1m-sf-2023": ("USGS 3DEP 1 m DEM, CA_SanFrancisco_B23", "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CA_SanFrancisco_B23/",
                             "public domain (USGS)", "2024-08-26", 1.0),
    "usgs-3dep-lpc-sf-2023": ("USGS 3DEP lidar point cloud CA_SanFrancisco_1_B23 (EPT on AWS usgs-lidar-public)",
                              "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanFrancisco_1_B23/ept.json", "public domain (USGS)",
                              "2023-12-31", 1.0),
    "meta-wri-chm-ca": ("Meta and WRI High Resolution Canopy Height Maps, California (alsgedi_ca_v5_float)",
                        "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/California/alsgedi_ca_v5_float/", "CC BY 4.0", "2020-12-31", 1.0),
    "overture-buildings": ("Overture Maps buildings (heights) in the GKG build", "https://docs.overturemaps.org/guides/buildings", "ODbL 1.0", None, None),
    "bts-ntnm-road-2022": ("BTS National Transportation Noise Map, road noise, 2022 release (2023 volumes)",
                           "https://www.bts.gov/geospatial/national-transportation-noise-map", "public domain (USDOT BTS)", "2026-05-01", 30.0),
    "datasf-sidewalk-widths": ("DataSF Sidewalk Widths (2014), 4g86-grxu", "https://data.sfgov.org/d/4g86-grxu", "PDDL 1.0", "2014-12-31", None),
    "datasf-curb-ramps": ("DataSF Curb Ramps, ch9w-7kih", "https://data.sfgov.org/d/ch9w-7kih", "PDDL 1.0", "2026-10-24", None),
    "osm-geofabrik-norcal-2026-10-21": ("OpenStreetMap, Geofabrik Northern California extract", "https://download.geofabrik.de/north-america/us/california/norcal.html",
                                        "ODbL 1.0", "2026-10-21", None),
    "overture-transportation": ("Overture Maps transportation segments in the GKG build (OSM-derived tags)", "https://overturemaps.org", "ODbL 1.0", None, None),
}
VAR = {"grade": "VAR_SIGNED_GRADE_PCT", "maxgrade": "VAR_MAX_GRADE_PCT", "width": "VAR_SIDEWALK_WIDTH_M", "surface": "VAR_SURFACE",
       "lit": "VAR_LIT", "shade": "VAR_SHADE_FRACTION", "noise": "VAR_TRANSPORT_NOISE_LAEQ24_DBA", "ramp": "VAR_CURB_RAMP_CONDITION_SCORE"}
UNIT = {"grade": "percent", "maxgrade": "percent", "width": "meters", "surface": None, "lit": "1 lit, 0 not lit", "shade": "share 0-1",
        "noise": "dBA", "ramp": "inventory score 1-100"}
PROC = {"grade": "PROC_DEM_PROFILE_GRADE", "maxgrade": "PROC_DEM_PROFILE_GRADE", "width": "PROC_SOURCE_TAG", "surface": "PROC_SOURCE_TAG",
        "lit": "PROC_SOURCE_TAG", "shade": "PROC_SHADOW_CASTING", "noise": "PROC_RASTER_ALONG_FEATURE", "ramp": "PROC_SOURCE_TAG"}
DERIV = {"grade": "computed", "maxgrade": "computed", "width": "observed", "surface": "observed", "lit": "observed", "shade": "computed",
         "noise": "computed", "ramp": "observed"}
SOURCE = {"grade": "usgs-3dep-1m-sf-2023", "maxgrade": "usgs-3dep-1m-sf-2023", "width": "datasf-sidewalk-widths",
          "surface": "overture-transportation", "lit": "osm-geofabrik-norcal-2026-10-21", "shade": "meta-wri-chm-ca",
          "noise": "bts-ntnm-road-2022", "ramp": "datasf-curb-ramps"}
if os.path.exists(f"{DIR}/lidar_dsm_1m.tif"):
    SOURCE["shade"] = "usgs-3dep-lpc-sf-2023"

# Common-source graph (GEOMETIS_SOURCE_SET=common; build plan docs/common-graph-build-plan-2026-12-16.md, decisions C1
# and C6 of December 16, 2026). One adapter per source for all eight graded cities, so:
# - ground elevation (grade, and the ground under the shade model) comes from the lidar point cloud's ground returns
#   (class 2), not from the USGS 1 m DEM product (C6 item 3); the rasters live in their own folder, COMMON_DIR;
# - canopy heights come from the global Meta and WRI product v6, not the California v5 edition (C6 item 4);
# - the DataSF sidewalk widths and curb ramps are left out (C1), so are their variables and uko:curbRampAt;
# - level of traffic stress uses posted speed and OpenStreetMap lanes and cycleway tags only (C6 item 6): no DataSF
#   speed limits and no SFMTA bikeway classes. The OSM cycleway tags map to the classes of MTI Report 11-19 as
#   track or separate -> IV (separated bikeway), lane -> II (bike lane), shared_lane and share_busway -> III (mixed
#   traffic); any side counts, as with the SFMTA classes in the full build.
COMMON = os.environ.get("GEOMETIS_SOURCE_SET", "full") == "common"
# Canopy height units: California v5 stores centimeters (UNITS=CENTIMETERS); global v6 stores whole meters as bytes
# (UNITS=METERS, read by job 515).
CHM_DIVISOR = 1.0 if COMMON else 100.0
COMMON_DIR = os.path.expanduser("~/geometis-data/gkg/public/2026-12-16-common-comfort")
CYCLEWAY_KEYS = ("cycleway", "cycleway:both", "cycleway:left", "cycleway:right")
OSM_BIKEWAY = {"track": "IV", "separate": "IV", "lane": "II", "shared_lane": "III", "share_busway": "III"}
if COMMON:
    DIR = COMMON_DIR
    DS = {k: v for k, v in DS.items() if not k.startswith("datasf-") and k not in ("usgs-3dep-1m-sf-2023", "meta-wri-chm-ca")}
    DS["meta-wri-chm-global-v6"] = ("Meta and WRI High Resolution Canopy Height Maps, global (alsgedi_global_v6_float)",
                                    "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/", "CC BY 4.0", None, 1.0)
    for d in (VAR, UNIT, PROC, DERIV, SOURCE):
        d.pop("width", None); d.pop("ramp", None)
    SOURCE.update(grade="usgs-3dep-lpc-sf-2023", maxgrade="usgs-3dep-lpc-sf-2023", shade="usgs-3dep-lpc-sf-2023")


# --------------------------------------------------------------------------- sun position (NOAA solar calculator equations)

def sun(lat, lon, when_utc):
    """Solar altitude and azimuth (degrees, azimuth clockwise from north) for a UTC datetime."""
    jd = when_utc.timestamp() / 86400.0 + 2440587.5
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    mr = math.radians(m)
    c = math.sin(mr) * (1.914602 - t * (0.004817 + 0.000014 * t)) + math.sin(2 * mr) * (0.019993 - 0.000101 * t) + math.sin(3 * mr) * 0.000289
    om = 125.04 - 1934.136 * t
    lam = l0 + c - 0.00569 - 0.00478 * math.sin(math.radians(om))
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(om))
    dec = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    y = math.tan(math.radians(eps / 2)) ** 2
    l0r = math.radians(l0)
    eqt = 4 * math.degrees(y * math.sin(2 * l0r) - 2 * e * math.sin(mr) + 4 * e * y * math.sin(mr) * math.cos(2 * l0r)
                           - 0.5 * y * y * math.sin(4 * l0r) - 1.25 * e * e * math.sin(2 * mr))
    minutes = when_utc.hour * 60 + when_utc.minute + when_utc.second / 60
    tst = (minutes + eqt + 4 * lon) % 1440
    ha = tst / 4 - 180
    latr, decr, har = math.radians(lat), math.radians(dec), math.radians(ha)
    cz = math.sin(latr) * math.sin(decr) + math.cos(latr) * math.cos(decr) * math.cos(har)
    zen = math.degrees(math.acos(max(-1, min(1, cz))))
    az = math.degrees(math.atan2(math.sin(har), math.cos(har) * math.sin(latr) - math.tan(decr) * math.cos(latr))) + 180
    return 90 - zen, az % 360


def local_to_utc(d, hour):
    """San Francisco clock time to UTC: daylight time from the second Sunday of March to the first Sunday of November."""
    y = int(d[:4])
    mar = date(y, 3, 8) + timedelta(days=(6 - date(y, 3, 8).weekday()) % 7)
    nov = date(y, 11, 1) + timedelta(days=(6 - date(y, 11, 1).weekday()) % 7)
    dd = date.fromisoformat(d)
    off = 7 if mar <= dd < nov else 8
    return datetime(dd.year, dd.month, dd.day, hour, tzinfo=timezone.utc) + timedelta(hours=off)


# --------------------------------------------------------------------------- steps

def step_stage():
    """OSM ways (lit) and nodes (benches, picnic tables, entrances) from the geojsonseq export; DataSF tables."""
    X(f"create schema if not exists {W}")
    X(f"""drop table if exists {W}.osm_way_lit; create table {W}.osm_way_lit (way_id bigint, lit text);
          drop table if exists {W}.osm_way_tags; create table {W}.osm_way_tags (way_id bigint, tags jsonb);
          drop table if exists {W}.osm_node; create table {W}.osm_node (node_id bigint, kind text, tags jsonb,
          geom geometry(Point, 4326))""")
    n_lit = n_node = 0
    nodes, ways = [], []
    with B.conn.cursor().copy(f"copy {W}.osm_way_lit from stdin") as cw, open(f"{DIR}/sf-osm.geojsonseq", encoding="utf-8") as fh:
        for line in fh:
            f = json.loads(line.lstrip("\x1e"))
            p, g = f["properties"], f["geometry"]
            if p.get("@type") == "way" and "lit" in p:
                cw.write_row([p["@id"], p["lit"]]); n_lit += 1
            if p.get("@type") == "way" and "highway" in p:
                ways.append([p["@id"], json.dumps({k: p[k] for k in ("highway", "lanes", "lanes:forward", "lanes:backward", "oneway")
                                                    + (CYCLEWAY_KEYS if COMMON else ()) if k in p})])
            elif p.get("@type") == "node" and g and g["type"] == "Point":
                k = ("seating" if p.get("amenity") == "bench" or p.get("leisure") == "picnic_table" else
                     "entrance" if "entrance" in p and p.get("railway") != "subway_entrance" else None)
                if k:
                    nodes.append([p["@id"], k, json.dumps(p), f"SRID=4326;POINT({g['coordinates'][0]} {g['coordinates'][1]})"])
    with B.conn.cursor().copy(f"copy {W}.osm_node from stdin") as cp:
        for r in nodes:
            cp.write_row(r); n_node += 1
    with B.conn.cursor().copy(f"copy {W}.osm_way_tags from stdin") as cp:
        for r in ways:
            cp.write_row(r)
    for t, k in (("osm_way_lit", "way_id"), ("osm_way_tags", "way_id"), ("osm_node", "node_id")):   # osmium writes a closed way twice
        X(f"delete from {W}.{t} a using {W}.{t} b where a.{k}=b.{k} and a.ctid > b.ctid; alter table {W}.{t} add primary key ({k})")
    if COMMON:
        log(step="stage", source_set="common", osm_ways_lit=n_lit, osm_nodes=Q(f"select kind, count(*) from {W}.osm_node group by 1"),
            datasf="left out (C1)")
        return
    X(f"""drop table if exists {W}.sidewalk; create table {W}.sidewalk (cnn text, side text, sidewalk_f real, width_min real, width_reco real,
          class text, geom geometry(Geometry, 4326));
          drop table if exists {W}.ramp; create table {W}.ramp (locid text primary key, cnn text, crexist text, score real, props jsonb,
          geom geometry(Point, 4326))""")
    sw = json.load(open(f"{DIR}/raw/datasf_4g86-grxu.geojson"))["features"]
    num = lambda v: float(v) if v not in (None, "") else None
    with B.conn.cursor().copy(f"copy {W}.sidewalk from stdin") as cp:
        for f in sw:
            p = f["properties"]
            cp.write_row([p["cnn"], p["side"], num(p["sidewalk_f"]), num(p["width_min"]), num(p["width_reco"]), p["class"],
                          "SRID=4326;" + _wkt(f["geometry"]) if f["geometry"] else None])
    rp = json.load(open(f"{DIR}/raw/datasf_ch9w-7kih.geojson"))["features"]
    seen = set()
    with B.conn.cursor().copy(f"copy {W}.ramp from stdin") as cp:
        for f in rp:
            p = f["properties"]
            if p["locid"] in seen or not f["geometry"]:
                continue
            seen.add(p["locid"])
            cp.write_row([p["locid"], p["cnn"], p["crexist"], num(p["conditionscore"]), json.dumps(p), "SRID=4326;" + _wkt(f["geometry"])])
    log(step="stage", osm_ways_lit=n_lit, osm_nodes=Q(f"select kind, count(*) from {W}.osm_node group by 1"),
        sidewalk_rows=len(sw), ramp_rows=len(seen), ramps_existing=Q(f"select count(*) from {W}.ramp where crexist='1'")[0][0])


def _wkt(g):
    from shapely.geometry import shape
    return shape(g).wkt


def step_rasters():
    """Building-height raster on the DEM grid, then the surface-height raster dsm_1m.tif (float32, meters)."""
    import numpy as np, rasterio
    from rasterio.features import rasterize
    from shapely import wkb
    with rasterio.open(f"{DIR}/dem_1m.vrt") as r:
        win = rasterio.windows.from_bounds(X0, Y0, X1, Y1, r.transform)
        dem = r.read(1, window=win, boundless=True, fill_value=np.nan).astype("float32")
        tr = r.window_transform(win)
        nod = r.nodata
    dem[dem == nod] = np.nan
    rows = Q(f"""select ST_AsBinary(ST_Transform(geom, {EPSG})), coalesce(height, -1) from gkg.building
                 where geom && ST_Transform(ST_MakeEnvelope({X0},{Y0},{X1},{Y1},{EPSG}), 4326) order by coalesce(height, -1)""")
    shapes = [(wkb.loads(bytes(g)), h) for g, h in rows if h > 0]
    bld = rasterize(shapes, out_shape=dem.shape, transform=tr, fill=0, dtype="float32")
    with rasterio.open(f"{DIR}/chm_1m.tif") as r:
        chm = r.read(1, window=rasterio.windows.from_bounds(X0, Y0, X1, Y1, r.transform), out_shape=dem.shape).astype("float32") / CHM_DIVISOR
    obj = np.maximum(chm, bld)
    lidar_share = 0.0
    if os.path.exists(f"{DIR}/lidar_dsm_1m.tif"):
        # Measured surface from the 2023 lidar (highest non-noise return per 1 m cell, job 426) replaces canopy and
        # building heights wherever it has a value. A 3x3 minimum filter removes objects narrower than about 2 m
        # (overhead wires, poles), which the lidar classification leaves in class 1; it trims crowns and roofs by 1 m.
        from scipy.ndimage import minimum_filter
        with rasterio.open(f"{DIR}/lidar_dsm_1m.tif") as r:
            lid = r.read(1, window=rasterio.windows.from_bounds(X0, Y0, X1, Y1, r.transform), out_shape=dem.shape).astype("float32")
        ok = np.isfinite(lid) & (lid > -1000) & np.isfinite(dem)
        comb = np.where(ok, np.maximum(lid - dem, 0), obj)
        obj = np.where(ok, minimum_filter(comb, size=3), obj).astype("float32")
        lidar_share = float(ok.mean())
        del lid, comb
    dsm = dem + obj
    prof = dict(driver="GTiff", height=dem.shape[0], width=dem.shape[1], count=1, dtype="float32", crs=f"EPSG:{EPSG}", transform=tr,
                compress="deflate", tiled=True, nodata=np.nan, BIGTIFF="YES")
    for name, a in (("dem_grid.tif", dem), ("obj_1m.tif", obj), ("dsm_1m.tif", dsm)):
        with rasterio.open(f"{DIR}/{name}", "w", **prof) as o:
            o.write(a, 1)
    log(step="rasters", lidar_cell_share=lidar_share, buildings=len(rows), buildings_without_height=sum(1 for _, h in rows if h <= 0),
        dem_nan_share=float(np.isnan(dem).mean()), canopy_over_2_5m_share=float((chm > 2.5).mean()), building_share=float((bld > 0).mean()))


def _features():
    return Q(f"""select e.eid, 'road' t, ST_AsBinary(ST_Transform(s.geom, {EPSG})), coalesce(s.is_bridge, false) or coalesce(s.is_tunnel, false)
                 from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                 where s.geofence_id='{G}' and s.in_core
                 union all
                 select e.eid, 'ped', ST_AsBinary(ST_Transform(s.geom, {EPSG})), coalesce(s.is_bridge, false) or coalesce(s.is_tunnel, false)
                 from gkg.pedestrian_edge s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                 where s.geofence_id='{G}' and s.in_core""")


def _points(line, step):
    import numpy as np, shapely
    n = max(1, int(round(line.length / step)))
    d = np.linspace(0, line.length, n + 1)
    xy = shapely.get_coordinates(shapely.line_interpolate_point(line, d))[:, :2]
    return d, xy


def step_samples():
    """Grade, shade and noise per feature, into {W}.sample (feature eid, variable, ref_date, local_hour, value)."""
    import numpy as np, rasterio
    from scipy.ndimage import map_coordinates
    from shapely import wkb
    with rasterio.open(f"{DIR}/dem_grid.tif") as r:
        dem, tr = r.read(1), r.transform
    with rasterio.open(f"{DIR}/dsm_1m.tif") as r:
        dsm = r.read(1)
    with rasterio.open(f"{DIR}/obj_1m.tif") as r:
        obj = r.read(1)
    dsm_f = np.nan_to_num(dsm, nan=-1e4)
    with rasterio.open(f"{DIR}/noise_road_30m.tif") as r:
        noise, ntr, nnod = r.read(1), r.transform, r.nodata
    H, Wd = dem.shape
    rc = lambda xy: ((tr.f - xy[:, 1]) / -tr.e - 0.5, (xy[:, 0] - tr.c) / tr.a - 0.5)   # fractional row, col of cell centers
    feats = _features()
    out = []
    pts_all, owner = [], []
    for eid, t, g, skip in feats:
        line = wkb.loads(bytes(g))
        if line.geom_type == "MultiLineString":
            from shapely.ops import linemerge
            line = linemerge(line)
            if line.geom_type != "LineString":
                continue
        if line.length <= 0:
            continue
        # noise (bridges and tunnels included: the noise map is not a ground model)
        _, xy5 = _points(line, SAMPLE_M)
        nr = ((ntr.f - xy5[:, 1]) / -ntr.e).astype(int); ncol = ((xy5[:, 0] - ntr.c) / ntr.a).astype(int)
        ok = (nr >= 0) & (nr < noise.shape[0]) & (ncol >= 0) & (ncol < noise.shape[1])
        lv = noise[nr[ok], ncol[ok]]
        lv = lv[(lv < 1e30) & (lv > 0)]
        if len(lv) >= 0.5 * len(xy5):
            out.append((eid, "noise", None, None, float(10 * np.log10(np.mean(10 ** (lv / 10))))))
        if skip:
            continue
        d, xy = _points(line, GRADE_STEP_M)
        r_, c_ = rc(xy)
        z = map_coordinates(dem, [r_, c_], order=1, mode="nearest")
        if np.isnan(z).any():
            continue
        out.append((eid, "grade", None, None, float((z[-1] - z[0]) / line.length * 100)))
        if line.length <= GRADE_WINDOW_M:
            mg = abs(z[-1] - z[0]) / line.length * 100
        else:
            k = max(1, int(round(GRADE_WINDOW_M / (d[1] - d[0]))))
            mg = float(np.max(np.abs(z[k:] - z[:-k]) / (d[k:] - d[:-k])) * 100)
        out.append((eid, "maxgrade", None, None, float(mg)))
        pts_all.append(xy5); owner.append(np.full(len(xy5), eid))
    P = np.concatenate(pts_all); O = np.concatenate(owner)
    pr, pc = rc(P)
    z0 = map_coordinates(dem, [pr, pc], order=1, mode="nearest") + EYE_M
    overhead = map_coordinates(obj, [pr, pc], order=0, mode="nearest") > OVERHEAD_M
    lat, lon = 37.76, -122.44
    steps = np.concatenate([np.arange(1, 100, 1.0), np.arange(100, 300, 2.0), np.arange(300, RAY_MAX_M + 1, 5.0)])
    order = np.argsort(O, kind="stable")
    O_s = O[order]
    uniq, start = np.unique(O_s, return_index=True)
    shade_stats = []
    for dd, hh in POSITIONS:
        alt, az = sun(lat, lon, local_to_utc(dd, hh))
        if alt < MIN_ALT:
            shade_stats.append((dd, hh, round(alt, 1), None)); continue
        dx, dy, tn = math.sin(math.radians(az)), math.cos(math.radians(az)), math.tan(math.radians(alt))
        shaded = overhead.copy()
        live = np.where(~shaded)[0]
        for s in steps:
            if len(live) == 0:
                break
            xs, ys = P[live, 0] + dx * s, P[live, 1] + dy * s
            rr = ((tr.f - ys) / -tr.e).astype(int); cc = ((xs - tr.c) / tr.a).astype(int)
            inside = (rr >= 0) & (rr < H) & (cc >= 0) & (cc < Wd)
            hit = np.zeros(len(live), bool)
            hit[inside] = dsm_f[rr[inside], cc[inside]] > z0[live[inside]] + s * tn
            shaded[live[hit]] = True
            live = live[~hit & inside]
        frac = np.add.reduceat(shaded[order].astype(float), start) / np.diff(np.append(start, len(O_s)))
        out.extend((int(e), "shade", dd, hh, float(f)) for e, f in zip(uniq, frac))
        shade_stats.append((dd, hh, round(alt, 1), round(float(frac.mean()), 3)))
    X(f"drop table if exists {W}.sample; create table {W}.sample (feature_eid bigint, var text, ref_date date, local_hour smallint, value double precision)")
    with B.conn.cursor().copy(f"copy {W}.sample from stdin") as cp:
        for r in out:
            cp.write_row(r)
    log(step="samples", features=len(feats), shade_points=len(P), rows=len(out), shade_by_position=shade_stats,
        by_var=Q(f"select var, count(*), round(avg(value)::numeric, 3) from {W}.sample group by 1 order by 1"))


def _bearing_sql(g):
    return f"degrees(ST_Azimuth(ST_StartPoint(ST_Transform({g},{EPSG})), ST_EndPoint(ST_Transform({g},{EPSG}))))"


def step_load():
    X(f"""alter table gkg.measured_value add column if not exists derivation text, add column if not exists ref_date date,
          add column if not exists local_hour smallint, add column if not exists street_side text, add column if not exists category_value text""")
    X(f"delete from gkg.measured_value where kind='{KIND}'")
    X(f"delete from gkg.entity where geofence_id='{G}' and src='{SRC}'")
    X(f"delete from gkg.aux_entity where geofence_id='{G}' and kind like 'comfort_%%'")
    # individuals and data sources
    for v in VAR.values():
        C.ent(U + v, "uko:ComfortVariable", "uko_individual")
    for p in set(PROC.values()):
        C.ent(U + p, "uko:EstimationProcedure", "uko_individual")
    for dv in ("OBSERVED", "COMPUTED"):
        C.ent(U + "DERIVATION_" + dv, "uko:ValueDerivation", "uko_individual")
    for k, (name, url, lic, sdate, res) in DS.items():
        u = f"{U}DataSource:{k}"
        X("insert into gkg.aux_entity values (%(g)s, %(u)s, 'uko:DataSource', 'data_source', %(n)s, %(p)s, null) "
          "on conflict (geofence_id, urn) do update set name=excluded.name, props=excluded.props",
          {"g": G, "u": u, "n": name, "p": json.dumps({"url": url, "sourceLicense": lic, "sourceDate": sdate, "retrievedOn": "2026-12-06",
                                                        "spatialResolutionM": res})})
        C.ent(u, "uko:DataSource", "aux:data_source")
    # work table of all observations: (feature eid, var, ref_date, hour, value, side, category)
    X(f"""drop table if exists {W}.obs; create table {W}.obs as
          select feature_eid, var, ref_date, local_hour, value, null::text side, null::text cat from {W}.sample""")
    # Evangelos, 2026-12-07 20:10: a road segment's maximum grade above 40% is removed and the reason kept in its place
    # (42 segments in the 2026-12-07 build; none carries an OSM bridge, tunnel or layer tag; the steep 10 m windows sit
    # where the line passes an overpass, retaining wall or pier edge). Signed end-to-end grades and pedestrian edges stay.
    n_unrel = X(f"""update {W}.obs o set value=null, cat=%(c)s from gkg.entity e
                    where e.eid=o.feature_eid and e.uko_class='uko:RoadSegment' and o.var='maxgrade' and o.value > 40""",
                {"c": GRADE_UNRELIABLE}).rowcount
    log(step="load", road_max_grade_removed=n_unrel)
    # lit, length-weighted over the OSM ways of the feature
    X(f"""insert into {W}.obs
          with w as (select e.eid, case l.lit when 'yes' then 1 when 'no' then 0 end v, abs(x.seg_to_frac - x.seg_from_frac) share
                from gkg.osm_crosswalk x join gkg.entity e on e.geofence_id=x.geofence_id and e.urn=x.segment_urn
                join {W}.osm_way_lit l on l.way_id=x.osm_way_id where x.geofence_id='{G}' and l.lit in ('yes','no'))
          select eid, 'lit', null::date, null::smallint, case when sum(v*share)/sum(share) >= 0.5 then 1 else 0 end, null, null
          from w where share > 0 group by eid""")
    # surface (Overture tag)
    X(f"""insert into {W}.obs
          select e.eid, 'surface', null::date, null::smallint, null::double precision, null::text, s.surface_type from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
          where s.geofence_id='{G}' and s.in_core and s.surface_type is not null
          union all
          select e.eid, 'surface', null, null, null, null, s.surface_type from gkg.pedestrian_edge s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
          where s.geofence_id='{G}' and s.in_core and s.surface_type is not null""")
    # sidewalk width (feet -> meters); compass side -> left or right of the segment's stored direction
    if not COMMON:
        _load_width()
    _load_point_entities()
    _load_observations()


def _load_width():
    X(f"""insert into {W}.obs
          select distinct on (m.seg_eid, coalesce(w.side,'Both')) m.seg_eid, 'width', null, null, w.sidewalk_f * 0.3048,
                 case when w.side in ('N','S','E','W') then
                   case when sin(radians(b.brg) - radians(case w.side when 'N' then 0 when 'E' then 90 when 'S' then 180 else 270 end)) > 0
                        then 'left' else 'right' end end, null
          from {W}.sidewalk w join gkg.cnn_segment_map m on m.cnn=w.cnn
          join gkg.entity e on e.eid=m.seg_eid join gkg.road_segment s on s.geofence_id=e.geofence_id and s.urn=e.urn,
          lateral (select {_bearing_sql('s.geom')} brg) b
          where w.sidewalk_f > 0 and (w.side is null or w.side in ('Both','N','S','E','W'))
          order by m.seg_eid, coalesce(w.side,'Both'), m.shared_m desc""")


def _load_point_entities():
    """Curb ramps (full source set only), seating and entrances, as entities."""
    ramps = "" if COMMON else f"""select '{G}', '{U}CurbRamp:datasf:'||locid, 'uko:CurbRamp', 'comfort_curb_ramp', locid, props, geom
          from {W}.ramp where crexist='1'
          union all
          """
    X(f"""insert into gkg.aux_entity (geofence_id, urn, uko_class, kind, name, props, geom)
          {ramps}select '{G}', '{U}Seating:osm:n'||node_id, 'uko:Seating', 'comfort_seating', tags->>'amenity', tags, geom from {W}.osm_node where kind='seating'
          union all
          select '{G}', '{U}BuildingEntrance:osm:n'||node_id, 'uko:BuildingEntrance', 'comfort_entrance', tags->>'entrance', tags, geom
          from {W}.osm_node where kind='entrance'""")
    X(f"""insert into gkg.entity (urn, geofence_id, uko_class, src) select urn, geofence_id, uko_class, '{SRC}' from gkg.aux_entity
          where geofence_id='{G}' and kind in ('comfort_curb_ramp','comfort_seating','comfort_entrance')""")
    if not COMMON:
        X(f"""insert into {W}.obs select e.eid, 'ramp', null, null, r.score, null, null from {W}.ramp r
              join gkg.entity e on e.geofence_id='{G}' and e.urn='{U}CurbRamp:datasf:'||r.locid where r.crexist='1' and r.score between 1 and 100""")


def _load_observations():
    # observation entities and measured values
    X(f"""alter table {W}.obs add column urn text; update {W}.obs set urn = '{U}ComfortObservation:'||var||':'||feature_eid
          ||coalesce(':'||ref_date||'T'||lpad(local_hour::text,2,'0'), '')||coalesce(':'||side, '')""")
    dup = Q(f"select count(*) - count(distinct urn) from {W}.obs")[0][0]
    X(f"insert into gkg.entity (urn, geofence_id, uko_class, src) select distinct urn, '{G}', 'uko:ComfortObservation', '{SRC}' from {W}.obs")
    for k, v in VAR.items():
        X(f"""insert into gkg.measured_value (eid, kind, feature_eid, variable, value, unit, procedure, source_table, source_eid, crash_derived,
                 derivation, ref_date, local_hour, street_side, category_value)
              select distinct on (o.urn) e.eid, '{KIND}', o.feature_eid, 'uko:{v}', o.value, %(u)s, 'uko:{PROC[k]}', %(st)s, d.eid, false,
                     '{DERIV[k]}', o.ref_date, o.local_hour, o.side, o.cat
              from {W}.obs o join gkg.entity e on e.geofence_id='{G}' and e.urn=o.urn
              join gkg.entity d on d.geofence_id='{G}' and d.urn='{U}DataSource:{SOURCE[k]}' where o.var='{k}'""",
          {"u": UNIT[k], "st": DS[SOURCE[k]][0]})
    log(step="load", duplicate_urns=dup, by_var=Q(f"select variable, count(*) from gkg.measured_value where kind='{KIND}' group by 1 order by 1"),
        entities=Q(f"select uko_class, count(*) from gkg.entity where geofence_id='{G}' and src='{SRC}' group by 1"))


EDGE_SRC = "Comfort attributes 2026-12-06: USGS 3DEP 1 m, Meta/WRI canopy heights, Overture, BTS noise map, DataSF, OpenStreetMap"
EDGE_METH = "relations/comfort.py (rules in the module docstring)"
RELS = ["uko:comfortValueOf", "sosa:observedProperty", "sosa:usedProcedure", "uko:valueSource", "uko:valueDerivation",
        "uko:seatingNear", "uko:curbRampAt", "uko:entranceOf"]
if COMMON:
    EDGE_SRC = "Comfort attributes, common-source graph: USGS 3DEP lidar, Meta/WRI canopy heights v6, Overture, BTS noise map, OpenStreetMap"
    RELS.remove("uko:curbRampAt")


def step_edges():
    for c in RELS:
        C.reset_source(c, EDGE_SRC, EDGE_METH)
    sm = (EDGE_SRC, EDGE_METH)
    mv = f"from gkg.measured_value v where v.kind='{KIND}'"
    ind = lambda col: f"join gkg.entity i on i.geofence_id='{G}' and i.urn='{U}'||substr(v.{col}, 5)"
    edges("uko:comfortValueOf", *sm, f"select v.eid, v.feature_eid, null::real {mv}")
    edges("sosa:observedProperty", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {ind('variable')} where v.kind='{KIND}'")
    edges("sosa:usedProcedure", *sm, f"select v.eid, i.eid, null::real from gkg.measured_value v {ind('procedure')} where v.kind='{KIND}'")
    edges("uko:valueSource", *sm, f"select v.eid, v.source_eid, null::real {mv}")
    edges("uko:valueDerivation", *sm, f"""select v.eid, i.eid, null::real from gkg.measured_value v
          join gkg.entity i on i.geofence_id='{G}' and i.urn='{U}DERIVATION_'||upper(v.derivation) where v.kind='{KIND}'""")
    X(f"""drop table if exists {W}.seat; create table {W}.seat as select e.eid, ST_Transform(a.geom, {EPSG}) g from gkg.aux_entity a
          join gkg.entity e on e.geofence_id=a.geofence_id and e.urn=a.urn where a.geofence_id='{G}' and a.kind='comfort_seating';
          create index on {W}.seat using gist (g);
          drop table if exists {W}.feat; create table {W}.feat as
          select e.eid, ST_Transform(s.geom, {EPSG}) g from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
          where s.geofence_id='{G}' and s.in_core
          union all
          select e.eid, ST_Transform(s.geom, {EPSG}) from gkg.pedestrian_edge s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
          where s.geofence_id='{G}' and s.in_core;
          create index on {W}.feat using gist (g); analyze {W}.seat; analyze {W}.feat""")
    edges("uko:seatingNear", *sm, f"select f.eid, t.eid, ST_Distance(f.g, t.g)::real from {W}.feat f join {W}.seat t on ST_DWithin(f.g, t.g, {SEAT_NEAR_M})")
    X(f"""drop table if exists {W}.node; create table {W}.node as select ne.eid, ST_Transform(n.geom, {EPSG}) g from gkg.intersection_node n
          join gkg.entity ne on ne.geofence_id=n.geofence_id and ne.urn=n.urn where n.geofence_id='{G}';
          create index on {W}.node using gist (g); analyze {W}.node""")
    if not COMMON:
        _curb_ramp_edges(sm)
    _entrance_edges(sm)
    _domain_range_check()


def _curb_ramp_edges(sm):
    edges("uko:curbRampAt", *sm, f"""
          select distinct on (e.eid) e.eid, coalesce(m.node_eid, nn.eid), coalesce(m.dist_m, nn.d)::real
          from {W}.ramp r join gkg.entity e on e.geofence_id='{G}' and e.urn='{U}CurbRamp:datasf:'||r.locid
          left join (select distinct on (cnn) cnn, node_eid, dist_m from gkg.cnn_node_map order by cnn, dist_m) m on m.cnn=r.cnn
          left join lateral (select n.eid, ST_Distance(n.g, ST_Transform(r.geom,{EPSG})) d from {W}.node n
                 where ST_DWithin(n.g, ST_Transform(r.geom,{EPSG}), 30)
                 order by n.g <-> ST_Transform(r.geom,{EPSG}) limit 1) nn on m.node_eid is null
          where r.crexist='1' and coalesce(m.node_eid, nn.eid) is not null""")


def _entrance_edges(sm):
    edges("uko:entranceOf", *sm, f"""
          with en as (select e.eid, a.geom from gkg.aux_entity a join gkg.entity e on e.geofence_id=a.geofence_id and e.urn=a.urn
                      where a.geofence_id='{G}' and a.kind='comfort_entrance'),
          b as (select en.eid, bl.urn from en join gkg.building bl on bl.geofence_id='{G}'
                and bl.geom && ST_Expand(en.geom, 0.00005) and ST_DWithin(ST_Transform(bl.geom,{EPSG}), ST_Transform(en.geom,{EPSG}), 1)),
          b1 as (select eid, min(urn) burn from b group by eid having count(*)=1),
          p1 as (select building_urn, min(place_urn) purn from gkg.place_building where geofence_id='{G}' group by 1 having count(*)=1)
          select b1.eid, pe.eid, null::real from b1 join p1 on p1.building_urn=b1.burn
          join gkg.entity pe on pe.geofence_id='{G}' and pe.urn=p1.purn""")


def _domain_range_check():
    removed = {}
    for c in RELS:
        r = B.rid(c)
        dom, rng = Q("select domain_classes, range_classes from gkg.relation_type where rid=%(r)s", {"r": r})[0]
        for side, cls in (("subj", dom), ("obj", rng)):
            if not cls:
                continue
            bad = B.conn.execute(f"""delete from gkg.edge x where x.rid=%(r)s and x.pid in (select pid from gkg.provenance where source=%(s)s)
                     and not exists (select 1 from gkg.entity e join gkg.class_closure k on k.uko_class=e.uko_class
                     where e.eid=x.{side} and k.ancestor = any(%(c)s))""", {"r": r, "s": EDGE_SRC, "c": list(cls)}).rowcount
            if bad:
                removed[f"{c} {side}"] = bad
    log(step="edges", removed_by_domain_range=removed)


def step_lts():
    """Contracted uko:levelOfTrafficStress on gkg.road_segment (MTI Report 11-19, Tables 2-4)."""
    X("""alter table gkg.road_segment add column if not exists level_of_traffic_stress smallint, add column if not exists lts_low smallint,
         add column if not exists lts_high smallint, add column if not exists lts_inputs jsonb""")
    X(f"""drop table if exists {W}.lanes; create table {W}.lanes as
          select e.eid, max((regexp_match(w.tags->>'lanes', '^\\d+'))[1]::int) lanes, bool_or(w.tags->>'oneway' in ('yes','1','-1')) oneway,
                 bool_or(w.tags->>'lanes:forward' is not null or w.tags->>'lanes:backward' is not null) dir_tagged
          from gkg.osm_crosswalk x join gkg.entity e on e.geofence_id=x.geofence_id and e.urn=x.segment_urn
          join {W}.osm_way_tags w on w.way_id=x.osm_way_id where x.geofence_id='{G}' and x.layer='vehicular' group by e.eid""")
    if COMMON:
        X(f"""alter table {W}.lanes add column if not exists bikeway text[];
              update {W}.lanes l set bikeway=b.cls from (
                select e.eid, array_agg(distinct m.cls) cls
                from gkg.osm_crosswalk x join gkg.entity e on e.geofence_id=x.geofence_id and e.urn=x.segment_urn
                join {W}.osm_way_tags w on w.way_id=x.osm_way_id
                cross join lateral unnest(array[{", ".join(f"w.tags->>'{k}'" for k in CYCLEWAY_KEYS)}]) t(v)
                join (values {", ".join(f"('{k}','{v}')" for k, v in OSM_BIKEWAY.items())}) m(tag, cls) on m.tag=t.v
                where x.geofence_id='{G}' and x.layer='vehicular' group by e.eid) b where b.eid=l.eid""")
        speed, bikeway, city_join = "s.speed_limit_mph", "l.bikeway", ""
    else:
        speed, bikeway, city_join = ("coalesce(a.city_speed_limit_mph::float, s.speed_limit_mph)", "a.bikeway_classes",
                                     "left join gkg.segment_city_attr a on a.seg_eid=e.eid ")
    rows = Q(f"""select s.geofence_id, s.urn, e.eid, s.road_classification, {speed}, l.lanes, l.oneway,
                        {bikeway} from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                 {city_join}left join {W}.lanes l on l.eid=e.eid
                 where s.geofence_id='{G}' and s.in_core and coalesce(s.subclass, '') not in ('parking_aisle', 'driveway')
                   and coalesce(s.road_classification, '') not in ('track', 'motorway')""")
    out = []
    for g, u, eid, sub, mph, lanes, oneway, bw in rows:
        bw = set(bw or [])
        lsrc = "OSM lanes tag" if lanes is not None else None
        if lanes is None and sub in ("residential", "living_street"):
            # Evangelos, 2026-12-07 12:56: default lane count for residential streets without a lanes tag. A way without
            # a oneway tag is two-way by OSM convention.
            lanes, lsrc = (1 if oneway else 2), "default: residential or living street without lanes tag (approved 2026-12-07)"
        inp = {"speed_mph": mph, "lanes_total": lanes, "lanes_source": lsrc, "oneway": oneway, "bikeway": sorted(bw), "road_class": sub}
        if bw & {"I", "IV"}:
            lo = hi = 1
        elif mph is None or lanes is None:
            lo, hi = None, None
        elif "II" in bw:
            per_dir = lanes if oneway else max(1, lanes // 2)
            w_lo = 1 if per_dir == 1 else 2 if per_dir == 2 else 3   # Table 3: 2 per direction with a raised median -> >2 (median unknown)
            w_hi = 1 if per_dir == 1 else 3                           # Table 2 and Table 3 without a median -> >3
            s_lo = 1 if mph <= 30 else 3 if mph <= 35 else 4     # Table 3 (not alongside parking)
            s_hi = 1 if mph <= 25 else 2 if mph <= 30 else 3 if mph <= 35 else 4   # Table 2 (alongside parking)
            lo, hi = max(w_lo, s_lo), max(w_hi, s_hi)          # bike lane width, reach and blockage unknown: lower bounds
            inp["note"] = "bike lane width, parking adjacency and blockage unknown; values are floors"
        else:   # mixed traffic, Table 4 (Class III shared-lane markings count as mixed traffic, report p. 21)
            col = 0 if lanes <= 3 else 1 if lanes <= 5 else 2
            row = 0 if mph <= 25 else 1 if mph <= 30 else 2
            t4 = [[(1, 2), (3, 3), (4, 4)], [(2, 3), (4, 4), (4, 4)], [(4, 4), (4, 4), (4, 4)]][row][col]
            if t4[0] != t4[1] and sub == "residential" and lanes < 3:
                lo = hi = t4[0]                               # footnote a: residential with fewer than 3 lanes
            else:
                lo, hi = t4                                   # centerline marking unknown
        out.append((g, u, lo if lo == hi else None, lo, hi, json.dumps(inp)))
    X("update gkg.road_segment set level_of_traffic_stress=null, lts_low=null, lts_high=null, lts_inputs=null where geofence_id=%(g)s", {"g": G})
    X(f"drop table if exists {W}.lts; create table {W}.lts (geofence_id text, urn text, v smallint, lo smallint, hi smallint, inp jsonb)")
    with B.conn.cursor().copy(f"copy {W}.lts from stdin") as cp:
        for r in out:
            cp.write_row(r)
    X(f"""update gkg.road_segment s set level_of_traffic_stress=l.v, lts_low=l.lo, lts_high=l.hi, lts_inputs=l.inp
          from {W}.lts l where s.geofence_id=l.geofence_id and s.urn=l.urn""")
    log(step="lts", segments=len(out), fixed=sum(1 for r in out if r[2] is not None), bounded=sum(1 for r in out if r[2] is None and r[3] is not None),
        missing_inputs=sum(1 for r in out if r[3] is None),
        by_value=Q(f"select v, count(*) from {W}.lts group by 1 order by 1"))


def step_check():
    o = {}
    n_road = Q(f"select count(*) from gkg.road_segment where geofence_id='{G}' and in_core")[0][0]
    n_ped = Q(f"select count(*) from gkg.pedestrian_edge where geofence_id='{G}' and in_core")[0][0]
    o["features"] = {"road_segment": n_road, "pedestrian_edge": n_ped}
    o["coverage"] = Q(f"""with f as (select e.eid, 'road' t from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                          where s.geofence_id='{G}' and s.in_core union all
                          select e.eid, 'ped' from gkg.pedestrian_edge s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn
                          where s.geofence_id='{G}' and s.in_core)
                     select v.variable, f.t, count(distinct v.feature_eid), round(count(distinct v.feature_eid)::numeric /
                            (select count(*) from f f2 where f2.t=f.t), 3)
                     from gkg.measured_value v join f on f.eid=v.feature_eid where v.kind='{KIND}' group by 1, 2 order by 1, 2""")
    o["distribution"] = Q(f"""select variable, count(*), round(min(value)::numeric,2), round(percentile_cont(0.5) within group (order by value)::numeric,2),
                          round(percentile_cont(0.99) within group (order by value)::numeric,2), round(max(value)::numeric,2)
                          from gkg.measured_value where kind='{KIND}' and value is not null group by 1 order by 1""")
    o["surface_values"] = Q(f"select category_value, count(*) from gkg.measured_value where kind='{KIND}' and category_value is not null group by 1 order by 2 desc")
    o["grade_vs_10m_dem"] = Q(f"""select count(*), round(avg(abs(v.value - s.grade*100))::numeric, 2),
                          round(percentile_cont(0.95) within group (order by abs(v.value - s.grade*100))::numeric, 2)
                          from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid join gkg.road_segment s on s.geofence_id=e.geofence_id and s.urn=e.urn
                          where v.kind='{KIND}' and v.variable='uko:VAR_SIGNED_GRADE_PCT' and s.grade is not null""")
    # published grades: San Francisco Bureau of Engineering figures as reported (Filbert Hyde-Leavenworth 31.5%; 22nd Vicksburg-Church 31.5%)
    o["steep_streets"] = Q(f"""select s.name, round(max(v.value)::numeric, 1) max_grade_pct, round(sum(s.length_m)::numeric) len_m
                          from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid join gkg.road_segment s on s.geofence_id=e.geofence_id and s.urn=e.urn
                          where v.kind='{KIND}' and v.variable='uko:VAR_MAX_GRADE_PCT'
                            and s.name in ('Filbert Street','22nd Street','Jones Street','Broderick Street','Bradford Street','Romolo Place')
                          group by 1 order by 2 desc""")
    o["edges"] = dict(Q("""select r.curie, count(*) from gkg.edge x join gkg.relation_type r using (rid) join gkg.provenance p on p.pid=x.pid
                           where p.source=%(s)s group by 1""", {"s": EDGE_SRC}))
    o["lts"] = Q(f"select level_of_traffic_stress, lts_low, lts_high, count(*) from gkg.road_segment where geofence_id='{G}' and lts_low is not null group by 1,2,3 order by 4 desc")
    o["grade_outliers_over_40pct"] = Q(f"""select e.uko_class, count(*) from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid
                          where v.kind='{KIND}' and v.variable='uko:VAR_MAX_GRADE_PCT' and v.value > 40 group by 1 order by 2 desc""")
    o["sidewalk_width_over_15m"] = Q(f"select count(*) from gkg.measured_value where kind='{KIND}' and variable='uko:VAR_SIDEWALK_WIDTH_M' and value > 15")[0][0]
    o["entrance_access"] = Q(f"select props->>'wheelchair', count(*) from gkg.aux_entity where geofence_id='{G}' and kind='comfort_entrance' group by 1")
    json.dump(o, open(f"comfort-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


def step_export():
    """Feature table for the PyTorch Geometric export: one row per road segment and pedestrian edge, keyed by URN.
    The repository has no PyG export yet (gap reported); the table is what such an export joins."""
    import pandas as pd
    df = pd.DataFrame(Q(f"""select e.urn, v.variable, v.ref_date, v.local_hour, v.street_side, v.value, v.category_value
                            from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid where v.kind='{KIND}'"""),
                      columns=["urn", "variable", "ref_date", "local_hour", "street_side", "value", "category"])
    df["col"] = (df.variable.str.replace("uko:VAR_", "").str.lower() + df.ref_date.astype(str).where(df.ref_date.notna(), "").str.replace("-", "").radd("_").where(df.ref_date.notna(), "")
                 + df.local_hour.astype("Int64").astype(str).where(df.local_hour.notna(), "").radd("h").where(df.local_hour.notna(), "")
                 + df.street_side.fillna("").radd("_").where(df.street_side.notna(), ""))
    note = df.category == GRADE_UNRELIABLE          # a removed value keeps its reason in a separate _note column
    df.loc[note, "col"] = df.loc[note, "col"] + "_note"
    num = df[df.category.isna()].pivot_table(index="urn", columns="col", values="value", aggfunc="first")
    cat = df[df.category.notna()].pivot_table(index="urn", columns="col", values="category", aggfunc="first")
    seats = pd.DataFrame(Q(f"""select f.urn, count(*) filter (where x.value_m <= 50) seats_50m, count(*) seats_100m from gkg.edge x
                               join gkg.relation_type r on r.rid=x.rid and r.curie='uko:seatingNear' join gkg.entity f on f.eid=x.subj group by 1"""),
                         columns=["urn", "seats_50m", "seats_100m"]).set_index("urn")
    lts = pd.DataFrame(Q(f"select urn, level_of_traffic_stress, lts_low, lts_high from gkg.road_segment where geofence_id='{G}' and in_core"),
                       columns=["urn", "lts", "lts_low", "lts_high"]).set_index("urn")
    out = num.join(cat, how="outer").join(seats, how="left").join(lts, how="left")
    out[["seats_50m", "seats_100m"]] = out[["seats_50m", "seats_100m"]].fillna(0)
    d = os.path.expanduser("~/geometis-data/gkg/exports"); os.makedirs(d, exist_ok=True)
    out.to_parquet(f"{d}/comfort-features-{TODAY}.parquet")
    log(step="export", rows=len(out), columns=len(out.columns), path=f"{d}/comfort-features-{TODAY}.parquet")


# Columns for the SPECTRA training export (Test 2 layout: one table per node type, keyed by URN, with a lineage
# manifest). Only attributes that the builder can produce for any geofence from public sources enter; DataSF sidewalk
# widths and curb ramps exist only for San Francisco and stay out (v20 Section 9.5.4, transfer evaluation).
SPECTRA_COMMON = {
    "grade_1m_pct": ("comfort VAR_SIGNED_GRADE_PCT (USGS 3DEP 1 m DEM)", "P"),
    "max_grade_1m_pct": ("comfort VAR_MAX_GRADE_PCT (USGS 3DEP 1 m DEM)", "P"),
    "noise_laeq24_dba": ("comfort VAR_TRANSPORT_NOISE_LAEQ24_DBA (BTS noise map); NaN = below 45 dBA or not modeled", "P"),
    "lit": ("comfort VAR_LIT (OSM lit tag); NaN = untagged", "P"),
    "surface": ("comfort VAR_SURFACE (Overture surface, from OSM)", "P"),
    "seats_50m": ("uko:seatingNear edges with distance <= 50 m (OSM benches and picnic tables)", "P"),
    "seats_100m": ("uko:seatingNear edges (OSM benches and picnic tables)", "P"),
}
for _d, _h in POSITIONS:
    SPECTRA_COMMON[f"shade_{_d.replace('-', '')}_{_h:02d}h"] = (f"comfort VAR_SHADE_FRACTION {_d} {_h:02d}:00 (3DEP DEM, Meta/WRI canopy, Overture buildings); NaN = sun below 2 degrees", "P")
SPECTRA_FEATURES = {
    "segment": dict(SPECTRA_COMMON, lts=("road_segment.level_of_traffic_stress (MTI Report 11-19; posted speed, OSM lanes, SFMTA bikeways)", "P"),
                    lts_low=("road_segment.lts_low", "P"), lts_high=("road_segment.lts_high", "P")),
    "ped_edge": dict(SPECTRA_COMMON),
}


def step_spectra():
    """Comfort feature tables beside the Test 2 export: OUT/<geofence>/{segment,ped_edge}_comfort.parquet and
    comfort_manifest.json. Raw values; no imputation or scaling (anything fitted is fitted per fold)."""
    import hashlib, pandas as pd
    out = os.path.expanduser(f"~/Geometis-mini/work/comfort-export/{G}")
    os.makedirs(out, exist_ok=True)
    mv = pd.DataFrame(Q(f"""select e.urn, v.variable, v.ref_date, v.local_hour, v.value, v.category_value
                            from gkg.measured_value v join gkg.entity e on e.eid=v.feature_eid
                            where v.kind='{KIND}' and v.variable in ('uko:VAR_SIGNED_GRADE_PCT','uko:VAR_MAX_GRADE_PCT',
                            'uko:VAR_TRANSPORT_NOISE_LAEQ24_DBA','uko:VAR_LIT','uko:VAR_SURFACE','uko:VAR_SHADE_FRACTION')"""),
                      columns=["urn", "variable", "ref_date", "local_hour", "value", "cat"])
    name = {"uko:VAR_SIGNED_GRADE_PCT": "grade_1m_pct", "uko:VAR_MAX_GRADE_PCT": "max_grade_1m_pct",
            "uko:VAR_TRANSPORT_NOISE_LAEQ24_DBA": "noise_laeq24_dba", "uko:VAR_LIT": "lit", "uko:VAR_SURFACE": "surface"}
    mv["col"] = mv.variable.map(name)
    sh = mv.variable == "uko:VAR_SHADE_FRACTION"
    mv.loc[sh, "col"] = ("shade_" + mv.loc[sh, "ref_date"].astype(str).str.replace("-", "") + "_"
                         + mv.loc[sh, "local_hour"].astype(int).map("{:02d}h".format))
    num = mv[mv.col != "surface"].pivot_table(index="urn", columns="col", values="value", aggfunc="first")
    cat = mv[mv.col == "surface"].set_index("urn")["cat"].rename("surface")
    seats = pd.DataFrame(Q("""select f.urn, count(*) filter (where x.value_m <= 50), count(*) from gkg.edge x
                              join gkg.relation_type r on r.rid=x.rid and r.curie='uko:seatingNear' join gkg.entity f on f.eid=x.subj group by 1"""),
                         columns=["urn", "seats_50m", "seats_100m"]).set_index("urn")
    manifest = {"features": {k: {c: {"source": s_, "tier": t} for c, (s_, t) in v.items()} for k, v in SPECTRA_FEATURES.items()},
                "ontology": B.ONTO_VERSION, "files": {}}
    base = {"segment": f"select urn from gkg.road_segment where geofence_id='{G}'",
            "ped_edge": f"select urn from gkg.pedestrian_edge where geofence_id='{G}'"}
    for kind, sql in base.items():
        df = pd.DataFrame(Q(sql), columns=["urn"]).set_index("urn").join(num).join(cat).join(seats)
        df[["seats_50m", "seats_100m"]] = df[["seats_50m", "seats_100m"]].fillna(0).astype(int)
        if kind == "segment":
            lts = pd.DataFrame(Q(f"select urn, level_of_traffic_stress, lts_low, lts_high from gkg.road_segment where geofence_id='{G}'"),
                               columns=["urn", "lts", "lts_low", "lts_high"]).set_index("urn")
            df = df.join(lts)
        for c in SPECTRA_FEATURES[kind]:
            if c not in df.columns:
                df[c] = float("nan")
        extra = [c for c in df.columns if c not in SPECTRA_FEATURES[kind]]
        if extra:
            raise SystemExit(f"lineage: {kind} columns not in SPECTRA_FEATURES: {extra}")
        df = df[list(SPECTRA_FEATURES[kind])].reset_index()
        p = f"{out}/{kind}_comfort.parquet"
        df.to_parquet(p, index=False)
        manifest["files"][p] = {"rows": len(df), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "tier": "P",
                                "non_null_share": {c: round(float(df[c].notna().mean()), 3) for c in SPECTRA_FEATURES[kind]}}
    json.dump(manifest, open(f"{out}/comfort_manifest.json", "w"), indent=1)
    log(step="spectra", files={k: v["rows"] for k, v in manifest["files"].items()},
        non_null={k: v["non_null_share"] for k, v in manifest["files"].items()})


STEPS = {"stage": step_stage, "rasters": step_rasters, "samples": step_samples, "load": step_load, "edges": step_edges,
         "lts": step_lts, "check": step_check, "export": step_export, "spectra": step_spectra}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
