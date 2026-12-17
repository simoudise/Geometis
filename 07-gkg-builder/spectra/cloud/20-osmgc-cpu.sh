#!/bin/bash
# Paid test 2: OSMGraphCLIP map-graph pipeline on a 32-processor machine, 200 locations, 32 workers.
set -u; . "$(dirname "$0")/common.sh"; need_login
COMMIT=${1:?code commit}
gcloud compute instances create spectra-osmgc-cpu --project=$PROJECT --zone=$ZONE \
  --machine-type=c2d-standard-32 --image-project=ubuntu-os-cloud --image-family=ubuntu-2204-lts --boot-disk-size=200GB \
  --boot-disk-type=pd-ssd --scopes=cloud-platform --labels=purpose=spectra-osmgc-timing \
  --max-run-duration=4h --instance-termination-action=DELETE \
  --metadata=bucket=$BUCKET,commit=$COMMIT --metadata-from-file=startup-script="$(dirname "$0")/vm-osmgc-cpu.sh" || exit 1
echo "created; results will appear in $BUCKET/results/osmgc-cpu/"
