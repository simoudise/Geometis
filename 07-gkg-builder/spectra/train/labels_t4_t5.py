"""Stage 0, tasks T4 (transit running time) and T5 (Bay Wheels flows): label tables with fold roles.

python labels_t4_t5.py EXPORT_DIR FOLD_FILE FOLD_SHA OUT_DIR SO_DIR
Runs on the Mac mini: DuckDB reads the 511 archive in SO_DIR (public data, October 2026), and a read-only database
connection reads the stop-segment and Bay Wheels entities. Design: docs/stage0-labels-t2-t5-design-2026-12-24.md.

T4. Runs are rebuilt from stop_observations.txt with the rules of relations/transit_rt.py (agency SF; a run's previous
observation of the same trip and service date must be at from_stop; observed running time 1-1,800 s; hour band by the
observed departure at from_stop; weekday or weekend by service date; groups of at least 5 runs). The scheduled running
time of the same run comes from the same rows' scheduled times (scheduled arrival at to_stop minus scheduled departure,
or arrival, at from_stop). This replaces the design's 2024-feed proposal: the archive carries the October 2026 schedule
of the observed trips, so observed and scheduled describe the same runs (PROPOSED, for the verification chat).
Label: ln(median observed / median scheduled) over the group's runs with both times; secondary ln(p90 observed /
median scheduled). Unit: stop segment x route x hour band x day type. Role: HELD only if both stops are held, SOURCE
only if both are source, else -2 (not scored); CV group: the from-stop's group when both stops are source (PROPOSED).

T5. Flows: station-to-station Bay Wheels trip flows, summed over hour bands and day types for October 2026. Unit: an
ordered dock pair. Every pair with a trip is kept; for each origin with a trip, 20 dock pairs with no trip are added,
drawn without replacement from the docks that appear in any flow and that the origin never reached (seed 20261218,
origins in sorted order; register v39). Role and CV group as for T4, with origin and destination docks.
"""
import hashlib, json, os, re, sys
import numpy as np
import pandas as pd

NOT_SCORED = -2
SEED = 20261218
ZERO_PER_ORIGIN = 20
BANDS = [(0, 6), (6, 9), (9, 15), (15, 19), (19, 24)]


def pair_roles(ra, rb, ca):
    """Role and CV group of a two-ended unit from its ends' roles (ra, rb) and the first end's CV group (ca)."""
    import folds as FD
    ra = np.asarray(ra); rb = np.asarray(rb); ca = np.asarray(ca)
    role = np.full(len(ra), NOT_SCORED, np.int8)
    role[(ra == FD.HELD) & (rb == FD.HELD)] = FD.HELD
    src = (ra == FD.SOURCE) & (rb == FD.SOURCE)
    role[src] = FD.SOURCE
    cv = np.where(src, ca, -1).astype(np.int8)
    return role, cv


def zero_pairs(pos, docks, per_origin=ZERO_PER_ORIGIN, seed=SEED):
    """pos: DataFrame of (o, d) pairs with at least one trip. docks: candidate dock ids. Returns sampled (o, d) zeros."""
    rng = np.random.default_rng(seed)
    docks = np.array(sorted(set(docks)))
    reached = pos.groupby("o").d.agg(set)
    rows = []
    for o in sorted(reached.index):
        cand = docks[(docks != o) & ~np.isin(docks, list(reached[o]))]
        k = min(per_origin, len(cand))
        if k:
            rows.append(pd.DataFrame({"o": o, "d": rng.choice(cand, size=k, replace=False)}))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["o", "d"])


T4_SQL = """
with r as (
  select trip_id, service_date, try_cast(stop_sequence as int) seq, from_stop_id fs, to_stop_id ts, route_id,
         observed_arrival_time oa, observed_departure_time od, scheduled_arrival_time sa, scheduled_departure_time sd
  from read_csv('{so}', header=true, all_varchar=true) where agency_id = 'SF'),
w as (
  select *, lag(ts) over p prev_ts, lag(coalesce(nullif(od,''), oa)) over p prev_od,
         lag(coalesce(nullif(sd,''), sa)) over p prev_sd
  from r window p as (partition by trip_id, service_date order by seq)),
s as (
  select fs, ts, route_id, service_date,
         {sec}(oa) - {sec}(prev_od) rt, {sec}(sa) - {sec}(prev_sd) st, ({sec}(prev_od) // 3600) % 24 h
  from w where prev_ts = fs and fs <> '' and ts <> '' and oa <> '' and prev_od is not null)
select fs, ts, route_id,
       case {band} end hb,
       case when isodow(strptime(service_date, '%Y%m%d')) >= 6 then 'weekend' else 'weekday' end daytype,
       count(*) n, quantile_cont(rt, 0.5) p50, quantile_cont(rt, 0.9) p90,
       count(st) filter (where st > 0) n_sched,
       quantile_cont(st, 0.5) filter (where st > 0) s50,
       quantile_cont(rt, 0.5) filter (where st > 0) p50_both
from s where rt between 1 and 1800
group by all having count(*) >= 5
"""


def t4_groups(so_dir):
    import duckdb
    con = duckdb.connect()
    con.execute("create macro secs(t) as try_cast(split_part(t,':',1) as int)*3600 + try_cast(split_part(t,':',2) as int)*60"
                " + try_cast(split_part(t,':',3) as int)")
    band = " ".join(f"when h >= {a} and h < {b} then {a}" for a, b in BANDS)
    q = T4_SQL.format(so=os.path.join(so_dir, "stop_observations.txt"), sec="secs", band=band)
    return con.execute(q).df()


def main():
    import psycopg
    from gkgraph import GKGraph
    import folds as FD
    export, fold_file, fold_sha, out, so_dir = sys.argv[1:6]
    got = hashlib.sha256(open(fold_file, "rb").read()).hexdigest()
    if got != fold_sha:
        sys.exit(f"fold file SHA-256 {got} != {fold_sha}")
    os.makedirs(out, exist_ok=True)
    con = psycopg.connect("dbname=geometis", options="-c default_transaction_read_only=on -c statement_timeout=900000")
    def rd(sql, p=None):
        with con.cursor() as cur:
            cur.execute(sql, p)
            return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
    seg = rd("""select s.urn seg_urn, rt.curie rel, t.urn stop_urn from gkg.entity s
                join gkg.edge e on e.subj = s.eid join gkg.relation_type rt on rt.rid = e.rid
                join gkg.entity t on t.eid = e.obj
                where s.src = 'uko:transit_stop_segment' and rt.curie in ('uko:segmentFromStop', 'uko:segmentToStop')""")
    mv = rd("""select s.urn seg_urn, m.component, m.value from gkg.measured_value m join gkg.entity s on s.eid = m.feature_eid
               where m.kind = 'transit_running_time' and m.variable = 'uko:VAR_RUNNING_TIME_MEDIAN'""")
    fl = rd("""select a.urn, (a.props->>'tripCount')::int n from gkg.aux_entity a
               where a.kind = 'trip_flow_baywheels' and a.props->>'level' = 'station'""")
    st = rd("""select e.eid db_eid, e.urn from gkg.entity e where e.src = 'aux:gbfs_station'""")
    con.close()
    G = GKGraph(os.path.join(export, "teacher"), verbose=False)
    urn = pd.read_parquet(os.path.join(export, "teacher", "nodes.parquet"), columns=["eid", "urn"])
    u2e = dict(zip(urn.urn, urn.eid))
    fo = pd.read_csv(fold_file, dtype={"geoid": str})
    tracts, tract_eid = FD.load_tracts(os.path.join(export, "teacher"))
    roles = {f: FD.roles(G, tracts, dict(zip(fo.geoid, fo.fold)), f, tract_eid) for f in range(5)}
    cvs = {f: FD.cv_groups(G, roles[f], f) for f in range(5)}
    man = {"fold_sha": got}

    def ends(a_eid, b_eid):
        ia, ib = G.lookup[a_eid], G.lookup[b_eid]
        cols = {}
        for f in range(5):
            r, c = pair_roles(roles[f][ia], roles[f][ib], cvs[f][ia])
            cols[f"role_{f}"] = r; cols[f"cv_{f}"] = c
        blk = [f"{x}_{y}" for x, y in np.floor(G.xy[ia] / 1000.0).astype(np.int64)]
        dist = np.hypot(*(G.xy[ia] - G.xy[ib]).T)
        return cols, blk, dist

    # T4
    g = t4_groups(so_dir)
    g["seg_urn"] = "urn:urban-kg:TransitStopSegment:511-sf:" + g.fs + "-" + g.ts
    se = seg.pivot_table(index="seg_urn", columns="rel", values="stop_urn", aggfunc="first")
    g = g.merge(se, left_on="seg_urn", right_index=True, how="inner")
    g["a"] = g["uko:segmentFromStop"].map(u2e); g["b"] = g["uko:segmentToStop"].map(u2e)
    man["t4_groups_without_export_stop"] = int((g.a.isna() | g.b.isna()).sum())
    g = g[g.a.notna() & g.b.notna() & (g.s50 > 0) & (g.n_sched >= 5)].copy()
    g["y"] = np.log(g.p50_both / g.s50); g["y_p90"] = np.log(g.p90 / g.s50)
    cols, blk, dist = ends(g.a.astype(np.int64).to_numpy(), g.b.astype(np.int64).to_numpy())
    for k, v in cols.items():
        g[k] = v
    g["block"] = blk; g["hour_band"] = g.hb; g["weekend"] = (g.daytype == "weekend").astype(np.int8)
    # Check: the rebuilt observed medians against the loaded values (same rules).
    mv["hb"] = mv.component.str.extract(r"(\d\d)-")[0].astype(int); mv["daytype"] = mv.component.str.split().str[0]
    chk = g.merge(mv, on=["seg_urn", "hb", "daytype"], how="inner")
    man["t4"] = {"rows": int(len(g)), "stop_segments": int(g.seg_urn.nunique()),
                 "rows_loaded_in_graph": int(len(mv)), "rows_matched_to_loaded": int(len(chk)),
                 "median_abs_diff_observed_median_s": float((chk.p50 - chk.value).abs().median()) if len(chk) else None,
                 "y_quantiles": {q: float(g.y.quantile(q)) for q in (0.05, 0.5, 0.95)},
                 "folds": {f: {k: int((g[f"role_{f}"] == c).sum()) for k, c in
                               (("source", FD.SOURCE), ("not_scored", NOT_SCORED), ("held", FD.HELD))} for f in range(5)}}
    keep = ["a", "b", "route_id", "hour_band", "weekend", "n", "y", "y_p90", "block"] + list(cols)
    g[keep].rename(columns={"a": "from_eid", "b": "to_eid"}).to_parquet(os.path.join(out, "t4-runtime.parquet"), index=False)

    # T5
    m = fl.urn.str.extract(r":station:(\d+)-(\d+):")
    fl["o"] = pd.to_numeric(m[0]); fl["d"] = pd.to_numeric(m[1])
    pos = fl.dropna(subset=["o", "d"]).groupby(["o", "d"], as_index=False).n.sum()
    pos = pos[pos.o != pos.d]
    st["eid"] = st.urn.map(u2e)
    db2x = dict(zip(st.db_eid, st.eid))
    docks = sorted(set(pos.o) | set(pos.d))
    man["t5_docks_in_flows"] = len(docks)
    man["t5_docks_without_export_station"] = int(sum(1 for k in docks if pd.isna(db2x.get(k, np.nan))))
    zero = zero_pairs(pos, docks).assign(n=0)
    P = pd.concat([pos.assign(zero_sampled=0), zero.assign(zero_sampled=1)], ignore_index=True)
    P["a"] = P.o.map(db2x); P["b"] = P.d.map(db2x)
    P = P[P.a.notna() & P.b.notna()].copy()
    cols, blk, dist = ends(P.a.astype(np.int64).to_numpy(), P.b.astype(np.int64).to_numpy())
    for k, v in cols.items():
        P[k] = v
    P["block"] = blk; P["log_dist_m"] = np.log(np.maximum(dist, 1.0)); P["y"] = P.n
    man["t5"] = {"pairs_with_trips": int((P.zero_sampled == 0).sum()), "zero_pairs": int(P.zero_sampled.sum()),
                 "trips": int(P.n.sum()), "origins": int(P.o.nunique()),
                 "folds": {f: {k: int((P[f"role_{f}"] == c).sum()) for k, c in
                               (("source", FD.SOURCE), ("not_scored", NOT_SCORED), ("held", FD.HELD))} for f in range(5)}}
    P[["a", "b", "y", "zero_sampled", "log_dist_m", "block"] + list(cols)].rename(
        columns={"a": "origin_eid", "b": "dest_eid"}).to_parquet(os.path.join(out, "t5-baywheels.parquet"), index=False)
    json.dump(man, open(os.path.join(out, "t4-t5-manifest.json"), "w"), indent=1)
    print(json.dumps(man))


if __name__ == "__main__":
    main()
