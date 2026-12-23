# Stage 2 pilot results (fold 1), December 22, 2026

Build chat. All six checks are evaluated below; the verification chat has not yet checked them.

## Summary

Checks 3, 4 and 6 are GO. Check 1 is STOP as written (the by-type condition fails; the mean gains pass). Check 5 is STOP (the original design learned more per epoch than the accelerated design). Check 2 picks 80 epochs, the largest budget tested; every model's best checkpoint was its last one. Under the approved rules, any STOP stops spending, so stage 3 does not start until Evangelos decides.

## 1. What ran

Evangelos decided on December 21 to run the pilot on the Mac mini first, on the whole city (register version 23). Every run used the fold file of December 7 (SHA-256 736a5b4d...), fold 1, the Mac mini's processor, six batch workers, and the approved accelerated design unless noted. Each run had checkpoints at 1x, 2x and 4x Test 2's budget (20, 40 and 80 epochs; 1,480, 2,960 and 5,920 steps). No crash label or other task label was read. Nothing ran on Google Cloud.

| Run | Job | Graph | Seed | Epochs | Minutes | Result |
|---|---|---|---|---|---|---|
| Teacher | 571 | teacher | 1 | 80, with full-neighborhood embeddings | 73 | finished |
| Common | 572 | common | 1 | 80 | 56 | finished |
| Distilled (weight 1.0) | 573 | common, with 633,135 Teacher-to-Common pairs | 1 | 80 | 57 | finished |
| Teacher, accelerated | 574 | teacher | 2 | 20 | 17 | finished |
| Teacher, original design | 574 (killed), rerun in 575 | teacher | 1 | 20 | 215 | the 574 attempt was killed by macOS for low swap (fault fixed); the 575 rerun finished |
| Teacher, original design | 575 | teacher | 2 | 20 | 217 | finished |

The 633,135 pairs are the Teacher's embedded source entities (2,268,335) that have a Common match under match.py.

## 2. Measurements

Recall@10 is the label-free cross-view score on validation group 0 (mean over types). The position probe is the ridge R-squared of map position from the vectors. Fidelity is the mean cosine between a model's vectors and the Teacher's vectors for 5,000 matched validation entities.

| Run | Untrained | 20 epochs | 40 epochs | 80 epochs |
|---|---|---|---|---|
| Teacher, Recall@10 | 0.250 | 0.370 | 0.371 | 0.444 |
| Teacher, position R-squared | 0.247 | 0.078 | 0.067 | 0.059 |
| Common, Recall@10 | 0.197 | 0.323 | 0.351 | 0.372 |
| Common, position R-squared | 0.280 | 0.124 | 0.092 | 0.101 |
| Common, fidelity (fidelity_post.py) | | -0.033 | -0.018 | -0.015 |
| Distilled, Recall@10 | 0.197 | 0.371 | 0.392 | 0.409 |
| Distilled, position R-squared | 0.280 | 0.107 | 0.092 | 0.104 |
| Distilled, fidelity | 0.013 | 0.321 | 0.349 | 0.314 |
| Teacher seed 2, Recall@10 | 0.269 | 0.337 | | |
| Teacher seed 2, position R-squared | 0.265 | 0.077 | | |
| Teacher original design seed 1, Recall@10 | 0.250 | 0.420 | | |
| Teacher original design seed 1, position R-squared | 0.247 | 0.084 | | |
| Teacher original design seed 2, Recall@10 | 0.269 | 0.434 | | |
| Teacher original design seed 2, position R-squared | 0.265 | 0.085 | | |

Gain in Recall@10 over the untrained encoder, by type (status job s553):

| Run | Checkpoint | Types | Types with a gain of 0.10 or more | Mean gain |
|---|---|---|---|---|
| Teacher | 20 epochs | 10 | 4 | 0.120 |
| Teacher | 80 epochs | 10 | 6 | 0.193 |
| Common | 20 epochs | 8 | 3 | 0.127 |
| Common | 80 epochs | 8 | 4 | 0.176 |
| Distilled | 20 epochs | 8 | 3 | 0.175 |
| Distilled | 80 epochs | 8 | 3 | 0.212 |

Types that gain little or lose at 20 epochs: access points, intersection nodes, pedestrian nodes, curb zones and places in the Teacher; access points, city blocks, intersection nodes, pedestrian edges and pedestrian nodes in the Common and Distilled Models. Buildings, places and road segments gain the most in the Common graph; buildings, pedestrian edges, curb ramps and Digital Curb zones in the Teacher.

## 3. The six approved checks (test plan change log, December 18)

**Check 1, training learns: STOP as written.** The rule asks that Recall@10 averaged over types at the 1x checkpoint exceed the untrained encoder's by at least 0.10, "in at least half of the types". The mean gains pass for all three models (0.120, 0.127, 0.175). The by-type condition fails for all three: 4 of 10 types in the Teacher and 3 of 8 in the Common and Distilled Models gain 0.10 or more. The rule's wording can also be read as asking only for the mean; this report does not choose a reading. Evangelos decides, after the verification chat's check. At 80 epochs the Teacher (6 of 10) and the Common Model (4 of 8) meet the by-type condition and the Distilled Model (3 of 8) does not.

**Check 2, training budget: 80 epochs (5,920 steps).** Each model's best checkpoint is its last one, and no earlier checkpoint lies within 0.01 of it (the closest gaps are 0.072 for the Teacher, 0.022 for the Common Model and 0.016 for the Distilled Model). The rule therefore picks 80 epochs for all three. Three checkpoints show only that the last one scored best; they do not show a steady rise (the Teacher was flat from 20 to 40 epochs, 0.370 to 0.371, then reached 0.444 at 80), and the Distilled Model's fidelity fell from 40 to 80 epochs. The rule can only pick among the checkpoints tested and cannot show whether a larger budget would score higher. Evangelos asked on December 21 whether the code has a stopping criterion; it does not, and his Contra Costa criteria are not yet in hand.

**Check 3, distillation pulls: GO.** At the chosen budget the Distilled Model's fidelity is 0.314 and the Common Model's is -0.015, a difference of 0.33 against the threshold of 0.10. The Distilled Model's fidelity was highest at 40 epochs (0.349).

**Check 4, position leakage: GO.** Every trained checkpoint's position R-squared is below its untrained encoder's (Teacher 0.247 to 0.059; Common 0.280 to 0.101; Distilled 0.280 to 0.104).

**Check 5, original versus accelerated: STOP.** At 20 epochs the accelerated design scored 0.370 (seed 1) and 0.337 (seed 2), a mean of 0.354. The original design scored 0.420 and 0.434, a mean of 0.427. The accelerated design is lower by 0.073, and the rule allows at most the original design's seed difference, 0.014. Under the rule, Evangelos decides which design stages 3 and 4 use. Facts that bear on that decision, measured on the Mac mini's processor:
- The original design takes about 8.7 seconds per step and the accelerated design about 0.7, so 20 original epochs took 3.6 hours and 80 accelerated epochs took 1.2 hours (including the embeddings).
- The accelerated Teacher at 80 epochs (0.444, seed 1) scored about the same as the original runs at 20 epochs (0.420 and 0.434). The difference lies within the accelerated design's own seed spread (0.033), it is not the comparison the rule makes (the rule compares equal epochs), and no original run went past 20 epochs.
- Position leakage was similar: R-squared 0.084 and 0.085 for the original design against 0.078 and 0.077 for the accelerated design at 20 epochs.
- The ratio of step times on Google Cloud graphics processors is not measured.

**Check 6, health and cost: GO, with two code faults found and fixed.** No run produced a non-finite loss. Peak memory stayed below the Mac mini's 24 GB for every finished run (the watchdog's figure of 17.4 GB adds the workers' shared pages more than once). The Mac mini runs cost nothing, so the cost condition does not bite on this machine. The earlier cloud attempt of December 18-19 (jobs 566-568) produced no result and was billed: Google Cloud billing shows a little over $10 in total for the project, of which about $6 came from that attempt, against the plan's estimate of about $4 for stages 1 and 2. Two faults in the training code surfaced and are fixed: the batch workers hung after the fork on Linux (the December 18-19 cloud pilot; commit 42c81eb, test_fork_safety.py), and finished batches piled up without limit when the training loop was slow (job 574; commit 887fd95, test_prefetch_bound.py). Neither fix changes a trained model (test_prefetch.py).

Not yet reported, and required: the untrained Recall@10 by type (needed to judge check 1's by-type threshold for types near the floor or the ceiling), and the matched share per entity type for the distillation pairs (rule R-W). Both are computable from files on the Mac mini.

## 4. What this does not show

These numbers say nothing about crash prediction or any other task; no label was read. The Distilled Model's higher Recall@10 than the Common Model's (0.409 against 0.372 at 80 epochs) is a label-free score on validation group 0 of one fold and one seed; H2 is decided only by the rules' held-out tests in stage 4. The runs used the Mac mini's processor; later stages on Google Cloud graphics processors will give numerically different results for the same settings.

## 5. For the verification chat

1. Recompute the by-type gains and the six checks from the run.json files in ~/geometis-data/stage2-mac/ (read-only status jobs).
2. Say whether check 1's wording admits the mean-only reading, and whether the 0.10 by-type threshold is reachable for types whose untrained Recall@10 is already high or near zero.
3. Say whether check 2's rule is adequate when every model's best checkpoint is its last one.
4. Recompute check 5 from the five Teacher runs, and say which of the speed-ups could cause the original design's higher score at equal epochs: anchors drawn from one small area (speed-up 3), or the anchors-only first view (speed-up 1) with its side effect on weight decay. Full-neighborhood inference (speed-up 2) does not enter Recall@10 during training, and Spot machines (speed-up 4) change no computation.

## 6. Decisions for Evangelos

1. Check 1: whether the rule reads "mean gain of at least 0.10 and a gain of at least 0.10 in half of the types" (STOP) or "mean gain of at least 0.10" (GO).
2. Check 5: which design stages 3 and 4 use, the original (better per epoch, about 12 times slower per step on the Mac mini) or the accelerated, and whether any further measurement should come first.
3. Check 2: whether stage 3 keeps the 80-epoch budget although every model's best checkpoint was its last one, or whether a stopping criterion (his Contra Costa criteria, once in hand) sets the budget instead.

## 7. Check 5 attribution: which part of the speed-up costs quality (added December 22, 20:05 UTC)

Jobs 575-577 on the Mac mini, free. Teacher Model, fold 1, 20 epochs, seeds 1 and 2. Gains are over the untrained encoder of the same seed. The rule was declared before these runs (test plan change log, December 22, item d): a faster design is adopted only if none of its three gains falls short of the original design's by more than the larger of the two designs' seed differences. An independent agent recomputed every number below and confirmed them.

| Design | Seconds per step | Citywide Recall@10 gain (s1, s2; mean) | Local-pool Recall@10 gain | Curb form-to-function gain |
|---|---|---|---|---|
| Original (citywide anchors, full first view) | about 8.7 | 0.170, 0.165; 0.167 | 0.188, 0.190; 0.189 | 0.796, 0.767; 0.781 |
| Anchors-only (citywide anchors, anchors-only first view) | about 5 | 0.160, 0.149; 0.155 | 0.203, 0.195; 0.199 | 0.796, 0.767; 0.781 |
| Accelerated (one small area per step, anchors-only first view) | about 4 | 0.120, 0.068; 0.094 | 0.125, 0.133; 0.129 | 0.792, 0.765; 0.778 |

- The accelerated design fails the rule. Its citywide shortfall is 0.073 against an allowance of 0.052, and its local-pool shortfall is 0.061 against 0.008.
- The anchors-only design fails the rule narrowly. Its citywide shortfall is 0.0127 against an allowance of 0.0116, a miss of 0.0011. It beats the original on the local-pool score by 0.010 and ties on the curb score.
- Attribution: drawing each step's anchors from one small area causes most of the loss (citywide gain 0.155 down to 0.094). The anchors-only first view costs little (0.167 down to 0.155).
- Limits, stated by the checker: the curb score sits at or near its ceiling of 1.0 for every trained design, so it cannot separate designs. Two seeds give a rough noise estimate, and the anchors-only verdict rests on a margin of 0.0011.
- Correction after the verification chat's check (docs/verification-dec22-checks-2026-12-22.md, item 2): rule (d) declares gains over the untrained encoder, but it does not say whether the allowance ("the two designs' seed differences") is taken on the gains or on the raw scores. The fail above uses the gains. On the raw citywide Recall@10 the allowance is 0.0137, and anchors-only passes every score on the Teacher. The screening rule of the same day takes its seed difference on raw scores. Rule (d) also names the Common Model, which has not run under the original or anchors-only design. The choice of reading is Evangelos's.
- Timing (verification chat, item 1): rule (d) was committed at 14:31 UTC, after the original and accelerated runs (jobs 571, 574 and 575) had reported. Only the anchors-only runs (job 576) were new.
- Confound (verification chat, item 6): the anchors-only runs used code 56f9d2d with the zero-gradient change of register v25; the original and accelerated runs used code from before it. The step from accelerated to anchors-only therefore changes two things, so the attribution above is approximate. The design rule compares outcomes and is not affected.
- The rule as declared selects the original design. A third seed, or a change of rule, is Evangelos's decision.

## 8. First screens of H2 and H1 (added December 22, 23:35 UTC)

Screening rule: test plan change log, December 22, second row (register v27). Label-free; no held-out label read. Margin M = 0.0333 (Teacher seeds 1 and 2 at 20 epochs; Common seeds 1 and 6 differ by 0.0083). An independent agent recomputed every number.

**H2 (job 578 against job 573).** The control is Common seed 1 distilled from Common seed 6, same code, design, fold, seed, weight and the same 468,457 distillation entities as the Distilled run.

| Epochs | Distilled Recall@10 | Control Recall@10 | Difference | Distilled fidelity to Teacher | Control fidelity to Teacher |
|---|---|---|---|---|---|
| 20 | 0.371 | 0.363 | +0.009 | 0.321 | -0.056 |
| 40 | 0.392 | 0.392 | +0.001 | 0.349 | -0.078 |
| 80 | 0.409 | 0.428 | -0.020 | 0.314 | -0.077 |

Verdict by the rule: unclear. The Distilled model copies the Teacher's vectors (fidelity 0.31 to 0.35), but a control that copies another Common model gains just as much on this label-free score, and leads at 80 epochs. On this score, distillation helps as a training signal whatever the teacher knows. The score is not H2's held-out tasks, so this is not an H2 verdict.

**H1 (job 579 against jobs 571 and 574).** The Teacher with curb regulations dropped from the function view, seeds 1 and 2, 20 epochs.

| Score (seed mean) | Full Teacher | Without curb regulations | Full minus ablation |
|---|---|---|---|
| Curb form-to-function Recall@10 | 0.997 | 0.753 | +0.244 |
| Citywide Recall@10 | 0.354 | 0.341 | +0.013 |
| Local-pool Recall@10 | 0.320 | 0.317 | +0.003 |

Verdict by the rule: supported. The checker judged the curb lead largely built in: the ablation never trained to match curb function features, and the curb score measures exactly that. The general scores show no difference beyond M. A fair H1 screen needs a score that the removal does not decide by construction, such as a held-out task, which the screen may not read.

## 9. Rule (d) under the raw-score reading, Teacher and Common (added December 23, 09:45 UTC)

Evangelos chose the raw-score reading on December 22 (register v29): gains are over the untrained encoder of the same seed, and the allowance is the larger of the two designs' seed differences in the raw score. Job 582 (Mac mini, free, code 9441fc5) ran the Common Data Model under the original and anchors-only designs, fold 1, seeds 1 and 2, 20 epochs. An independent agent recomputed every number below and confirmed them.

| Model, score | Original mean gain | Anchors-only mean gain | Shortfall | Allowance | Result |
|---|---|---|---|---|---|
| Teacher, citywide Recall@10 | 0.1673 | 0.1546 | +0.0127 | 0.0137 | within |
| Teacher, local-pool Recall@10 | 0.1892 | 0.1991 | -0.0099 | 0.0073 | within (anchors-only higher) |
| Common, citywide Recall@10 | 0.2381 | 0.2321 | +0.0059 | 0.0176 | within |
| Common, local-pool Recall@10 | 0.2365 | 0.2275 | +0.0090 | 0.0154 | within |

- The anchors-only design meets rule (d) under the reading Evangelos chose. The curb score (Teacher only) ties at its ceiling and is reported as a description.
- Step times on the Mac mini processor: Teacher about 8.7 s per step (original) and about 5 s (anchors-only); Common about 7.3 s (original) and about 3.8 s (anchors-only).
- Fragility, stated by the checker: the smallest headroom is 0.0010 (Teacher citywide). On three of the four comparisons the allowance comes from anchors-only's own seed difference. If the allowance were the original design's seed difference alone, or the smaller of the two, anchors-only would fail. Two seeds per design give a rough noise estimate.
