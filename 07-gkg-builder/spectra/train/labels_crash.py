"""Stage 0, task T1 (injury crashes): label table for street segments and intersections, with fold roles.

python -I labels_crash.py EXPORT_DIR FOLD_FILE FOLD_SHA OUT_DIR
Runs on the Mac mini only (CLAUDE.md: trip and label tables stay on Synapse machines). Reads the database with a
read-only connection and the Teacher export (for entity ids and the fold roles). Writes OUT_DIR/t1-crash.parquet and
OUT_DIR/t1-crash-manifest.json (counts only).

Units (Test 2's catalog definition, 09-demo/test2/features.py):
- street segments of classes trunk, primary, secondary, tertiary, residential, unclassified and living_street,
  without ramps (Overture subclass 'link'); strata arterial (trunk, primary, secondary), collector (tertiary),
  local (residential, unclassified, living_street);
- intersection nodes of kind 'intersection'.
Labels (Tier R, never features), from gkg.tims_crash joined to gkg.crash_attachment as Test 2 did (export.py
labels): a crash with an intersection attachment counts for the intersection, otherwise for its segment.
- y: injury crashes with collision dates January 1, 2024 to December 31, 2025 (the outcome window, Q5).
- y_past: injury crashes dated 2022 to 2023 (the past-crash ranking's equal-length window, correction 8d).
Fold roles: folds.roles on the Teacher graph for each of the five folds (positioned units by centroid against the
fold's tracts and the 1 km buffer), plus folds.cv_groups (1 km source blocks, 5 groups, seed (20261207, fold)).
"""
import hashlib, json, os, sys
import numpy as np
import pandas as pd
import psycopg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gkgraph import GKGraph
import folds as FD

GF = "us-ca-san-francisco"
STREET = ("trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street")
STRATUM = {"trunk": "arterial", "primary": "arterial", "secondary": "arterial", "tertiary": "collector",
           "residential": "local", "unclassified": "local", "living_street": "local"}
OUT0, OUT1 = "2024-01-01", "2025-12-31"
PAST0, PAST1 = "2022-01-01", "2023-12-31"


def main():
    export, fold_file, fold_sha, out = sys.argv[1:5]
    got = hashlib.sha256(open(fold_file, "rb").read()).hexdigest()
    if got != fold_sha:
        sys.exit(f"fold file SHA-256 {got} != {fold_sha}")
    os.makedirs(out, exist_ok=True)
    con = psycopg.connect("dbname=geometis", options="-c default_transaction_read_only=on -c statement_timeout=600000")
    def rd(sql, p=None):
        rows, cols = _fetch(con, sql, p)
        return pd.DataFrame(rows, columns=cols)
    seg = rd("""select r.urn, r.road_classification rc, r.length_m from gkg.road_segment r
                where r.geofence_id = %s and r.road_classification = any(%s) and coalesce(r.subclass, '') <> 'link'""",
             (GF, list(STREET)))
    nod = rd("""select n.urn from gkg.intersection_node n where n.geofence_id = %s and n.node_kind = 'intersection'""", (GF,))
    lab = rd("""with c as (select a.segment_urn, a.node_urn, t.collision_date d from gkg.crash_attachment a
                           join gkg.tims_crash t on t.case_id = a.case_id
                           where a.geofence_id = %s and t.collision_date between %s and %s)
                select coalesce(node_urn, segment_urn) urn, (node_urn is not null) at_node,
                       count(*) filter (where d between %s and %s) y,
                       count(*) filter (where d between %s and %s) y_past
                from c where coalesce(node_urn, segment_urn) is not null group by 1, 2""",
             (GF, PAST0, OUT1, OUT0, OUT1, PAST0, PAST1))
    con.close()
    seg = seg.assign(unit="segment", stratum=seg.rc.map(STRATUM))
    nod = nod.assign(unit="intersection", stratum="intersection", rc="intersection", length_m=np.nan)
    U = pd.concat([seg, nod], ignore_index=True)
    ls = lab[~lab.at_node].set_index("urn"); ln = lab[lab.at_node].set_index("urn")
    isseg = U.unit == "segment"
    U["y"] = np.where(isseg, U.urn.map(ls.y), U.urn.map(ln.y)); U["y"] = U.y.fillna(0).astype(int)
    U["y_past"] = np.where(isseg, U.urn.map(ls.y_past), U.urn.map(ln.y_past)); U["y_past"] = U.y_past.fillna(0).astype(int)
    G = GKGraph(os.path.join(export, "teacher"), verbose=False)
    urn = pd.read_parquet(os.path.join(export, "teacher", "nodes.parquet"), columns=["eid", "urn"])
    U = U.merge(urn, on="urn", how="left")
    miss = int(U.eid.isna().sum())
    U = U[U.eid.notna()].copy(); U["eid"] = U.eid.astype(np.int64)
    ix = G.lookup[U.eid.to_numpy()]
    U["block"] = [f"{a}_{b}" for a, b in np.floor(G.xy[ix] / 1000.0).astype(np.int64)]
    fo = pd.read_csv(fold_file, dtype={"geoid": str})
    tracts, tract_eid = FD.load_tracts(os.path.join(export, "teacher"))
    man = {"units": U.unit.value_counts().to_dict(), "units_missing_from_export": miss,
           "crashes_2024_2025": {k: int(v) for k, v in U.groupby("unit").y.sum().items()},
           "crashes_2022_2023": {k: int(v) for k, v in U.groupby("unit").y_past.sum().items()},
           "unattached_or_unscored_crashes_2024_2025": int(lab.y.sum() - U.y.sum()), "fold_sha": got, "folds": {}}
    for f in range(5):
        role = FD.roles(G, tracts, dict(zip(fo.geoid, fo.fold)), f, tract_eid)   # roles() leaves G unchanged
        cvg = FD.cv_groups(G, role, f)
        U[f"role_{f}"] = role[ix]; U[f"cv_{f}"] = cvg[ix]
        man["folds"][f] = {r: {"units": int((U[f"role_{f}"] == c).sum()), "crashes": int(U.y[U[f"role_{f}"] == c].sum())}
                           for r, c in (("source", FD.SOURCE), ("buffer", FD.BUFFER), ("held", FD.HELD))}
    U.drop(columns=["urn"]).to_parquet(os.path.join(out, "t1-crash.parquet"), index=False)
    json.dump(man, open(os.path.join(out, "t1-crash-manifest.json"), "w"), indent=1)
    print(json.dumps(man))


def _fetch(con, sql, p):
    with con.cursor() as cur:
        cur.execute(sql, p)
        return cur.fetchall(), [d.name for d in cur.description]


if __name__ == "__main__":
    main()
