#!/bin/bash
# Create the machines' own identity, spectra-runner, with one permission: read and write objects in the bucket
# gs://spectra-geometis-sf (job 540: the default compute identity of this project has no permissions). No key is created.
set -u; . "$(dirname "$0")/common.sh"; need_login
gcloud iam service-accounts describe $SA >/dev/null 2>&1 || \
  gcloud iam service-accounts create spectra-runner --display-name="SPECTRA test and training machines" || exit 1
sleep 20
gcloud storage buckets add-iam-policy-binding $BUCKET --member=serviceAccount:$SA --role=roles/storage.objectAdmin \
  --format="value(etag)" || exit 1
gcloud iam service-accounts keys list --iam-account=$SA --managed-by=user --format="value(name)" | wc -l | xargs echo "user-managed keys:"
