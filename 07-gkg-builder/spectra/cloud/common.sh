# Shared settings for the SPECTRA cloud scripts.
# Tests put a fake gcloud first on PATH; never put the real one in front of it (Dec 22: on the Mac mini this line
# made test_launcher.sh call the real gcloud, which tried to create machines; none was made, zones had no L4).
[ -n "${SPECTRA_FAKE_GCLOUD:-}" ] || export PATH=/opt/homebrew/bin:/opt/homebrew/share/google-cloud-sdk/bin:$PATH
# Every script that reads this file (10-l4-timing, 20-osmgc-cpu, 30-pilot-run, 06-sa-self-delete) stops when test
# settings are present but gcloud is not the fake one (verification chat, Dec 22, action 6).
if [ -n "${SPECTRA_FAKE_GCLOUD:-}${TEST_STEP:-}${WAIT_S:-}" ] && [ "$(gcloud fake-check 2>/dev/null)" != "fake" ]; then
  echo "test settings are present but gcloud is not the fake one; stop"; exit 2; fi
PROJECT=geometis
REGION=us-central1
ZONE=${ZONE:-us-central1-a}
BUCKET=gs://spectra-geometis-sf
R2=~/geometis-data/spectra-export/2026-12-17-r2
SUMS=~/Geometis-mini/work/spectra/export-sha256-2026-12-17-r2.txt
need_login() { gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q . || { echo "not signed in to Google Cloud; stop"; exit 1; }; [ "$(gcloud config get-value project 2>/dev/null)" = "$PROJECT" ] || { echo "project is not $PROJECT; stop"; exit 1; }; }
SA=spectra-runner@geometis.iam.gserviceaccount.com
# Wait for a test machine to finish (it writes DONE to the bucket and powers off), then delete it.
watch_and_delete() {  # name, results prefix, max minutes
  local name=$1 res=$2 max=$3 i st
  for i in $(seq 1 $((max / 2))); do
    st=$(gcloud compute instances describe $name --zone=$ZONE --format="value(status)" 2>/dev/null)
    [ -z "$st" ] && { echo "$name no longer exists"; return 0; }
    if gcloud storage ls $res/DONE >/dev/null 2>&1 || [ "$st" = "TERMINATED" ]; then break; fi
    sleep 120
  done
  echo "deleting $name (status $st)"; gcloud compute instances delete $name --zone=$ZONE --quiet
}
