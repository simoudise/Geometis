"""Fork-safety test for the batch-building processes (train.batches), added after the December 18-19 pilot stall.

The pilot runs logged the step-0 Recall@10 and then never logged step 1, on every attempt. Cause, reproduced on
Linux: the main process runs multithreaded PyTorch arithmetic (the step-0 Recall@10) before it forks the worker
processes; a forked worker then hangs on its first multithreaded PyTorch call, because the OpenMP thread pool it
inherits does not survive a fork. test_prefetch.py missed it, because it sets one arithmetic thread in the main
process, so no thread pool existed before the fork.

This test does what the pilot did, in the same order, with the default thread count: multithreaded arithmetic in the
main process, then train.batches with 2 workers whose batch function calls multithreaded PyTorch operations.
PASS: all batches arrive within 60 seconds. FAIL: a timeout. Run on Linux (the cloud machines' system).

python -I test_fork_safety.py
"""
import os, sys, threading
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train as TR


def fake_batch(step):
    a = torch.randn(400, 400); b = torch.randn(400, 4000)
    return step, float((a @ b).sum() + torch.unique(torch.randint(0, 1000, (200_000,))).float().sum())


def watchdog(done):
    # A thread, not a signal: the main thread waits inside multiprocessing and does not run signal handlers.
    if not done.wait(60):
        print(f"FAIL: workers hung (thread count in main process {torch.get_num_threads()})", flush=True)
        import multiprocessing as mp
        for c in mp.active_children():
            c.kill()
        os._exit(1)


if __name__ == "__main__":
    print("threads in main process:", torch.get_num_threads())
    x = torch.randn(2000, 2000); _ = x @ x; torch.unique(torch.randint(0, 10 ** 6, (5_000_000,)))
    TR.host_batch = fake_batch        # train.batches looks up host_batch when it is called
    done = threading.Event(); threading.Thread(target=watchdog, args=(done,), daemon=True).start()
    got = [b[0] for b in TR.batches(1, 7, 2)]
    done.set()
    print("PASS" if got == list(range(1, 7)) else f"FAIL: batches {got}")
