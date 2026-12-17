#!/bin/bash
# Create the private bucket and upload public data and code (no client data, no labels, no credentials).
set -u; . "$(dirname "$0")/common.sh"; need_login
COMMIT=${1:?code commit}   # usage: 00-bucket-upload.sh COMMIT CODE_TARBALL
gcloud storage buckets describe $BUCKET >/dev/null 2>&1 || \
  gcloud storage buckets create $BUCKET --project=$PROJECT --location=$REGION --uniform-bucket-level-access --public-access-prevention || exit 1
# The export as verified: every file must match the r2 checksum list before upload.
(cd $R2 && shasum -a 256 -c $SUMS --quiet) || { echo "r2 checksum mismatch; stop"; exit 1; }
gcloud storage cp -r $R2/teacher $R2/common $BUCKET/export/2026-12-17-r2/ || exit 1
gcloud storage cp $SUMS $BUCKET/export/ || exit 1
gcloud storage cp ~/geometis-data/osrm/norcal.osm.pbf $BUCKET/osm/ || exit 1
# Code snapshot of the named commit: a git archive made by the build chat and copied to the Mac mini beside this script.
CODE=${2:?code tarball (git archive of the commit)}
gcloud storage cp $CODE $BUCKET/code/$COMMIT.tar.gz || exit 1
gcloud storage ls -l -r $BUCKET | tail -5
gcloud storage du -s $BUCKET
