"""Traffic stress of the full graph's segments without the changes dated 2024-2025, for the hand-chosen set M2 (register v88, GG).

  python -I stress_after_time_rule.py EXPORT SIGNAL_MARKS OUT.parquet

It lets the verified loader (gkgload.py, the run "every") do the work and keeps the values that the loader computes. OUT: eid, lts_low, lts_high.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gkgload as L

got = {}
original = L.GKG._stress


class Done(Exception):
    pass


def keep(self, r, city, changed):
    out = original(self, r, city, changed)
    got["table"], got["man"] = out[["eid", "lts_low", "lts_high"]], self.man["traffic_stress"]
    c = city[city.speed_limit_mtab_date.astype("string").str[:4].isin(["2024", "2025"]).fillna(False)]
    got["dated"] = {"rows with a speed-limit date in 2024 or 2025": len(c), "of these still with a limit": int(c.city_speed_limit_mph.notna().sum())}
    raise Done


L.GKG._stress = keep
export, marks, out = sys.argv[1:4]
try:
    L.GKG(export, drop_signals=L.signals_to_leave(marks, export))
except Done:
    pass
got["table"].to_parquet(out, index=False)
print("segments", len(got["table"]), got["man"], got["dated"])
