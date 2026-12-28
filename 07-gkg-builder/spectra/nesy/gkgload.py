"""Load one GKG export, whole, for the neurosymbolic experiments (register v45, v57 D1-D10; design section 6).

  python -I gkgload.py EXPORT --signal-marks S --manifest OUT.json [--deciding CRASH_MARKS | --profile]

What it does that the SPECTRA loader (train/gkgraph.py) did not:
- It reads every table: also osm_crosswalk, place_building, stop_road and transit_stop_time.
- It reads every column and property key, or names the rule that keeps it out (fields.py). A field with no entry stops the load.
- Every ontology class is its own node type, with its own input layer. If a class comes from two kinds of source, each is a type.
- Categories keep every value as its own code; nothing is hashed.
- Dates become ages on 2024-01-01. A date inside 2024-2025 is removed by field, never by matching words in a name.
- An ontology individual (loading, Tuesday, painted safety zone) has its own code, so the network can tell it from the
  others of its class.
- Both ends of every street and walkway are read as edges of their own (from and to), so the direction of a slope or a
  one-way rule keeps its meaning. Rail segments that share a connector are joined.
- The level of traffic stress is recomputed from the speed and bikeway values that survive the time rule, because the
  export computed it before that rule removed changes dated 2024-2025 (independent check, December 27, 2026).
- Edges carry all their numbers and their provenance code, and run in both directions.
Entities that leave (all recorded in the manifest):
- countermeasures not known to be installed before 2024 (a placeholder date counts as unknown, register v65), and work
  zones not known to have ended before 2024 (register v44);
- signals that started in 2024 or later, or without a recorded year (register v64, v65), with every field that shows them;
- "pending" and "future" marks on signals and cameras count as missing (register v65); a pending pedestrian signal reads
  "NONE", because the city lists it as not installed and every other signal has a value.
The deciding run (crash_marks given, register v61 N7, v65, v68, v70 and v71) also leaves out: every countermeasure; red-light cameras;
the city's 20 mph limits and every 20 mph tag of OpenStreetMap; every protected lane (class IV) except those that the city
dates before 2019; on Slow Streets the 15 mph tags, the access rules that limit use or bar travel both ways, and the bicycle
and foot designations and the rule that allows walking (one-way rules and weight limits stay); the separately mapped cycleways beside the lanes that left, with
their observations and the walkway nodes that then have no way, and those nodes' access points. crash_marks.py names those streets and ways, outside Low.
Position is kept in G.xy for edge distances and bearings only, never as an input.
"""
import argparse
import json
import re
import sys
import time
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

for p in (Path(__file__).resolve().parent.parent / "low", Path(__file__).resolve().parent):
    sys.path.insert(0, str(p))
import fields as F  # noqa: E402
from thin_low import lts_row  # noqa: E402

T0, W0, W1 = pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")
URN_NS = uuid.UUID("6f1c2a5e-3b7d-4e8a-9c41-0d2b7e5f9a10")
D0, D1 = pd.Timestamp("1901-01-01", tz="UTC"), pd.Timestamp("2028-01-01", tz="UTC")     # outside: a placeholder, not a date
CLOCK = re.compile(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*$")
NOT_INSTALLED = ("planned", "pending", "proposed", "future", "design", "obsolete", "removed", "cancel")


def slog(v):
    v = np.asarray(v, np.float64)
    return np.where(np.isnan(v), 0.0, np.sign(v) * np.log1p(np.abs(np.nan_to_num(v)))).astype(np.float32)


def numbers(s, name):
    v = pd.to_numeric(s, errors="coerce")
    bad = int((v.isna() & s.notna() & (s.astype(str).str.strip() != "")).sum())
    if bad:
        raise ValueError(f"{name}: {bad} values are not numbers; its entry in fields.py is wrong")
    return v.to_numpy(np.float64, na_value=np.nan)


def hours(s, name):
    m = s.astype("string").str.extract(CLOCK.pattern)
    bad = int((m[0].isna() & s.notna()).sum())
    if bad:
        raise ValueError(f"{name}: {bad} values are not times of day")
    h, mi, se = (m[k].astype("Float64").to_numpy(np.float64, na_value=np.nan) for k in (0, 1, 2))
    return h + mi / 60 + np.nan_to_num(se) / 3600


def ages(s, name):
    """(age in years on 2024-01-01, number removed because they fall inside 2024-2025, number of placeholder dates)."""
    st = s.astype("string").str.strip()
    st = st.mask(st == "")
    d = pd.to_datetime(st, errors="coerce", utc=True, format="ISO8601")
    y = d.isna() & st.str.fullmatch(r"(?:19|20)\d\d").fillna(False).astype(bool)
    d = d.mask(y, pd.to_datetime(st.where(y), errors="coerce", utc=True, format="%Y"))
    bad = int((d.isna() & st.notna()).sum())
    if bad:
        raise ValueError(f"{name}: {bad} values are not dates, for example {st[d.isna() & st.notna()].iloc[0]!r}")
    inside = ((d >= W0) & (d < W1)).to_numpy(bool)
    a = ((T0 - d).dt.total_seconds() / (365.25 * 86400)).to_numpy(np.float64, na_value=np.nan).copy()
    odd = ((d < D0) | (d >= D1)).to_numpy(bool)
    a[inside | odd] = np.nan
    return a, int(inside.sum()), int(odd.sum())


def lts_inputs(s):
    """Fields of relations/comfort.py step_lts; its note is free text and its road class repeats a column."""
    j = [json.loads(x) if isinstance(x, str) and x else {} for x in s]
    return {"lanes_total": ("num", [d.get("lanes_total") for d in j]), "lanes_source": ("cat", [d.get("lanes_source") for d in j]),
            "oneway": ("bool", [d.get("oneway") for d in j]), "bikeway": ("multi", [";".join(d.get("bikeway") or []) or None for d in j])}


def access_restrictions(s):
    """Overture access rules as a set of codes: access type, heading, modes and every other condition with its value (for
    example a weight limit or hours). The conditions are short fixed terms, not text."""
    def term(v):
        v = " ".join(term(x) for x in v) if isinstance(v, list) else " ".join(str(v[k]) for k in sorted(v) if v[k] is not None) if isinstance(v, dict) else str(v)
        return re.sub(r"[;,|]", " ", v)

    def code(x):
        out = set()
        for r in json.loads(x) if isinstance(x, str) and x else []:
            w = r.get("when") or {}
            for mode in w.get("mode") or ["any"]:
                out.add("|".join([str(r.get("access_type")), str(w.get("heading") or "both"), str(mode), "part" if r.get("between") else "whole",
                                  "+".join(f"{k}={term(v)}" for k, v in sorted(w.items()) if v and k not in ("mode", "heading")) or "always"]))
        return ";".join(sorted(out)) or None
    return {"rules": ("multi", [code(x) for x in s])}


POINTS = {c: i * 22.5 for i, c in enumerate("N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split())}
DAY = re.compile(r"(\d{4}-\d{2}-\d{2})|(\d{1,2})/(\d{1,2})/(\d{4})")


def direction(s):
    """OpenStreetMap direction (degrees or compass point) as sine and cosine; a range or a list counts as missing."""
    def deg(x):
        x = str(x).strip().upper() if pd.notna(x) else ""
        return POINTS[x] if x in POINTS else float(x) if re.fullmatch(r"\d+(\.\d+)?", x) else np.nan
    a = np.radians(np.array([deg(x) for x in s], float))
    return {"sin": ("raw", np.sin(a)), "cos": ("raw", np.cos(a))}


def aps(s):
    """Accessible pedestrian signal: installed or not, and the number of push buttons. The rest of the text
    names the installing project and the device, and is not read (register v57 D2)."""
    st, n = [], []
    for x in s:
        x = str(x).strip().upper() if pd.notna(x) else ""
        x = "" if x.startswith(("PENDING", "FUTURE")) else x                # register v65: ignored
        st.append(None if not x else "installed" if "APS" in x else "other")
        m = re.search(r"\((\d+)\)\s*$", x)
        n.append(float(m.group(1)) if m else np.nan)
    return {"status": ("cat", st), "buttons": ("num", n)}


def not_yet(s):
    """A signal or camera field without its pending and future marks (register v65)."""
    return s.map(lambda x: None if pd.isna(x) or str(x).strip().upper().startswith(("PENDING", "FUTURE")) else re.sub(r"(?i);\s*(future|pending).*", "", str(x)))


def signals_to_leave(marks, folder):
    """Nodes whose signal started in 2024 or later or has no recorded year (signal_marks.py; register v64, v65)."""
    z = pd.read_parquet(marks)
    full = (Path(folder) / "attributes" / "node_city_attr.parquet").exists()
    z = z[(z.graph == ("full" if full else "osm")) & (z.node_eid >= 0)]
    return set(z.node_eid[z.node_mark != "before 2024"].astype(int))


def shows_slow_street(k):
    """An access rule that leaves a Slow Street in the deciding run: one that limits use, bars travel in both directions,
    designates the street for bicycles or walking, or allows walking (register v68, v70, v71). One-way rules and weight limits stay."""
    w = k.get("when") or {}
    if k.get("access_type") == "allowed" and w.get("mode") == ["foot"]:
        return True
    if k.get("access_type") == "designated":
        return bool({"bicycle", "foot"} & set(w.get("mode") or []))
    return bool(w.get("using")) or (k.get("access_type") == "denied" and not w.get("heading") and not w.get("vehicle"))


def without_iv(x):
    return [c for c in x if c != "IV"]


def policy_enacted(s):
    """Who enacted a curb policy, and when."""
    who, day = [], []
    for x in s:
        x = str(x) if pd.notna(x) else ""
        m = DAY.search(x)
        day.append(None if not m else m.group(1) or f"{m.group(4)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}")
        who.append(DAY.sub("", x).strip(" ,") or None)
    return {"by": ("cat", who), "date": ("date", day)}


def no_area(x):
    """A residential permit category without the permit area's letter or name, which is a location code."""
    return re.sub(r"(?i)^(residential permit)\b.*", r"\1", x) if isinstance(x, str) else x


def policy_sub_category(s):
    return {"name": ("cat", [no_area(x) if pd.notna(x) else None for x in s])}


def not_in_uko(s):
    """Fields of the SFMTA Digital Curb that have no UKO property (relations/digitalcurb.py)."""
    j = [json.loads(x) if isinstance(x, str) and x else {} for x in s]
    out = {}
    for k in sorted({k for d in j for k in d}):
        v = [None if d.get(k) in (None, "", "NONE") else d[k] for d in j]
        v = [no_area(x) for x in v]
        out[k] = ("num" if k in ("rate", "no_return") else "multi" if k == "weeks_of_month" else "cat", v)
    return out


# Parts of a mixed field that are not read, for the manifest.
NOT_READ = {"lts_inputs": {"speed_mph": "repeats speed_limit_mph or city_speed_limit_mph; carried limits dated 2024-2025", "road_class": "repeats road_classification", "note": "text"},
            "access_restrictions": {"between": "only whether a rule covers part of the segment, not where"}, "aps": {"(rest)": "names the project and the device: text"}}
SPLIT = {"lts_inputs": lts_inputs, "access_restrictions": access_restrictions, "direction": direction, "aps": aps, "policyEnactedBy": policy_enacted, "policy_sub_category": policy_sub_category, "not_in_uko": not_in_uko}


class Block:
    """Inputs of one node type: a float matrix, category codes (0 = missing) with their value lists, and list members."""
    def __init__(self, rows):
        self.rows, self.num, self.names, self.cat, self.vocab, self.multi = rows, [], [], {}, {}, {}

    def add(self, name, act, s, rec):
        s = pd.Series(s).reset_index(drop=True)
        assert len(s) == self.rows, name
        rec["missing"] = round(float(s.isna().mean()), 4) if len(s) else None
        if act in ("num", "clock", "date", "raw"):
            if act == "date":
                v, rec["removed_inside_2024_2025"], rec["placeholder_dates"] = ages(s, name)
                v = v / 10
            else:
                v = numbers(s, name) if act in ("num", "raw") else hours(s, name) / 24
            self.num += [v.astype(np.float32) if act != "num" else slog(v), np.isnan(v).astype(np.float32)]
            self.num[-2] = np.nan_to_num(self.num[-2])
            self.names += [name, name + "?"]
        elif act == "bool":
            m = {True: 1.0, False: 0.0, "true": 1.0, "false": 0.0, "t": 1.0, "f": 0.0, 1: 1.0, 0: 0.0}
            v = np.array([np.nan if pd.isna(x) else m[x.lower() if isinstance(x, str) else x] for x in s], np.float64)
            self.num += [np.nan_to_num(v).astype(np.float32), np.isnan(v).astype(np.float32)]
            self.names += [name, name + "?"]
        elif act == "cat":
            c = pd.Categorical(s.astype("string"))
            self.cat[name], self.vocab[name] = (c.codes + 1).astype(np.int32), [None, *c.categories.tolist()]
            rec["values"] = len(c.categories)
        elif act == "multi":
            parts = [[] if pd.isna(x) else [y.strip() for y in str(x).strip("[]").replace('"', "").replace(",", ";").split(";") if y.strip()] for x in s]
            voc = sorted({y for p in parts for y in p})
            ix = {y: i for i, y in enumerate(voc)}
            m = np.zeros((self.rows, len(voc)), np.float32)
            for i, p in enumerate(parts):
                m[i, [ix[y] for y in p]] = 1
            self.multi[name], self.vocab[name] = m, voc
            rec["values"] = len(voc)
        else:
            raise ValueError(f"{name}: unknown action {act}")

    def done(self):
        x = np.stack(self.num, 1) if self.num else np.zeros((self.rows, 0), np.float32)
        self.num = np.concatenate([x, *self.multi.values()], 1)
        self.names += [f"{k}={v}" for k in self.multi for v in self.vocab[k]]
        return self


class GKG:
    def __init__(self, folder, drop_signals=None, crash_marks=None, profile=False):
        if drop_signals is None and not profile:
            raise ValueError("name the signals that leave (signals_to_leave); register v64 and v65 remove them from every run")
        self.dir, self.profile, self.unlisted, self.ways_out = Path(folder), profile, {}, set()
        crash_following = crash_marks is None
        self.marked = None if crash_following else pd.read_parquet(crash_marks).set_index("urn")
        self.man = {"export": str(folder), "crash_following": crash_following, "fields": {}, "entities_left_out": {}, "edges": {}, "unlisted": self.unlisted}
        self.props = {k: dict(v) for k, v in F.PROPS.items()}
        t = pq.read_table(self.dir / "nodes.parquet").to_pandas()
        self.aux = pq.read_table(self.dir / "aux_entities.parquet").to_pandas()
        gone = self._leave(crash_following, t)
        t = t[~t.eid.isin(gone)].reset_index(drop=True)
        self.aux = self.aux[~self.aux.eid.isin(gone)].reset_index(drop=True)
        self.eid, self.urn, self.N = t.eid.to_numpy(np.int64), t.urn, len(t)
        self.gone = gone
        self.lookup = np.full(int(max(self.eid.max(), max(gone, default=0))) + 1, -1, np.int32)
        self.lookup[self.eid] = np.arange(self.N, dtype=np.int32)
        if len(np.unique(self.eid)) != self.N:
            raise ValueError("nodes.parquet repeats an entity")
        self.xy = np.full((self.N, 2), np.nan)
        self.shape = np.zeros((self.N, 8), np.float32)
        self._types(t)
        self.block = {}
        self.drop = {int(x) for x in drop_signals or ()}
        self._tables()
        self._aux()
        ind = np.flatnonzero(pd.Series(self.kind).astype(str).str.endswith("_individual").to_numpy())
        self._fill("nodes", ind, pd.DataFrame({"individual": self.urn.to_numpy(object)[ind]}), {"individual": "cat"})
        self._values()
        for i, name in enumerate(self.type_names):
            if name not in self.block:
                self.block[name] = Block(int((self.ntype == i).sum())).done()
                self.man["fields"].setdefault(name, {})["(none)"] = {"action": "class only"}
        self._edges(self.drop)
        if self.unlisted and not profile:
            raise ValueError("fields without an entry in fields.py: " + json.dumps(self.unlisted)[:3000])

    # ---------------------------------------------------------------- entities that leave
    def _leave(self, crash_following, t):
        a, out = self.aux, {}
        p = lambda kind: (lambda d: (d.eid.to_numpy(), pd.DataFrame([json.loads(x) if isinstance(x, str) else {} for x in d.props])))(a[a.kind == kind])
        e, q = p("countermeasure")
        if len(e):
            d = pd.to_datetime(q.get("installDate"), errors="coerce", utc=True, format="ISO8601")
            st = q.get("countermeasureStatus", pd.Series("", index=q.index)).astype("string").str.lower().fillna("")
            ok = (d < W0) & (d >= D0) & ~st.str.contains("|".join(NOT_INSTALLED))
            out["countermeasure: not known to be installed before 2024 (register v44)"] = set(e[~ok.to_numpy(bool)].tolist())
            if not crash_following:
                out["countermeasure: follows past crashes (N7)"] = set(e[ok.to_numpy(bool)].tolist())
        e, q = p("work_zone")
        if len(e):
            d = pd.to_datetime(q.get("workZoneEnd"), errors="coerce", utc=True, format="ISO8601")
            out["work zone: not known to have ended before 2024 (register v44)"] = set(e[~(d < W0).to_numpy(bool)].tolist())
        if self.marked is not None:
            w = self.marked.index[self.marked.cycleway]
            ways = self.ways_out = set(t.eid[t.urn.isin(w)].tolist())
            out["cycleway beside a protected lane that left (register v68)"] = ways
            lone = self._lone_nodes(ways)
            out["walkway node left with no way by those cycleways (register v70)"] = lone
            points = self._points_at(lone)
            out["access point of such a node (register v71)"] = points
            see = [pq.read_table(f, columns=["eid", "feature_eid"]).to_pandas() for f in sorted((self.dir / "values").glob("*.parquet"))]
            out["observation of such a cycleway or node"] = set().union(*(set(d.eid[d.feature_eid.isin(ways | lone | points)].tolist()) for d in see))
        self.man["entities_left_out"] = {k: len(v) for k, v in out.items()}
        return set().union(*out.values()) if out else set()

    # ---------------------------------------------------------------- types
    def _types(self, t):
        kind = t.src.astype(object).to_numpy().copy()
        self.table_of = {}
        for f in sorted((self.dir / "attributes").glob("*.parquet")):
            if "eid" in pq.read_schema(f).names:
                i = self.at(pq.read_table(f, columns=["eid"])["eid"].to_numpy())
                kind[i[i >= 0]] = f.stem                                # an entity that left has no place (-1)
        kind[self.at(self.aux.eid.to_numpy())] = "aux:" + self.aux.kind.to_numpy(object)
        for f in sorted((self.dir / "values").glob("*.parquet")):
            i = self.at(pq.read_table(f, columns=["eid"])["eid"].to_numpy())
            kind[i[i >= 0]] = "value:" + f.stem
        self.kind = kind
        c = pd.Categorical(t.uko_class.astype(str).to_numpy(object) + " @ " + kind.astype(str))
        self.ntype, self.type_names = c.codes.astype(np.int16), c.categories.tolist()
        self.row = np.zeros(self.N, np.int32)                            # position of each entity inside its type
        for i in range(len(self.type_names)):
            m = np.flatnonzero(self.ntype == i)
            self.row[m] = np.arange(len(m), dtype=np.int32)

    def at(self, eid):
        eid = np.asarray(eid, np.int64)
        ok = (eid >= 0) & (eid < len(self.lookup))
        i = np.where(ok, self.lookup[np.where(ok, eid, 0)], -1)
        lost = [int(e) for e in eid[i < 0] if int(e) not in self.gone]
        if lost:
            raise ValueError(f"{len(lost)} rows name an entity that nodes.parquet does not hold, for example {lost[0]}")
        return i

    # ---------------------------------------------------------------- inputs
    def rule(self, where, columns, listed):
        for c in columns:
            if c not in listed:
                self.unlisted.setdefault(where, []).append(c)
        return [c for c in columns if c in listed]

    def _fill(self, where, idx, df, spec):
        """Split rows by node type and add each field to its type's inputs."""
        cols = self.rule(where, df.columns, spec)
        for ti in np.unique(self.ntype[idx]):
            name, sel = self.type_names[ti], np.flatnonzero(self.ntype[idx] == ti)
            n = int((self.ntype == ti).sum())
            r = self.row[idx[sel]]
            if len(np.unique(r)) != len(r):
                raise ValueError(f"{where}: two rows for one entity")
            b = self.block.setdefault(name, Block(n))
            rec = self.man["fields"].setdefault(name, {})
            for c in cols:
                act, key = spec[c], c if c not in rec else f"{where}.{c}"
                rec[key] = {"from": where, "action": act}
                if act in F.LEFT_OUT or act == F.E:
                    continue
                if act != "geom" and not df[c].iloc[sel].notna().any():
                    rec[key]["note"] = "empty in this export"
                    continue
                full = pd.Series(df[c].iloc[sel].array, index=r).reindex(np.arange(n))
                if act == "geom":
                    self._geom(idx[sel], df[c].to_numpy(object)[sel])
                elif act == "each":
                    rec[key]["parts_not_read"] = NOT_READ.get(c, {})
                    for k, (a, v) in SPLIT[c](full).items():
                        rec[f"{key}.{k}"] = {"from": where, "action": a}
                        b.add(f"{key}.{k}", a, v, rec[f"{key}.{k}"])
                else:
                    b.add(key, act, full, rec[key])

    def _tables(self):
        A = self.dir / "attributes"
        have = {f.stem for f in A.glob("*.parquet")}
        if have - set(F.TABLES):
            self.unlisted["(tables)"] = sorted(have - set(F.TABLES))
        self.links = []
        by_urn = None
        for name in sorted(have & set(F.TABLES)):
            df, spec = pq.read_table(A / f"{name}.parquet").to_pandas(), F.TABLES[name]
            if self.drop and name in ("node_city_attr", "signal_place"):
                d = df.node_eid.isin(self.drop).to_numpy(bool)
                self.man.setdefault("signal_rows_left_out", {})[name] = int(d.sum())
                df = df[~d].reset_index(drop=True)
            if name == "node_city_attr":
                for c in {"ped_signal", "rlcam"} & set(df.columns):
                    wait = df[c].notna()
                    df[c] = not_yet(df[c])
                    if c == "ped_signal":
                        df.loc[wait & df[c].isna(), c] = "NONE"
                if self.marked is not None and "rlcam" in df:
                    self.man.setdefault("deciding_run", {})["red_light_cameras_left_out"] = int(df.rlcam.notna().sum())
                    df["rlcam"] = None
            if name == "pedestrian_node" and self.ways_out:
                df = self._degree_out(df)
            if name == "segment_city_attr" and self.marked is not None:
                df = self._city_out(df)
            if name == "road_segment" and "lts_inputs" in df:
                city = pq.read_table(A / "segment_city_attr.parquet").to_pandas() if "segment_city_attr" in have else None
                hit = np.zeros(len(df), bool)
                if self.marked is not None:
                    df, hit = self._road_out(df)
                    city = self._city_out(city) if city is not None else None
                df = self._stress(df, city, hit)
            if F.E in spec.values():
                by_urn = by_urn if by_urn is not None else pd.Series(np.arange(self.N), index=self.urn.to_numpy(object))
                self._ends(name, df, by_urn)
            if "eid" in df.columns:
                i = self.at(df.eid.to_numpy())
                self._fill(name, i[i >= 0], df[i >= 0], spec)
                continue
            if name in F.CITY_JOIN:
                i = self.at(df[F.CITY_JOIN[name][0]].to_numpy())
                self._fill(name, i[i >= 0], df[i >= 0], spec)
                continue
            by_urn = by_urn if by_urn is not None else pd.Series(np.arange(self.N), index=self.urn.to_numpy(object))
            u = lambda c: by_urn.reindex(df[c]).to_numpy()
            self.rule(name, df.columns, spec)
            note = {c: {"from": name, "action": spec[c]} for c in df.columns if c in spec}
            if name == "osm_crosswalk":
                for c in ("seg_from_frac", "seg_to_frac"):
                    note[c]["enters_as"] = "per segment: number of OpenStreetMap ways, summed length share and longest share"
            if name == "transit_stop_time":
                urn = [f"urn:urban-kg:StopTime:gtfs:{uuid.uuid5(URN_NS, '|'.join(['StopTime', str(a), str(b), str(int(c)), str(d)]))}"
                       for a, b, c, d in zip(df.feed_id, df.trip_id, df.stop_sequence, df.stop_urn)]
                i = by_urn.reindex(urn).to_numpy()
                self.man["stop_times"] = {"rows": len(df), "matched_to_an_entity": int((~np.isnan(i)).sum())}
                ok = ~np.isnan(i) & ~pd.Series(urn).duplicated().to_numpy()
                self._fill(name, i[ok].astype(np.int64), df[ok], spec)
            elif name == "osm_crosswalk":
                w = (df.seg_to_frac - df.seg_from_frac).clip(lower=0)
                g = pd.DataFrame({"i": u("segment_urn"), "w": w}).dropna().groupby("i").w.agg(["size", "sum", "max"])
                self._fill(name, g.index.to_numpy(np.int64), pd.DataFrame({"osm_ways": g["size"].to_numpy(), "osm_covered": g["sum"].to_numpy(), "osm_longest": g["max"].to_numpy()}),
                           {"osm_ways": "num", "osm_covered": "num", "osm_longest": "num"})
                self.man["fields"]["(link) osm_crosswalk"] = note
            elif name in ("place_building", "stop_road"):
                a, b = ("place_urn", "building_urn") if name == "place_building" else ("segment_urn", "stop_urn")
                s, o = u(a), u(b)
                ok = ~np.isnan(s) & ~np.isnan(o)
                self.links.append((f"table:{name}", s[ok].astype(np.int64), o[ok].astype(np.int64), {} if name == "place_building" else {"distance_m": df.distance_m.to_numpy(float)[ok]}))
                self.man["fields"][f"(link) {name}"] = {**note, "(rows)": {"rows": len(df), "matched": int(ok.sum())}}
            elif name == "signal_place":
                d = df[df.node_eid.notna()]
                g = d.groupby(d.node_eid.astype("int64")).agg(points=("points", "sum"), node_m=("node_m", "min"))
                i = self.at(g.index.to_numpy())
                self._fill(name, i[i >= 0], g.reset_index(drop=True)[i >= 0], {"points": "num", "node_m": "num"})
                self.man["fields"]["(link) signal_place"] = note

    def _ways_lost(self, ways):
        """How many of its ways each walkway node loses with the given cycleways, by urn."""
        f = self.dir / "attributes" / "pedestrian_edge.parquet"
        if not ways or not f.exists():
            return pd.Series(dtype=int)
        e = pq.read_table(f, columns=["eid", "from_node", "to_node"]).to_pandas()
        e = e[e.eid.isin(ways)]
        return pd.concat([e.from_node, e.to_node]).value_counts()

    def _lone_nodes(self, ways):
        less = self._ways_lost(ways)
        if not len(less):
            return set()
        n = pq.read_table(self.dir / "attributes" / "pedestrian_node.parquet", columns=["eid", "urn", "degree"]).to_pandas()
        lost = n.urn.map(less).fillna(0)
        return set(n.eid[(lost > 0) & (pd.to_numeric(n.degree) <= lost)].tolist())

    def _points_at(self, nodes):
        """Access points whose walkway node leaves: each joins one intersection to one walkway node."""
        f = self.dir / "attributes" / "access_point.parquet"
        if not nodes or not f.exists():
            return set()
        n = pq.read_table(self.dir / "attributes" / "pedestrian_node.parquet", columns=["eid", "urn"]).to_pandas()
        a = pq.read_table(f, columns=["eid", "pedestrian_node"]).to_pandas()
        return set(a.eid[a.pedestrian_node.isin(n.urn[n.eid.isin(nodes)])].tolist())

    def _degree_out(self, n):
        """The number of ways at each walkway node, without the cycleways that left."""
        less = n.urn.map(self._ways_lost(self.ways_out)).fillna(0)
        n = n.copy()
        n["degree"] = pd.to_numeric(n.degree) - less
        if (n.degree < 0).any():
            raise ValueError("a walkway node has fewer ways than the cycleways that left it")
        self.man.setdefault("deciding_run", {})["walkway_nodes"] = {"lost a way": int((less > 0).sum()), "left with no way, removed": int(((less > 0) & (n.degree == 0)).sum())}
        return n

    def _marks(self, eid):
        """Marks of crash_marks.py for each segment."""
        i = self.at(eid)
        if (i < 0).any():
            raise ValueError(f"{int((i < 0).sum())} segments have left the graph; their marks cannot be read")
        m = self.marked.reindex(self.urn.to_numpy(object)[i])
        if m.speed20.isna().any():
            raise ValueError(f"{int(m.speed20.isna().sum())} segments are not in the crash-following marks")
        return {k: m[k].to_numpy(bool) for k in ("speed20", "lane_out", "iv_out", "slow")}

    def _city_out(self, c):
        """The city's street fields without its 20 mph limits and without the protected lanes that leave."""
        m = self._marks(c.seg_eid)
        slow, lane = m["speed20"], m["lane_out"]
        c = c.copy()
        c.loc[slow, ["city_speed_limit_mph", "speed_limit_mtab_date"]] = None
        c.loc[lane, "bikeway_classes"] = c.bikeway_classes[lane].map(lambda x: ";".join(without_iv(x.split(";"))) or None)
        c.loc[lane, "bikeway_install_date"] = None
        self.man.setdefault("deciding_run", {})["city_segments"] = {"20 mph limits": int(slow.sum()), "protected lanes": int(lane.sum())}
        return c

    def _road_out(self, r):
        """OpenStreetMap's tags: every 20 mph tag, 15 mph tags and access rules on Slow Streets, and protected lanes unless
        the city dates one before 2019. A removed speed falls back to the builder's own rule (stage 5: 15 mph in an alley, 25
        on residential streets, else the class median already in the export). Returns the table and the rows it touched."""
        m = self._marks(r.eid)
        r = r.reset_index(drop=True).copy()
        v = pd.to_numeric(r.speed_limit_value, errors="coerce")
        mph = np.where(r.speed_limit_unit == "km/h", np.round(v / 1.609344), v)
        t15 = m["slow"] & (mph == 15)
        tag = (mph == 20) | t15
        cls = r.road_classification
        med = r[r.speed_limit_source == "class_median"].groupby("road_classification").speed_limit_mph.agg(["min", "max"])
        if (med["min"] != med["max"]).any():
            raise ValueError("a road class has two median speeds")
        alley = (r.subclass == "alley").to_numpy(bool) if "subclass" in r else np.zeros(len(r), bool)
        stat = alley | cls.isin(["residential", "living_street"]).to_numpy(bool)
        new = np.where(alley, 15.0, np.where(stat, 25.0, cls.map(med["min"]).astype(float)))
        src = np.where(stat, "statutory", np.where(np.isnan(new), "none", "class_median"))
        r.loc[tag, ["speed_limit_value", "speed_limit_unit"]] = None
        r.loc[tag, "speed_limit_mph"], r.loc[tag, "speed_limit_source"] = new[tag], src[tag]
        cut, acc = np.zeros(len(r), bool), np.zeros(len(r), bool)
        for i in np.flatnonzero(m["iv_out"]):
            j = json.loads(r.lts_inputs[i]) if isinstance(r.lts_inputs[i], str) and r.lts_inputs[i] else {}
            if "IV" in (j.get("bikeway") or []):
                j["bikeway"], cut[i] = without_iv(j["bikeway"]), True
                r.at[i, "lts_inputs"] = json.dumps(j)
        for i in np.flatnonzero(m["slow"]):
            old = r.access_restrictions[i] if "access_restrictions" in r else None
            x = json.loads(old) if isinstance(old, str) and old else []
            y = [k for k in x if not shows_slow_street(k)]
            if len(y) < len(x):
                r.at[i, "access_restrictions"], acc[i] = (json.dumps(y) if y else None), True
        km = lambda z: round(float(r.length_m[z].sum() / 1000), 2) if "length_m" in r else None
        self.man.setdefault("deciding_run", {})["road_tags"] = {k: [int(z.sum()), km(z)] for k, z in (
            ("20 mph tags", (mph == 20)), ("15 mph tags on Slow Streets", t15), ("protected-lane tags", cut), ("Slow Streets with an access rule", acc))}
        return r, tag | cut | m["speed20"] | m["lane_out"]

    def _stress(self, r, city, changed):
        """Level of traffic stress from the speed and bikeway values that survive the time rule and, in the deciding run, the
        crash-following rule. Rows that neither rule touches must keep the export's own value, or the load stops."""
        c = pd.DataFrame(index=r.eid) if city is None else city.drop_duplicates("seg_eid").set_index("seg_eid").reindex(r.eid)
        col = lambda k: c[k].reset_index(drop=True) if k in c else pd.Series(None, index=r.index, dtype=object)
        y = lambda k: col(k).astype("string").str[:4].isin(["2024", "2025"]).fillna(False).to_numpy(bool)
        touched = y("speed_limit_mtab_date") | y("bikeway_install_date") | changed
        speed = pd.to_numeric(col("city_speed_limit_mph"), errors="coerce").fillna(r.speed_limit_mph.reset_index(drop=True).astype(float))
        bike, out, bad = col("bikeway_classes"), [], 0
        old = [tuple(None if pd.isna(v) else int(v) for v in t) for t in zip(r.level_of_traffic_stress, r.lts_low, r.lts_high)]
        for i, x in enumerate(r.lts_inputs):
            if not isinstance(x, str) or not x:
                out.append((*old[i], None))
                continue
            j = json.loads(x)
            if city is not None:
                j["bikeway"] = bike[i].split(";") if isinstance(bike[i], str) and bike[i] else []
            j["lanes_source"] = j.get("lanes_source")
            v = lts_row(j, j.get("road_class"), speed[i], True, True, True)
            bad += (not touched[i]) and tuple(v[:3]) != old[i]
            out.append(v)
        if bad:
            raise ValueError(f"traffic stress: {bad} segments that no rule touches do not reproduce the export's value")
        self.man["traffic_stress"] = {"segments_touched": int(touched.sum()), "stress_changed": int(sum(tuple(v[:3]) != o for v, o in zip(out, old)))}
        r = r.copy()
        for k, n in enumerate(("level_of_traffic_stress", "lts_low", "lts_high")):
            r[n] = pd.array([v[k] for v in out], dtype="Int16")
        r["lts_inputs"] = [v[3] for v in out]
        return r

    def _ends(self, name, df, by_urn):
        """Edges from the two end columns of a street, walkway or rail segment."""
        i = self.at(df.eid.to_numpy())
        if name == "rail_segment":                                      # connectors are not entities: join the segments that share one
            e = pd.concat([pd.DataFrame({"i": i, "c": df[k]}) for k in ("from_connector", "to_connector")]).dropna().drop_duplicates()
            p = e.merge(e, on="c")
            p = p[(p.i_x < p.i_y) & (p.i_x >= 0)].drop_duplicates(["i_x", "i_y"])
            self.links.append(("table:rail_segment.shared_connector", p.i_x.to_numpy(np.int64), p.i_y.to_numpy(np.int64), {}))
            return
        for k in ("from_node", "to_node"):
            if k not in df:
                continue
            o = by_urn.reindex(df[k]).to_numpy()
            ok = ~np.isnan(o) & (i >= 0)
            self.links.append((f"table:{name}.{k}", i[ok].astype(np.int64), o[ok].astype(np.int64), {}))
            self.man.setdefault("ends", {})[f"{name}.{k}"] = {"filled": int(df[k].notna().sum()), "matched": int(ok.sum())}

    def _aux(self):
        for kind, d in self.aux.groupby("kind", sort=True):
            i = self.at(d.eid.to_numpy())
            self._geom(i, d.geom_wkb_hex.to_numpy(object))
            if kind not in self.props:
                self.unlisted.setdefault("(aux kinds)", []).append(kind)
                continue
            p = pd.DataFrame([json.loads(x) if isinstance(x, str) else {} for x in d.props])
            for c in p.columns:                                           # lists arrive as JSON arrays
                p[c] = [";".join(map(str, x)) if isinstance(x, list) else json.dumps(x) if isinstance(x, dict) else x for x in p[c]]
            if self.profile:
                for c in [c for c in p.columns if c not in self.props[kind]]:
                    s = p[c].dropna().astype(str)
                    self.man.setdefault("profile", {}).setdefault(kind, {})[c] = {"filled": len(s), "distinct": int(s.nunique()), "mean_length": round(float(s.str.len().mean()), 1),
                                                                                 "numbers": round(float(pd.to_numeric(s, errors="coerce").notna().mean()), 3)}
            if len(p.columns):
                self._fill("aux:" + kind, i, p, self.props[kind])
        self.man["aux_columns_left_out"] = {"name": "text", "props": "read key by key", "kind, uko_class": "the node type"}

    def _values(self):
        for f in sorted((self.dir / "values").glob("*.parquet")):
            d = pq.read_table(f).to_pandas()
            i = self.at(d.eid.to_numpy())
            d, i = d[i >= 0].reset_index(drop=True), i[i >= 0]
            if d.get("crash_derived", pd.Series(False, index=d.index)).fillna(False).astype(str).str.lower().isin(["true", "t", "1"]).any():
                raise ValueError(f"{f.name} holds a crash-derived value; the export should hold none")
            fe = d.feature_eid.fillna(-1).to_numpy(np.int64)
            j = np.where((fe >= 0) & (fe < len(self.lookup)), self.lookup[np.clip(fe, 0, len(self.lookup) - 1)], -1)
            self.xy[i[j >= 0]] = self.xy[j[j >= 0]]
            self._fill("value:" + f.stem, i, d, F.VALUES)
        for b in self.block.values():
            b.done()

    def _geom(self, idx, hexes):
        import shapely
        from pyproj import Transformer
        ok = pd.notna(hexes)
        idx, g = idx[ok], shapely.from_wkb(np.asarray(hexes[ok], object))
        if not len(g):
            return
        tr = Transformer.from_crs(4326, 3310, always_xy=True)
        g = shapely.transform(g, lambda a: np.c_[tr.transform(a[:, 0], a[:, 1])])
        c, b, k = shapely.centroid(g), shapely.bounds(g), shapely.get_type_id(g)
        self.xy[idx] = np.c_[shapely.get_x(c), shapely.get_y(c)]
        w, h = b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]
        th, line = np.arctan2(h, w), np.flatnonzero(k == 1)               # a line's own direction; for others the bounding box
        a, z = shapely.get_point(g[line], 0), shapely.get_point(g[line], -1)
        th[line] = np.arctan2(shapely.get_y(z) - shapely.get_y(a), shapely.get_x(z) - shapely.get_x(a))
        self.shape[idx] = np.c_[slog(shapely.length(g)) / 8, slog(shapely.area(g)) / 10, np.sin(2 * th), np.cos(2 * th), slog(shapely.get_num_coordinates(g)) / 5,
                                k == 0, np.isin(k, [1, 5]), np.isin(k, [3, 6])]

    # ---------------------------------------------------------------- edges
    def _edges(self, drop_signals):
        self.rel = {}
        files = [(f, f.stem) for f in sorted((self.dir / "edges").glob("*.parquet"))]
        if (self.dir / "distances.parquet").exists():
            files.append((self.dir / "distances.parquet", "rel_074_uko_hasDistanceMeasurement"))
        for f, name in files:
            t = pq.read_table(f)
            cols = self.rule(f.name, t.column_names, F.EDGES)
            s, o = self.at(t["subj"].to_numpy()), self.at(t["obj" if "obj" in t.column_names else "target"].to_numpy())
            ok = (s >= 0) & (o >= 0)
            rec = {"in_export": t.num_rows}
            if "hasControlType" in name and drop_signals:
                d = np.isin(t["subj"].to_numpy(), list(drop_signals))
                ok &= ~d
                rec["signals_left_out"] = int(d.sum())
            if "bikewayClass" in name and self.marked is not None:
                sub = t["subj"].to_numpy()
                lane = np.zeros(len(sub), bool)
                lane[s >= 0] = self._marks(sub[s >= 0])["lane_out"]
                d = lane & (self.urn.reindex(np.where(o >= 0, o, 0)).astype(str).str.endswith("BIKEWAY_CLASS_IV").to_numpy() & (o >= 0))
                ok &= ~d
                rec["protected_lanes_left_out"] = int(d.sum())
            val, flag = {}, {}
            for c in cols:
                act = F.EDGES[c]
                x = t[c].to_pandas()[ok].reset_index(drop=True)
                if act == "num" and x.notna().any():
                    v = x.to_numpy(np.float64, na_value=np.nan)
                    val[c], flag[c + "?"] = slog(v), np.isnan(v)
                elif act in ("cat", "bool") and x.nunique() > 1:
                    for z in sorted(x.dropna().unique()):
                        flag[f"{c}={z}"] = (x == z).fillna(False).to_numpy(bool)
            self._relation(name, s[ok], o[ok], val, flag, rec)
        for name, s, o, val in self.links:
            self._relation(name, s, o, {c: slog(x) for c, x in val.items()}, {c + "?": np.isnan(x) for c, x in val.items()}, {"in_export": len(s)})

    def _relation(self, name, s, o, val, flag, rec):
        """x holds the numbers of each edge, f its yes/no marks (one byte each)."""
        rec["read"], rec["edge_inputs"], rec["numbers"] = len(s), [*val, *flag], len(val)      # the first `numbers` names are x, the rest f
        self.man["edges"][name] = rec
        if not len(s):
            return
        x = np.stack(list(val.values()), 1).astype(np.float32) if val else np.zeros((len(s), 0), np.float32)
        y = np.stack(list(flag.values()), 1).astype(np.uint8) if flag else np.zeros((len(s), 0), np.uint8)
        for way, a, b in (("fwd", s, o), ("rev", o, s)):                 # messages run from a to b
            k = np.argsort(b, kind="stable")
            dst, start = np.unique(b[k], return_index=True)
            self.rel[f"{name}:{way}"] = {"dst": dst.astype(np.int32), "indptr": np.r_[start, len(b)].astype(np.int64), "src": a[k].astype(np.int32), "x": x[k], "f": y[k]}

    def manifest(self):
        m = self.man
        m["entities"], m["types"] = self.N, {n: {"entities": int(c), "numbers": int(self.block[n].num.shape[1]), "categories": {k: len(v) - 1 for k, v in self.block[n].vocab.items() if k in self.block[n].cat}}
                                             for n, c in zip(self.type_names, np.bincount(self.ntype, minlength=len(self.type_names)))}
        by = {}
        for t, d in m["fields"].items():
            for c, r in d.items():
                if r.get("action") in F.LEFT_OUT:
                    by.setdefault(r["action"], set()).add(f"{r['from']}.{c.split('.')[-1]}")
        m["left_out_by_rule"] = {k: sorted(v) for k, v in sorted(by.items())}
        m["shape_inputs"] = "G.shape: length, area, direction (sine, cosine), number of points, point, line, area; every type with a geometry"
        m["with_position"] = int(np.isfinite(self.xy[:, 0]).sum())
        return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--signal-marks", help="signal_marks.py output; the signals to leave are read from it")
    ap.add_argument("--deciding", help="crash_marks.py output: load the graph of the deciding run")
    ap.add_argument("--profile", action="store_true", help="list fields without an entry instead of stopping")
    a = ap.parse_args()
    t0 = time.time()
    g = GKG(a.export, signals_to_leave(a.signal_marks, a.export) if a.signal_marks else None, a.deciding, profile=a.profile)
    m = g.manifest()
    m["seconds"] = round(time.time() - t0, 1)
    Path(a.manifest).write_text(json.dumps(m, indent=1, default=str))
    print(json.dumps({"entities": g.N, "types": len(g.type_names), "relations": len(g.rel) // 2, "edges": int(sum(len(r["src"]) for r in g.rel.values()) // 2),
                      "unlisted": g.unlisted, "left_out": m["entities_left_out"], "seconds": m["seconds"]}))
