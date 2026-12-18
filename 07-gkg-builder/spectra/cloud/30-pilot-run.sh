#!/bin/bash
# Stage 2 pilot: one training run on one Spot L4 machine (register version 18, change 4). NOT LAUNCHED until the
# stage 2 go/stop thresholds are recorded and Evangelos approves the spending (register version 15).
# usage: 30-pilot-run.sh NAME COMMIT "train.py arguments after the graph and output paths" [MAX_HOURS]
#   e.g. 30-pilot-run.sh teacher-f1-s1 abc1234 "--fold 1 --seed 1 --steps 6000 --checkpoints 1500,3000,6000 \
#        --recall-at 1500,3000,6000 --workers 6 --device cuda" 8
# The machine copies the export, the fold file and the code from the bucket, resumes from the bucket's resume.pt if
# one exists, copies its output folder to the bucket every 5 minutes, and powers off when done. If Google stops the
# Spot machine (preemption), the termination action deletes it; this script then creates a new one, which resumes.
set -u; . "$(dirname "$0")/common.sh"; need_login
NAME=${1:?name}; COMMIT=${2:?commit}; TARGS=${3:?train arguments}; MAXH=${4:-8}
VM=spectra-$NAME; RES=$BUCKET/results/pilot/$NAME
IMG=$(gcloud compute images list --project=deeplearning-platform-release --no-standard-images \
      --format="value(family,creationTimestamp)" | grep -E "^pytorch-.*ubuntu-2204-nvidia" | sort -k2 -r | head -1 | awk '{print $1}')
[ -n "$IMG" ] || { echo "no PyTorch deep learning image found; stop"; exit 1; }
ZONES=$(gcloud compute machine-types list --filter="name=g2-standard-8" --format="value(zone)" \
        | grep -E "^us-(central1|east1|east4|west1|west4)-" | sort | awk '/^us-central1/{print; next}{rest=rest" "$0} END{print rest}')
create() {
  for z in $ZONES; do
    if gcloud compute instances create $VM --project=$PROJECT --zone=$z \
      --machine-type=g2-standard-8 --accelerator=type=nvidia-l4,count=1 --maintenance-policy=TERMINATE \
      --provisioning-model=SPOT --instance-termination-action=DELETE --max-run-duration=${MAXH}h \
      --image-project=deeplearning-platform-release --image-family=$IMG --boot-disk-size=150GB \
      --service-account=$SA --scopes=cloud-platform --labels=purpose=spectra-pilot \
      --metadata="^@^install-nvidia-driver=True@bucket=$BUCKET@commit=$COMMIT@results=$RES@train_args=$TARGS" \
      --metadata-from-file=startup-script="$(dirname "$0")/vm-pilot-run.sh" >/dev/null 2>$ERR; then
      ZONE=$z; echo "created $VM in $z"; return 0; fi
    # Only a capacity shortage moves on to the next zone; any other error stops the script (job 565 retried a
    # syntax error in every zone). The "@" delimiter lets the training arguments carry commas (--epochs 20,40,80).
    if grep -qiE "RESOURCE_POOL_EXHAUSTED|does not have enough resources|stockout|ZONE_RESOURCE|unavailable" $ERR; then
      echo "no Spot L4 in $z; trying the next zone"
    else
      echo "create failed for a reason other than capacity; stop:"; cat $ERR; exit 1
    fi
  done
  return 1
}
ERR=$(mktemp)
starts=0
while [ $starts -lt 6 ]; do
  gcloud storage ls $RES/DONE >/dev/null 2>&1 && { echo "$NAME finished"; break; }
  create || { echo "no Spot L4 capacity anywhere; waiting 10 minutes"; sleep 600; starts=$((starts+1)); continue; }
  starts=$((starts+1))
  watch_and_delete $VM $RES $((MAXH * 60 + 30))
  gcloud storage ls $RES/DONE >/dev/null 2>&1 || echo "$VM stopped before DONE (Spot preemption or time limit); restart $starts"
done
gcloud storage cat $RES/status.txt 2>/dev/null | tail -5
