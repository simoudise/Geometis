"""Streets whose inputs leave the deciding run because they may follow past crashes (register v61 N7, v65).

  python -I crash_marks.py <teacher export> <common export> <out.parquet>

One row per road segment of San Francisco, named by its urn, which the full graph, the Common export and Low share (their
entity numbers differ). The marks come from city data, so the file stays outside Low; the loader uses it only to remove.
  speed20   the city's speed limit is 20 mph, whatever its year
  lane2019  the city lists a protected lane (class IV) installed in 2019 or later
A lane without a recorded year and a street changed in 2024-2025 (the export hides both new values) are only counted.
"""
import hashlib
import sys

import pandas as pd

teacher, common, out = sys.argv[1:4]
r = pd.read_parquet(f"{teacher}/attributes/road_segment.parquet", columns=["eid", "urn", "length_m"])
c = pd.read_parquet(f"{teacher}/attributes/segment_city_attr.parquet").set_index("seg_eid")
if c.index.has_duplicates or set(r.urn) != set(pd.read_parquet(f"{common}/attributes/road_segment.parquet", columns=["urn"]).urn):
    raise SystemExit("the two exports do not hold the same segments once each")
c = c.reindex(r.eid).reset_index(drop=True)
year = pd.to_numeric(c.bikeway_install_date.astype("string").str[:4], errors="coerce")
iv = c.bikeway_classes.map(lambda x: isinstance(x, str) and "IV" in x.split(";"))
r["speed20"], r["lane2019"] = (c.city_speed_limit_mph == 20).to_numpy(bool), (iv & (year >= 2019)).fillna(False).to_numpy(bool)
km = lambda m: round(float(r.length_m[m].sum() / 1000), 2)
print("20 mph limits", int(r.speed20.sum()), km(r.speed20), "km; protected lanes from 2019", int(r.lane2019.sum()), km(r.lane2019), "km; without a year",
      int((iv & year.isna()).sum()), km((iv & year.isna()).to_numpy(bool)), "km")
r[["urn", "speed20", "lane2019"]].sort_values("urn").to_parquet(out, index=False)
print("sha256", hashlib.sha256(open(out, "rb").read()).hexdigest())
