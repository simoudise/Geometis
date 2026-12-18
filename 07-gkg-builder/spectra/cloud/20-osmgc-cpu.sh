#!/bin/bash
# Paid test 2: OSMGraphCLIP map-graph pipeline on a 32-processor machine, 200 locations; workers set by the second argument (default 16).
set -u; . "$(dirname "$0")/common.sh"; need_login
COMMIT=${1:?code commit}
WORKERS=${2:-16}   # job 546: 32 workers ran out of memory (OOM killer)
# The project may run 32 processors at a time in all regions (CPUS_ALL_REGIONS = 32, job s510), so this machine
# waits until no other spectra- machine exists (at most 4 hours).
for i in $(seq 1 48); do
  n=$(gcloud compute instances list --filter="name~^spectra-" --format="value(name)" | wc -l | tr -d ' ')
  [ "$n" = "0" ] && break; echo "waiting for $n spectra- machine(s) to finish"; sleep 300; done
[ "$n" = "0" ] || { echo "another spectra- machine still exists; stop"; exit 1; }
gcloud compute instances create spectra-osmgc-cpu --project=$PROJECT --zone=$ZONE \
  --machine-type=c2d-standard-32 --image-project=ubuntu-os-cloud --image-family=ubuntu-2404-lts-amd64 --boot-disk-size=200GB \
  --boot-disk-type=pd-ssd --service-account=$SA --scopes=cloud-platform --labels=purpose=spectra-osmgc-timing \
  --max-run-duration=4h --instance-termination-action=DELETE \
  --metadata=bucket=$BUCKET,commit=$COMMIT,workers=$WORKERS --metadata-from-file=startup-script="$(dirname "$0")/vm-osmgc-cpu.sh" || exit 1
echo "created"
watch_and_delete spectra-osmgc-cpu $BUCKET/results/osmgc-cpu 250
