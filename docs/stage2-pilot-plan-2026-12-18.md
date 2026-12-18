# Stage 2: fold-1 pilot, go/stop thresholds (draft, December 18, 2026)

INTERNAL. Build chat. DRAFT for Evangelos and the verification chat. Under register version 15, the go/stop thresholds go into the test plan's change log before stage 2 spends anything. Stages 1 and 2 together have a spending cap of about $25. About $4 has been spent so far.

## 1. What the pilot runs

All runs train in fold 1, on the r2 export, with the code at the commit the independent re-review passes. No task label is read anywhere in stage 2.

| Run | Graph | Seed | Training | Checkpoints |
|---|---|---|---|---|
| Teacher | teacher | 1 | 4 × Test 2's budget | 1×, 2×, 4× |
| Common | common | 1 | 4 × Test 2's budget | 1×, 2×, 4× |
| Distilled (weight 1.0) | common, with the pairs from the Teacher run | 1 | 4 × Test 2's budget | 1×, 2×, 4× |
| Original-versus-accelerated check | teacher | 1 and 2, each design | 1 × Test 2's budget | end only |

- **Test 2's budget** is 20 epochs, each epoch one step per 2 km square that holds at least 16 training entities (Test 2's rule). San Francisco has 93 such squares; fold 1's training area holds fewer.
- **The original-versus-accelerated check** compares the original design (city-wide anchors, full first view) with the accelerated design (tile anchors, anchors-only first view, register version 18). Evangelos asked for it to be possible before the settings are fixed.
- **Cost estimate:** about 10 L4-hours on demand (about $8.50), less on Spot machines; 1.99 s per Teacher step before the execution speed-ups. A spending report goes to Evangelos before stage 3.

## 2. What the pilot measures (all label-free)

- **Cross-view Recall@10** on the validation group (source CV group 0, 1 km blocks dealt at random with seed (20261207, fold); register version 19 work), on the 256-dimension relational block, with fixed pools of 1,000 entities per type for every type with at least 1,000 validation entities. The untrained encoder is measured first, then each checkpoint.
- **Distillation fidelity:** the mean cosine similarity between the Distilled Model's relational block and the Teacher's, on matched validation entities. The Common Model's own fidelity gives the reference.
- **Position leakage (H4's probe, the M13 rule):** the R-squared of a ridge regression from the relational block to the entity's x and y on validation entities, compared with the same probe on an untrained encoder.
- **Cost and health:** seconds per step, peak memory, any non-finite loss, and the cost per run.

## 3. Go/stop thresholds (PROPOSED)

Stage 3 starts only if every GO condition holds. Any STOP condition stops spending, and the result goes to Evangelos.

1. **Training learns (each of the three models).** GO: the Recall@10 averaged over types at the 1× checkpoint exceeds the untrained encoder's by at least 0.10 (absolute), in at least half of the types. STOP otherwise.
2. **Training budget for stages 3 and 4.** Each model takes the smallest checkpoint whose Recall@10 lies within 0.01 of that model's best checkpoint. All three models then use the largest of the three budgets so chosen, because the rules give them the same training budget (design, section 4). This is a GO rule with no stop outcome.
3. **Distillation pulls.** GO: the Distilled Model's fidelity at the chosen budget exceeds the Common Model's fidelity by at least 0.10. STOP otherwise, because H2 would then test a distillation that did not take hold.
4. **Position leakage.** GO: no trained model's probe R-squared exceeds the untrained encoder's, the same direction as Test 2's M13 result. STOP otherwise; that result goes to Evangelos as an H4 finding before any spending.
5. **Original versus accelerated.** GO: the accelerated design's mean Recall@10 over seeds 1 and 2 is no lower than the original's by more than the difference between the two seeds of the original design. STOP otherwise, and Evangelos decides which design stages 3 and 4 use.
6. **Health and cost.** GO: no non-finite loss, peak memory below the machine's limit, and a cost per run no more than 1.5 times this plan's estimate. STOP otherwise.

The numbers 0.10, 0.01 and 1.5 are proposals with no prior data behind them. The verification chat should check whether they can fire in both directions.

## 4. Change-log entries to record before stage 2

1. **Distillation term:** the cosine distance is averaged over the two training views. Rule R-W allows this (verification chat, December 18).
2. **Anchors-only first view, side effect:** parameters that no anchor depends on get no gradient in that step, so AdamW skips their weight-decay and momentum updates there. Evangelos accepted this on December 17 (register version 19, 4a); the pilot measures its effect through check 5.
3. **Fold file:** folds-2026-12-07.csv, SHA-256 736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882, reproduced by the verification chat.
4. **Label-free criterion details (PROPOSED here):**
   - Validation group: source CV group 0 of each fold. Its entities stay in the graph as neighbors but are never anchors or negatives.
   - Pools: 1,000 entities per type, fixed seed, for every type with at least 1,000 validation entities.
   - Score: the mean over types.
   - Views: two-view augmentations with a fixed seed.
5. **Teacher-to-Common match (PROPOSED for types the rules do not name):** entity types other than road segments and intersections match on the same URN and class, one to one (match.py). Pedestrian entities are left out.
6. **Gate entropy:** the regularizer averages over every destination entity of a layer; Test 2 averaged per type and layer. Found by the second code review; recorded rather than changed (PROPOSED).
7. **Negative candidates:** drawn from every training entity of the type inside the 50-1,000 m band, not from Test 2's tile plus a 750 m halo. Inside the 1 km band the difference is small; recorded (PROPOSED).
8. **Area entities other than tracts** (walksheds, districts, natural areas) take their fold role from their centroid (verification chat found no rule against it); recorded.
9. **Auxiliary property keys** follow export spec appendix C: numeric and categorical keys enter, times of day enter as hours, free text, identifiers, location codes and calendar dates stay out (gkgraph._aux; second code review, defect 4). The key-by-key list from job 552 goes to the verification chat.

