"""Transfer test: one attribute table and one label table per city, built by the same code from each city's open-data graph.

python -I units.py DBNAME GEOFENCE OUT_DIR [--labels-from DBNAME]
Runs on the Mac mini, reads with a read-only connection, and writes OUT_DIR/<geofence>-x.parquet (attributes, no crash field) and
OUT_DIR/<geofence>-y.parquet (crash counts 2023-2024 and the class x density cell of the simple crash rates). Units: street segments
inside the city (the classes of task T1, no ramps) and intersections inside the city. Crash counts are labels only.
Pieces of a street cut only by a footway, a driveway or a shape point are joined, because San Francisco's map holds far more footway crossings
than Oakland's; an intersection joins at least three road legs, one of them a street. Attributes: A1 = the street itself (class, length, speed limit, grade, bridge, tunnel, degree, stops within 30 m, tract density);
A2 = A1 plus the surroundings (places by class, buildings, street length by class within 50 m and 250 m).
Register v94 (January 1, 2027): the crash years changed from 2024-2025 to 2023-2024, and the distance to the nearest transit station left the table.
Rows are read in a fixed order, because a joined street carries the name of its first piece. OUT_DIR/<geofence>-y2425.parquet keeps the
earlier crash years 2024-2025 for comparison. OUT_DIR/<geofence>-pieces.parquet maps every street piece and every dropped junction to its unit.
Traffic stress is left out: step lts of comfort.py has run for San Francisco only.
"""
import json, os, sys
import numpy as np, pandas as pd, psycopg, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

RANK = {c: i for i, c in enumerate(["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service", "track", "unknown"])}
STREET = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"]
GROUP = {"motorway": "motorway", "trunk": "arterial", "primary": "arterial", "secondary": "arterial", "tertiary": "collector", "residential": "local", "unclassified": "local", "living_street": "local"}
PLACES = ["Restaurant", "ServiceEstablishment", "OfficeBuilding", "Clinic", "School", "Hotel", "Bar", "CoffeeShop", "GroceryStore", "RetailEstablishment"]
CUTS = (1000.0, 5000.0)


def aland():
    """Land area of each California tract in square meters (TIGER ALAND; the stored tract polygons include bay water)."""
    import geopandas as gpd
    d = gpd.read_file("zip://" + os.path.expanduser("~/geometis-data/gkg/tiger/2024/tl_2024_06_tract.zip"), ignore_geometry=True)
    return d.set_index("GEOID").ALAND.astype(float)


def main():
    db, g, out = sys.argv[1:4]
    ldb = sys.argv[sys.argv.index("--labels-from") + 1] if "--labels-from" in sys.argv else db
    con = psycopg.connect(f"dbname={db}", options="-c default_transaction_read_only=on")
    def rd(sql, p=None, c=con):
        with c.cursor() as cur:
            cur.execute(sql, p); return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])
    def geo(d): return shapely.from_wkb(d.pop("g").map(bytes).to_numpy(object))
    T = "ST_AsBinary(ST_Transform(geom,3310)) g"
    seg = rd(f"""select urn, coalesce(road_classification,'unknown') rc, coalesce(subclass,'') sub, length_m::float8, speed_limit_mph::float8 speed, grade::float8,
                 max_abs_grade::float8, coalesce(is_bridge,false)::int bridge, coalesce(is_tunnel,false)::int tunnel, from_node, to_node, in_core, {T} from gkg.road_segment where geofence_id=%s order by urn""", (g,))
    sg = geo(seg)
    nod = rd(f"select urn, degree::float8, node_kind, in_core, {T} from gkg.intersection_node where geofence_id=%s order by urn", (g,)); ng = geo(nod)
    tr = rd(f"select geoid, population::float8 pop, {T} from gkg.census_tract where geofence_id=%s order by geoid", (g,)); tg = geo(tr)
    land = tr.geoid.map(aland()).to_numpy(float) / 1e6; dens = np.where(land > 0, tr["pop"].to_numpy(float) / np.where(land > 0, land, 1), np.nan); tt = shapely.STRtree(tg)
    st = rd("select segment_urn u, count(*) n from gkg.stop_road where geofence_id=%s and distance_m<=30 group by 1", (g,)).set_index("u").n
    pl = rd(f"select replace(uko_class,'uko:','') k, {T} from gkg.place where geofence_id=%s", (g,)); pg = geo(pl)
    bd = rd("select ST_Area(ST_Transform(geom,3310)) a, ST_AsBinary(ST_PointOnSurface(ST_Transform(geom,3310))) g from gkg.building where geofence_id=%s", (g,)); bg = geo(bd)

    road = (~seg.rc.isin(["service", "track", "unknown"])).to_numpy(); ks = (seg.rc.isin(STREET) & (seg["sub"] != "link") & seg.in_core).to_numpy()
    strt = (seg.rc.isin(STREET) & (seg["sub"] != "link")).to_numpy()
    inc = pd.concat([pd.DataFrame({"node": seg[e], "i": np.arange(len(seg))}) for e in ("from_node", "to_node")], ignore_index=True)
    deg = inc[road[inc.i]].groupby("node").size(); slegs = inc[strt[inc.i]].groupby("node").size()
    def density(p):
        q, t = tt.query(p, predicate="within"); d = np.full(len(p), np.nan); d[q] = dens[t]; return d
    A = pd.DataFrame({"urn": seg.urn, "log_len": np.log(seg.length_m.clip(lower=1)), "rc": seg.rc.map(RANK).fillna(10), "speed": seg.speed, "grade": seg.grade.abs(),
        "max_grade": seg.max_abs_grade, "bridge": seg.bridge, "tunnel": seg.tunnel, "max_degree": np.fmax(seg.from_node.map(deg), seg.to_node.map(deg)),
        "stops": seg.urn.map(st).fillna(0), "pop_density": density(shapely.centroid(sg))}).astype({"rc": float})
    kn = ((nod.node_kind == "intersection") & nod.in_core & (nod.urn.map(deg).fillna(0) >= 3) & (nod.urn.map(slegs).fillna(0) >= 1)).to_numpy()
    cols = [c for c in A if c != "urn"]
    sinc = inc[strt[inc.i]]; inc = inc[road[inc.i]]
    v = A[cols].iloc[inc.i].reset_index(drop=True); v["node"] = inc.node.to_numpy(); gb = v.groupby("node")
    N = nod[["urn"]].assign(degree=nod.urn.map(deg).fillna(0).astype(float), pop_density=density(ng)).merge(gb.mean().add_prefix("mean_"), left_on="urn", right_index=True, how="left").merge(
        gb.max().add_prefix("max_"), left_on="urn", right_index=True, how="left").merge(sinc.assign(rc=A.rc.to_numpy()[sinc.i]).groupby("node").rc.min().rename("top_class"), left_on="urn", right_index=True, how="left")
    def near(G):
        """Surroundings of each geometry: counts per hectare within 50 m, sums within 250 m."""
        R = {}; b50 = shapely.buffer(G, 50); ha = shapely.area(b50) / 1e4; n = len(G)
        def s(tree, buf, w): q, t = tree.query(buf, predicate="intersects"); return np.bincount(q, weights=w[t], minlength=n)
        pt = shapely.STRtree(pg); R["places50"] = s(pt, b50, np.ones(len(pg))) / ha
        for k in PLACES: R["p50_" + k] = s(pt, b50, (pl.k == k).to_numpy(float)) / ha
        bt = shapely.STRtree(bg); R["bld_n50"] = s(bt, b50, np.ones(len(bg))) / ha; R["bld_a50"] = s(bt, b50, bd.a.to_numpy(float)) / ha
        b250 = shapely.buffer(shapely.centroid(G), 250, quad_segs=4); R["places250"] = s(pt, b250, np.ones(len(pg)))
        mt = shapely.STRtree(shapely.centroid(sg))
        for k in ("motorway", "arterial", "collector", "local"): R["st250_" + k] = s(mt, b250, seg.length_m.to_numpy() * (seg.rc.map(GROUP) == k).to_numpy())
        return pd.DataFrame(R)
    # One segment unit = the street between two road junctions: pieces cut only by a footway, a driveway or a shape point are joined.
    j = inc[ks[inc.i]]; c2 = j.groupby("node").size(); j = j[j.node.isin(c2.index[(c2 == 2) & (deg.reindex(c2.index) == 2)])].sort_values(["node", "i"]).i.to_numpy()
    a, b = j[0::2], j[1::2]; same = seg.rc.to_numpy()[a] == seg.rc.to_numpy()[b]; a, b = a[same], b[same]
    ch = pd.factorize(connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(seg),) * 2), directed=False)[1][ks])[0]
    g0 = A[ks].assign(length_m=seg.length_m[ks], ch=ch).groupby("ch")
    S = g0.agg({"urn": "first", "rc": "first", "speed": "median", "grade": "mean", "max_grade": "max", "bridge": "max", "tunnel": "max", "max_degree": "max", "stops": "sum", "pop_density": "mean", "length_m": "sum"}).reset_index(drop=True)
    S.insert(1, "log_len", np.log(S.length_m.clip(lower=1))); unit_of = pd.Series(S.urn.to_numpy()[ch], index=seg.urn[ks]); o = np.argsort(ch, kind="stable"); SG = shapely.multilinestrings(sg[ks][o], indices=ch[o])
    M = N[kn].reset_index(drop=True)
    S = pd.concat([S, near(SG)], axis=1).assign(unit="segment"); M = pd.concat([M, near(ng[kn])], axis=1).assign(unit="intersection", length_m=np.nan)
    X = pd.concat([S, M], ignore_index=True)
    c = shapely.centroid(np.r_[SG, ng[kn]]); X["block"] = [f"{int(a//1000)}_{int(b//1000)}" for a, b in zip(shapely.get_x(c), shapely.get_y(c))]
    con.close(); lc = psycopg.connect(f"dbname={ldb}", options="-c default_transaction_read_only=on")
    lab = rd("""select node_urn n, segment_urn s, t.collision_date >= '2024-01-01' late, t.collision_date < '2025-01-01' early from gkg.crash_attachment a join gkg.tims_crash t using (case_id)
                where a.geofence_id=%s and t.collision_date between '2023-01-01' and '2025-12-31'""", (g,), lc)
    lc.close(); keep = set(M.urn)   # a crash at a driveway or footway junction, which is no unit, counts for its street
    u = lab.n.where(lab.n.isin(keep), lab.s.map(unit_of)); late = u[lab.late].dropna().value_counts(); u = u[lab.early]; inside = u.notna(); lab = u[inside].value_counts()
    inv = {v: k for k, v in RANK.items()}; d = X.pop_density
    area = np.where(d.isna(), "unknown", np.where(d < CUTS[0], "low", np.where(d < CUTS[1], "mid", "high")))
    cls = X.rc.where(X.unit == "segment", X.top_class).fillna(10).astype(int).map(inv)
    band = np.where(X.unit == "segment", np.digitize(X.length_m.fillna(0), [50, 100, 200]), np.clip(X.degree.fillna(0), 2, 4)).astype(int).astype(str)
    Y = pd.DataFrame({"urn": X.urn, "y": X.urn.map(lab).fillna(0).astype(int), "cell": cls + "|" + area, "cell_band": cls + "|" + area + "|" + band})
    os.makedirs(out, exist_ok=True); X.to_parquet(f"{out}/{g}-x.parquet", index=False); Y.to_parquet(f"{out}/{g}-y.parquet", index=False)
    Y.assign(y=X.urn.map(late).fillna(0).astype(int)).to_parquet(f"{out}/{g}-y2425.parquet", index=False)   # the earlier crash years, for comparison only
    e = sinc[ks[sinc.i]]; e = e[~e.node.isin(keep)].assign(unit=lambda q: seg.urn.to_numpy()[q.i]); e["unit"] = e.unit.map(unit_of); e = e.drop_duplicates(["node", "unit"])
    pd.concat([pd.DataFrame({"piece": seg.urn[ks], "unit": seg.urn[ks].map(unit_of), "kind": "segment"}), pd.DataFrame({"piece": e.node, "unit": e.unit, "kind": "dropped_junction"}),
               pd.DataFrame({"piece": M.urn, "unit": M.urn, "kind": "intersection"})], ignore_index=True).to_parquet(f"{out}/{g}-pieces.parquet", index=False)
    num = X.select_dtypes("number")
    print(json.dumps({"city": g, "units": X.unit.value_counts().to_dict(), "duplicate_units": int(X.urn.duplicated().sum()), "km": round(X.length_m.sum() / 1000, 1), "blocks": int(X.block.nunique()),
        "crashes": Y.groupby(X.unit).y.sum().to_dict(), "crashes_on_no_unit": int((~inside).sum()), "cells": Y.cell.value_counts().to_dict()}, default=int))
    print(pd.DataFrame({"median": num.median(), "mean": num.mean(), "missing_segments": num[X.unit == "segment"].isna().mean(), "missing_intersections": num[X.unit == "intersection"].isna().mean()}).round(3).to_string())


if __name__ == "__main__":
    main()
