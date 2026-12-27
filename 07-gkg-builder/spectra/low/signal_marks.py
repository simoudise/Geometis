"""Installation-year marks for traffic signals (register v64, R1). They are used ONLY to decide which signals leave a run.

The marks stay in their own file and never enter the Low graph, because the years come from the city (DataSF Traffic Signals,
ybh5-27n2, field startyear: "Year equipment (traffic signal) began operation if known").

  python -I signal_marks.py <dir with thin_low.py> <teacher export> <common export> <sf-osm.geojsonseq> <signals.json> <out.parquet>

One row per marked intersection and graph. mark: "before 2024", "2024 on" or "no year" (register v64: signals installed
from 2024 on leave every run). An intersection takes the latest year among its signals; if any of them lacks a year, the
mark is "no year". The city file's data date is May 28, 2024, and it still lists as pending some signals that were already
on, so DATED adds the start dates that the city's own web pages give. The city file gives no reason for a signal, so no signal can be marked as crash-warranted.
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
C65 = "https://www.sfmta.com/projects/contract-65-new-traffic-signals"
BLOG = "https://www.sfmta.com/blog/preparing-great-highway-changes-new-traffic-signals-and-safety-improvements-place"
# (street names in the city row, type of that row, first year of operation, date on the page, source; read December 27, 2026)
DATED = [
    (("KEZAR", "LINCOLN"), "SIGNAL", 2023, "2023-09-14", C65),
    (("ALEMANY", "LAWRENCE"), "PENDING SIGNAL", 2023, "2023-11-30", C65),
    (("09TH ST", "DIVISION"), "PENDING SIGNAL", 2024, "2024-01-11", C65),
    (("ALEMANY", "THERESA"), "PENDING SIGNAL", 2024, "2024-02-23", C65),
    (("LOOMIS", "OAKDALE"), "PENDING SIGNAL", 2024, "2024-12-05", C65),
    (("ALEMANY", "ROUSSEAU"), "PENDING SIGNAL", 2024, "2024-12-19", C65),
    (("39TH AVE", "SKYLINE", "SLOAT"), "PENDING SIGNAL", 2025, "2025-02-28", C65),
    (("41ST AVE", "LINCOLN"), "PENDING SIGNAL", 2025, "2025-02-19", BLOG),
]
# A new Caltrans signal that the city file does not hold: Skyline Boulevard at Great Highway Extension, on in January 2025 (BLOG).
# It is named by its OpenStreetMap place, 8 to 17 m from the junction (independent check, status jobs s639 to s641).
DATED_PLACES = {258289372: (2025, BLOG)}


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
        rows.append((str(r.get("cnn")), r.get("type") or "", year(r.get("startyear")), " / ".join(str(r.get(f"street{k}") or "") for k in (1, 2, 3, 4)).upper(),
                     *T.T5070.transform(*ll)))
c = pd.DataFrame(rows, columns=["cnn", "type", "year", "streets", "x", "y"])
c["dated"] = ""
for names, typ, y, _, src in DATED:
    m = (c.type == typ) & c.streets.map(lambda s, names=names: all(n in s for n in names))
    if m.sum() != 1:
        raise SystemExit(f"{names}: {m.sum()} rows in the city file, expected 1")
    c.loc[m, ["year", "dated"]] = [y, src]
core = pd.read_parquet(f"{teacher}/attributes/intersection_node.parquet", columns=["eid", "in_core"]).set_index("eid").in_core
a = pd.read_parquet(f"{teacher}/attributes/node_city_attr.parquet", columns=["node_eid", "cnn"])
by = c[c.type.isin(ON)].groupby("cnn").agg(year=("year", "max"), missing=("year", lambda s: s.isna().any()), source=("dated", "max"))
by["source"] = np.where(by.year.isna(), "", np.where(by.source == "", "DataSF ybh5-27n2", by.source))
full = a.assign(cnn=a.cnn.astype(str)).join(by, on="cnn")
full["missing"] = full.missing.fillna(True).astype(bool)
full = full.assign(graph="full", in_core=full.node_eid.map(core), pending=False, osm_place_id=pd.NA)

s = T.read_signals(osm)
n = pd.read_parquet(f"{common}/attributes/intersection_node.parquet")
row, _, inc = T.signal_nodes(s, n)
xy = s[["x", "y"]].to_numpy()
on = c[c.type.isin(ON + ALSO) | (c.dated != "")]
wait = c[c.type.str.contains("PENDING SIGNAL|FUTURE SIGNAL") & (c.dated == "")]
d1, i1 = cKDTree(on[["x", "y"]]).query(xy)
d2, _ = cKDTree(wait[["x", "y"]]).query(xy)
s["year"] = np.where(d1 <= 50, on.year.to_numpy()[i1], np.nan)
s["source"] = np.where((d1 <= 50) & (on.dated.to_numpy()[i1] != ""), on.dated.to_numpy()[i1], "DataSF ybh5-27n2")
for i, (y, src) in DATED_PLACES.items():
    if (s.id == i).sum() != 1:
        raise SystemExit(f"OpenStreetMap place {i} not found")
    s.loc[s.id == i, ["year", "source"]] = [y, src]
s["pending"] = (d2 <= 50) & (d2 < d1) & ~s.id.isin(DATED_PLACES)
s.loc[s.pending, "year"] = np.nan
o = pd.DataFrame({"graph": "osm", "node_eid": pd.array(np.where(row >= 0, n.eid.to_numpy()[row], -1), dtype="Int64"), "osm_place_id": s.id, "year": s.year,
                  "missing": s.year.isna(), "pending": s.pending, "in_core": inc, "source": np.where(s.year.isna(), "", s.source)})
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
for d in sys.argv[7:]:
    kept = pd.read_parquet(f"{d}/attributes/signal_place.parquet", columns=["osm_place_id", "in_core"])
    k = kept[kept.in_core].merge(z[z.graph == "osm"], on="osm_place_id", how="left")
    print(d.rstrip("/").split("/")[-1], "core places by mark", k["mark"].value_counts(dropna=False).to_dict(), "marked intersections by mark",
          k.dropna(subset=["node_eid"]).drop_duplicates("node_eid").node_mark.value_counts(dropna=False).to_dict())
