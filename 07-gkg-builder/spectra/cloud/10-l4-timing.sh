#!/bin/bash
# Paid test 1: SPECTRA timing on one L4. The VM deletes itself at the end, and Google deletes it after 3 hours anyway.
set -u; . "$(dirname "$0")/common.sh"; need_login
COMMIT=${1:?code commit}
TARGS=${2:-}   # extra timing.py arguments, e.g. --fast
# Pick the newest PyTorch Deep Learning VM family on Ubuntu 22.04 (job 539: server-side regular-expression filters
# on family are refused, so the list is filtered here).
IMG=$(gcloud compute images list --project=deeplearning-platform-release --no-standard-images \
      --format="value(family,creationTimestamp)" | grep -E "^pytorch-.*ubuntu-2204-nvidia" | sort -k2 -r | head -1 | awk '{print $1}')
# The project may run 32 processors at a time in all regions (job s510), so wait until no other spectra- machine
# exists (at most 4.5 hours).
for i in $(seq 1 54); do
  n=$(gcloud compute instances list --filter="name~^spectra-" --format="value(name)" | wc -l | tr -d ' ')
  [ "$n" = "0" ] && break; echo "waiting for $n spectra- machine(s) to finish"; sleep 300; done
[ "$n" = "0" ] || { echo "another spectra- machine still exists; stop"; exit 1; }
[ -n "$IMG" ] || { echo "no PyTorch deep learning image found; stop"; exit 1; }
echo "image family: $IMG"
# L4 cards can be out of stock (jobs 542 and 544: us-central1-a, -b, -c), so try every US zone with quota in turn.
ok=""
# Zones that offer g2-standard-8 in US regions where the project has L4 quota (s518), us-central1 first.
ZONES=$(gcloud compute machine-types list --filter="name=g2-standard-8" --format="value(zone)" \
        | grep -E "^us-(central1|east1|east4|west1|west4)-" | sort | awk '/^us-central1/{print; next}{rest=rest" "$0} END{print rest}')
echo "zones to try: $(echo $ZONES | tr '\n' ' ')"
for z in $ZONES; do
  if gcloud compute instances create spectra-l4-timing --project=$PROJECT --zone=$z \
  --machine-type=g2-standard-8 --accelerator=type=nvidia-l4,count=1 --maintenance-policy=TERMINATE \
  --image-project=deeplearning-platform-release --image-family=$IMG --boot-disk-size=150GB \
  --service-account=$SA --scopes=cloud-platform --labels=purpose=spectra-timing \
  --max-run-duration=3h --instance-termination-action=DELETE \
  --metadata=install-nvidia-driver=True,bucket=$BUCKET,commit=$COMMIT,timing_args="$TARGS" \
  --metadata-from-file=startup-script="$(dirname "$0")/vm-l4-timing.sh"; then ok=$z; break; fi
  echo "no L4 capacity in $z; trying the next zone"
done
[ -n "$ok" ] || { echo "no L4 capacity in any listed zone; stop"; exit 1; }
ZONE=$ok
echo "created"
watch_and_delete spectra-l4-timing $BUCKET/results/l4-timing 190
