#!/bin/bash
# One SPECTRA training run on one Google Cloud L4 machine, watched until it ends. Rewritten Dec 22, 2026 after the
# cost review (docs/design-finalization-plan-2026-12-22.md). Spending needs Evangelos's approval of the written
# estimate first; this script refuses to run without a dollar ceiling.
#
# usage: 30-pilot-run.sh NAME COMMIT "TRAIN_ARGS" --max-hours H --max-dollars D [--on-demand|--spot]
#                        [--after PREVIOUS_NAME] [--resume] [--smoke]
#
# Safeguards (Evangelos, Dec 21; reviewer 2, Dec 22):
#  - refuses to start if another spectra machine exists, if the results folder is not empty (unless --resume), or if
#    --after names a run without a verified DONE (gate between paid jobs);
#  - deletes the machine on every exit path (trap), and treats only "was not found" as a deleted machine;
#  - stops and deletes the machine when progress.txt shows no new step for 30 minutes, when no checkpoint appears
#    within 40 minutes of creation, or when total machine-hours reach the dollar ceiling;
#  - restarts only after the machine itself recorded a Spot preemption, and only if the run's step grew; never after
#    an exit code, a time-limit deletion or an unexplained loss;
#  - exits 0 only when DONE is in the bucket, so a chained job never starts after a failure.
set -u
# A test run (any TEST_* or fake setting) must talk to the fake gcloud, never to Google Cloud. Checked before
# common.sh, which puts the real gcloud on PATH outside tests.
if [ -n "${SPECTRA_FAKE_GCLOUD:-}${TEST_STEP:-}${WAIT_S:-}" ] && [ "$(gcloud fake-check 2>/dev/null)" != "fake" ]; then
  echo "test settings are present but gcloud is not the fake one; stop"; exit 2; fi
. "$(dirname "$0")/common.sh"; need_login
NAME=${1:?name}; COMMIT=${2:?commit}; TARGS=${3:?train arguments}; shift 3
MAXH=""; MAXD=""; MODEL=SPOT; AFTER=""; RESUME=0; SMOKE=0
while [ $# -gt 0 ]; do case $1 in
  --max-hours) MAXH=$2; shift 2;; --max-dollars) MAXD=$2; shift 2;; --on-demand) MODEL=STANDARD; shift;;
  --spot) MODEL=SPOT; shift;; --after) AFTER=$2; shift 2;; --resume) RESUME=1; shift;; --smoke) SMOKE=1; shift;;
  *) echo "unknown option $1"; exit 2;; esac; done
[ -n "$MAXH" ] && [ -n "$MAXD" ] || { echo "--max-hours and --max-dollars are required"; exit 2; }
echo "$TARGS" | grep -q -- "--device cuda" || { echo "train arguments lack --device cuda; stop"; exit 2; }
# Hourly prices assumed for g2-standard-8 with one L4 in us-central1 (Google's list price on demand; Spot varies).
PRICE=$([ $MODEL = STANDARD ] && echo 0.85 || echo 0.40)
STALL_S=${STALL_S:-1800}; CKPT_S=${CKPT_S:-2400}; POLL=${POLL:-120}   # tests shorten these
VM=spectra-$NAME; RES=$BUCKET/results/pilot/$NAME
gone() {  # 0 = the machine does not exist; 1 = it exists; 2 = the answer is unknown (error other than "not found")
  local out; out=$(gcloud compute instances describe $VM --zone=$ZONE --format="value(status)" 2>&1) && { STATUS=$out; return 1; }
  echo "$out" | grep -qi "was not found" && return 0
  echo "describe failed: $out" >&2; return 2
}
cleanup() {
  local rc=$?                       # first: any command before this line would overwrite the exit code
  trap - EXIT                       # run once (job 577a printed the summary four times under macOS bash 3.2)
  if [ -n "${ZONE_SET:-}" ]; then
    for i in 1 2 3; do gone; r=$?; [ $r = 0 ] && break
      echo "deleting $VM"; gcloud compute instances delete $VM --zone=$ZONE --quiet && break; sleep 30; done
    gone; if [ $? != 0 ]; then echo "WARNING: $VM may still exist in $ZONE; check the console"; rc=10; fi
  fi
  # awk -v with single quotes: macOS bash 3.2 mangles escaped quotes inside $( ) inside double quotes (job 577a)
  hrs=$(awk -v u="$USED" 'BEGIN{printf "%.2f", u/3600}'); usd=$(awk -v u="$USED" -v p="$PRICE" 'BEGIN{printf "%.2f", u/3600*p}')
  echo "machine-hours used: $hrs, about \$$usd"
  exit $rc
}
USED=0; trap cleanup EXIT
if [ -n "$AFTER" ]; then
  gcloud storage ls $BUCKET/results/pilot/$AFTER/DONE >/dev/null 2>&1 || { echo "gate: $AFTER has no DONE; stop"; exit 2; }
fi
gcloud storage ls $BUCKET >/dev/null 2>&1 || { echo "cannot read the bucket $BUCKET; stop"; exit 2; }
# stderr kept apart: gcloud warns on stderr when the project has no machines at all (job 577a)
LERR=$(mktemp); OTHERS=$(gcloud compute instances list --filter="name~^spectra-" --format="value(name)" 2>$LERR) || { echo "cannot list machines: $(cat $LERR)"; exit 2; }
[ -z "$OTHERS" ] || { echo "another spectra machine exists ($OTHERS); stop"; exit 2; }
if [ $RESUME = 0 ] && gcloud storage ls "$RES/**" >/dev/null 2>&1; then echo "results folder $RES is not empty; stop"; exit 2; fi
IMG=${IMAGE_FAMILY:-$(gcloud compute images list --project=deeplearning-platform-release --no-standard-images \
      --format="value(family,creationTimestamp)" | grep -E "^pytorch-.*ubuntu-2204-nvidia" | sort -k2 -r | head -1 | awk '{print $1}')}
[ -n "$IMG" ] || { echo "no PyTorch deep learning image found; stop"; exit 2; }
echo "image family $IMG"
ZONES=${ZONES:-$(gcloud compute machine-types list --filter="name=g2-standard-8" --format="value(zone)" \
        | grep -E "^us-central1-" | sort)}   # the L4 quota is 1 in us-central1 and 0 elsewhere (reviewer 2, finding 12)
create() {  # $1 = minutes for this machine; sets ZONE and ID
  local z ERR OUT; ERR=$(mktemp); OUT=$(mktemp)
  for z in $ZONES; do
    ZONE=$z; ZONE_SET=1        # cleanup must know the zone even if the create call dies half way
    if gcloud compute instances create $VM --project=$PROJECT --zone=$z \
      --machine-type=g2-standard-8 --accelerator=type=nvidia-l4,count=1 --maintenance-policy=TERMINATE \
      --provisioning-model=$MODEL --instance-termination-action=DELETE --max-run-duration=${1}m \
      --image-project=deeplearning-platform-release --image-family=$IMG --boot-disk-size=150GB \
      --service-account=$SA --scopes=cloud-platform --labels=purpose=spectra-pilot \
      --metadata="^@^install-nvidia-driver=True@bucket=$BUCKET@commit=$COMMIT@results=$RES@train_args=$TARGS@resume=$RESUME@smoke=$SMOKE@max_hours=$MAXH" \
      --metadata-from-file=startup-script="$(dirname "$0")/vm-pilot-run.sh" --format="value(id)" >$OUT 2>$ERR; then
      ID=$(tail -1 $OUT); echo "created $VM in $z ($MODEL, ${1} minutes, id $ID)"; return 0; fi
    # A create that failed may still have made the machine (a timeout after Google accepted it): look, and delete.
    gone; if [ $? != 0 ]; then echo "create reported failure but $VM exists in $z; deleting it"
      gcloud compute instances delete $VM --zone=$z --quiet || { echo "cannot delete it; stop"; exit 1; }; fi
    ZONE_SET=""
    if grep -qiE "RESOURCE_POOL_EXHAUSTED|does not have enough resources|stockout|QUOTA" $ERR; then
      echo "no capacity or quota in $z: $(head -c 200 $ERR)"
    else
      echo "create failed for a reason other than capacity; stop:"; cat $ERR; exit 1
    fi
  done
  return 1
}
CEIL_S=$(awk -v d="$MAXD" -v p="$PRICE" 'BEGIN{printf "%d", d/p*3600}')
attempts=0; last_step=-1
while :; do
  gcloud storage ls $RES/DONE >/dev/null 2>&1 && { echo "$NAME finished"; exit 0; }
  left=$(( CEIL_S - USED )); [ $left -gt 600 ] || { echo "dollar ceiling reached; stop"; exit 3; }
  mins=$(( left / 60 )); maxm=$(awk -v h="$MAXH" 'BEGIN{printf "%d", h*60}'); [ $mins -gt $maxm ] && mins=$maxm
  [ $mins -lt 10 ] && mins=10
  create $mins || { attempts=$((attempts+1)); [ $attempts -ge 3 ] && { echo "no capacity after 3 rounds; stop"; exit 4; }
                    echo "waiting 10 minutes for capacity"; sleep ${WAIT_S:-600}; continue; }
  attempts=$((attempts+1)); exit0=0; t0=0; now=0; prog_t=0; seen_step=-1; seen_lines=-1; ck_seen=0; unknown=0; last=$(date +%s)
  while :; do
    sleep $POLL
    # Elapsed seconds on this machine: the real clock, or a fixed step per poll in test_launcher.sh.
    if [ -n "${TEST_STEP:-}" ]; then dt=$TEST_STEP; else t=$(date +%s); dt=$(( t - last )); last=$t; fi
    now=$(( now + dt )); USED=$(( USED + dt ))
    gone; g=$?
    if [ $g = 2 ]; then unknown=$((unknown+1)); [ $unknown -ge 3 ] && { echo "cannot see the machine 3 times; stop"; exit 5; }; continue; fi
    unknown=0
    if gcloud storage ls $RES/DONE >/dev/null 2>&1; then echo "$NAME DONE"; exit 0; fi
    ex=$(gcloud storage cat $RES/status.txt 2>/dev/null | grep -E "id=$ID( |$)" | tail -1)   # this machine's lines only
    case "$ex" in
      "exit 0 "*) exit0=$(( ${exit0:-0} + 1 )); [ $exit0 -ge 3 ] && { echo "run ended with exit 0 but no DONE; no restart"; exit 6; };;
      exit*) echo "run failed: $ex; no restart"; exit 6;;
    esac
    p=$(gcloud storage cat $RES/progress.txt 2>/dev/null)
    st=$(echo "$p" | grep -oE 'step=[0-9]+' | cut -d= -f2); ln=$(echo "$p" | grep -oE 'lines=[0-9]+' | cut -d= -f2)
    [ "$(echo "$p" | grep -oE 'ckpt=[0-9]+' | cut -d= -f2)" = "1" ] && ck_seen=1
    # Progress = a new step or new output lines (heartbeats of the embedding and of guard.py count).
    if [ -n "$st" ] && [ "$st" -gt "$seen_step" ]; then seen_step=$st; prog_t=$now; fi
    if [ -n "$ln" ] && [ "$ln" -gt "$seen_lines" ]; then seen_lines=$ln; prog_t=$now; fi
    [ $g = 0 ] && break                                       # machine gone
    if [ $(( now - prog_t )) -gt $STALL_S ]; then echo "no new step for $((STALL_S/60)) minutes; stop"; exit 7; fi
    if [ $(( now - t0 )) -gt $CKPT_S ] && [ $ck_seen = 0 ]; then echo "no checkpoint within $((CKPT_S/60)) minutes; stop"; exit 8; fi
    [ $USED -ge $CEIL_S ] && { echo "dollar ceiling reached; stop"; exit 3; }
  done
  ZONE_SET=""
  gcloud storage ls $RES/DONE >/dev/null 2>&1 && { echo "$NAME DONE"; exit 0; }
  ex=$(gcloud storage cat $RES/status.txt 2>/dev/null | grep -E "id=$ID( |$)" | tail -1)
  case "$ex" in
    preempted*) ;;
    exit*) echo "run ended without DONE: $ex; no restart"; exit 6;;
    *) [ $now -ge $(( mins * 60 - 300 )) ] && { echo "machine reached its time limit; no restart"; exit 11; }
       echo "machine gone with no preemption record; no restart"; exit 12;;
  esac
  if [ "$seen_step" -le "$last_step" ]; then echo "machine gone with no new progress since the last attempt; no restart"; exit 9; fi
  [ $ck_seen = 0 ] && { echo "machine gone before any checkpoint; no restart"; exit 9; }
  last_step=$seen_step; RESUME=1
  [ $attempts -ge 4 ] && { echo "4 machines used; stop"; exit 4; }
  echo "$VM disappeared (Spot preemption) at step $seen_step; restarting from the bucket's resume.pt"
done
