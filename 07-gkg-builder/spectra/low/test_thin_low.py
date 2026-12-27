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


def test_signal_places_join_in_chains():
    xy = np.array([[0, 0], [25, 0], [50, 0], [200, 0], [231, 0]], float)
    a = T.signal_places(xy)
    assert a[0] == a[1] == a[2] and len({a[0], a[3], a[4]}) == 3
    assert len(set(T.signal_places(np.array([[0, 0], [100, 0]], float)))) == 2


def test_signal_node_needs_three_legs_within_50_m():
    import pandas as pd
    import shapely
    c = T.T5070.transform(-122.4194, 37.7749)
    at = lambda dx: shapely.to_wkb(shapely.Point(T.T5070I.transform(c[0] + dx, c[1])), hex=True)
    n = pd.DataFrame({"geom_wkb_hex": [at(0), at(30), at(500)], "degree": [2, 4, 3], "in_core": [True, True, False]})
    s = pd.DataFrame({"x": [c[0], c[0] + 440, c[0] + 480], "y": [c[1]] * 3})
    row, d, core = T.signal_nodes(s, n)
    assert row.tolist() == [1, -1, 2] and abs(d[0] - 30) < .01 and core.tolist() == [True, False, False]


def test_walks_that_stay_blank():
    old = np.array([np.nan, np.nan, 5.0, 5.0])
    assert T.stays_blank(old, np.array([True, False, True, False])).tolist() == [False, True, False, False]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k)
