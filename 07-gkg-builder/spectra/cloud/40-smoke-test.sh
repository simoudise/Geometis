#!/bin/bash
# Phase 2 smoke test (design finalization plan, Dec 22): one on-demand L4 machine; the $0.50 ceiling limits it to about 35 minutes;
# NOT RUN until Evangelos approves the written estimate. A short Teacher run (300 steps, a checkpoint at step 200,
# resume file every 2 minutes) under every safeguard of 30-pilot-run.sh; the machine then checks at least 100 steps,
# a checkpoint, host memory under 75% and GPU memory under 75% (vm-pilot-run.sh, smoke mode).
# usage: 40-smoke-test.sh COMMIT
set -u
COMMIT=${1:?commit}; TAG=${2:+-$2}      # optional second argument names a rerun (e.g. r2) so its results folder is new
exec bash "$(dirname "$0")/30-pilot-run.sh" smoke-$COMMIT$TAG $COMMIT \
  "--graph teacher --fold 1 --seed 1 --steps 300 --checkpoints 200 --recall-at 200 --ckpt-minutes 2 --workers 6 --device cuda --no-embed" \
  --max-hours 2 --max-dollars 1.50 --on-demand --smoke
