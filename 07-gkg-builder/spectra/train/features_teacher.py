"""Transfer plan step 3, task T1: the teacher's attribute set (transfer plan section 1 and section 10 item 3).

python features_teacher.py EXPORT_DIR LABELS.parquet OUT_DIR [--cm before2024|export] [--wz before2024|export]
(Run without -I: the script imports features_m2 from its own folder.)
--cm before2024 counts only countermeasures with an install date before 2024-01-01 and a status that is not planned,
pending or obsolete (undated ones are dropped); --cm export counts every countermeasure the export keeps.
--wz before2024 counts only work zones that end before 2024-01-01 (undated ones are dropped); --wz export counts
every work zone the export keeps. The choice is Evangelos's (review of Dec 25, items 1-2) and is recorded in the
test plan change log with the output hashes.

Runs on the Mac mini. Reads only the public Teacher and Common exports and the eid and unit columns of the T1 label
table. Writes, under OUT_DIR:
- t1-teacher.parquet: the teacher's set, M2 (features_m2.build on the Teacher export) plus every extra attribute
  listed below that the Teacher export holds;
- t1-teacher-nocm.parquet: the same without the crash-responsive inputs (installed safety countermeasures), for the
  crash-proxy report of section 11 item 3(c), without a pass role;
- t1-common-full.parquet: the same recipe run on the Common export (diagnostic, without a pass role: it shows how much
  of the teacher's gain comes from attributes the common-source graph also holds but M2-common leaves out);
- t1-teacher-report.json: every column with the export entity or relation it comes from, missing shares, and the
  SHA-256 of each output.

The export already applies the export specification's leakage rules (Q5, Q6, Q9 and the crash-derived relations).
This script adds the stage 0 exclusions (register Dec 18, answer 6a: HPMS volume, curb citations, tract jobs,
zero-vehicle share, median household income) and keeps out camera counts (register Dec 12 and Dec 16), position
(in_core, share_in_core, administrative-area membership, coordinates; v20 M3) and source bookkeeping.

Extra segment attributes (each from the export named):
- own: subclass, surface type, access restriction present (road_segment); FHWA functional system (rel_097);
- comfort values on the segment, mean per variable (values/comfort.parquet, feature = the segment);
- pedestrian context: sidewalks alongside (rel_024), crosswalks crossing (rel_009, object), rail crossed (rel_009, subject);
- buildings fronting the segment (rel_049): count, mean and maximum height, mean footprint area, residential share;
- places whose main access is the segment (rel_051): total and per place class (classes with at least 500 links);
- vulnerable-population places near (rel_068); common spaces bordered (rel_056) and crossed (rel_058);
- truck routing constraints by class (rel_069); work zones on the segment (rel_121, log count);
- parking meters on the segment's curb zones (rel_112 through rel_109); seating near (rel_135);
- transit: departures and routes at the stops the segment connects to (rel_041, transit_stop);
- crash-responsive: installed countermeasures on the segment (rel_118; columns cm_*);
- tract statistics of the segment's tract (rel_004 with values/place_statistic.parquet): households per km2,
  workers 16+ per km2, median weekday noon meter rate, metered curb share.
Extra intersection attributes: control type (rel_119), accessible pedestrian signal (node_city_attr.aps), curb ramps
at the node and their mean condition score (rel_136, comfort values), places near the node, total and per class
(rel_008, classes with at least 2,000 links), vulnerable-population places nearby (rel_067), access points (rel_047),
countermeasures at the node (rel_118, cm_*), the tract statistics above, and the mean and maximum of every extra
segment attribute over the node's incident segments (as features_m2 does for M2).
"""
import hashlib, json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import features_m2  # noqa: E402

EXCLUDE = ("crash", "aadt", "cites", "citation", "job", "zero_vehicle", "income", "camera", "rlcam", "in_core",
           "share_in_core", "volume", "mode_share", "running", "flow", "high_injury", "hin_", "311", "baywheels")
BAD_STATUS = ("planned", "pending", "obsolete")
OPT = {"cm": "before2024", "wz": "before2024"}


def aux_props(G, kind):
    a = pq.read_table(os.path.join(G, "aux_entities.parquet"), columns=["eid", "kind", "props"]).to_pandas()
    a = a[a.kind == kind]
    return pd.DataFrame([json.loads(p) if p else {} for p in a.props], index=a.eid.values)


def rel(G, name):
    d = os.path.join(G, "edges")
    f = [x for x in os.listdir(d) if x.endswith(f"_{name}.parquet")]
    if not f:
        return None
    e = pq.read_table(os.path.join(d, f[0]), columns=["subj", "obj"]).to_pandas()
    return e.sort_values(["subj", "obj"], kind="stable").reset_index(drop=True)  # deterministic first-match choices


def codes(s):
    """Deterministic integer codes for a categorical column (sorted values; missing stays missing)."""
    s = s.astype("string")
    cats = sorted(s.dropna().unique())
    return s.map({c: float(i) for i, c in enumerate(cats)}).astype(float)


def count_by(e, key_col, index, prefix=None, by=None):
    if e is None or len(e) == 0:
        return {}
    if by is None:
        return {prefix: index.map(e.groupby(key_col).size()).fillna(0).to_numpy(float)}
    out = {}
    for k, g in e.groupby(by):
        out[f"{prefix}_{k}"] = index.map(g.groupby(key_col).size()).fillna(0).to_numpy(float)
    return out


def safe(name):
    return "".join(ch if ch.isalnum() else "_" for ch in str(name).replace("uko:", "")).strip("_").lower()


def extras(G):
    A = lambda n, cols=None: features_m2.rd(G, n, cols)
    nodes = pq.read_table(os.path.join(G, "nodes.parquet"), columns=["eid", "uko_class", "src", "urn"]).to_pandas()
    cls = nodes.set_index("eid").uko_class.astype(str)
    src = nodes.set_index("eid").src.astype(str)
    urn = nodes.set_index("eid").urn
    seg = A("road_segment", ["eid", "urn", "subclass", "surface_type", "access_restrictions"])
    nod = A("intersection_node", ["eid", "urn"])
    si, ni = pd.Index(seg.eid), pd.Index(nod.eid)
    S, N, prov = {}, {}, {}

    def put(D, cols, source):
        for k, v in cols.items():
            D[k] = v; prov[k] = source

    put(S, {"subclass_code": codes(seg.subclass).to_numpy(), "surface_code": codes(seg.surface_type).to_numpy(),
            "access_restricted": seg.access_restrictions.astype("string").fillna("").str.len().gt(2).astype(float).to_numpy()},
        "road_segment")
    e = rel(G, "uko_fhwaFunctionalSystem")
    if e is not None:
        m = e.drop_duplicates("subj").set_index("subj").obj.map(urn)
        put(S, {"fhwa_code": si.map(codes(m)).to_numpy(float)}, "rel_097")
    # Bikeway classes on the segment (rel_120). features_m2's n_bikeway reads the class string as a scalar and is
    # always 0, a stage 0 defect recorded in the change log; this column carries the bikeways for the teacher.
    e = rel(G, "uko_bikewayClass")
    if e is not None:
        put(S, count_by(e[e.subj.isin(si)], "subj", si, "n_bikeway_classes"), "rel_120")
    # Comfort values attached to the segment itself.
    cv = pq.read_table(os.path.join(G, "values", "comfort.parquet"), columns=["feature_eid", "variable", "value"]).to_pandas()
    cv["value"] = pd.to_numeric(cv.value, errors="coerce")
    cs = cv[cv.feature_eid.isin(si)].dropna(subset=["value"]).groupby(["feature_eid", "variable"]).value.mean().unstack()
    put(S, {"comfort_" + safe(c): si.map(cs[c]).to_numpy(float) for c in cs.columns}, "values/comfort (segment)")
    # Pedestrian context.
    put(S, count_by(rel(G, "uko_alongsideOf"), "obj", si, "n_sidewalk_alongside"), "rel_024")
    e = rel(G, "uko_crosses")
    if e is not None:
        put(S, count_by(e[e.subj.map(cls).eq("uko:Crosswalk")], "obj", si, "n_crosswalks"), "rel_009 (object)")
        put(S, count_by(e[e.subj.isin(si) & e.obj.map(src).eq("rail_segment")], "subj", si, "n_rail_crossed"), "rel_009 (subject, rail only)")
    # Buildings fronting the segment.
    e = rel(G, "uko_frontageOn")
    if e is not None:
        b = A("building", ["eid", "subtype", "height", "area_m2"]).set_index("eid")
        e = e[e.obj.isin(si)].assign(h=lambda d: d.subj.map(b.height), a=lambda d: d.subj.map(b.area_m2),
                                     r=lambda d: d.subj.map(b.subtype).map(lambda v: np.nan if pd.isna(v) else float(v == "residential")))
        g = e.groupby("obj")
        put(S, {"n_buildings_front": si.map(g.size()).fillna(0).to_numpy(float), "bld_height_mean": si.map(g.h.mean()).to_numpy(float),
                "bld_height_max": si.map(g.h.max()).to_numpy(float), "bld_area_mean": si.map(g.a.mean()).to_numpy(float),
                "bld_residential_share": si.map(g.r.mean()).to_numpy(float)}, "rel_049 + building")
    # Places whose main access is the segment.
    e = rel(G, "uko_servesAsMainAccess")
    if e is not None:
        e = e[e.subj.isin(si) & e.obj.map(src).eq("place")].assign(c=lambda d: d.obj.map(cls).map(safe))
        put(S, count_by(e, "subj", si, "places_main"), "rel_051")
        big = e.c.value_counts(); big = sorted(big[big >= 500].index)
        put(S, count_by(e[e.c.isin(big)], "subj", si, "places_main", by="c"), "rel_051 by class")
    put(S, count_by((lambda x: None if x is None else x[x.subj.isin(si)])(rel(G, "uko_nearVulnerablePopulation")), "subj", si,
                    "n_vulnerable_near"), "rel_068")
    put(S, count_by((lambda x: None if x is None else x[x.subj.isin(si)])(rel(G, "uko_bordersCommonSpace")), "subj", si,
                    "n_common_space_border"), "rel_056")
    put(S, count_by((lambda x: None if x is None else x[x.subj.isin(si)])(rel(G, "uko_crossesThroughCommonSpace")), "subj", si,
                    "n_common_space_cross"), "rel_058")
    e = rel(G, "uko_hasTruckRoutingConstraint")
    if e is not None:
        e = e[e.subj.isin(si)].assign(c=lambda d: d.obj.map(cls).map(safe))
        put(S, count_by(e, "subj", si, "truck", by="c"), "rel_069")
    e = rel(G, "uko_workZoneOn")
    if e is not None and OPT["wz"] == "before2024":
        wz = aux_props(G, "work_zone")
        end = pd.to_datetime(wz.get("workZoneEnd"), errors="coerce", utc=True)
        keep = set(wz.index[end < pd.Timestamp("2024-01-01", tz="UTC")])
        prov["_filter_work_zones"] = {"kept": len(keep), "dropped": int(len(wz) - len(keep))}
        e = e[e.subj.isin(keep)]
    if e is not None:
        put(S, {"log_work_zones": np.log1p(si.map(e[e.obj.isin(si)].groupby("obj").size()).fillna(0).to_numpy(float))}, "rel_121")
    zm, zs = rel(G, "uko_meterOnZone"), rel(G, "uko_curbZoneOnSegment")
    if zm is not None and zs is not None:
        z2s = zs.drop_duplicates("subj").set_index("subj").obj
        m = zm.assign(seg=zm.obj.map(z2s)).dropna(subset=["seg"])
        put(S, count_by(m, "seg", si, "n_parking_meters"), "rel_112 + rel_109")
    e = rel(G, "uko_seatingNear")
    if e is not None:
        put(S, count_by(e[e.subj.isin(si)], "subj", si, "n_seating_near"), "rel_135")
    e = rel(G, "uko_connectsToTransit")
    if e is not None:
        ts = A("transit_stop", ["eid", "departures_on_service_day", "route_urns", "location_type"]).set_index("eid")
        child = ~pd.to_numeric(ts.location_type, errors="coerce").fillna(0).eq(1)  # parent stations left out
        e = e[e.subj.isin(si) & e.obj.map(child).fillna(False).astype(bool)]
        e = e.assign(dep=pd.to_numeric(e.obj.map(ts.departures_on_service_day), errors="coerce"))
        r = e.assign(rt=e.obj.map(ts.route_urns).map(lambda v: list(v) if hasattr(v, "__len__") and not isinstance(v, str) else []))
        r = r.explode("rt").dropna(subset=["rt"])
        put(S, {"transit_departures": si.map(e.groupby("subj").dep.sum()).fillna(0).to_numpy(float),
                "transit_routes": si.map(r.groupby("subj").rt.nunique()).fillna(0).to_numpy(float)}, "rel_041 + transit_stop (child stops, unique routes)")
    e = rel(G, "uko_countermeasureOn")
    cm = None if e is None else e.assign(c=lambda d: d.subj.map(cls))
    if cm is not None and OPT["cm"] == "before2024":
        cp = aux_props(G, "countermeasure")
        inst = pd.to_datetime(cp.get("installDate"), errors="coerce", utc=True)
        st = cp.get("countermeasureStatus", pd.Series(index=cp.index, dtype=object)).astype("string").str.lower().fillna("")
        ok = (inst < pd.Timestamp("2024-01-01", tz="UTC")) & ~st.str.startswith(BAD_STATUS)
        keep = set(cp.index[ok.fillna(False)])
        prov["_filter_countermeasures"] = {"kept": len(keep), "dropped": int(len(cp) - len(keep))}
        cm = cm[cm.subj.isin(keep)]
    if cm is not None:
        put(S, count_by(cm[cm.obj.isin(si)], "obj", si, "cm_countermeasures"), "rel_118 (crash-responsive)")
    # Tract statistics through the unit's tract.
    ps = pq.read_table(os.path.join(G, "values", "place_statistic.parquet"), columns=["feature_eid", "variable", "value"]).to_pandas()
    ps["value"] = pd.to_numeric(ps.value, errors="coerce")
    P = ps.pivot_table(index="feature_eid", columns="variable", values="value", aggfunc="mean")
    tstat = pd.DataFrame(index=P.index)
    if {"VAR_HOUSEHOLDS", "VAR_LAND_AREA_KM2"} <= set(P.columns):
        tstat["tract_households_per_km2"] = P.VAR_HOUSEHOLDS / P.VAR_LAND_AREA_KM2
    if {"VAR_WORKERS_16_PLUS", "VAR_LAND_AREA_KM2"} <= set(P.columns):
        tstat["tract_workers16_per_km2"] = P.VAR_WORKERS_16_PLUS / P.VAR_LAND_AREA_KM2
    for v, n in (("VAR_MEDIAN_WEEKDAY_NOON_METER_RATE", "tract_meter_rate"), ("VAR_METERED_CURB_SHARE", "tract_metered_curb_share")):
        if v in P.columns:
            tstat[n] = P[v]
    tr = rel(G, "uko_withinCensusTract")
    t_of = tr[tr.obj.map(src).eq("census_tract")].drop_duplicates("subj").set_index("subj").obj
    for c in tstat.columns:
        S[c] = si.map(t_of).map(tstat[c]).to_numpy(float); prov[c] = "rel_004 + values/place_statistic"
        N[c] = ni.map(t_of).map(tstat[c]).to_numpy(float)
    # Intersection extras.
    e = rel(G, "uko_hasControlType")
    if e is not None:
        m = e.drop_duplicates("subj").set_index("subj").obj.map(urn)
        put(N, {"control_type_code": ni.map(codes(m)).to_numpy(float)}, "rel_119")
    nca = A("node_city_attr")
    if nca is not None:
        aps = nca.drop_duplicates("node_eid").set_index("node_eid").aps.astype("string").fillna("").str.len().gt(0).astype(float)
        put(N, {"aps": ni.map(aps).fillna(0).to_numpy(float)}, "node_city_attr.aps")
    e = rel(G, "uko_curbRampAt")
    if e is not None:
        e = e[e.obj.isin(ni)]
        cond = cv[cv.variable.astype(str).str.endswith("CURB_RAMP_CONDITION_SCORE")].groupby("feature_eid").value.mean()
        e = e.assign(s=e.subj.map(cond))
        g = e.groupby("obj")
        put(N, {"n_curb_ramps": ni.map(g.size()).fillna(0).to_numpy(float),
                "curb_ramp_condition_mean": ni.map(g.s.mean()).to_numpy(float)}, "rel_136 + values/comfort")
    e = rel(G, "uko_near")
    if e is not None:
        e = e[e.subj.isin(ni) & e.obj.map(src).eq("place")].assign(c=lambda d: d.obj.map(cls).map(safe))
        put(N, count_by(e, "subj", ni, "places_near"), "rel_008")
        big = e.c.value_counts(); big = sorted(big[big >= 2000].index)
        put(N, count_by(e[e.c.isin(big)], "subj", ni, "places_near", by="c"), "rel_008 by class")
    put(N, count_by((lambda x: None if x is None else x[x.subj.isin(ni)])(rel(G, "uko_hasVulnerablePopulationNearby")), "subj", ni,
                    "n_vulnerable_nearby"), "rel_067")
    put(N, count_by((lambda x: None if x is None else x[x.subj.isin(ni)])(rel(G, "uko_hasAccessPoint")), "subj", ni,
                    "n_access_points"), "rel_047")
    if cm is not None:
        put(N, count_by(cm[cm.obj.isin(ni)], "obj", ni, "cm_countermeasures_node"), "rel_118 (crash-responsive)")
    Sx = pd.DataFrame(S); Sx.insert(0, "urn", seg.urn.values)
    Nx = pd.DataFrame(N); Nx.insert(0, "urn", nod.urn.values)
    return Sx, Nx, prov


def build(G):
    S, N = features_m2.build(G)
    Sx, Nx, prov = extras(G)
    seg = features_m2.rd(G, "road_segment", ["urn", "from_node", "to_node"])
    xcols = [c for c in Sx.columns if c != "urn" and not c.startswith("tract_")]
    inc = pd.concat([pd.DataFrame({"node": seg.from_node.values, "i": np.arange(len(seg))}),
                     pd.DataFrame({"node": seg.to_node.values, "i": np.arange(len(seg))})])
    vals = Sx[xcols].iloc[inc.i.values].reset_index(drop=True); vals["node"] = inc.node.values
    g = vals.groupby("node")
    Nx = Nx.merge(g.mean().add_prefix("inc_mean_"), left_on="urn", right_index=True, how="left") \
           .merge(g.max().add_prefix("inc_max_"), left_on="urn", right_index=True, how="left")
    for c in xcols:
        prov["inc_mean_" + c] = prov["inc_max_" + c] = "incident segments: " + prov.get(c, "")
    S = S.merge(Sx, on="urn", how="left"); N = N.merge(Nx, on="urn", how="left")
    return S, N, prov


def main():
    export, labels, out = sys.argv[1:4]
    a = sys.argv[4:]
    for k in ("cm", "wz"):
        if f"--{k}" in a:
            OPT[k] = a[a.index(f"--{k}") + 1]
            if OPT[k] not in ("before2024", "export"):
                raise SystemExit(f"--{k} must be before2024 or export")
    os.makedirs(out, exist_ok=True)
    U = pd.read_parquet(labels, columns=["eid", "unit"])
    tn = pq.read_table(os.path.join(export, "teacher", "nodes.parquet"), columns=["eid", "urn"]).to_pandas()
    U = U.merge(tn, on="eid", how="left")
    rep = {"options": dict(OPT), "script_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "features_m2_sha256": hashlib.sha256(open(features_m2.__file__, "rb").read()).hexdigest(), "sets": {}}
    for name, g in (("t1-teacher", "teacher"), ("t1-common-full", "common")):
        S, N, prov = build(os.path.join(export, g))
        a = U[U.unit == "segment"][["eid", "urn"]].merge(S, on="urn", how="left")
        b = U[U.unit == "intersection"][["eid", "urn"]].merge(N, on="urn", how="left")
        cols = sorted((set(S.columns) | set(N.columns)) - {"urn"})
        F = pd.concat([a.reindex(columns=["eid"] + cols), b.reindex(columns=["eid"] + cols)], ignore_index=True)
        if len(F) != len(U) or F.eid.duplicated().any():
            raise SystemExit(f"{name}: {len(F)} rows for {len(U)} units")
        bad = [c for c in cols if any(k in c.lower() for k in EXCLUDE)]
        if bad:
            raise SystemExit(f"{name}: excluded inputs among the columns: {bad}")
        dead = [c for c in cols if F[c].nunique(dropna=True) <= 1]  # all missing or constant: carries nothing
        F = F.drop(columns=dead); cols = [c for c in cols if c not in dead]
        rep.setdefault("dropped_constant_or_empty", {})[name] = dead
        rep.setdefault("filters", {})[name] = {k: v for k, v in prov.items() if k.startswith("_filter")}
        variants = [(name, F)]
        if g == "teacher":
            variants.append(("t1-teacher-nocm", F[[c for c in F.columns if "cm_" not in c]]))
        for vn, V in variants:
            p = os.path.join(out, vn + ".parquet"); V.to_parquet(p, index=False)
            vc = [c for c in V.columns if c != "eid"]
            rep["sets"][vn] = {"rows": int(len(V)), "n_columns": len(vc), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(),
                               "columns": {c: {"source": {"fhwa_code": "rel_097 (Caltrans CRS functional classification, not HPMS)",
                                                          "tract_workers16_per_km2": "rel_004 + values/place_statistic (ACS commute table; kept by Evangelos Dec 17; not a T3 label)"}.get(c, prov.get(c, "M2 (features_m2.py)")),
                                               "missing_share": round(float(V[c].isna().mean()), 4)} for c in vc},
                               "units_without_match": {"segment": int(a.log_len.isna().sum()), "intersection": int(b.degree.isna().sum())}}
    json.dump(rep, open(os.path.join(out, "t1-teacher-report.json"), "w"), indent=1)
    print(json.dumps({k: {kk: v[kk] for kk in ("rows", "n_columns", "sha256", "units_without_match")} for k, v in rep["sets"].items()}, indent=1))


if __name__ == "__main__":
    main()
