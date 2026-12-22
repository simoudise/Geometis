#!/bin/bash
# Tests 30-pilot-run.sh against a fake gcloud (no Google Cloud call, no cost). PASS when every scenario ends with the
# expected exit code and the expected machine deletions.
HERE=$(cd "$(dirname "$0")" && pwd); L=$HERE/../30-pilot-run.sh
pass=0; fail=0
# Portable: SH picks the shell under test (SH=/bin/bash on macOS gives bash 3.2); tmo uses GNU timeout or perl.
SH=${SH:-bash}
export SPECTRA_FAKE_GCLOUD=1
tmo() { local t=$1; shift; if command -v timeout >/dev/null; then timeout $t "$@"; else perl -e 'alarm shift; exec @ARGV' $t "$@"; fi; }
IDX=0
want_run() { IDX=$((IDX+1)); [ -z "${ONLY:-}" ] && return 0; case " $ONLY " in *" $IDX "*) return 0;; esac; return 1; }
run() {  # name expected_rc expected_creates "extra options" ; scenario files set up by the caller in $FAKE
  want_run || return 0
  local name=$1 want=$2 wantc=$3; shift 3
  mkdir -p $FAKE/bin; cp $HERE/fake-gcloud $FAKE/bin/gcloud
  PATH=$FAKE/bin:$PATH WAIT_S=0 POLL=0 TEST_STEP=120 STALL_S=${STALL_S:-1800} CKPT_S=${CKPT_S:-2400} \
    tmo 60 $SH $L t1 abc123 "--fold 1 --seed 1 --steps 300 --device cuda" --max-hours 2 --max-dollars ${DOLLARS:-5} "$@" > $FAKE/out.txt 2>&1
  rc=$?; c=$(cat $FAKE/creates 2>/dev/null || echo 0); vm=$([ -f $FAKE/vm ] && echo left || echo none)
  if [ $rc = $want ] && [ $c = $wantc ] && [ $vm = none ]; then pass=$((pass+1)); echo "PASS $name (rc $rc, machines $c)"
  else fail=$((fail+1)); echo "FAIL $name: rc $rc (want $want), machines $c (want $wantc), machine $vm"; tail -5 $FAKE/out.txt; fi
}
run_keep() {
  want_run || return 0
  local name=$1 want=$2 wantc=$3; shift 3
  mkdir -p $FAKE/bin; cp $HERE/fake-gcloud $FAKE/bin/gcloud
  PATH=$FAKE/bin:$PATH WAIT_S=0 POLL=0 TEST_STEP=120 STALL_S=${STALL_S:-1800} CKPT_S=${CKPT_S:-2400} \
    tmo 120 $SH $L t1 abc123 "--fold 1 --seed 1 --steps 300 --device cuda" --max-hours 2 --max-dollars ${DOLLARS:-5} "$@" > $FAKE/out.txt 2>&1
  rc=$?
  if [ $rc = $want ] && grep -q "may still exist" $FAKE/out.txt; then pass=$((pass+1)); echo "PASS $name (rc $rc)"
  else fail=$((fail+1)); echo "FAIL $name: rc $rc (want $want)"; tail -5 $FAKE/out.txt; fi
}
new() { FAKE=$(mktemp -d); export FAKE; mkdir -p $FAKE/bucket/spectra-geometis-sf/results/pilot; R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; }
tick() { cat > $FAKE/tick.sh; chmod +x $FAKE/tick.sh; }

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R
echo "step=$((N*50)) ckpt=$([ $N -ge 3 ] && echo 5 || echo 0) t=0" > $R/progress.txt
[ $N -ge 6 ] && { echo done > $R/DONE; rm -f $FAKE/vm; }
T
run "normal run ends with DONE" 0 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=50 ckpt=1 t=0" > $R/progress.txt
T
STALL_S=600 run "hung run is stopped and deleted" 7 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) ckpt=1 t=0" > $R/progress.txt
[ $N -ge 2 ] && echo "exit 3 id=1001 now" > $R/status.txt
T
run "failed run (exit 3) is not restarted" 6 1

new; tick <<'T'
#!/bin/bash
[ $N -ge 2 ] && touch $FAKE/describe_err
[ $N -ge 5 ] && rm -f $FAKE/describe_err
exit 0
T
run "machine unseen 3 times: stop, then delete it" 5 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R
c=$(cat $FAKE/creates)
if [ $c = 1 ]; then echo "step=$((N*50)) lines=$N ckpt=1 t=0" > $R/progress.txt; [ $N -ge 3 ] && { echo "preempted id=1001 x" >> $R/status.txt; rm -f $FAKE/vm; }
else [ $N -ge 6 ] && { echo "preempted id=1002 x" >> $R/status.txt; rm -f $FAKE/vm; }; fi
T
run "preemption: one restart, then no progress means no second restart" 9 2

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) ckpt=0 t=0" > $R/progress.txt
T
run "no checkpoint within the limit" 8 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) ckpt=1 t=0" > $R/progress.txt
T
DOLLARS=0.5 run "dollar ceiling stops the run" 3 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R
c=$(cat $FAKE/creates)
echo "step=$((c*1000+N*50)) ckpt=1 t=0" > $R/progress.txt
if [ $c = 1 ]; then [ $N -ge 3 ] && { echo "preempted id=1001 x" >> $R/status.txt; rm -f $FAKE/vm; }; else [ $N -ge 7 ] && { echo done > $R/DONE; rm -f $FAKE/vm; }; fi
T
run "preemption with progress: restart resumes and finishes" 0 2
[ -f $FAKE/create.log ] && { grep -c "resume=1" $FAKE/create.log | grep -q '^1$' && { pass=$((pass+1)); echo "PASS second machine asked to resume"; } || { fail=$((fail+1)); echo "FAIL resume flag"; }; }
new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) lines=$N ckpt=1 t=0" > $R/progress.txt
[ $N -ge 4 ] && rm -f $FAKE/vm
T
run "machine gone without a preemption record: no restart" 12 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) lines=$N ckpt=1 t=0" > $R/progress.txt
[ $N -ge 60 ] && rm -f $FAKE/vm
T
run "machine deleted at its time limit: no restart" 11 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=$((N*50)) lines=$N ckpt=1 t=0" > $R/progress.txt
[ $N -ge 3 ] && echo "exit 0 id=1001 x" > $R/status.txt
T
run "exit 0 without DONE: no restart" 6 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=50 lines=$N ckpt=1 t=0" > $R/progress.txt
[ $N -ge 30 ] && { echo done > $R/DONE; rm -f $FAKE/vm; }
T
STALL_S=600 run "output lines without new steps (embedding) count as progress" 0 1

new; tick <<'T'
#!/bin/bash
R=$FAKE/bucket/spectra-geometis-sf/results/pilot/t1; mkdir -p $R; echo "step=50 lines=1 ckpt=1 t=0" > $R/progress.txt
T
touch $FAKE/delete_fail; STALL_S=600 run_keep "delete fails at cleanup: non-zero exit and a warning" 10 1

new; echo "ERROR: operation timed out" > $FAKE/create_fail; touch $FAKE/create_fail_but_made
run "create fails but the machine exists: it is deleted, then stop" 1 1
new; echo spectra-other > $FAKE/others; run "another spectra machine exists" 2 0
new; mkdir -p $R; echo x > $R/vm.log; run "results folder not empty" 2 0
new; run "gate: previous run has no DONE" 2 0 --after t0
new; if want_run; then mkdir -p $FAKE/bin; cp $HERE/fake-gcloud $FAKE/bin/gcloud
PATH=$FAKE/bin:$PATH tmo 30 $SH $L t1 abc123 "--fold 1 --steps 300" --max-hours 2 --max-dollars 5 > $FAKE/out.txt 2>&1
[ $? = 2 ] && { pass=$((pass+1)); echo "PASS missing --device cuda is refused"; } || { fail=$((fail+1)); echo "FAIL missing --device cuda"; }; fi
new; echo "ERROR: Quota 'GPUS_ALL_REGIONS' exceeded. Limit: 1.0 globally." > $FAKE/create_fail
run "quota error in every zone: three rounds, then stop" 4 3
echo "passed $pass, failed $fail"; [ $fail = 0 ] && echo PASS || echo FAIL
