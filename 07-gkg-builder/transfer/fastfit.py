"""Same predictions as transfer.fit_predict, faster: bins are computed once per attribute table and weights (they never depend on the target),
and settings that differ only in the number of trees share one fit."""
import hashlib
import numpy as np
import transfer   # sets OMP_NUM_THREADS before scikit-learn loads
from sklearn.ensemble import HistGradientBoostingRegressor
import sklearn.ensemble._hist_gradient_boosting.gradient_boosting as H

_Real, _store = H._BinMapper, {}


def _mapper(**kw):
    m = _Real(**kw); fit = m.fit_transform
    def fit_transform(X, y=None, **f):
        k = hashlib.md5(X.tobytes() + f["sample_weight"].tobytes()).digest()
        if k not in _store:
            if len(_store) >= 6: _store.clear()
            _store[k] = (fit(X, **f), {a: v for a, v in m.__dict__.items() if a != "fit_transform"})
        m.__dict__.update(_store[k][1]); return _store[k][0]
    m.fit_transform = fit_transform; return m


H._BinMapper = _mapper


def groups(settings):
    g = {}
    for i, c in enumerate(settings): g.setdefault(tuple((k, v) for k, v in c.items() if k != "max_iter"), []).append((c["max_iter"], i))
    return list(g.items())


def fit_group(fixed, iters, X, y, w, Z):
    """Predictions for every (number of trees, setting number) in iters."""
    want = {n for n, _ in iters}; got = {}
    m = HistGradientBoostingRegressor(loss="poisson", random_state=0, early_stopping=False, max_iter=max(want), **dict(fixed)).fit(X, y, sample_weight=w)
    if len(want) == 1: got[max(want)] = m.predict(Z)
    else:
        for n, p in enumerate(m.staged_predict(Z), 1):
            if n in want: got[n] = np.array(p)
    return {i: got[n] for n, i in iters}
