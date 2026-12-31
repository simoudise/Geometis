"""Step 0: compute the reasoned label R5 and score it beside B0 on source blocks only (docs/step0-specification-2026-12-31.md, sections 3 and 4).

  python -I r5_score.py <labels by type.parquet> <units draw 1.parquet> <units draw 2.parquet> <facts draw 1.parquet> <facts draw 2.parquet> <OUT.json>

Needs r5_units.py and train/eval_t1.py beside it. READS CRASH LABELS: run it only after the freeze and after item B4 passes (register v86, AA). No score changes a rule, a value or this script.
B0 comes first: main() checks it against eval_t1.b0 before it reads a rule value. For each fold and draw the rates come from four of the five groups of 1 km source blocks and predict the fifth. The labels of a fold's held-out and buffer units are blanked before anything is computed for that fold.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "train"), str(Path(__file__).resolve().parents[2] / "train") if len(Path(__file__).resolve().parents) > 2 else ""]

import numpy as np
import pandas as pd

import eval_t1
import r5_units
from eval_t1 import b0
from r5_units import GROUPS

TYPES = {"ped": "y_ped", "bike": "y_bike", "other": "y_other"}
PSEUDO = 5.0            # crashes of prior weight that pull a cell's rate toward its class rate, for the scores by crash type only
B, SEED = 9999, 20261231


def exposure(d):
    return np.where(d.unit.to_numpy() == "segment", d.length_m.to_numpy(float) / 1000.0, 1.0)


def rates(src, dst, y, shrink):
    """Crashes per exposure of the cell; without source units, of the road class; then of all. As eval_t1.b0, for one kind of unit."""
    s = pd.DataFrame({"cell": src.b0_cell.to_numpy(), "cls": src.b0_cell.str.split("|").str[0].to_numpy(), "y": y, "e": exposure(src)})
    total = s.y.sum() / s.e.sum()
    cls = s.groupby("cls")[["y", "e"]].sum(); cls_rate = cls.y / cls.e
    cell = s.groupby("cell")[["y", "e"]].sum()
    if shrink:
        cls_rate = (cls.y + PSEUDO) / (cls.e + PSEUDO / total) if total > 0 else cls_rate
        prior = pd.Series(cell.index.str.split("|").str[0], index=cell.index).map(cls_rate)
        cell_rate = (cell.y + PSEUDO) / (cell.e + PSEUDO / prior) if total > 0 else cell.y / cell.e
    else:
        cell_rate = cell.y / cell.e
    return dst.b0_cell.map(cell_rate).fillna(dst.b0_cell.str.split("|").str[0].map(cls_rate)).fillna(total).to_numpy(float)


def mean_f(src, dst, t):
    """Exposure-weighted mean of F over the source units of the same cell and group; then of the same class and group; then of the group; then 1."""
    s = pd.DataFrame({"cell": src.b0_cell.to_numpy(), "cls": src.b0_cell.str.split("|").str[0].to_numpy(), "g": src[f"{t}_group"].to_numpy(), "e": exposure(src)})
    s["ef"] = s.e * src[f"{t}_f"].to_numpy(float)
    d = pd.DataFrame({"cell": dst.b0_cell.to_numpy(), "cls": dst.b0_cell.str.split("|").str[0].to_numpy(), "g": dst[f"{t}_group"].to_numpy()})
    out = pd.Series(np.nan, index=d.index)
    for keys in (["cell", "g"], ["cls", "g"], ["g"]):
        m = s.groupby(keys)[["ef", "e"]].sum().reset_index(); m["m"] = m.ef / m.e
        out = out.fillna(d.merge(m[keys + ["m"]], on=keys, how="left").m)
    return out.fillna(1.0).to_numpy(float)


def predict(src, dst, reasoned, shrink=False):
    """Expected crashes of each type on the units of dst. src and dst hold one kind of unit."""
    out = {}
    for t, col in TYPES.items():
        mu = rates(src, dst, src[col].to_numpy(float), shrink) * exposure(dst)
        if reasoned and t != "other":
            mu = mu * dst[f"{t}_f"].to_numpy(float) / mean_f(src, dst, t)
        out[t] = mu
    return pd.DataFrame(out)


def deviance(y, mu):
    mu = np.clip(mu, 1e-9, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 2 * (np.where(y > 0, y * np.log(y / mu), 0.0) - (y - mu))


def capture(d, y, mu, share=0.10):
    """Share of crashes on the top 10% of units: by length for segments, by count for intersections. Units with the same predicted rate share the rest of the 10% evenly, because B0 gives whole cells one rate.
    (eval_t1.capture lets the row order decide such ties.)"""
    if y.sum() == 0:
        return None
    w = d.length_m.to_numpy(float) if d.unit.iloc[0] == "segment" else np.ones(len(d))
    t = pd.DataFrame({"r": [float(f"{x:.9g}") for x in mu / w], "w": w, "y": y}).groupby("r")[["w", "y"]].sum().sort_index(ascending=False)
    before = t.w.cumsum() - t.w
    part = ((share * w.sum() - before) / t.w).clip(0, 1)
    return float((t.y * part).sum() / y.sum())


def cross_fit(U, fold):
    """Predictions for every source unit of a fold, each from the four other groups of source blocks."""
    U = U[U[f"role_{fold}"] == 0].reset_index(drop=True)                # held-out and buffer units leave here, with their labels
    out = []
    for kind in ("segment", "intersection"):
        k = U[U.unit == kind]
        for g in range(5):
            src, dst = k[k[f"cv_{fold}"] != g], k[k[f"cv_{fold}"] == g]
            if len(src) and len(dst):
                p = dst[["urn", "unit", "length_m", "block", "y", *TYPES.values(), "ped_group", "bike_group"]].reset_index(drop=True)
                for name, r in (("R5", True), ("B0", False)):
                    a, b = predict(src, dst, r), predict(src, dst, r, shrink=True)
                    p[f"{name}_all"] = a.sum(axis=1)
                    for t in TYPES:
                        p[f"{name}_{t}"] = b[t]
                out.append(p)
    p = pd.concat(out, ignore_index=True)
    assert len(p) == len(U) and (kinds := set(p.unit)) <= {"segment", "intersection"} and kinds
    return p


def ratio(P, y, mu, rng_draws):
    """Observed over expected with a 95% interval; the bootstrap resamples 1 km blocks of the whole city and keeps a block's folds and draws together."""
    s = pd.DataFrame({"b": P.block.to_numpy(), "o": y, "e": mu}).groupby("b").sum().reindex(rng_draws["blocks"]).fillna(0.0)
    if s.e.sum() == 0:
        return None
    o, e = s.o.to_numpy()[rng_draws["idx"]].sum(axis=1), s.e.to_numpy()[rng_draws["idx"]].sum(axis=1)
    q = np.quantile(o[e > 0] / e[e > 0], [.025, .975])
    n = int((s.e > 0).sum())
    return {"blocks": n, "ratio": float(s.o.sum() / s.e.sum()), "low": float(q[0]), "high": float(q[1]), "observed_mean_per_fold_and_draw": float(s.o.sum() / 10), "expected_mean_per_fold_and_draw": float(s.e.sum() / 10)}


def check_b0(L):
    """Before any rule value is read: B0 here must equal eval_t1.b0 on every split that the scores use."""
    for f in range(5):
        for kind in ("segment", "intersection"):
            k = L[(L[f"role_{f}"] == 0) & (L.unit == kind)]
            for g in range(5):
                a, b = k[k[f"cv_{f}"] != g].reset_index(drop=True), k[k[f"cv_{f}"] == g].reset_index(drop=True)
                if len(a) and len(b) and not np.allclose(predict(a, b, False).sum(axis=1), b0(a, b), rtol=1e-9):
                    raise SystemExit("B0 differs from eval_t1.b0")


def check_units(L, units, facts):
    for u, f in zip(units, facts):
        known = {r for gs in GROUPS.values() for rs in gs.values() for r in rs}
        if set(zip(u.urn, u.unit)) != set(zip(L.urn, L.unit)) or not u.urn.is_unique:
            raise SystemExit("the units of the labels and of the rules differ")
        if not all(set(u[f"{t}_group"]) <= set(gs) for t, gs in GROUPS.items()):
            raise SystemExit("unknown group")
        if not known <= set(f.rule) or not set(f.urn[f.rule.isin(known)]) <= set(u.urn):
            raise SystemExit("facts without a rule or a unit")


def score(L, units, facts, b=B):
    res, keep = {"scores": [], "observed_over_expected": {}}, []
    for d, u in enumerate(units, 1):
        U = L.merge(u, on=["urn", "unit"], how="left", validate="one_to_one")
        if U[["ped_f", "bike_f"]].isna().any().any():
            raise SystemExit(f"draw {d}: units without a rule value")
        same = U.assign(ped_f=1.0, bike_f=1.0)
        for f in range(5):
            chk = same[same[f"role_{f}"] == 0]                           # with every F equal to 1 the label must equal B0
            for kind in ("segment", "intersection"):
                k = chk[chk.unit == kind]
                if not np.allclose(predict(k, k, True), predict(k, k, False), rtol=1e-9):
                    raise SystemExit("R5 with F = 1 differs from B0")
            p = cross_fit(U, f)
            keep.append(p.assign(draw=d, fold=f))
            for kind, q in p.groupby("unit"):
                q = q.reset_index(drop=True)
                for name in ("R5", "B0"):
                    for t, col in {"all": "y", **TYPES}.items():
                        y, mu = q[col].to_numpy(float), q[f"{name}_{t}"].to_numpy(float)
                        res["scores"].append({"draw": d, "fold": f, "unit": kind, "label": name, "type": t, "units": len(q), "crashes": int(y.sum()), "deviance": float(deviance(y, mu).sum()), "capture10": capture(q, y, mu)})
    P = pd.concat(keep, ignore_index=True)
    blocks = np.array(sorted(P.block.unique())); draws = {"blocks": blocks, "idx": np.random.default_rng(SEED).integers(0, len(blocks), (b, len(blocks)))}
    fired = {(d, r): set(x.urn) for d, f in enumerate(facts, 1) for r, x in f.groupby("rule")}
    for t, gs in GROUPS.items():
        for r in sorted({r for rs in gs.values() for r in rs}):
            uses = P[f"{t}_group"].isin([g for g, rs in gs.items() if r in rs]).to_numpy()          # only units whose label can use the rule
            on = np.array([u in fired.get((d, r), ()) for u, d in zip(P.urn, P.draw)])
            for where, m in (("fires", on & uses), ("silent", ~on & uses)):
                for name in ("R5", "B0"):
                    res["observed_over_expected"][f"{r} {where} {name}"] = ratio(P[m], P.loc[m, TYPES[t]].to_numpy(float), P.loc[m, f"{name}_{t}"].to_numpy(float), draws) if m.any() else None
    return res


def main():
    out = Path(sys.argv[6])
    if out.exists():
        raise SystemExit(f"{out} exists: the labels are scored once")
    L = pd.read_parquet(sys.argv[1])
    check_b0(L)
    u1, u2, f1, f2 = (pd.read_parquet(x) for x in sys.argv[2:6])
    check_units(L, [u1, u2], [f1, f2])
    res = score(L, [u1, u2], [f1, f2])
    res["sha256"] = {Path(x).name: hashlib.sha256(Path(x).read_bytes()).hexdigest() for x in [__file__, eval_t1.__file__, r5_units.__file__, *sys.argv[1:6]]}
    json.dump(res, open(out, "w"), indent=1)
    s = pd.DataFrame(res["scores"])
    print(s.groupby(["type", "unit", "label", "draw"])[["crashes", "deviance"]].sum().join(s.groupby(["type", "unit", "label", "draw"]).capture10.mean()).round(3).to_string())
    for k, v in res["observed_over_expected"].items():
        print(k, None if v is None else {a: round(b, 2) for a, b in v.items()})


if __name__ == "__main__":
    main()
