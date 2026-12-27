"""Installation-year marks for traffic signals (register v64, R1). They are used ONLY to decide which signals leave a run.

The marks stay in their own file and never enter the Low graph, because the years come from the city (DataSF Traffic Signals,
ybh5-27n2, field startyear: "Year equipment (traffic signal) began operation if known").

  python -I signal_marks.py <dir with thin_low.py> <teacher export> <common export> <sf-osm.geojsonseq> <signals.json> <out.parquet>

One row per marked intersection and graph. mark: "before 2024", "2024 on" or "no year" (register v64: signals installed
from 2024 on leave every run). An intersection takes the latest year among its signals; if any of them lacks a year, the
mark is "no year". The city file gives no reason for a signal, so no signal can be marked as crash-warranted.
  full  the city row behind each edge, by its street-centerline number (CNN)
  osm   every OpenStreetMap signalized place of the extract, before thinning; year of the nearest operating city signal
        within 50 m; pending = the nearest city signal of any status within 50 m was pending or future in the file
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, sys.argv[1])
import thin_low as T  # noqa: E402

ON = ("SIGNAL", "SIGNAL (CONTRACTOR MAINTAINED)", "CALTRANS")          # the types the full graph loads
ALSO = ("CALTRANS - HAWK", "CALTRANS (BY CONTRACTOR CONSORTIUM GLC)")  # signals too; used only to find a year for an OSM signal
teacher, common, osm, sig, out = sys.argv[2:7]


def year(v):
    y = pd.to_numeric(str(v)[:4], errors="coerce")
    return float(y) if 1900 <= y <= 2030 else np.nan


def mark(y, missing):
    return "no year" if missing or y != y else "2024 on" if y >= 2024 else "before 2024"


rows = []
for r in json.load(open(sig)):
    p = r.get("shape") or {}
    if p:
        ll = p["coordinates"] if "coordinates" in p else (float(p["longitude"]), float(p["latitude"]))
        rows.append((str(r.get("cnn")), r.get("type") or "", year(r.get("startyear")), *T.T5070.transform(*ll)))
c = pd.DataFrame(rows, columns=["cnn", "type", "year", "x", "y"])
core = pd.read_parquet(f"{teacher}/attributes/intersection_node.parquet", columns=["eid", "in_core"]).set_index("eid").in_core
a = pd.read_parquet(f"{teacher}/attributes/node_city_attr.parquet", columns=["node_eid", "cnn"])
by = c[c.type.isin(ON)].groupby("cnn").year.agg(["max", lambda s: s.isna().any()])
full = a.assign(cnn=a.cnn.astype(str)).join(by.set_axis(["year", "missing"], axis=1), on="cnn")
full["missing"] = full.missing.fillna(True).astype(bool)
full = full.assign(graph="full", in_core=full.node_eid.map(core), pending=False, osm_place_id=pd.NA)

s = T.read_signals(osm)
n = pd.read_parquet(f"{common}/attributes/intersection_node.parquet")
row, _, inc = T.signal_nodes(s, n)
xy = s[["x", "y"]].to_numpy()
on, wait = c[c.type.isin(ON + ALSO)], c[c.type.str.contains("PENDING SIGNAL|FUTURE SIGNAL")]
d1, i1 = cKDTree(on[["x", "y"]]).query(xy)
d2, _ = cKDTree(wait[["x", "y"]]).query(xy)
s["year"] = np.where(d1 <= 50, on.year.to_numpy()[i1], np.nan)
s["pending"] = (d2 <= 50) & (d2 < d1)
s.loc[s.pending, "year"] = np.nan
o = pd.DataFrame({"graph": "osm", "node_eid": pd.array(np.where(row >= 0, n.eid.to_numpy()[row], -1), dtype="Int64"), "osm_place_id": s.id, "year": s.year,
                  "missing": s.year.isna(), "pending": s.pending, "in_core": inc})
z = pd.concat([full.drop(columns="cnn"), o], ignore_index=True)
z["mark"] = [mark(y, m) for y, m in zip(z.year, z.missing)]
z["osm_place_id"] = z.osm_place_id.astype("Int64")
node = z[z.node_eid >= 0].groupby(["graph", "node_eid"]).mark.agg(lambda v: "2024 on" if (v == "2024 on").any() else "no year" if (v == "no year").any() else "before 2024")
z["node_mark"] = [node.get((g, e)) for g, e in zip(z.graph, z.node_eid)]
z.to_parquet(out, index=False)
print("rows", len(z), "sha256", T.sha(out))
print(z[z.in_core.astype(bool)].groupby(["graph", "mark", "pending"]).size().to_string())
for g, k in z[z.in_core.astype(bool)].groupby("graph"):
    y = k.year.dropna()
    print(g, "core rows", len(k), "latest year", y.max(), "rows by year from 2018", y[y >= 2018].value_counts().sort_index().to_dict())
