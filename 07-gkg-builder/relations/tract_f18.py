"""Factor 18 (walking comfort) for each census tract, stored under tract fingerprint version sf-tract-v2.
INTERNAL: this module holds the factor 18 scoring method; keep it out of documents that may leave Synapse.

python -m relations.tract_f18 [compute|store|check]      (from 07-gkg-builder/, on the Mac mini, through the job runner)

Source: docs/derived-attributes-design-2026-12-08.md, section 3.1, approved by Evangelos on December 8, 2026 (07:59:
"1. approved 2. OK to start with 3. OK"). Public data only; reads no trip table.

Rules (from the design and the city computation in relations/city_fingerprint.py, whose constants this module imports):
- Components, conditions, the 60% coverage guard, the 21 June 15:00 shade position and the 15 m curb-ramp rule are the
  city's (formula f18-v1).
- Network: core pedestrian edges with length > 0 (gkg.pedestrian_edge.in_core), as for the city.
- Tract assignment: an edge counts toward the tract that contains its midpoint. If the midpoint lies within 2 m of
  more than one 2020 tract, the edge counts 1/n in each of the n tracts (n = 2 on a shared boundary; n > 2 only at a
  corner, which the design does not mention and which this module reports). All San Francisco tracts take part in
  the assignment, so an edge on the boundary with a tract that has no fingerprint still counts only half.
- A tract with less than 1 km of weighted core pedestrian network gets no factor 18 value.
- A component is dropped at tract level when more than half of the tracts with at least 1 km fail its coverage guard.
  A component whose 10th-to-90th percentile spread is under 0.05 is reported as not varying within the city.
- Storage (step store): version sf-tract-v2 = the nine sf-tract-v1 components, copied with their standardized values
  against the v1 reference set, plus the factor 18 components. Own entity sources (fp:fingerprint_v2,
  fp:factor_value_v2) and own edge provenance, so v1 and v2 can each be rebuilt without touching the other. No
  fingerprint distances are computed for v2 (weighting factor 18 into a distance is a separate decision).
"""
import json, sys, time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from relations import build as B
from relations import stats_build as S
from relations import city_fingerprint as C
from relations.build import X, Q, log, copy, edges

G = S.G
TODAY = date.today().isoformat()
FP_V2 = "sf-tract-v2"
SRC_FP, SRC_FV = "fp:fingerprint_v2", "fp:factor_value_v2"
EDGE_SRC = "GKG tract fingerprint v2 (relations/tract_f18.py)"
EDGE_METH = f"fingerprint {FP_V2}, {C.F18_VERSION}"
BOUNDARY_M = 2.0     # design 3.1
MIN_NET_M = 1000.0   # design 3.1
OUT = Path.home() / "Geometis-mini" / "work" / "gkg-full"


def _edges_table():
    """One row per (core pedestrian edge, tract) with the edge's weight and the inputs of every component."""
    X("drop table if exists _tr; drop table if exists _pe")
    X(f"""create temp table _tr as select t.geoid, ST_Transform(t.geom, 26910) g from gkg.census_tract t where t.geofence_id='{G}'""")
    X("create index on _tr using gist (g)")
    X(f"""create temp table _pe as select e.eid, p.subclass, p.length_m l, ST_Transform(ST_LineMerge(p.geom), 26910) gm
          from gkg.pedestrian_edge p join gkg.entity e on e.geofence_id=p.geofence_id and e.urn=p.urn
          where p.geofence_id='{G}' and p.in_core and p.length_m > 0""")
    X("""alter table _pe add column mid geometry; update _pe set mid = case when GeometryType(gm)='LINESTRING'
         then ST_LineInterpolatePoint(gm, 0.5) else ST_PointOnSurface(gm) end""")
    X("create index on _pe using gist (mid)")
    w = pd.DataFrame(Q(f"""select pe.eid, tr.geoid from _pe pe join _tr tr on ST_DWithin(tr.g, pe.mid, {BOUNDARY_M})"""),
                     columns=["eid", "geoid"])
    pe = pd.DataFrame(Q("select eid, subclass, l from _pe"), columns=["eid", "subclass", "l"])
    pe["l"] = pe.l.astype(float)
    # Component inputs per edge. Duplicate values per edge would distort the shares, so they are counted and refused.
    def one(var, extra=""):
        r = pd.DataFrame(Q(f"""select feature_eid, value from gkg.measured_value where kind='comfort' and variable='{var}' {extra}"""),
                         columns=["eid", var])
        dup = int(r.eid.duplicated().sum())
        if dup:
            raise SystemExit(f"{var}: {dup} edges carry more than one value")
        return r.set_index("eid")[var].astype(float)
    pe = pe.set_index("eid")
    pe["grade"] = one("uko:VAR_MAX_GRADE_PCT")
    pe["shade"] = one("uko:VAR_SHADE_FRACTION", f"and ref_date='{C.F18_SHADE_POS[0]}' and local_hour={C.F18_SHADE_POS[1]}")
    pe["noise"] = one("uko:VAR_TRANSPORT_NOISE_LAEQ24_DBA")
    pe["lit"] = one("uko:VAR_LIT")
    seat = {r[0] for r in Q("""select distinct x.subj from gkg.edge x join gkg.relation_type r on r.rid=x.rid
                               and r.curie='uko:seatingNear' where x.value_m <= 100""")}
    pe["seat"] = pe.index.isin(seat)
    pe["stepfree"] = _crosswalk_ok()
    pe = pe.reset_index()
    n = w.groupby("eid").geoid.transform("count")
    w["w"] = 1.0 / n
    info = dict(edges=len(pe), edges_unassigned=int((~pe.eid.isin(w.eid)).sum()),
                length_unassigned_km=round(float(pe.loc[~pe.eid.isin(w.eid), "l"].sum()) / 1000, 2),
                edges_on_boundary=int((w.groupby("eid").size() == 2).sum()), edges_at_corner=int((w.groupby("eid").size() > 2).sum()))
    return pe, w, info


def _crosswalk_ok():
    """Series indexed by eid: True when a DataSF curb ramp lies within F18_RAMP_M of both crosswalk ends (city rule)."""
    from scipy.spatial import cKDTree
    r = np.array(Q(f"""select ST_X(g), ST_Y(g) from (select ST_Transform(geom, 26910) g from gkg.aux_entity
                       where geofence_id='{G}' and uko_class='uko:CurbRamp') x"""), float)
    cw = Q(f"""select e.eid, ST_X(a), ST_Y(a), ST_X(b), ST_Y(b) from (select p.urn, ST_Transform(ST_StartPoint(ST_LineMerge(p.geom)), 26910) a,
               ST_Transform(ST_EndPoint(ST_LineMerge(p.geom)), 26910) b from gkg.pedestrian_edge p
               where p.geofence_id='{G}' and p.in_core and p.subclass='crosswalk' and p.length_m > 0) x
               join gkg.entity e on e.geofence_id='{G}' and e.urn=x.urn where a is not null""")
    ids = [c[0] for c in cw]
    xy = np.array([c[1:] for c in cw], float)
    t = cKDTree(r)
    da, _ = t.query(xy[:, 0:2]); db, _ = t.query(xy[:, 2:4])
    return pd.Series(np.maximum(da, db) <= C.F18_RAMP_M, index=ids)


COMPS = [  # (component, input column, condition, scope)
    ("climb", "grade", lambda v: v <= 8, "net"),
    ("summer shade", "shade", lambda v: v >= 0.5, "net"),
    ("quiet", "noise", lambda v: v < 55, "net"),
    ("lit", "lit", lambda v: v == 1, "net"),
    ("rest", "seat", None, "net"),
    ("step-free crossing", "stepfree", None, "crosswalk"),
]


def _shares(df, wcol):
    """Component shares and known shares over the rows of df, weighted by length times wcol."""
    out = {}
    L = df.l * df[wcol]
    net = L.sum()
    cwm = df.subclass.eq("crosswalk")
    for name, col, cond, scope in COMPS:
        if scope == "crosswalk":
            known = df[col].notna() & cwm
            good = known & df[col].fillna(False).astype(bool)
            tot = L[cwm].sum()
        elif cond is None:   # rest: an edge without a seat counts as without (city rule)
            known = pd.Series(True, index=df.index)
            good = df[col].astype(bool)
            tot = net
        else:
            known = df[col].notna()
            good = known & cond(df[col])
            tot = net
        k, g = L[known].sum(), L[good].sum()
        out[name] = (g / k if k else None, k / tot if tot else 0.0)
    return out, net


def compute():
    t0 = time.time()
    pe, w, info = _edges_table()
    # Self-check: the same per-edge table must reproduce the stored city values.
    pe["one"] = 1.0
    city, city_net = _shares(pe, "one")
    stored = dict(Q(f"""select split_part(v.component, ' share', 1), v.value from gkg.measured_value v join gkg.entity e on e.eid=v.eid
                        where e.src='{C.F18_SRC}'"""))
    bad = [k for k, v in city.items() if stored.get(k) is not None and abs(float(v[0]) - float(stored[k])) > 1e-9]
    city_check = {k: dict(recomputed=None if v[0] is None else round(float(v[0]), 4), stored=None if stored.get(k) is None
                          else round(float(stored[k]), 4), known=round(float(v[1]), 3)) for k, v in city.items()}
    if bad:
        raise SystemExit(f"per-edge table does not reproduce the city values: {bad} {city_check}")
    fp_tracts = [r[0] for r in Q("select props->>'tract' from gkg.aux_entity a join gkg.entity e on e.geofence_id=a.geofence_id "
                                  "and e.urn=a.urn where e.src='fp:fingerprint'")]
    d = w.merge(pe.drop(columns="one"), on="eid")
    rows = []
    for geoid in sorted(fp_tracts):
        sub = d[d.geoid == geoid]
        if sub.empty:
            rows.append(dict(geoid=geoid, net_m=0.0)); continue
        sh, net = _shares(sub, "w")
        r = dict(geoid=geoid, net_m=float(net))
        for k, (s, cov) in sh.items():
            r[k], r[k + " known"] = s, cov
        rows.append(r)
    t = pd.DataFrame(rows).set_index("geoid")
    elig = t[t.net_m >= MIN_NET_M]
    summary = {}
    for name, *_ in COMPS:
        ok = elig[name].notna() & (elig[name + " known"] >= C.F18_GUARD)
        v = elig.loc[ok, name]
        q10, q50, q90 = (float(v.quantile(q)) if len(v) else None for q in (0.1, 0.5, 0.9))
        summary[name] = dict(tracts_pass_guard=int(ok.sum()), tracts_fail_guard=int((~ok).sum()),
                             dropped=bool((~ok).sum() > len(elig) / 2), p10=q10, median=q50, p90=q90,
                             not_varying=(q90 - q10 < 0.05) if len(v) else None)
    res = dict(formula=C.F18_VERSION, boundary_m=BOUNDARY_M, min_network_m=MIN_NET_M, guard=C.F18_GUARD, assignment=info,
               city_check=city_check, city_core_km=round(city_net / 1000, 1), fingerprint_tracts=len(fp_tracts),
               tracts_below_min_network=int((t.net_m < MIN_NET_M).sum()), tracts_eligible=len(elig),
               network_km_per_tract=dict(p10=round(float(elig.net_m.quantile(.1)) / 1000, 2), median=round(float(elig.net_m.median()) / 1000, 2),
                                         p90=round(float(elig.net_m.quantile(.9)) / 1000, 2)),
               components=summary, seconds=round(time.time() - t0, 1))
    return t, res


def step_compute():
    """Compute and report; store nothing."""
    t, res = compute()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"tract-f18-compute-{TODAY}.json").write_text(json.dumps(res, indent=1, default=str))
    t.round(4).to_csv(OUT / f"tract-f18-values-{TODAY}.csv")
    log(step="compute", **res)


def step_store():
    t, res = compute()
    keep = [k for k, v in res["components"].items() if not v["dropped"]]
    # Delete what this module wrote before (edges by provenance, then edges touching its entities, then the entities).
    rels = ["uko:fingerprintOf", "uko:usesReferenceSet", "uko:hasFactorValue", "uko:valueOfFactor"]
    for c in rels:
        B.reset_source(c, EDGE_SRC, EDGE_METH)
    B.drop_edges_of_src(SRC_FP, SRC_FV)
    S.drop_src(SRC_FP, SRC_FV)
    X(f"delete from gkg.aux_entity a using (select urn from gkg.aux_entity where geofence_id='{G}' and kind='fingerprint' "
      f"and props->>'fingerprintVersion'='{FP_V2}') o where a.geofence_id='{G}' and a.urn=o.urn")
    S.ent("urn:urban-kg:FACTOR_18", "uko:FingerprintFactor", "uko_individual")
    v1 = pd.DataFrame(Q("""select a.props->>'tract', v.variable, v.component, v.value, v.unit, v.formula_version, v.standardized,
                           v.source_eid, v.feature_eid, v.period_start, v.period_end
                           from gkg.measured_value v join gkg.entity e on e.eid=v.eid and e.src='fp:factor_value'
                           join gkg.entity f on f.eid=v.fingerprint_eid join gkg.aux_entity a on a.geofence_id=f.geofence_id and a.urn=f.urn"""),
                      columns=["geoid", "fac", "comp", "value", "unit", "fver", "z", "source", "feature", "p0", "p1"])
    tract_eid = dict(Q(f"""select c.geoid, e.eid from gkg.census_tract c join gkg.entity e on e.geofence_id=c.geofence_id and e.urn=c.urn
                           where c.geofence_id='{G}'"""))
    s_d = S.src_eid("gkg-derived")
    fps, rows = {}, []
    for geoid, r in t.iterrows():
        u = S.murn("Fingerprint", G, geoid, FP_V2)
        fps[geoid] = S.ent(u, "uko:Fingerprint", SRC_FP)
        X("insert into gkg.aux_entity values (%(g)s,%(u)s,'uko:Fingerprint','fingerprint',%(n)s,%(p)s,null) on conflict (geofence_id, urn) "
          "do update set props=excluded.props",
          {"g": G, "u": u, "n": f"tract {geoid}", "p": json.dumps({"fingerprintVersion": FP_V2, "computedOn": TODAY, "tract": geoid,
                                                                   "definedAs": "sf-tract-v1 components plus FACTOR_18 (f18-v1)"})})
        for _, c in v1[v1.geoid == geoid].iterrows():
            rows.append(dict(urn=S.murn("FactorValue", G, geoid, FP_V2, c.fac, c.comp), cls="uko:FactorValue", feature=int(c.feature),
                             variable=c.fac, value=float(c.value), unit=c.unit, component=c.comp, formula_version=c.fver,
                             z=None if pd.isna(c.z) else float(c.z), residual=False, proc="PROC_FINGERPRINT_FORMULA",
                             source=None if pd.isna(c.source) else int(c.source), p0=c.p0, p1=c.p1, fingerprint=fps[geoid]))
        if r.net_m < MIN_NET_M:
            continue
        for name in keep:
            s, cov = r[name], r[name + " known"]
            if pd.isna(s) or cov < C.F18_GUARD:
                continue
            scope = "core crosswalk length" if name == "step-free crossing" else "core pedestrian network length"
            rows.append(dict(urn=S.murn("FactorValue", G, geoid, FP_V2, "FACTOR_18", name), cls="uko:FactorValue",
                             feature=tract_eid.get(geoid), variable="FACTOR_18", value=float(s), unit="share 0-1 of network length",
                             component=f"{name} share [input known on {cov:.1%} of the tract's {scope}]", formula_version=C.F18_VERSION,
                             residual=False, proc="PROC_FINGERPRINT_FORMULA", source=s_d, p0=TODAY, p1=TODAY, fingerprint=fps[geoid]))
    S.add_values("factor_value", SRC_FV, rows)
    X("drop table if exists _fp2"); X("create temp table _fp2 (geoid text, eid bigint)")
    copy("_fp2", ["geoid", "eid"], fps.items())
    rs = S.eid(S.murn("ReferenceSet", G, S.REFSET_VERSION))
    own = f"join gkg.entity oe on oe.eid=v.eid and oe.src='{SRC_FV}'"
    edges("uko:fingerprintOf", EDGE_SRC, EDGE_METH, f"""select f.eid, t.eid, null::real from _fp2 f join gkg.census_tract c
             on c.geofence_id='{G}' and c.geoid=f.geoid join gkg.entity t on t.geofence_id=c.geofence_id and t.urn=c.urn""")
    edges("uko:usesReferenceSet", EDGE_SRC, EDGE_METH, f"select eid, {rs}, null::real from _fp2")
    edges("uko:hasFactorValue", EDGE_SRC, EDGE_METH, f"select v.fingerprint_eid, v.eid, null::real from gkg.measured_value v {own}")
    edges("uko:valueOfFactor", EDGE_SRC, EDGE_METH, f"""select v.eid, f.eid, null::real from gkg.measured_value v {own} join gkg.entity f
             on f.geofence_id='{G}' and f.urn='urn:urban-kg:'||v.variable""")
    S._own_value_edges((SRC_FV,), EDGE_SRC, EDGE_METH)
    n18 = sum(1 for r in rows if r["variable"] == "FACTOR_18")
    log(step="store", fingerprints=len(fps), values=len(rows), factor18_values=n18, components_kept=keep,
        components_dropped=[k for k in res["components"] if k not in keep])


def step_check():
    r = {}
    r["values_by_factor"] = Q(f"""select v.variable, count(*), count(distinct v.fingerprint_eid) from gkg.measured_value v
                                  join gkg.entity e on e.eid=v.eid where e.src='{SRC_FV}' group by 1 order by 1""")
    r["f18_by_component"] = Q(f"""select split_part(v.component, ' share', 1), count(*), round(min(v.value)::numeric,3), round(avg(v.value)::numeric,3),
                                  round(max(v.value)::numeric,3) from gkg.measured_value v join gkg.entity e on e.eid=v.eid
                                  where e.src='{SRC_FV}' and v.variable='FACTOR_18' group by 1 order by 1""")
    r["edges"] = Q(f"""select r.curie, count(*) from gkg.edge x join gkg.provenance p on p.pid=x.pid join gkg.relation_type r on r.rid=x.rid
                       where p.source='{EDGE_SRC}' group by 1 order by 1""")
    r["values_without_fingerprint_edge"] = Q(f"""select count(*) from gkg.measured_value v join gkg.entity e on e.eid=v.eid and e.src='{SRC_FV}'
        where not exists (select 1 from gkg.edge x where x.rid=(select rid from gkg.relation_type where curie='uko:hasFactorValue') and x.obj=v.eid)""")[0][0]
    r["v1_values_untouched"] = Q("select count(*) from gkg.measured_value v join gkg.entity e on e.eid=v.eid and e.src='fp:factor_value'")[0][0]
    print(json.dumps(r, default=str, indent=1))


STEPS = [("compute", step_compute), ("store", step_store), ("check", step_check)]

if __name__ == "__main__":
    want = sys.argv[1:] or ["compute"]
    for name, fn in STEPS:
        if name in want:
            t = time.time()
            log(step=name, status="start")
            fn()
            log(step=name, status="done", seconds=round(time.time() - t, 1))
