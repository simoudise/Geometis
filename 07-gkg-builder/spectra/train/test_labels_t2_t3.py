"""Unit tests for the pure parts of labels_t2_t3.py (section roles, clipped logit)."""
import numpy as np
import folds as FD
from labels_t2_t3 import section_roles, logit_clipped, NOT_SCORED

def test_section_roles():
    S, H, B = FD.SOURCE, FD.HELD, FD.BUFFER
    sid = np.array([1, 1, 2, 2, 3, 3, 4])
    role = np.array([S, S, H, H, S, H, B])
    cv = np.array([2, 3, -1, -1, 1, -1, -1])
    r = section_roles(role, cv, sid)
    assert r.loc[1, "role"] == S and r.loc[1, "cv"] == 2      # tie between 2 and 3 -> lowest
    assert r.loc[2, "role"] == H and r.loc[2, "cv"] == -1
    assert r.loc[3, "role"] == NOT_SCORED and r.loc[3, "cv"] == -1
    assert r.loc[4, "role"] == NOT_SCORED

def test_logit():
    y, c = logit_clipped([0.0, 0.5, 1.0], [100, 100, 10])
    assert c.tolist() == [True, False, True]
    assert abs(y[1]) < 1e-12 and abs(y[0] - np.log(0.005 / 0.995)) < 1e-12 and abs(y[2] - np.log(0.95 / 0.05)) < 1e-12

if __name__ == "__main__":
    test_section_roles(); test_logit(); print("test_labels_t2_t3 PASS")
