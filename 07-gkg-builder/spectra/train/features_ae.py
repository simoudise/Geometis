"""Stage 0, task T1: the AlphaEarth baseline (64 values for 2021, pooled within 15 m of each segment, as on December 7).

python -I features_ae.py EXPORT_DIR LABELS.parquet OUT_DIR
Runs on the Mac mini with a read-only database connection (AlphaEarth is public; it is kept out of the exports).
Segments take their own vector; intersections take the mean of their incident segments' vectors (stage 0 plan,
section 3, PROPOSED). Writes OUT_DIR/t1-alphaearth.parquet (eid plus ae00..ae63) and prints coverage counts.
"""
import json, os, sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import psycopg

DSN = "dbname=geometis options='-c default_transaction_read_only=on -c statement_timeout=1500000'"


def main():
    export, labels, out = sys.argv[1:4]
    T = os.path.join(export, "teacher")
    U = pd.read_parquet(labels, columns=["eid", "unit"])
    U = U.merge(pq.read_table(os.path.join(T, "nodes.parquet"), columns=["eid", "urn"]).to_pandas(), on="eid", how="left")
    seg = pq.read_table(os.path.join(T, "attributes", "road_segment.parquet"), columns=["urn", "from_node", "to_node"]).to_pandas()
    with psycopg.connect(DSN) as con, con.cursor() as cur:
        cur.execute("""select e.urn, x.vec::text from gkg.embedding x join gkg.entity e on e.eid = x.feature_eid
                       where x.unit = 'segment_15m' and x.year = 2021""")
        rows = cur.fetchall()
    E = pd.DataFrame(rows, columns=["urn", "vec"])
    V = E.vec.str.strip("[]").str.split(",", expand=True).astype(float)
    V.columns = [f"ae{i:02d}" for i in range(V.shape[1])]
    V.index = E.urn.values
    cols = list(V.columns)
    sv = seg[["urn"]].join(V, on="urn")
    inc = pd.concat([sv.assign(node=seg.from_node.values), sv.assign(node=seg.to_node.values)])
    nv = inc.groupby("node")[cols].mean()
    s = U[U.unit == "segment"][["eid", "urn"]].join(V, on="urn")
    n = U[U.unit == "intersection"][["eid", "urn"]].join(nv, on="urn")
    F = pd.concat([s, n], ignore_index=True).drop(columns=["urn"])
    if len(F) != len(U):
        raise SystemExit("row count")
    os.makedirs(out, exist_ok=True)
    F.to_parquet(os.path.join(out, "t1-alphaearth.parquet"), index=False)
    print(json.dumps({"vectors": int(len(V)), "dims": len(cols), "segments_without": int(s.ae00.isna().sum()),
                      "intersections_without": int(n.ae00.isna().sum()), "rows": int(len(F))}))


if __name__ == "__main__":
    main()
