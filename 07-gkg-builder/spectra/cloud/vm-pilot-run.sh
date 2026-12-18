#!/bin/bash
# Startup script of one stage 2 pilot run (30-pilot-run.sh). Public data and code only.
md() { curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/instance/$1"; }
BUCKET=$(md attributes/bucket); COMMIT=$(md attributes/commit); RES=$(md attributes/results); TARGS=$(md attributes/train_args)
W=/opt/spectra; mkdir -p $W/out && cd $W
exec > >(tee -a $W/out/vm.log) 2>&1
sync_out() { gcloud storage rsync -r $W/out $RES >/dev/null 2>&1; }
finish() { rc=$?; echo "exit $rc" >> $W/out/status.txt; sync_out; [ $rc = 0 ] && echo done | gcloud storage cp - $RES/DONE; shutdown -h now; }
trap finish EXIT
for i in $(seq 1 60); do nvidia-smi >/dev/null && break; sleep 10; done
gcloud storage cp -r $BUCKET/export/2026-12-17-r2 $BUCKET/export/export-sha256-2026-12-17-r2.txt \
  $BUCKET/folds/folds-2026-12-07.csv $BUCKET/code/$COMMIT.tar.gz . || exit 1
(cd 2026-12-17-r2 && sha256sum -c ../export-sha256-2026-12-17-r2.txt --quiet) || { echo "checksum mismatch; stop"; exit 1; }
gcloud storage cp -r "$RES/*" $W/out/ 2>/dev/null && echo "resuming from the bucket's copy" || true
mkdir -p code && tar -xzf $COMMIT.tar.gz -C code
TR=$(dirname $(find code -name train.py -path "*spectra/train*" | head -1))
PY=""; for c in /opt/conda/bin/python /opt/python/bin/python3 $(command -v python3); do
  [ -x "$c" ] && "$c" -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null && { PY=$c; break; }; done
[ -n "$PY" ] || { echo "no CUDA PyTorch; stop"; exit 1; }
$PY -m pip install -q pyarrow pandas shapely pyproj scipy scikit-learn psutil || exit 1
GRAPH=$(echo "$TARGS" | grep -q -- "--graph common" && echo common || echo teacher)
ARGS=$(echo "$TARGS" | sed 's/--graph [a-z]*//')
# A Distilled or control run names its pairs file as --distill NAME.npz; the file lives in the bucket under pairs/
# (made by match.py --pairs from the Teacher run of the same fold and seed) and is copied here first.
DP=$(echo "$ARGS" | grep -o -- "--distill [^ ]*" | awk '{print $2}')
if [ -n "$DP" ]; then
  gcloud storage cp $BUCKET/pairs/$(basename $DP) $W/$(basename $DP) || { echo "pairs file missing in the bucket; stop"; exit 1; }
  ARGS=$(echo "$ARGS" | sed "s#--distill [^ ]*#--distill $W/$(basename $DP)#")
fi
( while true; do sleep 300; sync_out; done ) & SYNC=$!
cd $TR && $PY -I train.py $W/2026-12-17-r2/$GRAPH $W/out --fold-file $W/folds-2026-12-07.csv \
  --fold-sha 736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882 $ARGS
rc=$?; kill $SYNC; exit $rc
