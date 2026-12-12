"""Read-only inventory of the San Francisco GKG for the Teacher Model export specification (decision D0, Dec 12 2026).

Writes counts, column lists and sizes only (no rows) to work/spectra/inventory-<date>.json. Nothing is changed in
the database: the connection is opened read-only through connection options (a SET would be undone by a rollback).

Sections:
  tables      every table and view in every non-system schema, with its total size on disk
  columns     every column of every table in schema gkg (name, type)
  sf_rows     rows that belong to geofence us-ca-san-francisco, for every gkg table with a geofence_id column
  entities    San Francisco entities by uko_class and src
  aux         San Francisco aux_entity rows by uko_class and kind, with the props keys each kind uses
  edges       San Francisco edges by relation, subject class and object class
  values      San Francisco measured values by kind and variable, with period range
  distances   San Francisco distance measurements
  embeddings  embeddings by model, unit and year
  machine     memory and disk of the Mac mini
"""
import json
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

import psycopg

SF = "us-ca-san-francisco"
DSN = os.environ.get("GEOMETIS_PG_DSN", "dbname=geometis")
OPTS = "-c default_transaction_read_only=on -c work_mem=1GB -c statement_timeout=0"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else f"spectra/inventory-{date.today().isoformat()}.json")


def q(conn, sql, params=None):
    t = time.time()
    cur = conn.execute(sql, params or ())
    cols = [d.name for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    print(f"{len(rows):>8} rows  {time.time() - t:7.1f} s  {sql.split()[0:6]}", flush=True)
    return rows


def main():
    res = {"geofence": SF, "run_at": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
    with psycopg.connect(DSN, options=OPTS) as conn:
        res["tables"] = q(conn, """
            select n.nspname as schema, c.relname as name, c.relkind as kind,
                   pg_total_relation_size(c.oid) as bytes, c.reltuples::bigint as est_rows
            from pg_class c join pg_namespace n on n.oid = c.relnamespace
            where c.relkind in ('r','v','m','p')
              and n.nspname not in ('pg_catalog','information_schema','pg_toast','tiger','topology')
            order by 1, 2""")
        res["columns"] = q(conn, """
            select table_name as tbl, column_name as col, data_type as type, ordinal_position as pos
            from information_schema.columns where table_schema = 'gkg' order by 1, 4""")
        geo_tables = sorted({r["tbl"] for r in res["columns"] if r["col"] == "geofence_id"})
        base = {r["name"] for r in res["tables"] if r["schema"] == "gkg" and r["kind"] in ("r", "p", "m")}
        res["sf_rows"] = []
        for t in geo_tables:
            if t in base:
                n = conn.execute(f"select count(*) from gkg.{t} where geofence_id = %s", (SF,)).fetchone()[0]
                res["sf_rows"].append({"tbl": t, "rows": n})
        print("sf_rows done", flush=True)
        res["entities"] = q(conn, """
            select uko_class, src, count(*) as n from gkg.entity where geofence_id = %s
            group by 1, 2 order by 3 desc""", (SF,))
        res["aux"] = q(conn, """
            select uko_class, kind, count(*) as n,
                   count(*) filter (where geom is not null) as with_geom
            from gkg.aux_entity where geofence_id = %s group by 1, 2 order by 3 desc""", (SF,))
        res["aux_props"] = q(conn, """
            select kind, k as prop, count(*) as n
            from gkg.aux_entity, lateral jsonb_object_keys(coalesce(props, '{}'::jsonb)) k
            where geofence_id = %s group by 1, 2 order by 1, 2""", (SF,))
        res["edges"] = q(conn, """
            select e.rid, r.curie, r.crash_derived, s.uko_class as subj_class, o.uko_class as obj_class,
                   count(*) as n, count(e.value_m) as with_value_m
            from gkg.edge e
            join gkg.entity s on s.eid = e.subj
            join gkg.entity o on o.eid = e.obj
            join gkg.relation_type r on r.rid = e.rid
            where s.geofence_id = %s
            group by 1, 2, 3, 4, 5 order by 1, 6 desc""", (SF,))
        mv_cols = {r["col"] for r in res["columns"] if r["tbl"] == "measured_value"}
        per = [c for c in ("period_start", "period_end", "ref_date", "observed_at") if c in mv_cols]
        per_sql = "".join(f", min({c})::text as min_{c}, max({c})::text as max_{c}" for c in per)
        res["values"] = q(conn, f"""
            select m.kind, m.variable, bool_or(m.crash_derived) as crash_derived, count(*) as n{per_sql}
            from gkg.measured_value m join gkg.entity v on v.eid = m.eid
            where v.geofence_id = %s group by 1, 2 order by 1, 3 desc""", (SF,))
        res["distances"] = q(conn, """
            select d.measured_to, count(*) as n
            from gkg.distance_measurement d join gkg.entity s on s.eid = d.subj
            where s.geofence_id = %s group by 1""", (SF,))
        emb_cols = [r["col"] for r in res["columns"] if r["tbl"] == "embedding"]
        grp = [c for c in ("model", "unit", "year", "dim") if c in emb_cols]
        if grp:
            res["embeddings"] = q(conn, f"select {', '.join(grp)}, count(*) as n from gkg.embedding "
                                        f"group by {', '.join(grp)} order by {', '.join(grp)}")
        res["relation_type"] = q(conn, "select * from gkg.relation_type order by rid")
    mem = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip()
    df = subprocess.run(["df", "-k", str(Path.home())], capture_output=True, text=True).stdout
    res["machine"] = {"memsize_bytes": mem, "df_home": df, "ncpu": os.cpu_count()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
