"""Unit tests for labels_t4_t5.py: pair roles, zero-pair sampling, and the T4 run rebuild on a tiny archive."""
import os, tempfile
import numpy as np
import pandas as pd
import folds as FD
from labels_t4_t5 import pair_roles, zero_pairs, t4_groups, NOT_SCORED

def test_pair_roles():
    S, H, B = FD.SOURCE, FD.HELD, FD.BUFFER
    r, c = pair_roles([S, H, S, B], [S, H, H, B], [3, -1, 2, -1])
    assert r.tolist() == [S, H, NOT_SCORED, NOT_SCORED] and c.tolist() == [3, -1, -1, -1]

def test_zero_pairs():
    pos = pd.DataFrame({"o": [1, 1, 2], "d": [2, 3, 1]})
    z = zero_pairs(pos, range(1, 30), per_origin=20, seed=7)
    assert (z.groupby("o").size() == 20).all()
    assert not z.merge(pos, on=["o", "d"]).shape[0] and (z.o != z.d).all()
    z2 = zero_pairs(pos, range(1, 30), per_origin=20, seed=7)
    assert z.equals(z2)
    small = zero_pairs(pos, [1, 2, 3, 4], per_origin=20)
    assert sorted(small[small.o == 1].d) == [4] and sorted(small[small.o == 2].d) == [3, 4]

def test_t4_groups():
    d = tempfile.mkdtemp()
    hdr = "trip_id,trip_start_time,schedule_relationship,service_date,vehicle_id,stop_sequence,observed_arrival_time,observed_departure_time,uncertainty,dwell_time_secs,scheduled_dwell_time_secs,route_id,agency_id,direction_id,from_stop_id,to_stop_id,scheduled_arrival_time,scheduled_departure_time"
    rows = []
    for k in range(6):   # six Mondays-like trips on 2026-10-05 (a Monday), 07:00 departures
        t = f"SF:{k}:x"
        rows.append(f"{t},,0,20261005,9,1,07:00:{k:02d},07:00:{k:02d},0,0,0,SF:1,SF,0,,100,07:00:00,07:00:00")
        rows.append(f"{t},,0,20261005,9,2,07:02:{k:02d},07:02:{k:02d},0,0,0,SF:1,SF,0,100,200,07:01:30,07:01:30")
    rows.append("AC:1,,0,20261005,9,2,07:02:00,07:02:00,0,0,0,AC:1,AC,0,100,200,07:01:30,07:01:30")
    open(os.path.join(d, "stop_observations.txt"), "w").write(hdr + "\n" + "\n".join(rows) + "\n")
    g = t4_groups(d)
    assert len(g) == 1
    r = g.iloc[0]
    assert r.fs == "100" and r.ts == "200" and r.hb == 6 and r["daytype"] == "weekday" and r.n == 6
    assert abs(r.p50 - 120) < 1e-9 and abs(r.s50 - 90) < 1e-9 and r.n_sched == 6

if __name__ == "__main__":
    test_pair_roles(); test_zero_pairs(); test_t4_groups(); print("test_labels_t4_t5 PASS")
