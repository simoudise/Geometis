#!/bin/bash
# Startup script (the machine powers off when done; the Mac mini job deletes it) on spectra-l4-timing. Logs go to the bucket; the VM deletes itself when done or on failure.
md() { curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/instance/$1"; }
BUCKET=$(md attributes/bucket); COMMIT=$(md attributes/commit); NAME=$(md name); ZONE=$(md zone | awk -F/ '{print $NF}')
W=/opt/spectra; mkdir -p $W && cd $W
exec > >(tee -a $W/run.log) 2>&1
finish() { gcloud storage cp $W/run.log $W/*.json $BUCKET/results/l4-timing/ 2>/dev/null; echo done | gcloud storage cp - $BUCKET/results/l4-timing/DONE; shutdown -h now; }
trap finish EXIT
for i in $(seq 1 60); do nvidia-smi && break; sleep 10; done
gcloud storage cp -r $BUCKET/export/2026-12-17-r2 $BUCKET/export/export-sha256-2026-12-17-r2.txt $BUCKET/code/$COMMIT.tar.gz . || exit 1
(cd 2026-12-17-r2 && sha256sum -c ../export-sha256-2026-12-17-r2.txt --quiet) || { echo "checksum mismatch in the cloud; stop"; exit 1; }
mkdir code && tar -xzf $COMMIT.tar.gz -C code
TR=$(dirname $(find code -name timing.py | head -1))
PY=""; for c in /opt/conda/bin/python /opt/python/bin/python3 $(ls -d /opt/*/bin/python3 2>/dev/null) $(command -v python3); do
  [ -x "$c" ] && "$c" -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null && { PY=$c; break; }; done
[ -n "$PY" ] || { echo "no Python with CUDA PyTorch found on the image; stop"; exit 1; }
$PY -m pip install -q pyarrow pandas shapely pyproj scipy scikit-learn psutil || exit 1
$PY -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
cd $TR && /usr/bin/time -v $PY -I timing.py $W/2026-12-17-r2 $W/spectra-timing-l4.json --graphs teacher,common --devices cuda $(md attributes/timing_args) \
  --steps 10 --warmup 3 --max-config-s 900
