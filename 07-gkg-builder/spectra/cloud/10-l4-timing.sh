#!/bin/bash
# Paid test 1: SPECTRA timing on one L4. The VM deletes itself at the end, and Google deletes it after 3 hours anyway.
set -u; . "$(dirname "$0")/common.sh"; need_login
COMMIT=${1:?code commit}
IMG=$(gcloud compute images list --project=deeplearning-platform-release --no-standard-images \
      --filter="family~^pytorch-.*cu12.*ubuntu-2204 AND status=READY" --sort-by=~creationTimestamp --limit=1 --format="value(family)")
[ -n "$IMG" ] || { echo "no PyTorch deep learning image found; stop"; exit 1; }
echo "image family: $IMG"
gcloud compute instances create spectra-l4-timing --project=$PROJECT --zone=$ZONE \
  --machine-type=g2-standard-8 --accelerator=type=nvidia-l4,count=1 --maintenance-policy=TERMINATE \
  --image-project=deeplearning-platform-release --image-family=$IMG --boot-disk-size=150GB \
  --scopes=cloud-platform --labels=purpose=spectra-timing \
  --max-run-duration=3h --instance-termination-action=DELETE \
  --metadata=install-nvidia-driver=True,bucket=$BUCKET,commit=$COMMIT \
  --metadata-from-file=startup-script="$(dirname "$0")/vm-l4-timing.sh" || exit 1
echo "created; results will appear in $BUCKET/results/l4-timing/"
