"""Checks that train.batches keeps at most 2 x workers batches waiting when the training loop is slower than the
workers (job 574: unbounded waiting batches made macOS kill the original-design run). Each fake batch is a 20 MB
array; the loop takes 0.3 s per batch while 3 workers build one in 0.01 s. PASS: the main process grows by less than
0.4 GB over 60 batches (an unbounded queue would hold about 1.2 GB) and the batches arrive in step order.

python -I test_prefetch_bound.py
"""
import os, sys, time
import numpy as np
import psutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train as TR


def fat_batch(step):
    time.sleep(0.01)
    return step, np.full(2_500_000, step, np.float64)


if __name__ == "__main__":
    TR.host_batch = fat_batch
    me = psutil.Process(); base = me.memory_info().rss; peak = 0; got = []
    for s, a in TR.batches(1, 61, 3):
        got.append(s); time.sleep(0.3); peak = max(peak, me.memory_info().rss - base)
    ok = got == list(range(1, 61)) and peak < 0.4 * 2 ** 30
    print(f"growth {peak / 2 ** 30:.2f} GB, order {'ok' if got == list(range(1, 61)) else 'WRONG'}")
    print("PASS" if ok else "FAIL")
