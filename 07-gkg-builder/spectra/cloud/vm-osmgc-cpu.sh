#!/bin/bash
# Ubuntu 24.04 (Python 3.12): job 543 failed on Ubuntu 22.04 because torchgeo 0.7 needs Python 3.11 or later.
# Startup script (the machine powers off when done; the Mac mini job deletes it) on spectra-osmgc-cpu.
md() { curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/instance/$1"; }
BUCKET=$(md attributes/bucket); COMMIT=$(md attributes/commit); NAME=$(md name); ZONE=$(md zone | awk -F/ '{print $NF}')
W=/opt/spectra; mkdir -p $W && cd $W
exec > >(tee -a $W/run.log) 2>&1
finish() { gcloud storage cp $W/run.log $W/*.json $BUCKET/results/osmgc-cpu/ 2>/dev/null; echo done | gcloud storage cp - $BUCKET/results/osmgc-cpu/DONE; shutdown -h now; }
trap finish EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get update -q && apt-get install -y -q postgresql postgresql-contrib postgis osm2pgsql python3-venv python3-dev git build-essential || exit 1
# Larger PostgreSQL memory settings for many parallel band queries (job 546 waited up to 12 minutes per query).
sudo -u postgres psql -c "alter system set shared_buffers='16GB'" -c "alter system set work_mem='256MB'" -c "alter system set max_connections=200" && systemctl restart postgresql
sudo -u postgres createuser -s root; createdb osm_norcal && psql -d osm_norcal -c "create extension postgis; create extension hstore;" || exit 1
gcloud storage cp $BUCKET/osm/norcal.osm.pbf $BUCKET/code/$COMMIT.tar.gz . || exit 1
mkdir -p r2/teacher && gcloud storage cp -r $BUCKET/export/2026-12-17-r2/teacher/attributes r2/teacher/ || exit 1
/usr/bin/time -v osm2pgsql --create --slim --hstore --cache 16000 --number-processes 16 -d osm_norcal norcal.osm.pbf || exit 1
git clone -q https://github.com/d-michail/osmgraphclip.git repo && git -C repo checkout -q 7c28143c7b9dfca8e490e5538d767823252aee89 || exit 1
python3 -m venv venv && venv/bin/pip install -q --upgrade pip && venv/bin/pip install -q "torch==2.8.0" "torchvision==0.23.0" \
  --index-url https://download.pytorch.org/whl/cpu && venv/bin/pip install -q "torch_geometric==2.6.1" "transformers>=4.56,<4.57" \
  "sentence-transformers>=5.1,<5.2" "lightning>=2.5,<2.6" "torchmetrics>=1.8,<1.9" "torchgeo>=0.7,<0.8" "timm>=1.0,<1.1" \
  "numpy<2.4" einops jsonargparse psutil scipy scikit-learn osmnx geopandas shapely pandas rasterio networkx sympy \
  psycopg2-binary python-dotenv h3 pyarrow huggingface_hub tqdm || exit 1
mkdir code && tar -xzf $COMMIT.tar.gz -C code
OT=$(find code -name osmgc_timing.py | head -1)
/usr/bin/time -v venv/bin/python $OT $W/r2 $W/repo $W/osmgc-out $W/osmgc-timing-cpu32.json --sample 200 --workers $(md attributes/workers) --no-cache \
  --postgis-url postgresql:///osm_norcal
