"""Export of the Teacher graph (database geometis) and the Common graph (database geometis_common), plan step 2.

Rules: docs/spectra-export-spec-2026-12-12.md (section 0 governs where its other lines disagree), decision register
version 10 (section 7, corrections 5-7) and docs/common-graph-build-plan-2026-12-16.md. Build chat, December 17, 2026.

The connection is read-only (connection option default_transaction_read_only=on), so the export cannot change either
database. It writes Parquet files and a manifest (counts per entity type and relation, what each rule removed, the
SHA-256 of every file) to <outdir>.

Removal rules, applied in this order (an entity carries the first rule that removes it):
  fingerprint  fingerprints, factor values, fingerprint distances, reference set, fingerprint factor individuals (Q1)
  crash        crash records, intersection risk profiles, High Injury Network, CPUC collision counts, and every
               measured value the builder marked crash_derived; every crash-derived relation (relation_type)
  task         HPMS volume observations, observed running times and the transit stop segments, Bay Wheels flows
               (Q8), and the place statistics of the task variables (jobs, jobs reachable, income, zero-vehicle
               share, mode share; values computed from task data leave with it)
  alphaearth   AlphaEarth embeddings and the MLO individuals that describe them (Q2)
  incident     police, call, citation, 311 and camera counts (decisions of December 12 and 16)
  time         outcome window 2024-01-01 to 2025-12-31 (Q5): taxi flows (their period overlaps the window);
               weather values observed inside it (local date); work zones whose period overlaps it; countermeasures
               installed inside it; DataSF curb policies whose start date (policyValidFrom) falls inside it, and the
               curb rules whose every policy leaves (the SFMTA Digital Curb policies are exempt: their single
               START_DATE, 2025-01-01, is a dataset snapshot date; Evangelos, December 17, register v12); segment bikeway-class edges whose install date falls inside it.
               City segment attributes dated inside the window (speed limit, pavement condition, bikeway classes)
               are set to null in the attribute file.
  common       (Common graph only; C1) data-source individuals of sources outside the common-source set
Edges leave when their relation leaves (crash-derived, fingerprint, task, AlphaEarth, incident and flow relations of
export spec appendix B) or when either end leaves; distance rows leave when either end leaves.

Usage: python -I export_graph.py <teacher|common> <outdir> [--dry]
--dry computes the removal counts only and writes manifest-dry.json, with no Parquet files.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import psycopg
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

SF = "us-ca-san-francisco"
W0, W1 = "2024-01-01", "2025-12-31"
OPTS = "-c default_transaction_read_only=on -c work_mem=1GB -c statement_timeout=0"
ISO = r"'^\d{4}-\d{2}-\d{2}'"          # a value that starts with an ISO date
RULES = ["fingerprint", "crash", "task", "alphaearth", "incident", "time", "common"]
CODE = {r: i + 1 for i, r in enumerate(RULES)}          # 0 = kept
NAME = {0: "kept", **{v: k for k, v in CODE.items()}}

FP_CLASSES = {"uko:Fingerprint", "uko:FactorValue", "uko:FingerprintDistance", "uko:ReferenceSet", "uko:FingerprintFactor"}
CRASH_CLASSES = {"reo:HistoricalIncidentRecord", "uko:IntersectionRiskProfile", "uko:HighInjuryNetwork"}
CRASH_SRC = {"reo:cpuc_collision_count", "tims_crash", "reo:av_crash_report", "reo:av_crash_report_dmv", "aux:risk_profile",
             "aux:hin_feature", "aux:hin_network"}
TASK_CLASSES = {"uko:TrafficVolumeObservation", "uko:TransitRunningTimeObservation", "uko:TransitStopSegment"}
TASK_SRC = {"tko:trip_flow_baywheels", "hpms_volume", "uko:transit_running_time", "uko:transit_stop_segment"}
TASK_VARS = {"VAR_COMMUTE_MODE_SHARE", "VAR_JOB_COUNT", "VAR_JOBS_REACHABLE", "VAR_MEDIAN_HOUSEHOLD_INCOME",
             "VAR_HOUSEHOLDS_INCOME_BELOW_35K", "VAR_HOUSEHOLDS_INCOME_100K_PLUS", "VAR_ZERO_VEHICLE_HOUSEHOLD_SHARE"}
# Place statistics the export spec left unsettled (appendix A kept every non-task statistic; appendix B, relation 83,
# also removed unnamed "fingerprint-only statistics"). Evangelos decided on December 17 to keep them (register v11);
# the manifest counts them.
UNSETTLED_VARS = {"VAR_WORKERS_16_PLUS", "VAR_MEDIAN_WEEKDAY_NOON_METER_RATE", "VAR_METERED_CURB_SHARE"}
INCIDENT_SRC = {"reo:incident_count", "reo:service_request_count", "reo:camera_count_redlight", "reo:camera_count_speed"}
TIME_SRC = {"tko:trip_flow_taxi"}
# Common graph (C1): data sources outside the common-source set (inventory section 5), matched on their names.
NON_C1_SOURCE_WORDS = ("TIMS", "HPMS", "LODES", "LEHD", "DataSF", "SFMTA", "511 ", "Bay Wheels", "BLS ", "FAA ", "CPUC",
                       "NHTSA", "DMV", "MTC ", "alphaearth", "alsgedi_ca_v5", "1 m DEM", "GHCN-Daily", "Integrated Surface")
# Relations that leave whole (export spec appendix B), with their rule. Crash-derived relations come from relation_type.
REL_OUT = {**{c: "fingerprint" for c in ("uko:fingerprintOf", "uko:usesReferenceSet", "uko:hasReferenceMember",
                                          "uko:hasFactorValue", "uko:valueOfFactor", "uko:distanceFrom", "uko:distanceTo",
                                          "uko:factorSetUsed")},
           **{c: "task" for c in ("uko:hasVolumeObservation", "uko:volumeMode", "uko:volumeMethod", "uko:volumeSource",
                                   "uko:segmentFromStop", "uko:segmentToStop", "uko:segmentOfRoute", "uko:runningTimeOf",
                                   "uko:runningTimeRoute")},
           **{c: "alphaearth" for c in ("mlo:embeddingOf", "mlo:embeddingProducedBy", "mlo:poolingRule")},
           **{c: "incident" for c in ("reo:countCategory", "reo:countPlace", "reo:recordOrigin", "reo:countDayOfWeek")},
           **{c: "time" for c in ("tko:flowOrigin", "tko:flowDestination", "tko:flowMode", "tko:flowSource")}}
# Attribute tables (export spec appendix C), the columns that leave, and city attributes nulled by date.
TABLES = ["road_segment", "intersection_node", "pedestrian_edge", "pedestrian_node", "rail_segment", "access_point",
          "building", "place", "transit_stop", "transit_route", "transit_stop_time", "walkshed_area", "census_tract",
          "transit_agency", "service_calendar", "osm_crosswalk", "place_building", "stop_road",
          "segment_city_attr", "node_city_attr"]
LEAVE_COLS = {"census_tract": {"median_household_income", "zero_vehicle_share", "households_below_35k", "households_100k_plus"}}
CITY_DATED = {"city_speed_limit_mph": "speed_limit_mtab_date", "school_zone_limit_mph": "speed_limit_mtab_date",
              "pci": "pci_date", "bikeway_classes": "bikeway_install_date"}
OID_ARROW = {20: pa.int64(), 21: pa.int16(), 23: pa.int32(), 700: pa.float32(), 701: pa.float64(), 16: pa.bool_()}


def log(**k):
    print(json.dumps({"t": time.strftime("%H:%M:%S"), **k}, default=str), flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def in_window(expr):
    return f"({expr} ~ {ISO} and left({expr}, 10)::date between '{W0}' and '{W1}')"


def copy_csv(conn, sql, path):
    """COPY a query to a CSV file (the fastest read path; allowed in a read-only session). Returns the Arrow types of
    its columns from the query's own result description (numbers and booleans typed, everything else string), so no
    column type is guessed from the data."""
    desc = conn.execute(f"select * from ({sql}) x limit 0").description
    types = {d.name: OID_ARROW.get(d.type_code, pa.string()) for d in desc}
    with open(path, "wb") as f, conn.cursor().copy(f"copy ({sql}) to stdout with (format csv, header true)") as cp:
        for block in cp:
            f.write(block)
    return types


def csv_opts(types):
    return dict(parse_options=pacsv.ParseOptions(newlines_in_values=True),
                convert_options=pacsv.ConvertOptions(column_types=types, strings_can_be_null=True,
                                                     true_values=["t"], false_values=["f"]))


def read_csv(conn, sql, path):
    t = pacsv.read_csv(path, **csv_opts(copy_csv(conn, sql, path)))
    path.unlink()
    return t


def stream_csv(conn, sql, path):
    return pacsv.open_csv(path, read_options=pacsv.ReadOptions(block_size=1 << 26), **csv_opts(copy_csv(conn, sql, path)))


class Export:
    def __init__(self, graph, outdir, dry):
        self.graph, self.out, self.dry = graph, Path(outdir), dry
        self.db = {"teacher": "geometis", "common": "geometis_common"}[graph]
        self.conn = psycopg.connect(f"dbname={self.db}", options=OPTS, autocommit=True)
        self.tmp = self.out / "_tmp"
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.man = {"graph": graph, "database": self.db, "geofence": SF, "window": [W0, W1], "dry": dry,
                    "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "code_sha256": sha256(__file__),
                    "files": {}, "notes": []}

    def q(self, sql, a=None):
        return self.conn.execute(sql, a or ()).fetchall()

    def rid_of(self, curie):
        r = self.q("select rid from gkg.relation_type where curie = %s", (curie,))
        return r[0][0] if r else None

    # ---------- entities and rules ----------
    def load_entities(self):
        t = read_csv(self.conn, f"select eid, uko_class, src, urn from gkg.entity where geofence_id = '{SF}'",
                     self.tmp / "entity.csv")
        self.ent, self.eid = t, t["eid"].to_numpy()
        self.n = int(self.eid.max()) + 1
        self.insf = np.zeros(self.n, bool)
        self.insf[self.eid] = True
        self.rule = np.zeros(self.n, np.int8)
        self.cls, self.src = t["uko_class"].to_pylist(), t["src"].to_pylist()
        log(step="entities", rows=len(self.eid), max_eid=self.n - 1)

    def mark(self, eids, rule, why):
        e = np.unique(np.asarray(list(eids), dtype=np.int64))
        e = e[e < self.n]
        e = e[self.insf[e]]
        new = e[self.rule[e] == 0]
        self.rule[new] = CODE[rule]
        self.man.setdefault("rule_detail", []).append({"rule": rule, "what": why, "entities": int(len(e)),
                                                       "newly_removed": int(len(new))})
        log(step="rule", rule=rule, what=why, entities=len(e), newly=len(new))

    def by_class_src(self, classes=(), srcs=(), prefix=None):
        return [e for e, c, s in zip(self.eid.tolist(), self.cls, self.src)
                if c in classes or s in srcs or (prefix and c.startswith(prefix))]

    def aux_eids(self, where):
        return [r[0] for r in self.q(f"""select e.eid from gkg.aux_entity a join gkg.entity e
                    on e.geofence_id = a.geofence_id and e.urn = a.urn where a.geofence_id = '{SF}' and ({where})""")]

    def apply_rules(self):
        self.mark(self.by_class_src(FP_CLASSES), "fingerprint", "fingerprint classes")
        self.mark(self.by_class_src(CRASH_CLASSES, CRASH_SRC), "crash", "crash records, risk profiles, HIN, CPUC counts")
        self.mark([r[0] for r in self.q("select eid from gkg.measured_value where crash_derived")], "crash",
                  "measured values marked crash_derived")
        self.mark(self.by_class_src(TASK_CLASSES, TASK_SRC), "task", "HPMS volume, running times, stop segments, Bay Wheels flows")
        tv = "', '".join(sorted(TASK_VARS))
        self.mark([r[0] for r in self.q(f"""select eid from gkg.measured_value where kind = 'place_statistic'
                    and regexp_replace(variable, '^uko:', '') in ('{tv}')""")], "task", "task place statistics")
        self.mark(self.by_class_src(prefix="mlo:"), "alphaearth", "AlphaEarth embeddings and MLO individuals")
        self.mark(self.by_class_src(srcs=INCIDENT_SRC), "incident", "police, call, citation, 311 and camera counts")
        self.mark(self.by_class_src(srcs=TIME_SRC), "time", "taxi flows (period June 2023-May 2024 overlaps the window)")
        self.mark([r[0] for r in self.q(f"""select eid from gkg.measured_value where kind = 'weather'
                    and (observed_at at time zone 'America/Los_Angeles')::date between '{W0}' and '{W1}'""")],
                  "time", "weather values observed inside the window (local date)")
        self.mark(self.aux_eids(f"""a.kind = 'work_zone' and a.props->>'workZoneStart' ~ {ISO}
                    and left(a.props->>'workZoneStart', 10)::date <= '{W1}'
                    and left(coalesce(a.props->>'workZoneEnd', a.props->>'workZoneStart'), 10)::date >= '{W0}'"""),
                  "time", "work zones whose period overlaps the window")
        self.mark(self.aux_eids("a.kind = 'countermeasure' and " + in_window("a.props->>'installDate'")),
                  "time", "countermeasures installed inside the window")
        # Digital Curb policies (kind dc_curb_policy) are exempt: all 19,834 carry the same START_DATE, 2025-01-01, with
        # no end date, which Evangelos treats as a dataset snapshot date (December 17, register v12, decision 2).
        self.mark(self.aux_eids("a.kind = 'curb_policy' and " + in_window("a.props->>'policyValidFrom'")),
                  "time", "DataSF curb policies whose start date falls inside the window (Digital Curb exempt)")
        rid = self.rid_of("uko:hasCurbRule")
        if rid is not None:
            parents = {}
            for s, o in self.q("select subj, obj from gkg.edge where rid = %s", (rid,)):
                if s < self.n and self.insf[s]:
                    parents.setdefault(o, []).append(self.rule[s] != 0)
            self.mark([o for o, g in parents.items() if all(g)], "time", "curb rules whose every policy leaves")
        if self.graph == "common":
            rows = self.q(f"""select e.eid, a.name from gkg.aux_entity a join gkg.entity e on e.geofence_id = a.geofence_id
                              and e.urn = a.urn where a.geofence_id = '{SF}' and a.kind = 'data_source'""")
            out = [(e, n) for e, n in rows if any(w.lower() in (n or "").lower() for w in NON_C1_SOURCE_WORDS)]
            self.man["common_rule_sources"] = sorted(n for _, n in out)
            self.mark([e for e, _ in out], "common", "data-source individuals outside the common-source set (C1)")
        uv = "', '".join(sorted(UNSETTLED_VARS))
        self.man["place_statistics_kept_by_decision_dec17"] = {r[0]: r[1] for r in self.q(f"""
            select regexp_replace(m.variable, '^uko:', ''), count(*) from gkg.measured_value m join gkg.entity e on e.eid = m.eid
            where e.geofence_id = '{SF}' and m.kind = 'place_statistic'
              and regexp_replace(m.variable, '^uko:', '') in ('{uv}') group by 1""")}

    def entity_counts(self):
        g = pa.table({"cls": self.ent["uko_class"], "rule": pa.array(self.rule[self.eid])}) \
            .group_by(["cls", "rule"]).aggregate([([], "count_all")])
        out = {}
        for c, r, n in zip(g["cls"].to_pylist(), g["rule"].to_pylist(), g["count_all"].to_pylist()):
            d = out.setdefault(c, {"before": 0, "after": 0})
            d["before"] += n
            if r == 0:
                d["after"] += n
            else:
                d[f"removed_{NAME[r]}"] = n
        self.man["entities"] = dict(sorted(out.items()))
        rule = self.rule[self.eid]
        self.man["entities_total"] = {"before": int(len(rule)), "after": int((rule == 0).sum()),
                                      **{f"removed_{k}": int((rule == v).sum()) for k, v in CODE.items()}}
        log(step="entity_counts", **self.man["entities_total"])

    def keep_mask(self):
        k = np.zeros(self.n, bool)
        k[self.eid] = self.rule[self.eid] == 0
        return k

    def endpoint_rules(self, s, o, k, d):
        first = np.where(self.rule[s] != 0, self.rule[s], self.rule[o])[~k]
        for name, v in CODE.items():
            c = int((first == v).sum())
            if c:
                d[f"removed_endpoint_{name}"] = d.get(f"removed_endpoint_{name}", 0) + c

    def in_sf(self, s, o):
        ins = (s < self.n) & (o < self.n)
        ins[ins] = self.insf[s[ins]] & self.insf[o[ins]]
        return ins

    # ---------- edges ----------
    def edges(self):
        """One COPY of the whole edge table (no per-relation scans), read in blocks; one Parquet file per relation."""
        keep = self.keep_mask()
        rels = {r[0]: (r[1], r[2]) for r in self.q("select rid, curie, crash_derived from gkg.relation_type order by rid")}
        bike_rid = self.rid_of("uko:bikewayClass")
        bike_out = np.zeros(0, np.int64)
        if self.q("select to_regclass('gkg.segment_city_attr')")[0][0]:
            bike_out = np.array([r[0] for r in self.q(f"""select seg_eid from gkg.segment_city_attr
                                                          where {in_window('bikeway_install_date')}""")], np.int64)
        (self.out / "edges").mkdir(parents=True, exist_ok=True)
        p = self.tmp / "edge.csv"
        rec = {rid: {"rid": rid, "curie": c, "before": 0, "after": 0} for rid, (c, _) in rels.items()}
        writers = {}
        for b in stream_csv(self.conn, "select rid, subj, obj, pid, value_m from gkg.edge", p):
            r, s, o = b.column("rid").to_numpy(), b.column("subj").to_numpy(), b.column("obj").to_numpy()
            ins = self.in_sf(s, o)
            b, r, s, o = b.filter(pa.array(ins)), r[ins], s[ins], o[ins]
            for rid in np.unique(r).tolist():
                m = r == rid
                curie, crash = rels[rid]
                d = rec[rid]
                ss, oo = s[m], o[m]
                d["before"] += int(m.sum())
                if curie in REL_OUT or crash:
                    d["removed_relation_rule"] = REL_OUT.get(curie, "crash")
                    continue
                k = keep[ss] & keep[oo]
                if rid == bike_rid and len(bike_out):
                    kb = ~np.isin(ss, bike_out)
                    d["removed_time_bikeway_install"] = d.get("removed_time_bikeway_install", 0) + int((k & ~kb).sum())
                    k &= kb
                self.endpoint_rules(ss, oo, k, d)
                d["after"] += int(k.sum())
                if not self.dry and k.any():
                    tb = pa.Table.from_batches([b]).filter(pa.array(m)).filter(pa.array(k)).drop_columns(["rid"])
                    if rid not in writers:
                        f = self.out / "edges" / f"rel_{rid:03d}_{curie.replace(':', '_')}.parquet"
                        writers[rid] = (pq.ParquetWriter(f, tb.schema, compression="zstd"), f)
                    writers[rid][0].write_table(tb)
        p.unlink()
        for rid, (w, f) in writers.items():
            w.close()
            self.file(f, rec[rid]["after"])
        self.man["edges"] = {d["curie"]: d for d in rec.values() if d["before"]}
        self.man["edges_total"] = {"before": sum(d["before"] for d in rec.values()),
                                   "after": sum(d["after"] for d in rec.values())}
        log(step="edges", **self.man["edges_total"])

    def distances(self):
        keep = self.keep_mask()
        p = self.tmp / "dist.csv"
        f = self.out / "distances.parquet"
        w, d = None, {"before": 0, "after": 0}
        for b in stream_csv(self.conn, "select subj, target, straight_m, walk_m, measured_to, inside_target, pid "
                                       "from gkg.distance_measurement", p):
            s, o = b.column("subj").to_numpy(), b.column("target").to_numpy()
            ins = self.in_sf(s, o)
            s, o, b = s[ins], o[ins], b.filter(pa.array(ins))
            k = keep[s] & keep[o]
            d["before"] += len(s)
            d["after"] += int(k.sum())
            self.endpoint_rules(s, o, k, d)
            if not self.dry and k.any():
                tb = pa.Table.from_batches([b]).filter(pa.array(k))
                w = w or pq.ParquetWriter(f, tb.schema, compression="zstd")
                w.write_table(tb)
        p.unlink()
        if w:
            w.close()
            self.file(f, d["after"])
        self.man["distances"] = d
        log(step="distances", **d)

    # ---------- nodes, values and attributes ----------
    def nodes(self):
        k = self.rule[self.eid] == 0
        f = self.out / "nodes.parquet"
        pq.write_table(self.ent.filter(pa.array(k)), f, compression="zstd")
        self.file(f, int(k.sum()))

    def values(self):
        keep = self.keep_mask()
        t = read_csv(self.conn, f"""select m.* from gkg.measured_value m join gkg.entity e on e.eid = m.eid
                                    where e.geofence_id = '{SF}'""", self.tmp / "mv.csv")
        t = t.filter(pa.array(keep[t["eid"].to_numpy()]))
        (self.out / "values").mkdir(exist_ok=True)
        kinds = np.array(t["kind"].to_pylist(), dtype=object)
        for kind in sorted(set(kinds.tolist())):
            sub = t.filter(pa.array(kinds == kind))
            f = self.out / "values" / f"{kind}.parquet"
            pq.write_table(sub, f, compression="zstd")
            self.file(f, sub.num_rows)

    def aux(self):
        keep = self.keep_mask()
        t = read_csv(self.conn, f"""select e.eid, a.kind, a.uko_class, a.name, a.props::text as props,
                                    encode(ST_AsBinary(a.geom), 'hex') as geom_wkb_hex
                                    from gkg.aux_entity a join gkg.entity e on e.geofence_id = a.geofence_id and e.urn = a.urn
                                    where a.geofence_id = '{SF}'""", self.tmp / "aux.csv")
        t = t.filter(pa.array(keep[t["eid"].to_numpy()]))
        f = self.out / "aux_entities.parquet"
        pq.write_table(t, f, compression="zstd")
        self.file(f, t.num_rows)

    def attributes(self):
        keep = self.keep_mask()
        (self.out / "attributes").mkdir(exist_ok=True)
        for tbl in TABLES:
            if not self.q(f"select to_regclass('gkg.{tbl}')")[0][0]:
                continue
            cols = self.q("""select column_name, udt_name from information_schema.columns where table_schema = 'gkg'
                             and table_name = %s order by ordinal_position""", (tbl,))
            names = [c for c, _ in cols]
            sel = []
            for c, typ in cols:
                if c in LEAVE_COLS.get(tbl, set()):
                    continue
                val = f"array_to_string(t.{c}, ';')" if typ.startswith("_") else f"t.{c}"
                if typ == "geometry":
                    sel.append(f"encode(ST_AsBinary(t.{c}), 'hex') as {c}_wkb_hex")
                elif tbl == "segment_city_attr" and c in CITY_DATED:
                    sel.append(f"case when {in_window('t.' + CITY_DATED[c])} then null else {val} end as {c}")
                else:
                    sel.append(f"{val} as {c}")
            if "geofence_id" in names and "urn" in names:
                src = f"gkg.{tbl} t join gkg.entity e on e.geofence_id = t.geofence_id and e.urn = t.urn where t.geofence_id = '{SF}'"
                sel = ["e.eid as eid"] + sel
            elif "geofence_id" in names:
                src = f"gkg.{tbl} t where t.geofence_id = '{SF}'"
            else:
                key = "seg_eid" if "seg_eid" in names else "node_eid"
                src = f"gkg.{tbl} t join gkg.entity e on e.eid = t.{key} where e.geofence_id = '{SF}'"
            t = read_csv(self.conn, f"select {', '.join(sel)} from {src}", self.tmp / f"{tbl}.csv")
            idcol = next((c for c in ("eid", "seg_eid", "node_eid") if c in t.column_names), None)
            before = t.num_rows
            if idcol and before:
                t = t.filter(pa.array(keep[t[idcol].to_numpy()]))
            f = self.out / "attributes" / f"{tbl}.parquet"
            pq.write_table(t, f, compression="zstd")
            self.file(f, t.num_rows)
            self.man.setdefault("attribute_tables", {})[tbl] = {"rows_before": before, "rows_after": t.num_rows,
                                                                "columns_left_out": sorted(LEAVE_COLS.get(tbl, set()))}
            log(step="attributes", table=tbl, before=before, after=t.num_rows)

    def file(self, f, rows):
        self.man["files"][str(f.relative_to(self.out))] = {"rows": rows, "bytes": f.stat().st_size, "sha256": sha256(f)}

    def checks(self):
        """Correction 5: curb regulations outside the window remain. Kept and removed curb policies by start year."""
        keep = self.keep_mask()
        by = {}
        for e, y in self.q(f"""select e.eid, coalesce(left(a.props->>'policyValidFrom', 4), 'undated') from gkg.aux_entity a
                               join gkg.entity e on e.geofence_id = a.geofence_id and e.urn = a.urn
                               where a.geofence_id = '{SF}' and a.kind in ('curb_policy', 'dc_curb_policy')"""):
            d = by.setdefault(y, {"kept": 0, "removed": 0})
            d["kept" if keep[e] else "removed"] += 1
        self.man["check_curb_policies_by_start_year"] = dict(sorted(by.items()))

    def db_state(self):
        return {"entities": self.q("select count(*) from gkg.entity")[0][0],
                "builds": [str(x) for x in self.q("select count(*), max(finished) from gkg.build")[0]]}

    def run(self):
        self.man["db_state_at_start"] = self.db_state()
        self.load_entities()
        self.apply_rules()
        self.entity_counts()
        self.edges()
        self.distances()
        if not self.dry:
            self.nodes()
            self.values()
            self.aux()
            self.attributes()
        self.checks()
        self.man["db_state_at_end"] = self.db_state()
        if self.man["db_state_at_end"] != self.man["db_state_at_start"]:
            self.man["notes"].append("DATABASE CHANGED DURING THE EXPORT: the freeze was broken; do not use this export")
        self.man["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        name = "manifest-dry.json" if self.dry else "manifest.json"
        (self.out / name).write_text(json.dumps(self.man, indent=1, default=str))
        for p in self.tmp.glob("*"):
            p.unlink()
        self.tmp.rmdir()
        log(step="done", manifest=str(self.out / name))


if __name__ == "__main__":
    Export(sys.argv[1], sys.argv[2], "--dry" in sys.argv[3:]).run()
