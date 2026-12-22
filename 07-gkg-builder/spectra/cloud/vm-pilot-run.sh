#!/bin/bash
# Startup script of one SPECTRA training run on Google Cloud (30-pilot-run.sh creates the machine). Public data and
# code only. Rewritten Dec 22, 2026 after the cost review (docs/design-finalization-plan-2026-12-22.md, reviewer 2):
# - training runs under guard.py, which stops it after 20 minutes without new output, on low memory, or at the
#   time limit (finding 1: a dead batch worker used to hang the run until the machine's 8-hour limit);
# - the exit code goes to status.txt, and the launcher never restarts a run that wrote one (finding 2);
# - DONE is written only after the final files are confirmed in the bucket (finding 5);
# - the device must be cuda (finding 7); the code commit enters the run identity and an existing results folder is
#   refused unless the launcher asked to resume (finding 8); package versions are pinned (finding 10);
# - progress.txt (step, checkpoint seen, time) goes to the bucket every 2 minutes for the launcher's watchdog;
# - the machine deletes itself at the end, and powers off if it cannot.
md() { curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/instance/$1"; }
BUCKET=$(md attributes/bucket); COMMIT=$(md attributes/commit); RES=$(md attributes/results)
TARGS=$(md attributes/train_args); RESUME=$(md attributes/resume); SMOKE=$(md attributes/smoke); MAXH=$(md attributes/max_hours)
ZONE=$(md zone | awk -F/ '{print $NF}'); NAME=$(md name)
W=/opt/spectra; mkdir -p $W/out && cd $W
exec > >(tee -a $W/out/vm.log) 2>&1
sync_out() { gcloud storage rsync -r -x '.*\.part$' $W/out $RES >/dev/null 2>&1; }
sync_retry() { for i in 1 2 3 4 5; do sync_out && return 0; sleep 20; done; return 1; }
self_delete() { gcloud compute instances delete "$NAME" --zone="$ZONE" --quiet || shutdown -h now; }
finish() {
  rc=$?
  [ -n "${PROG:-}" ] && kill $PROG 2>/dev/null
  echo "exit $rc $(date -u +%FT%TZ)" >> $W/out/status.txt
  write_progress
  if ! sync_retry; then echo "final upload failed"; rc=97; fi
  if [ $rc = 0 ]; then
    need="final.pt run.json"
    echo "$TARGS" | grep -q -- "--no-embed" || need="$need embed-source.npy embed-source-eids.npy"
    for f in $need; do gcloud storage ls $RES/$f >/dev/null 2>&1 || { echo "$f missing in the bucket; no DONE"; rc=98; }; done
    [ $rc = 0 ] && echo done | gcloud storage cp - $RES/DONE
  fi
  [ $rc = 0 ] || { echo "exit $rc $(date -u +%FT%TZ) (after upload checks)" >> $W/out/status.txt; sync_out; }
  self_delete
}
write_progress() {
  local st ck
  st=$(grep -oE '^\{"step": [0-9]+, "epoch"' $W/out/train.log 2>/dev/null | tail -1 | grep -oE '[0-9]+' | head -1)
  ck=0; [ -f $W/out/resume.pt ] && ck=$(stat -c %s $W/out/resume.pt)
  ls $W/out/ckpt-*.pt >/dev/null 2>&1 && ck=1$ck
  echo "step=${st:-0} ckpt=$ck t=$(date +%s)" > $W/out/progress.txt
}
trap finish EXIT
echo "$TARGS" | grep -q -- "--device cuda" || { echo "train arguments lack --device cuda; stop"; exit 2; }
for i in $(seq 1 60); do nvidia-smi >/dev/null 2>&1 && break; sleep 10; done
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || { echo "no GPU; stop"; exit 2; }
if [ "$RESUME" != "1" ] && gcloud storage ls "$RES/**" >/dev/null 2>&1; then echo "results folder is not empty and no resume was asked; stop"; exit 2; fi
gcloud storage cp -r $BUCKET/export/2026-12-17-r2 $BUCKET/export/export-sha256-2026-12-17-r2.txt \
  $BUCKET/folds/folds-2026-12-07.csv $BUCKET/code/$COMMIT.tar.gz . || exit 1
(cd 2026-12-17-r2 && sha256sum -c ../export-sha256-2026-12-17-r2.txt --quiet) || { echo "checksum mismatch; stop"; exit 1; }
if [ "$RESUME" = "1" ]; then gcloud storage cp "$RES/resume.pt" "$RES/train.log" "$RES/status.txt" $W/out/ 2>/dev/null && echo "resuming from the bucket's resume.pt"; fi
mkdir -p code && tar -xzf $COMMIT.tar.gz -C code
TR=$(dirname $(find code -name train.py -path "*spectra/train*" | head -1))
PY=""; for c in /opt/conda/bin/python /opt/python/bin/python3 $(command -v python3); do
  [ -x "$c" ] && "$c" -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null && { PY=$c; break; }; done
[ -n "$PY" ] || { echo "no CUDA PyTorch; stop"; exit 2; }
# Versions of the Mac mini's tested environment (status job s569, Dec 22); torch comes with the image and is logged.
$PY -m pip install -q pyarrow==26.0.0 pandas==3.0.6 shapely==2.2.0 pyproj==3.8.0 scipy==1.18.1 scikit-learn==1.9.1 \
  psutil==7.2.2 || exit 1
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
$PY -I guard.py $W/out/train.log 20 ${MAXH:-8} -- $PY -I train.py $W/2026-12-17-r2/$GRAPH $W/out \
  --fold-file $W/folds-2026-12-07.csv --fold-sha 736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882 $ARGS
rc=$?
if [ $rc = 0 ] && [ "$SMOKE" = "1" ]; then
  # Smoke-test checks (design finalization plan, phase 2): at least 100 steps logged, a checkpoint was written, host
  # memory under 75% of the machine's, GPU memory under 75% of the card's.
  $PY -I - $W/out/train.log <<'PYS'
import json, re, sys, psutil, torch
steps, ck = [], False
for line in open(sys.argv[1]):
    if line.startswith('{"step": ') and '"epoch"' in line:
        steps.append(json.loads(line))
host = max((s.get("rss_gb", 0) for s in steps), default=0) / (psutil.virtual_memory().total / 2 ** 30)
gpu = max((s.get("gpu_gb", 0) for s in steps), default=0) / (torch.cuda.get_device_properties(0).total_memory / 2 ** 30)
ok = bool(steps) and steps[-1]["step"] >= 100 and host < 0.75 and gpu < 0.75
print(json.dumps({"smoke": "PASS" if ok else "FAIL", "last_step": steps[-1]["step"] if steps else 0,
                  "host_share": round(host, 3), "gpu_share": round(gpu, 3)}))
sys.exit(0 if ok else 4)
PYS
  rc=$?
  ls $W/out/ckpt-*.pt >/dev/null 2>&1 || { echo "smoke: no checkpoint written"; rc=4; }
fi
exit $rc
