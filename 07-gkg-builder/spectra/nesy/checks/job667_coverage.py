"""Counts of rule facts on T1's units inside and outside the city's core area. Reads no crash label.

  python -I coverage.py <low draw> <r5 units.parquet> <facts.parquet> <expert facts.parquet> <t1-crash-b0.parquet> <teacher nodes.parquet>
"""
import sys
from pathlib import Path

import pandas as pd

low, units, facts, expert, labels, nodes = sys.argv[1:7]
a = pd.concat([pd.read_parquet(Path(low) / "attributes" / f"{t}.parquet", columns=["eid", "urn", "in_core"]) for t in ("road_segment", "intersection_node")])
u, f = pd.read_parquet(units), pd.concat([pd.read_parquet(facts)[["rule", "eid"]], pd.read_parquet(expert)])
core = a.set_index("eid").in_core
lab = pd.read_parquet(labels, columns=["eid", "unit"]).merge(pd.read_parquet(nodes, columns=["eid", "urn"]), on="eid")
print(Path(low).name, "label units", len(lab), "units here", len(u), "same set", set(zip(lab.urn, lab.unit)) == set(zip(u.urn, u.unit)))
f["core"] = f.eid.map(core)
f = f[f.eid.isin(a.eid[a.urn.isin(u.urn)])]
print(f.groupby(["rule", "core"]).size().unstack(fill_value=0).rename(columns={True: "core", False: "outside"}).to_string())
