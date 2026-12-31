"""Step 0, section 5: how often the rules that fire on a missing one-way tag fire wrongly. Compares each Low draw with the unthinned open-data export. Reads no crash label.

  python -I twins_check.py <common export dir> <facts draw 1.parquet> <facts draw 2.parquet>
"""
import json
import sys
from pathlib import Path

import pandas as pd


def table(facts, full):
    """facts: rule, urn. full: urn, oneway (True, False or None) in the unthinned map."""
    way = full.set_index("urn").oneway
    out = {}
    for r in ("RR-01m", "RR-06m", "RR-10m"):
        w = facts.urn[facts.rule == r].map(lambda u: {True: "one-way", False: "two-way"}.get(way[u], "no tag there either") if u in way.index else "not in the unthinned map")
        out[r] = {"units": len(w), **w.value_counts().to_dict()}
    return out


def main():
    root = Path(sys.argv[1])
    road = pd.read_parquet(next(root.rglob("road_segment.parquet")), columns=["urn", "lts_inputs"])
    road["oneway"] = [json.loads(v).get("oneway") if isinstance(v, str) else None for v in road.lts_inputs]
    for d, f in enumerate(sys.argv[2:4], 1):
        print("draw", d, table(pd.read_parquet(f), road))


if __name__ == "__main__":
    main()
