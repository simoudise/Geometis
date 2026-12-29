"""Maps for Evangelos's final decision on each expert rule: the whole city, and four places drawn at random (seed 20261229) among the marked streets. No crash is read or shown.

  python -I map_expert_rules.py <low draw> <facts parquet of run_expert_rules_on_low.py> <output folder>
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
from matplotlib.collections import LineCollection
from pyproj import Transformer

low, facts, out = Path(sys.argv[1]), pd.read_parquet(sys.argv[2]), Path(sys.argv[3])
out.mkdir(exist_ok=True)
plt.rcParams["font.family"] = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
T = Transformer.from_crs(4326, 3310, always_xy=True)
A = lambda t: pd.read_parquet(low / "attributes" / f"{t}.parquet")
geom = lambda d: shapely.transform(shapely.from_wkb(d.geom_wkb_hex.to_numpy(object)), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])])
CL = ["trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street"]
road, node, place, stop = A("road_segment"), A("intersection_node"), A("place"), A("transit_stop")
road = road[road.in_core & road.road_classification.isin(CL) & ~road.subclass.eq("link")].reset_index(drop=True)
road["g"], node["g"], place["g"], stop["g"] = geom(road), geom(node), geom(place), geom(stop)
place = place[place.operating_status.ne("permanently_closed")]
c, k = place.taxonomy_primary, place.uko_class.astype(str).str.removeprefix("uko:")
stage = "music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
bars = "bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
hall = "music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium".split()
stops = stop[stop.uko_class.astype(str).str.removeprefix("uko:") != "StationEntrance"]
dots = {"RE-01": [("stage venue", place[c.isin(stage)], "#7a3b9a"), ("bar", place[c.isin(bars)], "#d08a00")],
        "RE-02": [("venue", place[c.isin(hall)], "#7a3b9a"), ("transit stop", stops, "#1b7f4d")],
        "RE-03": [("school", place[k.isin(["School", "ElementarySchool", "MiddleSchool", "HighSchool", "PrivateSchool"])], "#7a3b9a"), ("park or playground", place[c.isin(["park", "playground"])], "#1b7f4d")],
        "RE-04": [("transit stop", stops, "#1b7f4d")],
        "RE-05": [("hospital, assisted living or senior service", place[k.isin(["Hospital", "AssistedLivingFacility"]) | c.eq("senior_citizen_service")], "#7a3b9a")]}
dots["RE-07"] = dots["RE-01"]
TITLE = {"RE-01": "Entertainment district: streets within 50 m of a venue that has at least 10 bars and venues within 200 m, two of them stage venues.",
         "RE-02": "Venue and stop: streets that cross the straight line from a venue to its nearest transit stop, up to 400 m away.",
         "RE-03": "School and park: streets that cross the straight line from a school to the nearest park or playground, up to 400 m away.",
         "RE-04": "Two routes: streets that cross the straight line between two stops that share no route, within 100 m of each other.",
         "RE-05": "Older walkers: main streets (trunk, primary, secondary, tertiary) within 150 m of a hospital, assisted living home or senior service.",
         "RE-07": "District arterial: the main streets (trunk, primary, secondary, tertiary) among the streets of RE-01."}
xy = lambda g: [np.asarray(x.coords) for x in g]
name = road.name if "name" in road else pd.Series("", index=road.index)
if "name" not in road: print("no street name column; columns:", list(road.columns))
allseg, cen = xy(road.g), shapely.centroid(road.g.to_numpy())
cx, cy = shapely.get_x(cen), shapely.get_y(cen)
# question P: the first intersection beyond a point where the map only splits the street, within 20 m along it
fr, to, ln = road.from_node.to_numpy(object), road.to_node.to_numpy(object), road.length_m.to_numpy()
at = {}
for i, (a0, b0) in enumerate(zip(fr, to)):
    for x in {a0, b0}: at.setdefault(x, []).append(i)
T1 = set(node.urn[node.in_core & node.node_kind.eq("intersection")])
def beyond(on):
    new = set()
    for i in np.flatnonzero(on):
        for x in (fr[i], to[i]):
            d, seen = 0., {i}
            while x not in T1:
                nx = [q for q in at.get(x, []) if q not in seen]
                if len(nx) != 1: break
                q = nx[0]; seen.add(q); d += ln[q]
                if d > 20: break
                x = to[q] if fr[q] == x else fr[q]
            if x in T1 and d <= 20: new.add(x)
    return new
def links(rule):                                                        # the straight lines of RE-02 to RE-04
    if rule in ("RE-02", "RE-03"):
        a, b = (q.g.to_numpy() for _, q, _ in dots[rule]); r = []
        for p in a:
            d = shapely.distance(p, b)
            if d.min() <= 400: r += [np.array([p.coords[0], t.coords[0]]) for t in b[d == d.min()]]
        return r
    if rule == "RE-04":
        e = lambda t: pd.read_parquet(next((low / "edges").glob(f"*{t}.parquet")))
        g, routes = dict(zip(stop.eid, stop.g)), e("uko_servesStop").groupby("obj").subj.agg(set).to_dict()
        t = e("uko_hasTransferTo")
        return [np.array([g[a].coords[0], g[b].coords[0]]) for a, b in zip(t.subj, t.obj) if a in routes and b in routes and not routes[a] & routes[b] and 0 < g[a].distance(g[b]) <= 100]
    return []
rng = np.random.default_rng(20261229)
for rule, d in facts.groupby("rule"):
    on = road.eid.isin(d.eid).to_numpy(); ends = node[node.eid.isin(d.eid)]
    more = node[node.urn.isin(beyond(on)) & ~node.eid.isin(d.eid)]; lk = links(rule)
    fig = plt.figure(figsize=(20, 13.6)); gs = fig.add_gridspec(2, 3, width_ratios=[1.25, 1, 1])
    ax = [fig.add_subplot(gs[:, 0])] + [fig.add_subplot(gs[i, j]) for i in (0, 1) for j in (1, 2)]
    picks = []
    for i in rng.permutation(np.flatnonzero(on)):
        if all(np.hypot(cx[i] - cx[j], cy[i] - cy[j]) > 1200 for j in picks): picks.append(i)
        if len(picks) == 4: break
    for a, p in zip(ax, [None] + picks):
        close = p is not None
        a.add_collection(LineCollection(allseg, colors="#c9ced3", linewidths=1.6 if close else .35))
        a.add_collection(LineCollection([allseg[i] for i in np.flatnonzero(on)], colors="#c8102e", linewidths=4 if close else 1.1, label="marked street"))
        if close:
            a.set_xlim(cx[p] - 260, cx[p] + 260); a.set_ylim(cy[p] - 260, cy[p] + 260)
            a.scatter(shapely.get_x(ends.g.to_numpy()), shapely.get_y(ends.g.to_numpy()), s=60, facecolors="white", edgecolors="#c8102e", linewidths=1.8, zorder=4, label="marked intersection")
            a.scatter(shapely.get_x(more.g.to_numpy()), shapely.get_y(more.g.to_numpy()), s=70, facecolors="#f3b300", edgecolors="#222", linewidths=1, marker="s", zorder=4, label="question P: would be added")
            if lk: a.add_collection(LineCollection(lk, colors="#222", linewidths=1.2, linestyles=":", zorder=3, label="straight line of the rule"))
            for lab, q, col in dots[rule]:
                a.scatter(shapely.get_x(q.g.to_numpy()), shapely.get_y(q.g.to_numpy()), s=42, color=col, zorder=5, label=lab)
            a.plot([cx[p] + 140, cx[p] + 240], [cy[p] - 245] * 2, color="#222", lw=3, zorder=7); a.text(cx[p] + 190, cy[p] - 238, "100 m", ha="center", va="bottom", fontsize=11, zorder=7)
            seen = set()
            for i in np.flatnonzero((abs(cx - cx[p]) < 230) & (abs(cy - cy[p]) < 230)):
                n = name.iloc[i]
                if isinstance(n, str) and n and n not in seen and road.length_m.iloc[i] > 40:
                    seen.add(n); q = allseg[i]; ang = np.degrees(np.arctan2(*(q[-1] - q[0])[::-1])); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
                    a.text(cx[i], cy[i], n, fontsize=9, rotation=ang, ha="center", va="center", color="#222", zorder=2.5, bbox=dict(fc="white", ec="none", alpha=.6, pad=.4))
            a.set_title(f"Close-up {picks.index(p) + 1}: {name.iloc[p] or 'unnamed street'}", fontsize=15)
        else:
            a.set_xlim(cx.min(), cx.max()); a.set_ylim(cy.min(), cy.max())
            for n, j in enumerate(picks): a.text(cx[j], cy[j], str(n + 1), fontsize=15, weight="bold", ha="center", va="center", bbox=dict(boxstyle="square", fc="white", ec="#222"))
            a.set_title("San Francisco; the numbers mark the close-ups", fontsize=15)
        a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
    h = dict(zip(*ax[1].get_legend_handles_labels()[::-1])); fig.legend(h.values(), h.keys(), loc="lower left", bbox_to_anchor=(.01, .02), fontsize=14, ncol=1, frameon=False)
    fig.suptitle(f"{rule}. {TITLE[rule]}\n{int(on.sum()):,} street pieces (red) and {len(ends):,} intersections; {len(more):,} more under question P. Circles and squares show only in the close-ups.\nMap: OpenStreetMap, Overture and transit schedules. The close-ups are drawn at random. No crash is shown.", fontsize=16, x=.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(out / f"{rule}.png", dpi=80); plt.close(fig)
    print(rule, "streets", int(on.sum()), "intersections", len(ends), "added under question P", len(more), "close-ups", [str(name.iloc[p]) for p in picks])

# what two additions would change (questions Q and R); counts only
tree = shapely.STRtree(road.g.to_numpy()); art = road.road_classification.isin(CL[:4]).to_numpy()
print("open places", {x: int(c.eq(x).sum()) for x in ("opera_and_ballet", "retirement_home", "nursing", "nursing_home", "skilled_nursing", "assisted_living_facility", "senior_citizen_service")})
def hit(g, d=None):
    m = np.zeros(len(road), bool)
    if len(g): m[tree.query(np.array(list(g), object), **({"predicate": "dwithin", "distance": d} if d else {"predicate": "intersects"}))[1]] = True
    return m
old2 = road.eid.isin(facts.eid[facts.rule == "RE-02"]).to_numpy(); old5 = road.eid.isin(facts.eid[facts.rule == "RE-05"]).to_numpy(); sg = stops.g.to_numpy(); ls = []
for p in place.g[c.eq("opera_and_ballet")]:
    d = shapely.distance(p, sg)
    if d.min() <= 400: ls += [shapely.linestrings([p.coords[0], t.coords[0]]) for t in sg[d == d.min()]]
print("RE-02 with opera_and_ballet: street pieces added", int((hit(ls) & ~old2).sum()))
for x in (["retirement_home"], ["nursing"], ["retirement_home", "nursing"]):
    print("RE-05 with", x, "street pieces added", int((hit(place.g[c.isin(x)], 150) & art & ~old5).sum()), "names of the first places", place.name[c.isin(x)].head(0).tolist() if "name" in place else "")
