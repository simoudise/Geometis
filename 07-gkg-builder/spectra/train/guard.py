"""Run one command under a watchdog (safeguard 3 of Dec 21) and report its memory.

python -I guard.py LOG STALL_MIN MAX_HOURS -- COMMAND ...
Starts COMMAND with its output appended to LOG, then checks the process and its children every 30 seconds:
- stall: LOG did not grow for STALL_MIN minutes. Progress, not processor time, decides: the pilot's hung workers
  spun at about 77% of a processor each, so a hang can burn processor time (tested Dec 21). train.py prints a line
  every 50 steps and fullinfer.py prints a heartbeat every 2 minutes during the embedding;
- memory: the machine's available memory fell under 1.5 GB, or swap in use grew by more than 4 GB since the start
  (macOS compresses and swaps before available memory falls; on Dec 22 it killed a run for low swap while
  available memory still looked fine to this check);
- time: the run passed MAX_HOURS.
Any of these kills the command and its children and exits with code 9; otherwise the command's own exit code.
Prints one line per 10 minutes and a final summary (peak resident memory of the command and its children).
Errors from reading one process's figures never skip the checks (the job 569 monitor's fault).
"""
import json, os, subprocess, sys, time
import psutil


def tree(p):
    try:
        return [p] + p.children(recursive=True)
    except psutil.Error:
        return [p]


def main():
    i = sys.argv.index("--")
    log, stall_min, max_h = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    cmd = sys.argv[i + 1:]
    out = open(log, "a")
    proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT)
    p = psutil.Process(proc.pid)
    t0 = time.time(); peak = 0.0; last_print = 0.0; why = None
    size, grown = os.path.getsize(log), time.time()
    swap0 = psutil.swap_memory().used
    while proc.poll() is None:
        cpu = rss = 0.0
        for q in tree(p):
            try:
                c = q.cpu_times(); cpu += c.user + c.system
                rss += q.memory_info().rss
            except psutil.Error:
                pass
        now = time.time(); peak = max(peak, rss / 2 ** 30)
        avail = psutil.virtual_memory().available / 2 ** 30
        s = os.path.getsize(log)
        if s != size:
            size, grown = s, now
        if now - grown > stall_min * 60:
            why = f"stall: no new output for {stall_min:g} minutes"
        elif avail < 1.5:
            why = f"memory: {avail:.2f} GB available"
        elif (psutil.swap_memory().used - swap0) / 2 ** 30 > 4:
            why = "memory: swap grew by more than 4 GB"
        elif now - t0 > max_h * 3600:
            why = f"time: over {max_h:g} hours"
        if now - last_print >= 600:
            print(json.dumps({"min": round((now - t0) / 60, 1), "cpu_min": round(cpu / 60, 1), "rss_gb": round(rss / 2 ** 30, 2),
                              "available_gb": round(avail, 2)}), flush=True)
            last_print = now
        if why:
            for q in reversed(tree(p)):
                try:
                    q.kill()
                except psutil.Error:
                    pass
            proc.wait()
            break
        time.sleep(30)
    rc = 9 if why else proc.returncode
    print(json.dumps({"exit": rc, "stopped_by": why, "minutes": round((time.time() - t0) / 60, 1),
                      "peak_rss_gb": round(peak, 2)}), flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
