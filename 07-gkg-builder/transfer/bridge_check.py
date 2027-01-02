"""Row 9, step 1 (docs/distillation-more-cities-proposal-2027-01-02.md, register v96): does the high fidelity of San Francisco's teacher reach eight other cities?

python bridge_check.py KNOWN_TABLES NEW_TABLES EVAL_DIR FP_KNOWN_RESULT.json FP_NEW_RESULT.json OUT.json      (Mac mini; aggregates only)
The bridges are those of row 6: one learns the scores of the high-fidelity teacher, one those of the same recipe on the low-fidelity graph, both on the same San Francisco units.
No crash record of a student city enters a bridge. Each unit kind is scaled to the city's crash total of 2023 and 2024; Poisson deviance; 1 km blocks.
Fixed before the run: gain = percent by which the high-fidelity bridge's deviance lies below the low-fidelity bridge's. STOP if the mean gain over the eight cities is zero or negative.
Otherwise step 2 may run (it needs Evangelos's own yes). Oakland runs along only to reproduce row 6 (2.26, 0.92, 3.85) and enters no mean.
"""
import json, sys
import numpy as np, pandas as pd
import transfer as T
import distill_check as C
import distill_step2 as S2

OLD, NEW = ("sacramento", "fresno", "riverside"), ("san-jose", "san-diego", "long-beach", "stockton", "bakersfield"); M = ("high", "low", "direct", "simple rates")


def main():
    d, n, ev, f5, f8, out = sys.argv[1:7]; X = S2.table(d, C.SF, "y2425"); G = S2.teacher_scores(d, ev); both = G["teacher"].index.intersection(G["common-full"].index)
    Z = pd.concat([S2.table(d if c in OLD + ("oakland",) else n, f"us-ca-{c}").assign(city=c) for c in ("oakland",) + OLD + NEW], ignore_index=True)
    full = [c for c in X if c not in S2.DROP]; bare = [c for c in full if not c.startswith(("p50_", "places"))]
    if set(full) - set(Z): raise SystemExit(f"attributes missing in a student city: {set(full) - set(Z)}")
    L = []
    for u in ("segment", "intersection"):
        s, z = X[X.unit == u].reset_index(drop=True), Z[Z.unit == u].reset_index(drop=True); t = s[s.urn.isin(both)].reset_index(drop=True); p = {}
        for k, g in (("high", "teacher"), ("low", "common-full")):
            q = t.assign(y=G[g].loc[t.urn].to_numpy()); p[k] = T.trees(q, z, full); p[k + ", no places"] = T.trees(q, z, bare)
        p = pd.DataFrame(p | {"direct": T.trees(s, z, full)})
        for c, i in z.groupby("city").groups.items():
            w = z.loc[i].reset_index(drop=True); q = p.loc[i].reset_index(drop=True); q["simple rates"] = T.heldout(lambda a, b: T.rates(a, b, "cell_band"), w); y = w.y.to_numpy(float)
            L.append(pd.DataFrame({m: T.dev(y, q[m].to_numpy() * y.sum() / q[m].sum()) for m in q}).assign(block=w.block, unit=u, city=c))
    L = pd.concat(L); dist = json.load(open(f5))["distance"]["san-francisco"]; new = json.load(open(f8))["cities"]; dist.update({c: new[c]["distance"]["san-francisco"] for c in NEW}); R = {}; draws = {}
    for c in ("oakland",) + OLD + NEW:
        a = L[L.city == c]; B = a.drop(columns=["unit", "city"]).groupby("block").sum(); V = B[["high", "low"]].to_numpy(); b = V[np.random.default_rng(1).integers(len(V), size=(2000, len(V)))].sum(1); draws[c] = 100 * (1 - b[:, 0] / b[:, 1])
        R[c] = {"fingerprint distance from San Francisco": dist[c], "crashes": int(Z[Z.city == c].y.sum()), "high vs low": T.boot(B, "high", "low"), "by kind": {u: T.boot(a[a.unit == u].drop(columns=["unit", "city"]).groupby("block").sum(), "high", "low") for u in ("segment", "intersection")},
                "no places": T.boot(B, "high, no places", "low, no places"), "high vs direct": T.boot(B, "high", "direct"), "high vs the city's own simple rates": T.boot(B, "high", "simple rates"), "deviance": B.sum().round(1).to_dict()}
    E = OLD + NEW; g = [R[c]["high vs low"][0] for c in E]
    exact = float(np.mean([100 * (1 - R[c]["deviance"]["high"] / R[c]["deviance"]["low"]) for c in E])); m = np.mean([draws[c] for c in E], axis=0)
    O = {"cities": R, "mean gain over eight cities": [round(exact, 3)] + np.percentile(m, [2.5, 97.5]).round(3).tolist(), "cities with a gain": int(sum(x > 0 for x in g)), "rank correlation of gain and distance, description only": round(float(pd.Series(g).corr(pd.Series([dist[c] for c in E]), method="spearman")), 3),
         "mean against the direct model": round(float(np.mean([R[c]["high vs direct"][0] for c in E])), 2), "reading": "the mean gain is above zero: step 2 may be proposed" if exact > 0 else "STOP"}
    json.dump(O, open(out, "w"), indent=1); print(json.dumps(O, indent=1))


if __name__ == "__main__":
    main()
