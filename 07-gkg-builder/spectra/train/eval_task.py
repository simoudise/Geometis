"""Stage 0 and later: score one feature set on tasks T2-T5 in one fold with one head seed.

python eval_task.py TASK LABELS.parquet FEATURES.parquet|B0 OUT.json --fold F --seed S [--label COL] [--trials 8]

TASK: t2 (ln AADT, squared error), t3 (one tract label, squared error; --label names it), t4 (ln observed/scheduled
running time, squared error), t5 (Bay Wheels trips per dock pair, Poisson deviance). Runs on the Mac mini only.

Head: the same as eval_t1.py (Test 2's): scikit-learn histogram gradient boosting, 8 configurations drawn with seed S
from the same space, chosen by the mean loss over the fold's 5 source CV groups; held-out labels are read once, after
the choice. Rows with role -2 (a unit straddling roles) are never used. FEATURES.parquet holds the key columns of
LABELS (row_id) plus feature columns; columns that every task's feature sets share (t4: hour_band, weekend; t5:
log_dist_m) are taken from LABELS and added to every feature set, B0 excepted (stage 0 plan, section 2).

B0 (stage 0 plan, section 3): t2 the source mean by cell (column b0_cell of LABELS: road class by area type, falling
back to the overall source mean); t3 and t4 the overall source mean; t5 the source mean trips by distance band
(quartiles of the source pairs' log distance) (PROPOSED cut points).

Measures: t2-t4 sum of squared errors and its mean (primary), per-block sums; t5 Poisson deviance (primary) and the
share of held-out trips on the top 10 percent of held-out pairs by prediction (secondary), per-block sums.
"""
import argparse, json, os
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

SPACE = {"learning_rate": [0.03, 0.05, 0.1], "max_leaf_nodes": [15, 31, 63], "min_samples_leaf": [20, 50, 100],
         "l2_regularization": [0.0, 1.0, 10.0], "max_iter": [300, 600]}
SOURCE, HELD = 0, 2
SHARED = {"t2": [], "t3": [], "t4": ["hour_band", "weekend"], "t5": ["log_dist_m"]}


def deviance(y, mu):
    mu = np.clip(mu, 1e-9, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(y > 0, y * np.log(y / mu), 0.0)
    return 2 * (t - (y - mu))


def loss(task, y, p):
    return deviance(y, p) if task == "t5" else (y - p) ** 2


def configs(n, seed):
    rng = np.random.default_rng(seed)
    return [{k: v[rng.integers(len(v))] for k, v in SPACE.items()} for _ in range(n)]


def fit_predict(task, cfg, Xtr, ytr, Xte, seed):
    m = HistGradientBoostingRegressor(loss="poisson" if task == "t5" else "squared_error", random_state=seed,
                                      early_stopping=False, **cfg)
    m.fit(Xtr, ytr)
    return m.predict(Xte)


def b0(task, src, dst):
    if task == "t2" and "b0_cell" in src:
        cell = src.groupby("b0_cell").y.mean()
        return dst.b0_cell.map(cell).fillna(src.y.mean()).to_numpy()
    if task == "t5":
        cuts = np.quantile(src.log_dist_m, [0.25, 0.5, 0.75])
        bs, bd = np.digitize(src.log_dist_m, cuts), np.digitize(dst.log_dist_m, cuts)
        m = pd.Series(src.y.to_numpy()).groupby(bs).mean()
        return pd.Series(bd).map(m).fillna(src.y.mean()).to_numpy()
    return np.full(len(dst), src.y.mean())


def top_share(y, p, q=0.10):
    if y.sum() <= 0:
        return float("nan")
    k = max(1, int(np.ceil(q * len(y))))
    return float(y[np.argsort(-p, kind="stable")[:k]].sum() / y.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["t2", "t3", "t4", "t5"]); ap.add_argument("labels"); ap.add_argument("features")
    ap.add_argument("out"); ap.add_argument("--fold", type=int, required=True); ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--label", default="y"); ap.add_argument("--trials", type=int, default=8)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: held-out labels are read once")
    L = pd.read_parquet(a.labels)
    L = L.assign(row_id=np.arange(len(L)), y=L[a.label].astype(float)).dropna(subset=["y"])
    role, cvg = L[f"role_{a.fold}"].to_numpy(), L[f"cv_{a.fold}"].to_numpy()
    src = L[role == SOURCE].reset_index(drop=True)
    cvs = cvg[role == SOURCE]
    dst = L[role == HELD].reset_index(drop=True)
    res = {"task": a.task, "label": a.label, "features": os.path.basename(a.features), "fold": a.fold, "seed": a.seed,
           "n_source": int(len(src)), "n_held": int(len(dst))}
    if a.features == "B0":
        best = None
        pred = b0(a.task, src, dst)
    else:
        F = pd.read_parquet(a.features)
        if any(k in F.columns for k in ("y", a.label)) or any("crash" in c or "aadt" in c for c in F.columns):
            raise SystemExit("feature table holds a label column")
        cols = [c for c in F.columns if c != "row_id"]
        def X(d):
            M = d[["row_id"] + SHARED[a.task]].merge(F, on="row_id", how="left")
            return M[SHARED[a.task] + cols].to_numpy(np.float64)
        Xs, Xd = X(src), X(dst)
        keep = ~np.all(np.isnan(Xs), axis=0)
        Xs, Xd = Xs[:, keep], Xd[:, keep]
        res["columns_left_out"] = int((~keep).sum())
        ys = src.y.to_numpy()
        scores = []
        for i, cfg in enumerate(configs(a.trials, a.seed)):
            tot, cnt = 0.0, 0
            for g in range(5):
                tr, va = cvs != g, cvs == g
                if va.sum() == 0 or tr.sum() == 0:
                    continue
                p = fit_predict(a.task, cfg, Xs[tr], ys[tr], Xs[va], a.seed)
                tot += loss(a.task, ys[va], p).sum(); cnt += int(va.sum())
            scores.append(tot / max(cnt, 1))
        best = configs(a.trials, a.seed)[int(np.argmin(scores))]
        res["cv_scores"] = [float(s) for s in scores]
        pred = fit_predict(a.task, best, Xs, ys, Xd, a.seed)
    res["best_config"] = best
    y = dst.y.to_numpy()          # held-out labels read here, once
    l = loss(a.task, y, pred)
    res["sum_loss"] = float(l.sum()); res["mean_loss"] = float(l.mean()) if len(l) else float("nan")
    if a.task == "t5":
        res["top10_share"] = top_share(y, pred)
    res["per_block"] = pd.Series(l).groupby(dst.block.to_numpy()).sum().round(6).to_dict()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pd.DataFrame({"row_id": dst.row_id, "y": y, "pred": pred}).to_parquet(a.out.replace(".json", "-pred.parquet"), index=False)
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_block"}))


if __name__ == "__main__":
    main()
