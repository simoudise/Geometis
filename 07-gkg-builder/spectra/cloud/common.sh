# Shared settings for the SPECTRA cloud scripts.
export PATH=/opt/homebrew/bin:/opt/homebrew/share/google-cloud-sdk/bin:$PATH
PROJECT=geometis
REGION=us-central1
ZONE=${ZONE:-us-central1-a}
BUCKET=gs://spectra-geometis-sf
R2=~/geometis-data/spectra-export/2026-12-17-r2
SUMS=~/Geometis-mini/work/spectra/export-sha256-2026-12-17-r2.txt
need_login() { gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q . || { echo "not signed in to Google Cloud; stop"; exit 1; }; [ "$(gcloud config get-value project 2>/dev/null)" = "$PROJECT" ] || { echo "project is not $PROJECT; stop"; exit 1; }; }
