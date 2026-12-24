"""Stage 0, tasks T2 (traffic volume) and T3 (tract attributes): label tables with fold roles.

python -I labels_t2_t3.py EXPORT_DIR FOLD_FILE FOLD_SHA OUT_DIR
Runs on the Mac mini with a read-only database connection (task data were removed from the exports). Design:
docs/stage0-labels-t2-t5-design-2026-12-24.md; definitions: docs/stage0-task-suite-plan-2026-12-18.md section 2.

T2. Unit: an HPMS section (sid) with an AADT (average annual daily traffic) value and at least one matched road segment
in gkg.segment_volume_match. Label: ln(AADT). A section is HELD in fold f only if every matched segment is held, SOURCE
only if every one is source; otherwise -2 (not scored in that fold). A source section's CV group is the most common
group among its segments (ties: the lowest number) (PROPOSED). The section's position for blocks is its longest segment.

T3. Unit: a census tract in the fold file. Labels: ln(jobs) (LODES, VAR_JOB_COUNT), ln(median household income),
the zero-vehicle household share and the 10 commute mode shares (register v22), shares on the logit scale. A share of
0 or 1 is clipped to 0.5/n from the bound, with n the tract's households (zero-vehicle share) or workers aged 16 and
over (mode shares) (PROPOSED). Tracts take their fold role from the fold file (folds.roles).
"""
import hashlib, json, os, sys
import numpy as np
import pandas as pd

GF = "us-ca-san-francisco"
NOT_SCORED = -2


def section_roles(seg_role, seg_cv, sid):
    """seg_role, seg_cv, sid: arrays over matched segments. Returns DataFrame indexed by sid with role and cv."""
    import folds as FD
    d = pd.DataFrame({"sid": sid, "role": seg_role, "cv": seg_cv})
    g = d.groupby("sid")
    allheld = g.role.agg(lambda r: bool((r == FD.HELD).all()))
    allsrc = g.role.agg(lambda r: bool((r == FD.SOURCE).all()))
    role = pd.Series(NOT_SCORED, index=allheld.index, dtype=np.int8)
    role[allheld] = FD.HELD
    role[allsrc] = FD.SOURCE
    def mode(v):
        v = v[v >= 0]
        if len(v) == 0:
            return -1
        c = np.bincount(v.astype(int))
        return int(np.argmax(c))      # argmax returns the lowest index on ties
    cv = g.cv.agg(mode).astype(np.int8)
    cv[role != FD.SOURCE] = -1
    return pd.DataFrame({"role": role, "cv": cv})


def logit_clipped(p, n):
    p = np.asarray(p, float); n = np.asarray(n, float)
    eps = np.where(n > 0, 0.5 / np.maximum(n, 1.0), 1e-3)
    q = np.clip(p, eps, 1.0 - eps)
    return np.log(q / (1.0 - q)), (p <= 0) | (p >= 1)


def main():
    import psycopg
    from gkgraph import GKGraph
    import folds as FD
    export, fold_file, fold_sha, out = sys.argv[1:5]
    got = hashlib.sha256(open(fold_file, "rb").read()).hexdigest()
    if got != fold_sha:
        sys.exit(f"fold file SHA-256 {got} != {fold_sha}")
    os.makedirs(out, exist_ok=True)
    con = psycopg.connect("dbname=geometis", options="-c default_transaction_read_only=on -c statement_timeout=600000")
    def rd(sql, p=None):
        with con.cursor() as cur:
            cur.execute(sql, p)
            return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
    vol = rd("""select m.urn, m.sid, h.aadt, r.length_m from gkg.segment_volume_match m
                join gkg.hpms_section h on h.sid = m.sid join gkg.road_segment r on r.urn = m.urn
                where r.geofence_id = %s and h.aadt > 0""", (GF,))
    stat = rd("""select e.urn, m.variable, m.travel_mode, m.value from gkg.measured_value m
                 join gkg.entity e on e.eid = m.feature_eid
                 where m.kind = 'place_statistic' and m.variable = any(%s)""",
              (["VAR_JOB_COUNT", "VAR_MEDIAN_HOUSEHOLD_INCOME", "VAR_ZERO_VEHICLE_HOUSEHOLD_SHARE",
                "VAR_COMMUTE_MODE_SHARE", "VAR_HOUSEHOLDS", "VAR_WORKERS_16_PLUS"],))
    con.close()
    G = GKGraph(os.path.join(export, "teacher"), verbose=False)
    urn = pd.read_parquet(os.path.join(export, "teacher", "nodes.parquet"), columns=["eid", "urn"])
    fo = pd.read_csv(fold_file, dtype={"geoid": str})
    tracts, tract_eid = FD.load_tracts(os.path.join(export, "teacher"))
    roles = {f: FD.roles(G, tracts, dict(zip(fo.geoid, fo.fold)), f, tract_eid) for f in range(5)}
    cvs = {f: FD.cv_groups(G, roles[f], f) for f in range(5)}
    man = {"fold_sha": got}

    # T2
    vol = vol.merge(urn, on="urn", how="left")
    man["t2_segments_missing_from_export"] = int(vol.eid.isna().sum())
    vol = vol[vol.eid.notna()].copy(); ix = G.lookup[vol.eid.astype(np.int64).to_numpy()]
    S = vol.groupby("sid").agg(aadt=("aadt", "first"), n_segments=("urn", "size"), length_m=("length_m", "sum"))
    S["y"] = np.log(S.aadt.astype(float))
    lon = vol.loc[vol.groupby("sid").length_m.idxmax()].set_index("sid")
    lix = G.lookup[lon.eid.astype(np.int64).to_numpy()]
    S.loc[lon.index, "block"] = [f"{a}_{b}" for a, b in np.floor(G.xy[lix] / 1000.0).astype(np.int64)]
    man["t2"] = {"sections": int(len(S)), "segments": int(len(vol)), "folds": {}}
    for f in range(5):
        r = section_roles(roles[f][ix], cvs[f][ix], vol.sid.to_numpy())
        S[f"role_{f}"] = r.role.reindex(S.index).to_numpy(); S[f"cv_{f}"] = r.cv.reindex(S.index).to_numpy()
        man["t2"]["folds"][f] = {k: int((S[f"role_{f}"] == c).sum()) for k, c in
                                (("source", FD.SOURCE), ("buffer_or_mixed", NOT_SCORED), ("held", FD.HELD))}
    S.reset_index().to_parquet(os.path.join(out, "t2-volume.parquet"), index=False)

    # T3
    stat["key"] = np.where(stat.variable == "VAR_COMMUTE_MODE_SHARE", "share_" + stat.travel_mode.fillna("NA"), stat.variable)
    W = stat.pivot_table(index="urn", columns="key", values="value", aggfunc="first")
    ct = pd.read_parquet(os.path.join(export, "teacher", "attributes", "census_tract.parquet"), columns=["eid", "urn", "geoid"])
    T = ct.merge(W, left_on="urn", right_index=True)
    T = T[T.geoid.isin(set(fo.geoid))].copy()
    T["y_log_jobs"] = np.log1p(T.VAR_JOB_COUNT)
    T["y_log_income"] = np.log(T.VAR_MEDIAN_HOUSEHOLD_INCOME)
    T["y_logit_zero_vehicle"], zc = logit_clipped(T.VAR_ZERO_VEHICLE_HOUSEHOLD_SHARE, T.VAR_HOUSEHOLDS)
    clipped = {"zero_vehicle": int(np.nansum(zc))}
    for c in [c for c in T.columns if c.startswith("share_")]:
        T["y_logit_" + c[6:].lower()], cc = logit_clipped(T[c], T.VAR_WORKERS_16_PLUS)
        clipped[c[6:].lower()] = int(np.nansum(cc))
    tix = G.lookup[T.eid.astype(np.int64).to_numpy()]
    T["block"] = [f"{a}_{b}" if np.isfinite(a) else "none" for a, b in np.floor(G.xy[tix] / 1000.0)]
    for f in range(5):
        T[f"role_{f}"] = roles[f][tix]; T[f"cv_{f}"] = cvs[f][tix]
    ycols = [c for c in T.columns if c.startswith("y_")]
    man["t3"] = {"tracts": int(len(T)), "labels": ycols, "clipped_shares": clipped,
                 "missing_per_label": {c: int(T[c].isna().sum()) for c in ycols},
                 "folds": {f: {k: int((T[f"role_{f}"] == c).sum()) for k, c in
                               (("source", FD.SOURCE), ("buffer", FD.BUFFER), ("held", FD.HELD))} for f in range(5)}}
    T[["eid", "geoid", "block"] + ycols + [f"{p}_{f}" for f in range(5) for p in ("role", "cv")]].to_parquet(
        os.path.join(out, "t3-tract.parquet"), index=False)
    json.dump(man, open(os.path.join(out, "t2-t3-manifest.json"), "w"), indent=1)
    print(json.dumps(man))


if __name__ == "__main__":
    main()
