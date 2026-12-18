"""Load one SPECTRA export (Teacher or Common, folder written by spectra/export_graph.py) into memory for training.

Every node and every relation of the export is loaded; nothing is sampled or dropped here (correction 3: training
uses the full exported graphs). Relation 74 (distance measurements, distances.parquet) is loaded as a relation with
the walking distance as its edge value.

Memory layout (for 64 million edges on a 24 GB machine):
- nodes: one dense index 0..N-1; a lookup array maps database eid to index.
- node type: the export's `src` column (51 kinds in the Teacher graph). Each type has its own input encoder.
- position: x, y in EPSG:3310 meters from the entity's own geometry (attribute tables and aux entities) or, for
  values, from the feature the value describes. Position is never an encoder input (v20 M3); it feeds the
  distance-matched negatives and the relative edge features (distance and bearing).
- relations: one key per relation and direction ("fwd" carries subject -> object messages, "rev" the reverse).
  Each key stores its edges sorted by destination: dst_unique, indptr, src (int32) and value (float32).

Input features (timing-harness version, December 17, 2026): numeric, boolean and low-cardinality categorical
columns of the attribute tables, numeric keys of aux-entity properties, and value plus variable for measured
values, each through the fixed transform sign(x) * log1p(|x|) (nothing fitted on data, v20 M9), plus an 8-number
shape block from the geometry. The run plan (plan step 4) fixes the final feature list, the form and function
groups and the C2 masking rates; those change the input encoders only, which the timing run measures separately.
"""
import json, os, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

SHAPE_DIM = 8
MAX_CAT = 32          # categorical columns with more levels than this are treated as text and not read
TEXT_DISTINCT = 0.5   # a string property whose distinct values exceed this share of its non-missing rows is free text
TEXT_MEANLEN = 40     # ... as is one whose values average more than 40 characters
HASH_BUCKETS = 32     # columns for a categorical attribute with more than MAX_CAT values
TEXT_COLS = {"name", "urn", "gers_id", "geofence_id", "from_node", "to_node", "build_id", "lts_inputs",
             "taxonomy_hierarchy", "props", "geom_wkb_hex", "connector_id", "feed_id", "stop_id", "route_id",
             "trip_id", "parent_urn", "route_urns", "agency_urn", "stop_urn", "route_urn", "origin_urn",
             "segment_urn", "osm_way_id", "osm_version", "layer", "cnn", "sig_num", "geoid", "short_name", "long_name",
             "pedestrian_node", "intersection_node"}
# Columns that enter the model, per attribute table: export specification appendix C, "enter" lists (commit
# 9ecfd1c). geom enters as the shape block only (no absolute position, v20 M3). Every other column (keys, text,
# dates for the time rule) is not read. test_features.py checks this dict against the specification.
ENTER = {
    "road_segment": ["road_classification", "subclass", "speed_limit_value", "speed_limit_unit", "surface_type", "length_m",
                     "in_core", "access_restrictions", "elev_from_m", "elev_to_m", "grade", "max_abs_grade", "is_bridge",
                     "is_tunnel", "speed_limit_mph", "speed_limit_source", "level_of_traffic_stress", "lts_low", "lts_high",
                     "lts_inputs"],
    "intersection_node": ["degree", "node_kind", "in_core", "elevation_m"],
    "pedestrian_edge": ["edge_class", "subclass", "surface_type", "length_m", "in_core", "elev_from_m", "elev_to_m", "grade",
                        "max_abs_grade", "is_bridge", "is_tunnel"],
    "pedestrian_node": ["degree", "in_core", "elevation_m"],
    "rail_segment": ["rail_class", "length_m", "in_core"],
    "access_point": [],
    "building": ["subtype", "class", "height", "num_floors", "area_m2", "in_core"],
    "place": ["basic_category", "taxonomy_primary", "confidence", "operating_status", "brand", "uko_class", "uko_class_via",
              "classified_by", "in_core"],
    "transit_stop": ["uko_class", "location_type", "departures_on_service_day", "wheelchair_boarding", "in_core"],
    "transit_route": ["route_type", "uko_class", "trips_on_service_day", "service_day"],
    "walkshed_area": ["distance_threshold_m", "decay_method", "beta", "snap_m", "nodes_reached", "decay_weighted_nodes",
                      "area_m2"],
    "census_tract": ["share_in_core", "population", "households", "acs5_end_year"],
    "segment_city_attr": ["city_speed_limit_mph", "school_zone_limit_mph", "pci", "bikeway_classes"],
    "node_city_attr": ["signal_type", "ped_signal", "aps", "rlcam"],
    "transit_agency": [], "service_calendar": [],
}
# Columns the specification lets in that a later decision of Evangelos removed from every model's input.
# Register version 19 (Dec 17, 2026): the core-area flags are coarse position information (v20 M3).
REMOVED_BY_DECISION = {"in_core": "register v19 (1a)", "share_in_core": "register v19 (1a)"}
ENTER = {t: [c for c in cols if c not in REMOVED_BY_DECISION] for t, cols in ENTER.items()}
# Property keys of auxiliary entities: the specification lets numeric and categorical keys enter and keeps text,
# identifier and date keys out, without a list per kind. Numeric keys are read unless their name matches one of
# these patterns: coordinates (v20 M3; comfort_curb_ramp carries latitude and longitude), identifiers and
# location codes (cnn, locid, invenid, zip codes, GEOIDs), and dates. Every key read is listed in
# feature_manifest for the verification chat.
import re as _re
# Property keys that never enter: coordinates and location codes (v20 M3), identifiers (keys only) and calendar dates
# (time rule only). Code review 2, defect 4, added grid, segment, xcoord/ycoord, position, location and district.
DENY_KEY = _re.compile(r"(^|[^a-z])(lat|latitude|lon|lng|longitude|x|y|easting|northing|coord\w*|point\w*|geom\w*|"
                       r"shape\w*|centroid)([^a-z]|$)|id$|^@|^id|cnn|objectid|globalid|osm|wikidata|ref$|zip|postcode|"
                       r"geoid|fips|tract|address|date|update|year|month|epoch|grid|segment|xcoord|ycoord|xloc|yloc|xpos|"
                       r"ypos|position|location|district|block", _re.I)
# Times of day (for example a curb rule's ruleStartTime) enter as hours after midnight (spec line 86, "curb rule
# hours"); calendar timestamps stay out through DENY_KEY's date words.
TIME_OF_DAY = _re.compile(r"^\s*(\d{1,2}):(\d{2})(:\d{2})?\s*$")

ATTR_TABLE = {"road_segment": "road_segment", "intersection_node": "intersection_node",
              "pedestrian_edge": "pedestrian_edge", "pedestrian_node": "pedestrian_node", "rail_segment": "rail_segment",
              "access_point": "access_point", "building": "building", "place": "place", "transit_stop": "transit_stop",
              "transit_route": "transit_route", "walkshed_area": "walkshed_area", "census_tract": "census_tract",
              "transit_agency": "transit_agency", "service_calendar": "service_calendar"}


def slog(v):
    v = np.nan_to_num(np.asarray(v, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    return (np.sign(v) * np.log1p(np.abs(v))).astype(np.float32)


def log(**k):
    print(json.dumps({"t": time.strftime("%H:%M:%S"), **k}, default=str), flush=True)


def rss_gb():
    """Peak resident memory of this process so far, in GiB (macOS reports bytes, Linux kilobytes)."""
    import resource, sys
    m = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(m / (2 ** 30 if sys.platform == "darwin" else 2 ** 20), 2)


class GKGraph:
    def __init__(self, folder, verbose=True):
        t0 = time.time()
        self.folder = folder
        nodes = pq.read_table(os.path.join(folder, "nodes.parquet"), columns=["eid", "src"]).to_pandas()
        self.eid = nodes.eid.to_numpy(np.int64)
        self.N = len(self.eid)
        self.lookup = np.full(int(self.eid.max()) + 1, -1, np.int32)
        self.lookup[self.eid] = np.arange(self.N, dtype=np.int32)
        # Node type: the export's src, except that aux entities take their aux kind and measured values their value
        # kind, because one src can hold entities of different kinds (src "comfort" holds curb ramps, seats,
        # entrances and comfort observations).
        tname = nodes.src.to_numpy(object).copy()
        aux = pq.read_table(os.path.join(folder, "aux_entities.parquet"), columns=["eid", "kind"]).to_pandas()
        ai = self.lookup[aux.eid.to_numpy(np.int64)]
        tname[ai[ai >= 0]] = ("aux/" + aux.kind[ai >= 0]).to_numpy(object)
        V = os.path.join(folder, "values")
        for f in sorted(os.listdir(V)):
            ve = pq.read_table(os.path.join(V, f), columns=["eid"]).column("eid").to_numpy()
            vi = self.lookup[ve]
            tname[vi[vi >= 0]] = "value/" + f[:-8]
        cats = pd.Categorical(tname)
        self.type_names = list(cats.categories)
        self.ntype = cats.codes.astype(np.int16)
        self.xy = np.full((self.N, 2), np.nan, np.float64)
        self.shape = np.zeros((self.N, SHAPE_DIM), np.float32)
        self.feat = {}            # type name -> (local index array, float32 matrix)
        self.feature_manifest = {}  # type name -> what entered (columns or property keys)
        self.groups = {}            # type name -> [(group name, width)] in column order; the shape block follows
        if verbose:
            log(step="nodes", n=self.N, types=len(self.type_names), s=round(time.time() - t0, 1), rss_gb=rss_gb())
        self._attributes()
        self._aux()
        self._values()
        for t in self.type_names:   # types with no readable column get one constant input
            if t not in self.feat:
                ix = np.where(self.ntype == self.type_names.index(t))[0]
                self.feat[t] = (ix, np.ones((len(ix), 1), np.float32)); self.groups[t] = [("constant", 1)]
        # row[i]: row of node i in its type's matrix; nodes of a type that its table does not cover point to an
        # appended all-zero row.
        self.row = np.zeros(self.N, np.int32)
        for t, (ix, m) in list(self.feat.items()):
            ti = self.type_names.index(t)
            allix = np.where(self.ntype == ti)[0]
            m = np.r_[m, np.zeros((1, m.shape[1]), np.float32)]
            self.row[allix] = len(m) - 1
            self.row[ix] = np.arange(len(ix), dtype=np.int32)
            self.feat[t] = (ix, m)
        if verbose:
            log(step="features", s=round(time.time() - t0, 1), rss_gb=rss_gb(),
                with_xy=int(np.isfinite(self.xy[:, 0]).sum()),
                dims={t: int(m.shape[1]) for t, (_, m) in self.feat.items()})
        self._edges(verbose)
        self.in_dims = {t: int(m.shape[1]) + SHAPE_DIM for t, (_, m) in self.feat.items()}
        # group_slices[t] = {group name: (start, end)} over the full input (attributes then the shape block).
        self.group_slices = {}
        for t, (_, m) in self.feat.items():
            off, sl = 0, {}
            for name, w in self.groups[t]:
                sl[name] = (off, off + w); off += w
            assert off == m.shape[1], f"{t}: groups cover {off} of {m.shape[1]} columns"
            sl["shape"] = (off, off + SHAPE_DIM)
            self.group_slices[t] = sl
        if verbose:
            log(step="loaded", s=round(time.time() - t0, 1), rss_gb=rss_gb(), keys=len(self.keys),
                edges=int(sum(len(k["src"]) for k in self.keys.values())))

    # ---------- geometry ----------
    def _geom(self, idx, wkb_hex):
        import shapely
        from pyproj import Transformer
        ok = pd.notna(wkb_hex)
        idx, g = idx[ok], shapely.from_wkb(np.asarray(wkb_hex[ok], dtype=object))
        c = shapely.centroid(g)
        x, y = shapely.get_x(c), shapely.get_y(c)
        if np.nanmax(np.abs(x)) <= 180:
            x, y = Transformer.from_crs(4326, 3310, always_xy=True).transform(x, y)
            g = shapely.transform(g, lambda a: np.c_[Transformer.from_crs(4326, 3310, always_xy=True).transform(a[:, 0], a[:, 1])])
        self.xy[idx, 0], self.xy[idx, 1] = x, y
        b = shapely.bounds(g)
        w, h = b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]
        th = np.arctan2(h, w)
        s = self.shape
        s[idx, 0] = slog(shapely.length(g)) / 8
        s[idx, 1] = slog(shapely.area(g)) / 10
        s[idx, 2], s[idx, 3] = np.sin(2 * th), np.cos(2 * th)
        s[idx, 4] = slog(shapely.get_num_coordinates(g)) / 5
        s[idx, 5] = (shapely.get_type_id(g) == 0).astype(np.float32)
        s[idx, 6] = np.isin(shapely.get_type_id(g), [1, 5]).astype(np.float32)
        s[idx, 7] = np.isin(shapely.get_type_id(g), [3, 6]).astype(np.float32)

    # ---------- features ----------
    def _table_matrix(self, df):
        """Fixed, unit-free transforms (v20 M9: nothing fitted on data). Returns (matrix, groups) where groups lists
        (column name, width) in column order; each entered column is one feature group for masking (M1)."""
        cols, groups = [], []
        for c in df.columns:
            if c in TEXT_COLS or c in ("eid", "seg_eid", "node_eid") or c.endswith("_wkb_hex") or c.endswith("_date"):
                continue
            s = df[c]
            if pd.api.types.is_bool_dtype(s.dtype):
                x = s.fillna(False).astype(bool).to_numpy(np.float32)[:, None]
            elif pd.api.types.is_numeric_dtype(s.dtype):
                v = s.astype("float64").to_numpy(np.float64, na_value=np.nan)
                x = np.c_[slog(v), np.isnan(v).astype(np.float32)]
            else:
                lv = s.dropna().astype(str).unique()
                if len(lv) == 0:
                    continue
                if len(lv) <= MAX_CAT:
                    x = pd.get_dummies(pd.Categorical(s.astype("string"), categories=sorted(lv)), dummy_na=True).to_numpy(np.float32)
                else:
                    # Many categories (for example taxonomy_primary): a fixed hash into HASH_BUCKETS columns plus a
                    # missing column; the hash is a fixed function of the text, nothing is fitted.
                    import zlib
                    hb = np.array([zlib.crc32(str(v).encode()) % HASH_BUCKETS if pd.notna(v) else HASH_BUCKETS
                                   for v in s.to_numpy(object)])
                    x = np.zeros((len(s), HASH_BUCKETS + 1), np.float32); x[np.arange(len(s)), hb] = 1.0
            cols.append(x); groups.append((str(c), x.shape[1]))
        if not cols:
            return np.ones((len(df), 1), np.float32), [("constant", 1)]
        return np.concatenate(cols, 1), groups

    def _attributes(self):
        A = os.path.join(self.folder, "attributes")
        for t, tbl in ATTR_TABLE.items():
            f = os.path.join(A, f"{tbl}.parquet")
            if t not in self.type_names or not os.path.exists(f):
                continue
            df = pq.read_table(f).to_pandas()
            if "eid" not in df.columns:
                continue
            ix = self.lookup[df.eid.to_numpy(np.int64)]
            keep = ix >= 0
            df, ix = df[keep], ix[keep]
            geo = next((c for c in df.columns if c.endswith("_wkb_hex")), None)
            if geo:
                self._geom(ix, df[geo].to_numpy(object))
            cols = [c for c in ENTER.get(tbl, []) if c in df.columns]
            self.feature_manifest[t] = {"table": tbl, "columns": cols,
                                        "missing_from_export": [c for c in ENTER.get(tbl, []) if c not in df.columns]}
            mat, grp = self._table_matrix(df[cols]) if cols else (np.ones((len(df), 1), np.float32), [("constant", 1)])
            self.feat[t] = (ix, mat); self.groups[t] = grp
        # Segment and node city attributes join their segment or node (extra columns appended).
        for tbl, key, t in (("segment_city_attr", "seg_eid", "road_segment"), ("node_city_attr", "node_eid", "intersection_node")):
            f = os.path.join(A, f"{tbl}.parquet")
            if os.path.exists(f) and t in self.feat:
                df = pq.read_table(f).to_pandas()
                ix0, m0 = self.feat[t]
                cols = [c for c in ENTER[tbl] if c in df.columns]
                self.feature_manifest[t]["columns"] = self.feature_manifest[t]["columns"] + [f"{tbl}.{c}" for c in cols]
                extra, egrp = self._table_matrix(df[cols])
                pos = pd.Series(np.arange(len(ix0)), index=ix0).reindex(self.lookup[df[key].to_numpy(np.int64)]).to_numpy()
                add = np.zeros((len(ix0), extra.shape[1] + 1), np.float32)
                ok = ~np.isnan(pos)
                add[pos[ok].astype(int), :-1] = extra[ok]
                add[pos[ok].astype(int), -1] = 1.0
                self.feat[t] = (ix0, np.c_[m0, add])
                self.groups[t] = self.groups[t] + [(f"{tbl}.{n}", w) for n, w in egrp[:-1]] + \
                    [(f"{tbl}.{egrp[-1][0]}", egrp[-1][1] + 1)]   # the last group also carries the joined flag

    def _aux(self):
        df = pq.read_table(os.path.join(self.folder, "aux_entities.parquet"),
                           columns=["eid", "kind", "props", "geom_wkb_hex"]).to_pandas()
        ix = self.lookup[df.eid.to_numpy(np.int64)]
        df = df[ix >= 0].assign(ix=ix[ix >= 0])
        self._geom(df.ix.to_numpy(), df.geom_wkb_hex.to_numpy(object))
        for t in np.unique(self.type_names_of(df.ix.to_numpy())):
            sub = df[self.ntype[df.ix.to_numpy()] == self.type_names.index(t)]
            if not t.startswith("aux/"):
                continue
            P = pd.DataFrame([json.loads(p) if isinstance(p, str) else {} for p in sub.props])
            # Export spec appendix C: numeric and categorical keys enter; free-text keys are not read; identifier
            # keys are keys only; date keys feed the time rule (code review 2, defect 4).
            cols, cls = {}, {}
            for c in P.columns:
                if DENY_KEY.search(str(c)):
                    cls[str(c)] = "denied: identifier, location or date"
                    continue
                raw = P[c]
                nn = raw.dropna()
                if len(nn) == 0:
                    cls[str(c)] = "empty"
                    continue
                v = pd.to_numeric(raw, errors="coerce")
                if v.notna().sum() >= 0.5 * len(nn):
                    cols[str(c)] = v.astype("float64"); cls[str(c)] = "numeric"
                    continue
                st = nn.astype(str)
                tod = st.str.extract(TIME_OF_DAY.pattern)
                if tod[0].notna().mean() >= 0.5:
                    h = raw.astype(str).str.extract(TIME_OF_DAY.pattern)
                    cols[str(c)] = h[0].astype(float) + h[1].astype(float) / 60.0; cls[str(c)] = "time of day (hours)"
                    continue
                if st.nunique() > TEXT_DISTINCT * len(st) or st.str.len().mean() > TEXT_MEANLEN:
                    cls[str(c)] = "free text (not read)"
                    continue
                cols[str(c)] = raw.where(raw.isna(), raw.astype(str)).astype("object"); cls[str(c)] = "categorical"
            if cols:
                # Property keys get a "prop:" prefix so that _table_matrix never confuses one with a table column it
                # skips (job 554: the OpenStreetMap tag "layer" collided with TEXT_COLS).
                m, grp = self._table_matrix(pd.DataFrame({"prop:" + k: v for k, v in cols.items()}, index=P.index))
                grp = [(n[5:] if n.startswith("prop:") else n, w) for n, w in grp]
            else:
                m, grp = np.ones((len(sub), 1), np.float32), [("constant", 1)]
            self.feature_manifest[t] = {"props": cls, "columns": int(m.shape[1])}
            self.feat[t] = (sub.ix.to_numpy(), m.astype(np.float32))
            self.groups[t] = grp

    def type_names_of(self, ix):
        return np.array(self.type_names, dtype=object)[self.ntype[ix]]

    def _values(self):
        V = os.path.join(self.folder, "values")
        parts = [pq.read_table(os.path.join(V, f), columns=["eid", "feature_eid", "variable", "value"]).to_pandas()
                 for f in sorted(os.listdir(V))]
        df = pd.concat(parts, ignore_index=True)
        ix = self.lookup[df.eid.to_numpy(np.int64)]
        fe = df.feature_eid.fillna(-1).to_numpy(np.int64)
        fx = np.where((fe >= 0) & (fe < len(self.lookup)), self.lookup[np.clip(fe, 0, len(self.lookup) - 1)], -1)
        ok = (ix >= 0)
        has = ok & (fx >= 0)
        self.xy[ix[has]] = self.xy[fx[has]]
        df = df[ok].assign(ix=ix[ok])
        for t in np.unique(self.type_names_of(df.ix.to_numpy())):
            sub = df[self.ntype[df.ix.to_numpy()] == self.type_names.index(t)]
            if not t.startswith("value/"):
                continue
            var = pd.get_dummies(pd.Categorical(sub.variable), dummy_na=False).to_numpy(np.float32)
            self.feature_manifest[t] = {"value_and_variable": sorted(sub.variable.dropna().unique().tolist())}
            self.feat[t] = (sub.ix.to_numpy(), np.c_[slog(sub.value.to_numpy(np.float64)), var].astype(np.float32))
            self.groups[t] = [("value", 1), ("variable", var.shape[1])]

    # ---------- fold restriction ----------
    def restrict(self, keep):
        """Cut every edge with an endpoint outside keep (bool array over nodes), in place (code review defect 2;
        evaluation rules, per-fold training: source entities only, crossing edges cut). Nodes outside keep stay in
        the node table but have no edges, so sampling from kept seeds never reaches them. Returns edges removed."""
        removed = 0
        for name in list(self.keys):
            K = self.keys[name]
            d = np.repeat(K["dst"], np.diff(K["indptr"]))
            ok = keep[d] & keep[K["src"]]
            removed += int((~ok).sum())
            if ok.all():
                continue
            s, d, v = K["src"][ok], d[ok], K["val"][ok]
            del self.keys[name]
            if len(s):
                du, start = np.unique(d, return_index=True)     # d stays sorted after masking
                self.keys[name] = {"dst": du.astype(np.int32), "indptr": np.r_[start, len(d)].astype(np.int64),
                                   "src": s, "val": v}
        self.nkeys = np.zeros(self.N, np.int16)
        for k in self.keys.values():
            self.nkeys[k["dst"]] += 1
        self.key_names_all = getattr(self, "key_names_all", self.key_names)
        self.key_names = sorted(self.keys)
        self.kept = keep
        return removed

    # ---------- edges ----------
    def _add_key(self, name, s, d, v):
        o = np.argsort(d, kind="stable")
        s, d, v = s[o], d[o], v[o]
        du, start = np.unique(d, return_index=True)
        indptr = np.r_[start, len(d)].astype(np.int64)
        self.keys[name] = {"dst": du.astype(np.int32), "indptr": indptr, "src": s.astype(np.int32),
                           "val": v.astype(np.float32)}

    def _edges(self, verbose):
        self.keys = {}
        E = os.path.join(self.folder, "edges")
        files = sorted(os.listdir(E))
        jobs = [(f[:-8], os.path.join(E, f), "subj", "obj", "value_m") for f in files]
        jobs.append(("rel_074_uko_hasDistanceMeasurement", os.path.join(self.folder, "distances.parquet"), "subj", "target", "walk_m"))
        for name, f, sc, oc, vc in jobs:
            t = pq.read_table(f, columns=[sc, oc, vc])
            s = self.lookup[t.column(sc).to_numpy()]
            o = self.lookup[t.column(oc).to_numpy()]
            v = np.nan_to_num(t.column(vc).to_numpy(zero_copy_only=False).astype(np.float32), nan=-1.0)
            del t
            if (s < 0).any() or (o < 0).any():
                raise ValueError(f"{name}: endpoint outside the node table")
            self._add_key(name + ":fwd", s, o, v)
            self._add_key(name + ":rev", o, s, v)
            if verbose and len(s) > 1_000_000:
                log(step="edges", rel=name, n=len(s), rss_gb=rss_gb())
        # Number of keys with at least one edge into each node (used to share the fan-out among relations).
        self.nkeys = np.zeros(self.N, np.int16)
        for k in self.keys.values():
            self.nkeys[k["dst"]] += 1
        self.key_names = sorted(self.keys)
