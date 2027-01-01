"""Row 6, step 1 (docs/distillation-design-2027-01-01.md): does anything from the high-fidelity teacher reach Oakland?

python distill_check.py TABLES_DIR EVAL_DIR OUT.json      (Mac mini; aggregates only)
Teacher scores: held-out predictions of job 596, mean over its five seeds: "teacher" (299 attributes, high-fidelity San Francisco) and "common-full"
(the same recipe on the low-fidelity graph). Every street piece and junction was scored by a model that did not see its fold.
Each score set is summed over the joined units of units.py (pieces by length, dropped junctions shared equally by the units that meet there). One bridge per
score set learns to reproduce it from the low-fidelity attributes of San Francisco, with the 24 settings of transfer.py, and then scores Oakland.
Fixed before the run: the deciding number is the percent by which the high-fidelity bridge's Poisson deviance in Oakland lies below the low-fidelity
bridge's (both scaled to Oakland's crash total per unit kind), crash years 2023 and 2024 (register v94), 95% interval over 2,000 resamples of 1 km
blocks. Lower end above zero: step 2 runs. Otherwise the test stops. The teachers learned from San Francisco's crashes of 2024 and 2025, because
job 596 ran before register v94; the same scoring on Oakland's crashes of 2024 and 2025 stands beside it and does not decide.
A unit enters a bridge's training if its scored pieces hold at least half of its length; the sum is then scaled up to the full length. Both bridges train on the same units.
"""
import glob, json, os, sys
import numpy as np, pandas as pd, psycopg
import transfer as T

SF, OAK = "us-ca-san-francisco", "us-ca-oakland"


def urns():
    with psycopg.connect("dbname=geometis", options="-c default_transaction_read_only=on") as c:
        d = pd.DataFrame(c.execute("select eid, urn from gkg.entity where geofence_id=%s", (SF,)).fetchall(), columns=["eid", "urn"])
    with psycopg.connect("dbname=geometis_common", options="-c default_transaction_read_only=on") as c:
        l = pd.DataFrame(c.execute("select urn, length_m::float8 from gkg.road_segment where geofence_id=%s", (SF,)).fetchall(), columns=["urn", "length_m"])
    f = sorted(glob.glob(os.path.expanduser("~/geometis-data/spectra-export/2026-12-17-r2/**/nodes.parquet"), recursive=True))   # job 596 read its ids from this export
    for p in f:
        if "common" in p.lower(): continue
        x = pd.read_parquet(p, columns=["eid", "urn"]).set_index("eid").urn; y = d.set_index("eid").urn.reindex(x.index); print(p[-60:], len(x), "entities; names that differ from the database today:", int((x != y).sum()), flush=True)
        if (x != y).mean() > 0.001: d = x.reset_index(); print("the export's names are used")
    return d.set_index("eid").urn, l.set_index("urn").length_m


def scores(ev, name, eid):
    runs = {}
    for p in sorted(glob.glob(f"{ev}/{name}/f?-s?-pred.parquet")): runs.setdefault(p[-14], []).append(pd.read_parquet(p))
    if sorted(runs) != list("12345") or any(len(v) != 5 for v in runs.values()): raise SystemExit(f"{name}: expected 5 seeds x 5 folds, found { {k: len(v) for k, v in runs.items()} }")
    M = pd.DataFrame({s: pd.concat(v).assign(urn=lambda d: d.eid.map(eid)).dropna(subset="urn").set_index("urn").mu for s, v in runs.items()})
    if M.index.duplicated().any(): raise SystemExit("a unit was scored twice")
    return M


def main():
    new, ev, out = sys.argv[1:4]; eid, length = urns(); R = {}
    def table(c, labels="y"):
        t = pd.read_parquet(f"{new}/{c}-x.parquet").merge(pd.read_parquet(f"{new}/{c}-{labels}.parquet"), on="urn", validate="1:1")
        return t.assign(cls=t.cell.str.split("|").str[0], e=np.where(t.unit == "segment", t.length_m.clip(lower=1) / 1000, 1.0))
    X = table(SF); O = {"2023-2024": table(OAK), "2024-2025": table(OAK, "y2425")}
    full = [c for c in X if c not in {"urn", "unit", "block", "y", "cell", "cell_band", "cls", "e", "length_m"}]; noplace = [c for c in full if not c.startswith(("p50_", "places"))]
    P = pd.read_parquet(f"{new}/{SF}-pieces.parquet"); P["len"] = P.piece.map(length); share = P[P.kind == "dropped_junction"].groupby("piece").unit.transform("count")
    G = {}
    for n in ("teacher", "common-full"):
        M = scores(ev, n, eid); q = P.join(M, on="piece"); hit = q["1"].notna()
        s = q[(q.kind == "segment")]; h = s["1"].notna(); cov = (s.len * h).groupby(s.unit).sum() / s.len.groupby(s.unit).sum()
        seg = s.groupby("unit")[list("12345")].sum(min_count=1).div(cov, axis=0); j = q[q.kind == "dropped_junction"]; jj = j[list("12345")].div(share, axis=0).groupby(j.unit).sum()
        seg = seg.add(jj.reindex(seg.index).fillna(0)); inter = q[q.kind == "intersection"].set_index("unit")[list("12345")]
        G[n] = pd.concat([seg[cov >= 0.5], inter.dropna()])
        R[n] = {"scored": int(len(M)), "matched": {k: round(float(v), 4) for k, v in hit.groupby(q.kind).mean().items()}, "units_used": int(len(G[n])), "sum": round(float(G[n].mean(axis=1).sum()), 1)}
    low = {n: {k: v for k, v in R[n]["matched"].items() if k != "dropped_junction" and v < 0.9} for n in G}; print("matched", {n: R[n]["matched"] for n in G}, flush=True)
    if any(low.values()): raise SystemExit(f"fewer than 90% of the pieces have a score: {low}")
    both = G["teacher"].index.intersection(G["common-full"].index); D = X[X.urn.isin(both)].reset_index(drop=True); R["units"] = {u: {"all": int((X.unit == u).sum()), "used": int((D.unit == u).sum()), "without_a_match": int((X.unit == u).sum() - (D.unit == u).sum())} for u in ("segment", "intersection")}; print(json.dumps(R, indent=1), flush=True)
    a, b = (G[n].loc[D.urn].mean(axis=1) for n in ("teacher", "common-full")); R["agreement_of_the_two_score_sets_spearman"] = {u: round(float(a[(D.unit == u).to_numpy()].corr(b[(D.unit == u).to_numpy()], method="spearman")), 3) for u in ("segment", "intersection")}
    pred = {}; any_y = O["2023-2024"]
    for u in ("segment", "intersection"):
        S = D[D.unit == u].reset_index(drop=True); Z = any_y[any_y.unit == u].reset_index(drop=True); p = {}
        for n in ("teacher", "common-full"):
            g = G[n].loc[S.urn]; p[n] = T.trees(S.assign(y=g.mean(axis=1).to_numpy()), Z, full); p[n + ", no place attributes"] = T.trees(S.assign(y=g.mean(axis=1).to_numpy()), Z, noplace)
            for s in "12345": p[f"{n}, seed {s}"] = T.trees(S.assign(y=g[s].to_numpy()), Z, full)
        r = pd.read_parquet(f"{new}/{SF}-y2425.parquet").set_index("urn"); Q = S.assign(y=S.urn.map(r.y))
        p["san francisco's low-fidelity model, learned from crashes"] = T.trees(Q, Z, full); p["san francisco's simple rates"] = T.rates(Q, Z, "cell_band"); pred[u] = pd.DataFrame(p).set_axis(Z.urn)
    R["oakland"] = {}
    for yrs, d in O.items():
        L = []
        for u in pred:
            z = d[d.unit == u].reset_index(drop=True); q = pred[u].loc[z.urn].reset_index(drop=True); q["oakland's simple rates"] = T.heldout(lambda x, w: T.rates(x, w, "cell_band"), z); y = z.y.to_numpy(float)
            L.append(pd.DataFrame({c: T.dev(y, q[c].to_numpy() * y.sum() / q[c].sum()) for c in q}).assign(block=z.block, unit=u))
        B = pd.concat(L); f = lambda m, k, W=B: T.boot(W.drop(columns="unit").groupby("block").sum(), m, k)
        R["oakland"][yrs] = {"deviance": B.drop(columns=["block", "unit"]).sum().round(1).to_dict(), "teacher vs common-full": f("teacher", "common-full"),
            "by kind": {u: f("teacher", "common-full", B[B.unit == u]) for u in pred}, "without place attributes": f("teacher, no place attributes", "common-full, no place attributes"),
            "by teacher seed": [f(f"teacher, seed {s}", f"common-full, seed {s}") for s in "12345"],
            **{f"teacher vs {k}": f("teacher", k) for k in ("san francisco's low-fidelity model, learned from crashes", "san francisco's simple rates", "oakland's simple rates")}}
    lo = R["oakland"]["2023-2024"]["teacher vs common-full"][1]; R["verdict"] = "step 2 runs" if lo > 0 else "the test stops: the high-fidelity bridge has no lower error in Oakland"
    json.dump(R, open(out, "w"), indent=1); print(json.dumps(R, indent=1))


if __name__ == "__main__":
    main()
