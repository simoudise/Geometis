#!/bin/bash
# Register v26 (Dec 22, 2026): spectra-runner may delete, read and follow the deletion of compute machines whose
# names start with "spectra-", so a finished machine deletes itself. The IAM condition limits the instance
# permissions to those names; zoneOperations.get (read-only) is needed to wait for the deletion. No key is created.
set -u; . "$(dirname "$0")/common.sh"; need_login
ROLE=projects/$PROJECT/roles/spectraSelfDelete
gcloud iam roles describe spectraSelfDelete --project=$PROJECT >/dev/null 2>&1 || \
  gcloud iam roles create spectraSelfDelete --project=$PROJECT --title="SPECTRA machine self-delete" \
    --permissions=compute.instances.delete,compute.instances.get,compute.zoneOperations.get --stage=GA --format=none || exit 1
gcloud projects add-iam-policy-binding $PROJECT --member=serviceAccount:$SA --role=$ROLE --format=none \
  --condition='expression=resource.type != "compute.googleapis.com/Instance" || resource.name.extract("/instances/{name}").startsWith("spectra-"),title=spectra-machines-only' || exit 1
echo "bindings of $SA:"
gcloud projects get-iam-policy $PROJECT --flatten="bindings[].members" --filter="bindings.members:$SA" \
  --format="table(bindings.role,bindings.condition.title)"
gcloud iam service-accounts keys list --iam-account=$SA --managed-by=user --format="value(name)" | wc -l | xargs echo "user-managed keys:"
