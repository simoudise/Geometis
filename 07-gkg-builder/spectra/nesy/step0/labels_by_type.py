"""Step 0: injury crashes of 2024 and 2025 by type for the T1 units. READS CRASH LABELS: run it only after the freeze and after item B4 passes (register v86, AA).

  python -I labels_by_type.py <teacher export dir> <t1-crash-b0.parquet> <OUT.parquet>

Only units in the city's core area stay (question FF of docs/step0-specification-2026-12-31.md): the crash table covers San Francisco only, so a unit outside the city would carry a false zero.
The query is that of labels_crash.py plus the pedestrian and bicycle flags. A crash with a pedestrian counts as pedestrian, one with a cyclist and no pedestrian as cyclist, every other one as other.
The three types must add up to the frozen count y for every unit; otherwise the script stops. It prints that check and the three totals, nothing else. OUT stays on the Mac mini.
"""
import sys
from pathlib import Path

import pandas as pd

SQL = """select coalesce(a.node_urn, a.segment_urn) urn, (a.node_urn is not null) at_node,
                count(*) filter (where t.pedestrian is true) y_ped,
                count(*) filter (where t.bicycle is true and t.pedestrian is not true) y_bike,
                count(*) filter (where t.bicycle is not true and t.pedestrian is not true) y_other
         from gkg.crash_attachment a join gkg.tims_crash t on t.case_id = a.case_id
         where a.geofence_id = 'us-ca-san-francisco' and t.collision_date between '2024-01-01' and '2025-12-31'
               and coalesce(a.node_urn, a.segment_urn) is not null group by 1, 2"""


def join(units, lab):
    """units: urn, unit, y. lab: urn, at_node, y_ped, y_bike, y_other."""
    lab = lab.assign(unit=lab.at_node.map({True: "intersection", False: "segment"})).drop(columns="at_node")
    out = units.merge(lab, on=["urn", "unit"], how="left", validate="one_to_one")
    c = ["y_ped", "y_bike", "y_other"]
    out[c] = out[c].fillna(0).astype(int)
    if not (out[c].sum(axis=1) == out.y).all():
        raise SystemExit("the three types do not add up to the frozen counts")
    return out


def main():
    import psycopg
    root, frozen, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    if out.exists():
        raise SystemExit(f"{out} exists")
    U = pd.read_parquet(frozen).drop(columns="y_past").merge(pd.read_parquet(root / "nodes.parquet", columns=["eid", "urn"]), on="eid", how="left", validate="one_to_one")
    core = pd.concat([pd.read_parquet(root / "attributes" / f"{t}.parquet", columns=["urn", "in_core"]) for t in ("road_segment", "intersection_node")]).drop_duplicates("urn").set_index("urn").in_core
    U = U[U.urn.map(core).eq(True)].reset_index(drop=True)
    if len(U) != 52118:
        raise SystemExit(f"{len(U)} units, not 52,118")
    with psycopg.connect("dbname=geometis", options="-c default_transaction_read_only=on -c statement_timeout=600000") as con, con.cursor() as cur:
        cur.execute(SQL); lab = pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
    L = join(U, lab)
    L.to_parquet(out, index=False)
    print("the types add up to the frozen count for all", len(L), "units; totals", L[["y_ped", "y_bike", "y_other"]].sum().to_dict())


if __name__ == "__main__":
    main()
