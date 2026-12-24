# Stage 0, task T1 (injury crashes): frozen margins for the verification chat

INTERNAL. Build chat, December 23, 2026, 22:41 UTC. Transfer plan section 11, item 3 (register v40) requires these values to enter the test plan's change log, with the analysis script's hash, before step 3 reads any held-out result. No step 3 model has run.

## Inputs

- Runs: Mac mini job 589 (eval_t1.py, commit 5ff71be): B0 on folds 0-4 (no seed); M2 and M2-common on folds 0-4 with head seeds 1-5. No run failed. Jobs 586-588 failed before any held-out label was read (causes in docs/HANDOFF.md, December 23 entries).
- Labels and features: ~/geometis-data/stage0/features/t1-crash-b0.parquet (job 559), t1-m2.parquet and t1-m2-common.parquet (job 587, features_m2.py commit 5085fb8).
- Freeze script: freeze_t1.py, commit 73c9a81, SHA-256 744a3ab161180800d80c7b1da066eda0cf39556572626ca19615c441e30ecbb2; run as status job s590. Output on the Mac mini: ~/geometis-data/stage0/frozen-t1-2026-12-23.json. Per-fold values: ~/Geometis-mini/work/spectra/stage0-t1-perfold-B0-M2.json.
- Fold file SHA-256 736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882; bootstrap seed 20261218.
- Independent check: a separate agent recomputed all 26 values from the per-fold file with its own script and found every one to match.

## Definitions

- Deviance: raw Poisson deviance of the segment and intersection heads, summed over the five held-out areas. Deviance refit: the same after one intercept per held-out area (sensitivity).
- Capture: share of held-out crashes on the top 10 (or 5) percent of units, by length for segments and by count for intersections, pooled over folds by crash count (PROPOSED pooling; please check).
- A feature set's value is the mean over its head seeds. Gap = B0 − M2 for deviance; M2 − B0 for capture. MG part (b) = 0.10 × gap. E = max(0.05 × gap, 0.01 × |B0|); in all six measures the 0.05 × gap term is larger, so the extension of the 1 percent term to capture (flagged earlier) changes nothing.

## Frozen values

| Measure | B0 | M2 | Gap | MG part (b) | E |
|---|---|---|---|---|---|
| Deviance (primary) | 38,012.28 | 23,405.19 | 14,607.10 | 1,460.71 | 730.35 |
| Deviance, intercept refit | 36,285.08 | 22,383.42 | 13,901.66 | 1,390.17 | 695.08 |
| Capture top 10%, segments | 0.25757 | 0.36029 | 0.10272 | 0.01027 | 0.00514 |
| Capture top 5%, segments | 0.13562 | 0.22502 | 0.08940 | 0.00894 | 0.00447 |
| Capture top 10%, intersections | 0.23576 | 0.52994 | 0.29419 | 0.02942 | 0.01471 |
| Capture top 5%, intersections | 0.14651 | 0.32169 | 0.17517 | 0.01752 | 0.00876 |

M2's pooled deviance across its five seeds runs from 23,155 to 23,606 (standard deviation 182).

## Reported beside the margins (no pass role)

M2-common: deviance 24,280.63 (refit 23,364.57); capture top 10% 0.34039 for segments and 0.50029 for intersections.

**Consequence for step 3, stated before any step 3 result.** M2 beats M2-common by 875 in deviance, which is less than MG part (b) (1,461). The teacher check (transfer plan section 5) needs the teacher to beat the common model by the larger of 2 × SE and part (b). The teacher is M2 plus every other attribute the input rules allow, so it may gain more than M2 does. But if the teacher adds little beyond M2, D will be untestable on T1: the detailed graph would then hold too little extra crash information beyond the common sources to distill.

## All six T1 baselines (added December 24, 13:40 UTC; no pass role)

Job 589 finished at 13:37 UTC with no failure. Status job s591 reran freeze_t1.py on all outputs: the frozen values above are unchanged. An independent agent recomputed every number below from the per-fold file (~/Geometis-mini/work/spectra/stage0-t1-perfold-all.json) and found all to match.

| Set | Deviance | Deviance, refit | Capture 10%, segments | Capture 10%, intersections | Deviance SD across seeds |
|---|---|---|---|---|---|
| B0 | 38,012 | 36,285 | 0.258 | 0.236 | (one run) |
| M2 | 23,405 | 22,383 | 0.360 | 0.530 | 182 |
| M2-common | 24,281 | 23,365 | 0.340 | 0.500 | 197 |
| Past-crash ranking (2022-2023 counts through the same head) | 23,948 | 22,494 | 0.251 | 0.653 | 0.004 |
| AlphaEarth | 33,002 | 29,416 | 0.224 | 0.257 | 490 |
| Random embeddings | 40,500 | 32,298 | 0.095 | 0.097 | 1,425 |

M2-common is worse than M2 on every one of the five seeds (paired difference +875, standard deviation 189).

What the table says, stated before step 3:
- The past-crash ranking nearly matches M2 on deviance and catches far more intersection crashes in its top 10 percent (65 percent against 53 percent). Restored rule (c) of register v40 compares the teacher and student with this ranking; on intersections, both will start behind it.
- AlphaEarth recovers about a third of the B0-to-M2 gap; random embeddings do worse than B0, as they should.
