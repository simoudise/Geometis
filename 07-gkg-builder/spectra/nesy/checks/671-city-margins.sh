#!/bin/bash
# Job 671 (build chat, register v88): refit B0 and M2 (the two baselines behind the margins) on the city's units, five folds, head seeds 1 to 5, and freeze the margins. Reads the T1 labels, held-out ones included, for the baselines only; trains no model of the neurosymbolic design. About 75 minutes.
C=~/Geometis-mini/work/spectra/r670; O=~/geometis-data/stage0/city; E=~/geometis-data/stage0/eval-t1-city; P=~/geometis-venv/bin/python; L=$O/t1-crash-b0.parquet
[ -f $O/t1-m2.parquet ] && [ -f $L ] || { echo "job 670 has not finished"; exit 1; }
mkdir -p $E
for f in 0 1 2 3 4; do [ -f $E/B0/f$f-s0.json ] || $P -I $C/eval_t1.py $L B0 $E/B0/f$f-s0.json --fold $f --seed 0 > /dev/null || exit 1; done
for s in 1 2 3 4 5; do for f in 0 1 2 3 4; do [ -f $E/m2/f$f-s$s.json ] || $P -I $C/eval_t1.py $L $O/t1-m2.parquet $E/m2/f$f-s$s.json --fold $f --seed $s > /dev/null || exit 1; done; echo "M2 seed $s done $(date -u +%H:%M)"; done
$P -I $C/freeze_t1.py $E ~/geometis-data/stage0/frozen-t1-city-2026-12-31.json || exit 1
shasum -a 256 ~/geometis-data/stage0/frozen-t1-city-2026-12-31.json $C/eval_t1.py $C/freeze_t1.py
