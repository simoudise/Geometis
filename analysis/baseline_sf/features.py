"""Build the segment feature table for the San Francisco tile-embedding baseline.

Pre-registration: docs/baseline-tile-embeddings-sf.md (branch ontology-audit).
Runs on the Mac mini with a read-only connection. Writes one parquet file under
~/geometis-data/gkg/exports/baseline-sf/ and prints row counts. No output leaves the Mac mini.
"""
import os
import sys
import json
import numpy as np
import pandas as pd
import psycopg

DSN = "dbname=geometis options='-c default_transaction_read_only=on -c statement_timeout=1500000'"
OUT = os.path.expanduser("~/geometis-data/gkg/exports/baseline-sf")
GF = "us-ca-san-francisco"
STREET = ("primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "trunk")
CURB_CATS = ("reo:NC_DOUBLE_PARKING", "reo:NC_BLOCKING_BIKE_LANE", "reo:NC_BLOCKING_BUS_ZONE", "reo:NC_RED_ZONE",
             "reo:NC_LOADING_ZONE_MISUSE", "reo:NC_TRANSIT_LANE_BLOCKING", "reo:NC_INTERSECTION_BLOCKING",
             "reo:NC_OBSTRUCTING_TRAFFIC", "reo:NC_SIDEWALK_PARKING", "reo:NC_CROSSWALK_BLOCKING",
             "reo:NC_ACCESSIBILITY_BLOCKING", "reo:NC_DRIVEWAY_BLOCKING", "reo:NC_FIRE_ACCESS_BLOCKING",
             "reo:NC_POSTED_NO_PARKING")


def q(con, sql, params=None):
    with con.cursor() as cur:
        cur.execute(sql, params)
        cols = [d.name for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)


def main():
    os.makedirs(OUT, exist_ok=True)
    report = {}
    with psycopg.connect(DSN) as con:
        seg = q(con, """
            select r.urn, e.eid, r.road_classification rc, r.length_m, r.from_node, r.to_node,
                   r.speed_limit_mph, r.grade, r.max_abs_grade, r.is_bridge, r.is_tunnel, r.lts_low, r.lts_high,
                   a.city_speed_limit_mph, a.school_zone_limit_mph, a.pci,
                   coalesce(cardinality(a.bikeway_classes), 0) n_bikeway
            from gkg.road_segment r join gkg.entity e on e.urn = r.urn
            left join gkg.segment_city_attr a on a.seg_eid = e.eid
            where r.geofence_id = %s and r.road_classification = any(%s)""", (GF, list(STREET)))
        report["segments"] = len(seg)

        y = q(con, """
            select a.segment_urn urn, count(*) crashes
            from gkg.tims_crash t join gkg.crash_attachment a on a.case_id = t.case_id
            where t.county ilike '%%san francisco%%' and t.collision_date between '2022-01-01' and '2025-12-31'
              and a.segment_urn is not null
            group by 1""")
        tot = q(con, """select count(*) n, count(a.segment_urn) attached from gkg.tims_crash t
            left join gkg.crash_attachment a on a.case_id = t.case_id
            where t.county ilike '%%san francisco%%' and t.collision_date between '2022-01-01' and '2025-12-31'""")
        report["crashes_2022_2025"] = int(tot.n[0])
        report["crashes_attached_to_a_segment"] = int(tot.attached[0])

        aadt = q(con, """
            select distinct on (m.urn) m.urn, h.aadt
            from gkg.segment_volume_match m join gkg.hpms_section h on h.sid = m.sid
            where h.aadt is not null
            order by m.urn, m.share10 desc nulls last, m.dist asc nulls last""")

        emb = q(con, """
            select e.urn, x.vec::text vec, x.coverage
            from gkg.embedding x join gkg.entity e on e.eid = x.feature_eid
            where x.unit = 'segment_15m' and x.year = 2021""")

        node = q(con, """
            select n.urn, n.degree, (c.signal_type is not null and c.signal_type <> '') signal,
                   (c.ped_signal is not null and c.ped_signal <> '') ped_signal
            from gkg.intersection_node n join gkg.entity e on e.urn = n.urn
            left join gkg.node_city_attr c on c.node_eid = e.eid
            where n.geofence_id = %s""", (GF,))

        stops = q(con, """select segment_urn urn, count(*) n_stops from gkg.stop_road
            where geofence_id = %s and distance_m <= 30 group by 1""", (GF,))

        curb = q(con, """
            select se.urn, ze.src, count(*) n
            from gkg.edge x join gkg.entity ze on ze.eid = x.subj join gkg.entity se on se.eid = x.obj
            where x.rid = 109 group by 1, 2""")

        loading = q(con, """
            select se.urn, count(distinct x.subj) n_loading_zones
            from gkg.edge x
            join gkg.edge hp on hp.rid = 111 and hp.subj = x.subj
            join gkg.edge hr on hr.rid = 113 and hr.subj = hp.obj
            join gkg.entity re on re.eid = hr.obj join gkg.aux_entity ra on ra.urn = re.urn
            join gkg.entity se on se.eid = x.obj
            where x.rid = 109 and ra.props->>'curbActivity' in ('ACT_LOADING_GOODS', 'ACT_LOADING_PASSENGERS')
            group by 1""")

        cites = q(con, """
            select e.urn, sum(m.value) cites_2018_2021
            from gkg.measured_value m join gkg.entity e on e.eid = m.feature_eid
            where m.kind = 'incident_count' and m.origin = 'reo:ORIGIN_CITATION_OR_ARREST'
              and m.category = any(%s) and m.period_start < '2022-01-01'
            group by 1""", (list(CURB_CATS),))

        tract = q(con, """
            select distinct on (w.segment_urn) w.segment_urn urn, t.geoid,
                   st_x(st_centroid(t.geom)) tx, st_y(st_centroid(t.geom)) ty,
                   t.population / nullif(st_area(t.geom::geography) / 1e6, 0) pop_density,
                   t.zero_vehicle_share, t.median_household_income,
                   st_area(t.geom::geography) / 1e6 area_km2
            from gkg.segment_within_tract w join gkg.census_tract t on t.urn = w.tract_urn
            where w.geofence_id = %s order by w.segment_urn, t.geoid""", (GF,))

        jobs = q(con, """select tract geoid, sum(jobs) jobs from gkg.lodes_wac
            where year = (select max(year) from gkg.lodes_wac) group by 1""")

    df = seg.merge(y, on="urn", how="left")
    df["crashes"] = df["crashes"].fillna(0).astype(int)
    report["crashes_on_modeled_segments"] = int(df.crashes.sum())

    df = df.merge(aadt, on="urn", how="left")
    df["aadt_missing"] = df.aadt.isna().astype(int)
    df["log_aadt"] = np.log1p(df.aadt.fillna(0))
    df["log_len"] = np.log(df.length_m.clip(lower=1.0))

    vec = emb.vec.str.strip("[]").str.split(",", expand=True).astype(float)
    vec.columns = [f"ae{i:02d}" for i in range(vec.shape[1])]
    emb = pd.concat([emb[["urn", "coverage"]].rename(columns={"coverage": "ae_coverage"}), vec], axis=1)
    df = df.merge(emb, on="urn", how="left")
    report["segments_without_embedding"] = int(df.ae00.isna().sum())

    nd = node.set_index("urn")
    for end in ("from_node", "to_node"):
        j = nd.reindex(df[end])
        df[f"{end}_degree"] = j.degree.to_numpy()
        df[f"{end}_signal"] = j.signal.fillna(False).astype(int).to_numpy()
        df[f"{end}_ped"] = j.ped_signal.fillna(False).astype(int).to_numpy()
    df["max_degree"] = df[["from_node_degree", "to_node_degree"]].max(axis=1)
    df["any_signal"] = df[["from_node_signal", "to_node_signal"]].max(axis=1)
    df["any_ped_signal"] = df[["from_node_ped", "to_node_ped"]].max(axis=1)

    df = df.merge(stops, on="urn", how="left")
    cw = curb.pivot_table(index="urn", columns="src", values="n", aggfunc="sum", fill_value=0)
    cw.columns = ["curb_" + c.replace("uko:", "").replace(":", "_") for c in cw.columns]
    df = df.merge(cw, left_on="urn", right_index=True, how="left")
    df = df.merge(loading, on="urn", how="left").merge(cites, on="urn", how="left")
    df = df.merge(tract, on="urn", how="left").merge(jobs, on="geoid", how="left")
    df["job_density"] = df.jobs / df.area_km2
    fill0 = ["n_stops", "n_loading_zones", "cites_2018_2021"] + list(cw.columns)
    df[fill0] = df[fill0].fillna(0)
    df["school_zone"] = df.school_zone_limit_mph.notna().astype(int)
    for c in ("is_bridge", "is_tunnel"):
        df[c] = df[c].fillna(False).astype(int)
    report["segments_without_tract"] = int(df.geoid.isna().sum())
    report["curb_columns"] = list(cw.columns)
    report["segments_with_aadt"] = int((df.aadt_missing == 0).sum())

    df.drop(columns=["from_node", "to_node", "eid"]).to_parquet(os.path.join(OUT, "features.parquet"), index=False)
    with open(os.path.join(OUT, "features-report.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    sys.exit(main())
