"""Unit tests for the rules of thin_low.py on made-up numbers (no data). Run: python test_thin_low.py"""
import json

import numpy as np

import thin_low as T


def test_ranks_fixed_and_shared():
    a = T.ranks("road", ["w1", "w2", "w1"], 1)
    assert a[0] == a[2] and a[0] != a[1]
    assert (T.ranks("road", ["w2", "w1"], 1) == a[[1, 0]]).all()
    assert T.ranks("road", ["w1"], 2)[0] != a[0]
    u = T.ranks("x", range(20000), 1)
    assert 0 <= u.min() and u.max() < 1 and abs(u.mean() - .5) < .01


def test_capped_targets_keep_the_total():
    w = np.array([.1, .2, .3, .4])
    have = np.array([.9, .3, .2, .5])
    lev = T.capped_targets([2., 1., .5, .4], have, w, .30)
    assert abs((lev * w).sum() - .30) < 1e-9 and (lev <= have + 1e-12).all()
    assert (T.capped_targets([1, 1, 1, 1], have, w, .99) == have).all()       # already below the target: nothing removed


def test_cutoff_nested_and_whole_features():
    rng = np.random.default_rng(0)
    f = rng.integers(0, 300, 1000)
    r, s = T.ranks("a", f, 1), rng.random(1000)
    low, mid = r <= T.cutoff(r, s, .2 * s.sum()), r <= T.cutoff(r, s, .5 * s.sum())
    assert (mid | ~low).all()                                                   # the higher level contains the lower
    assert abs(s[low].sum() / s.sum() - .2) < .01
    for x in np.unique(f):
        assert len(set(low[f == x])) == 1
    assert (r <= T.cutoff(r, s, 2 * s.sum())).all() and not (r <= T.cutoff(r, s, 0)).any()


def test_oneway_rule():
    ow = {"access_type": "denied", "when": {"mode": None, "heading": "backward", "vehicle": None}, "between": None}
    bus = {"access_type": "denied", "when": {"mode": ["hgv"], "heading": None}, "between": None}
    contra = {"access_type": "denied", "when": {"mode": ["bicycle"], "heading": "backward"}, "between": None}
    assert T.is_oneway(ow) and not T.is_oneway(bus) and not T.is_oneway(contra)
    assert T.drop_oneway(json.dumps([ow])) is None
    assert json.loads(T.drop_oneway(json.dumps([ow, bus]))) == [bus]
    s = json.dumps([bus])
    assert T.drop_oneway(s) is s and T.drop_oneway(None) is None


def test_lts():
    inp = {"lanes_total": 4, "lanes_source": "OSM lanes tag", "oneway": None, "bikeway": ["II"], "speed_mph": 25}
    assert T.lts_row(inp, "secondary", 25, True, True, True)[:3] == (None, 2, 3)
    assert T.lts_row(inp, "secondary", 25, True, True, False)[:3] == (3, 3, 3)          # lane removed: mixed traffic, 4 lanes
    assert T.lts_row(inp, "secondary", 25, False, True, False)[:3] == (None, None, None)  # no lane count, no value
    assert T.lts_row(inp, "residential", 25, False, True, False)[:3] == (1, 1, 1)        # approved default of 2 lanes
    assert T.lts_row({**inp, "bikeway": ["IV"]}, "primary", float("nan"), True, True, True)[:3] == (1, 1, 1)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k)
