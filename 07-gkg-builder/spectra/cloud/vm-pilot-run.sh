#!/bin/bash
# Startup script of one SPECTRA training run on Google Cloud (30-pilot-run.sh creates the machine). Public data and
# code only. Rewritten Dec 22, 2026 after two cost reviews (docs/design-finalization-plan-2026-12-22.md):
# - training runs under guard.py (stops after 20 minutes without new output, on low memory, or at the time limit);
# - every status line carries this machine's instance id; a Spot preemption writes "preempted", every other end
#   writes "exit N"; the launcher restarts only after "preempted";
# - DONE is written only after the final files are confirmed in the bucket, and the bucket's resume.pt is removed;
# - a resume request fails unless the bucket holds resume.pt (no silent restart from step 0);
# - the device must be cuda; the code commit enters the run identity;
# - package versions: the smoke test records pip freeze; later runs install exactly that list (code/requirements-cloud.txt);
# - progress.txt (step, train.log lines, checkpoint seen, time) goes to the bucket every 2 minutes;
# - the machine deletes itself at the end (register v26: spectra-runner may delete spectra-* machines); if that
#   fails it powers off and the launcher deletes it.
md() { curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/instance/$1"; }
BUCKET=$(md attributes/bucket); COMMIT=$(md attributes/commit); RES=$(md attributes/results)
TARGS=$(md attributes/train_args); RESUME=$(md attributes/resume); SMOKE=$(md attributes/smoke); MAXH=$(md attributes/max_hours)
ZONE=$(md zone | awk -F/ '{print $NF}'); NAME=$(md name); ID=$(md id)
W=/opt/spectra; mkdir -p $W/out && cd $W
exec > >(tee -a $W/out/vm.log) 2>&1
NOSYNC=0
sync_out() { [ $NOSYNC = 1 ] && return 0; gcloud storage rsync -r -x '.*\.part$' $W/out $RES >/dev/null 2>&1; }
sync_retry() { for i in 1 2 3 4 5; do sync_out && return 0; sleep 20; done; return 1; }
self_delete() { gcloud compute instances delete "$NAME" --zone="$ZONE" --quiet 2>/dev/null || shutdown -h now; }
write_progress() {
  local st ln ck
  st=$(grep -oE '^\{"step": [0-9]+, "epoch"' $W/out/train.log 2>/dev/null | tail -1 | grep -oE '[0-9]+' | head -1)
  ln=$(wc -l < $W/out/train.log 2>/dev/null || echo 0)
  ck=0; { [ -f $W/out/resume.pt ] || ls $W/out/ckpt-*.pt >/dev/null 2>&1; } && ck=1
  echo "step=${st:-0} lines=$ln ckpt=$ck id=$ID t=$(date +%s)" > $W/out/progress.txt
}
finish() {
  rc=$?
  [ -n "${PROG:-}" ] && kill $PROG 2>/dev/null
  [ $NOSYNC = 1 ] && self_delete
  if [ "$(md preempted)" = "TRUE" ]; then
    echo "preempted id=$ID $(date -u +%FT%TZ)" >> $W/out/status.txt; write_progress; sync_out; exit 0
  fi
  echo "exit $rc id=$ID $(date -u +%FT%TZ)" >> $W/out/status.txt
  write_progress
  if ! sync_retry; then echo "final upload failed"; rc=97; fi
  if [ $rc = 0 ]; then
    need="final.pt run.json"
    echo "$TARGS" | grep -q -- "--no-embed" || need="$need embed-source.npy embed-source-eids.npy"
    for f in $need; do gcloud storage ls $RES/$f >/dev/null 2>&1 || { echo "$f missing in the bucket; no DONE"; rc=98; }; done
    if [ $rc = 0 ]; then
      gcloud storage rm $RES/resume.pt >/dev/null 2>&1
      echo done | gcloud storage cp - $RES/DONE || rc=99
    fi
  fi
  [ $rc = 0 ] || { echo "exit $rc id=$ID $(date -u +%FT%TZ) (after upload checks)" >> $W/out/status.txt; sync_out; }
  self_delete
}
trap finish EXIT
echo "machine $NAME id $ID zone $ZONE commit $COMMIT resume=$RESUME smoke=$SMOKE"
echo "$TARGS" | grep -q -- "--device cuda" || { echo "train arguments lack --device cuda; stop"; exit 2; }
for i in $(seq 1 60); do nvidia-smi >/dev/null 2>&1 && break; sleep 10; done
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || { echo "no GPU; stop"; exit 2; }
gcloud storage ls $BUCKET >/dev/null || { echo "cannot read the bucket; stop"; exit 2; }
if [ "$RESUME" != "1" ] && gcloud storage ls "$RES/**" >/dev/null 2>&1; then
  echo "results folder is not empty and no resume was asked; stop"; NOSYNC=1; exit 2; fi
gcloud storage cp -r $BUCKET/export/2026-12-17-r2 $BUCKET/export/export-sha256-2026-12-17-r2.txt \
  $BUCKET/folds/folds-2026-12-07.csv $BUCKET/code/$COMMIT.tar.gz . || exit 1
(cd 2026-12-17-r2 && sha256sum -c ../export-sha256-2026-12-17-r2.txt --quiet) || { echo "checksum mismatch; stop"; exit 1; }
if [ "$RESUME" = "1" ]; then
  gcloud storage cp "$RES/resume.pt" $W/out/resume.pt || { echo "resume asked but the bucket has no resume.pt; stop"; exit 2; }
  gcloud storage cp "$RES/train.log" "$RES/status.txt" $W/out/ 2>/dev/null; echo "resuming from the bucket's resume.pt"
fi
mkdir -p code && tar -xzf $COMMIT.tar.gz -C code
TR=$(dirname $(find code -name train.py -path "*spectra/train*" | head -1))
PY=""; for c in /opt/conda/bin/python /opt/python/bin/python3 /opt/*/bin/python3 $(command -v python3); do
  [ -x "$c" ] && "$c" -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null && { PY=$c; break; }; done
[ -n "$PY" ] || { echo "no CUDA PyTorch; stop"; exit 2; }
$PY --version
if gcloud storage cp $BUCKET/code/requirements-cloud.txt $W/req.txt 2>/dev/null; then
  $PY -m pip install -q -r $W/req.txt || exit 1          # the exact list the smoke test recorded
else
  [ "$SMOKE" = "1" ] || { echo "no requirements-cloud.txt yet; only the smoke test may run unpinned; stop"; exit 2; }
  $PY -m pip install -q pyarrow pandas shapely pyproj scipy scikit-learn psutil || exit 1
fi
$PY -m pip freeze > $W/out/pip-freeze.txt
$PY -c "import torch, numpy, pandas; print('versions', torch.__version__, torch.version.cuda, numpy.__version__, pandas.__version__)"
GRAPH=$(echo "$TARGS" | grep -q -- "--graph common" && echo common || echo teacher)
ARGS=$(echo "$TARGS" | sed 's/--graph [a-z]*//')
DP=$(echo "$ARGS" | grep -o -- "--distill [^ ]*" | awk '{print $2}')
if [ -n "$DP" ]; then
  gcloud storage cp $BUCKET/pairs/$(basename $DP) $W/$(basename $DP) || { echo "pairs file missing in the bucket; stop"; exit 1; }
  ARGS=$(echo "$ARGS" | sed "s#--distill [^ ]*#--distill $W/$(basename $DP)#")
fi
( while true; do sleep 120; write_progress; sync_out; done ) & PROG=$!
cd $TR || exit 1
export SPECTRA_COMMIT=$COMMIT
FOLDS="--fold-file $W/folds-2026-12-07.csv --fold-sha 736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882"
train() { $PY -I guard.py $W/out/train.log 20 ${MAXH:-8} -- $PY -I train.py $W/2026-12-17-r2/$GRAPH $W/out $FOLDS $ARGS; }
if [ "$SMOKE" != "1" ]; then train; exit $?; fi

# Smoke test (design finalization plan, phase 2): the run is stopped once after its first resume file, resumed, and
# must finish; then the checks below, and the GPU embedding of the full source set from final.pt.
# Host memory in use by the whole machine (MemTotal - MemAvailable), sampled every 5 s (register v28: the summed
# process-tree figure of job 578a counts pages that the fork-shared workers share more than once).
( while true; do awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{printf "%.3f\n", (t-a)/1048576}' /proc/meminfo >> $W/out/host-used-gb.txt; sleep 5; done ) & MEMS=$!
( for i in $(seq 1 120); do sleep 10; [ -f $W/out/resume.pt ] && { pkill -TERM -f "train.py $W/2026"; break; }; done ) &
train; echo "first leg ended (rc $?); resuming"
[ -f $W/out/resume.pt ] || { echo "smoke: no resume.pt after the stop"; exit 4; }
train || { echo "smoke: the resumed leg failed"; exit 4; }
grep -q '"peak_rss_gb"' $W/out/vm.log || true
kill $MEMS 2>/dev/null
$PY -I - $W/out/train.log $W/out/vm.log $W/out/host-used-gb.txt <<'PYS'
import json, sys, psutil, torch
steps = [json.loads(l) for l in open(sys.argv[1]) if l.startswith('{"step": ') and '"epoch"' in l]
peaks = [json.loads(l)["peak_rss_gb"] for l in open(sys.argv[2]) if l.startswith('{"exit"') and "peak_rss_gb" in l]
used = [float(x) for x in open(sys.argv[3]) if x.strip()]
total = psutil.virtual_memory().total / 2 ** 30; card = torch.cuda.get_device_properties(0).total_memory / 2 ** 30
host = max(used, default=0) / total                     # whole machine in use, peak of the 5 s samples (v28)
tree = max(peaks, default=0) / total                    # guard.py's summed process tree, reported only
gpu = max((s.get("gpu_gb", 0) for s in steps), default=0) / card
late = [s.get("rss_gb", 0) for s in steps if s["step"] >= 100]
flat = (max(late) - min(late)) < 1.0 if late else False   # host memory flat after step 100 (within 1 GB)
ok = bool(steps) and steps[-1]["step"] >= 300 and host < 0.75 and gpu < 0.75 and flat
print(json.dumps({"smoke": "PASS" if ok else "FAIL", "last_step": steps[-1]["step"] if steps else 0,
                  "host_share": round(host, 3), "host_peak_gb": round(max(used, default=0), 2), "tree_share_reported": round(tree, 3), "gpu_share": round(gpu, 3), "flat_after_100": flat}))
sys.exit(0 if ok else 4)
PYS
rc=$?; [ $rc = 0 ] || exit $rc
ls $W/out/ckpt-*.pt >/dev/null 2>&1 || { echo "smoke: no checkpoint written"; exit 4; }
# GPU embedding of the full source set (the 24 GB question); its peak GPU memory is printed.
$PY -I guard.py $W/out/embed.log 20 0.4 -- $PY -I -c "
import runpy, sys, torch
sys.argv = ['train.py', '$W/2026-12-17-r2/$GRAPH', '$W/out/embed-test'] + '$FOLDS'.split() + '$ARGS'.replace('--no-embed', '').split() + ['--embed-only', '$W/out/final.pt']
try:
    runpy.run_path('train.py', run_name='__main__')
finally:
    print('embed peak gpu gb', round(torch.cuda.max_memory_allocated() / 2 ** 30, 2), 'reserved', round(torch.cuda.max_memory_reserved() / 2 ** 30, 2), flush=True)
" ; echo "embedding test rc $?"
cp $W/out/pip-freeze.txt $W/out/requirements-cloud.txt
exit 0
