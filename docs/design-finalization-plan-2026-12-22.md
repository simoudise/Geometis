# SPECTRA design finalization on the Mac mini: revised plan (December 22, 2026)

Build chat. Status: APPROVED by Evangelos on December 22 ("1. approved, 2. change it, 3. yes, 4. yes"; register version 25). Section 3's decisions 2-4 are settled as recommended; the specifications of the secondary scores and the design criteria are in the test plan's change log (Dec 22 row).

Evangelos's rule (register version 24): finalize the design by experiments on the Mac mini before any move to Google Cloud, so that (1) the setup is sound to test the hypothesis, (2) the code has no leaks that could create expensive problems on Google Cloud, and (3) the experiments run efficiently without compromising (1).

Two independent reviewers checked the build chat's first proposal on December 22. Neither wrote the work. Reviewer 1 judged the plan's soundness (verdict: approve with changes). Reviewer 2 audited the training code and the cloud launcher for faults that could cost money. This plan takes in both reviews.

## 1. What the reviews changed

Reviewer 1:
- The first proposal fixed only the Teacher's design. The Distilled Model's targets and the H2 control depend on that design, so the plan must re-run Common, Distilled and one control under the chosen design.
- Recall@10 compares each entity with 1,000 validation entities drawn from the whole city. The original design trains on anchors from the whole city, so the score's pools resemble its training; the accelerated design trains on anchors inside one 2 km square. A score with local pools should sit beside the citywide score.
- No label-free score measures the form-versus-function objective that H1 depends on.
- The rules give all three models one training budget, so a stopping rule must produce one shared budget, not a separate stop for each run. For the Distilled Model and the control, the rules' criterion is recall plus fidelity.
- One seed per arm cannot attribute the check-5 gap; each decision run needs two seeds, compared by gain over the untrained encoder.
- The design must be chosen on Teacher and Common criteria declared in advance, never on the Distilled-versus-Common gap, so that the choice does not steer H2.
- The full program (stages 3 to 6, roughly 300 to 350 runs by the reviewer's count) costs about 12 times more under the original design on the Mac mini's step times; that figure should weigh in the decision.
- Four claims in the results document went beyond the data; they are corrected (commit after a4635bd).

Reviewer 2 found no memory growth in the training loop (bounded queue and one-thread workers tested), but found faults in how cloud runs are watched and restarted:
1. On the cloud machine no watchdog runs, and a dead batch worker leaves the run hung with no output (tested by killing a worker). The launcher waits for the 8-hour limit and then restarts, up to six times: up to 48 machine-hours, about $40.
2. The launcher ignores the machine's exit code and retries lasting failures (non-finite loss, wrong resume file, out of memory, missing CUDA) six times.
3. The launcher exits 0 after a failure, so a chained paid job starts anyway, as in December.
4. Any error from the "describe machine" call counts as "machine gone", so an expired sign-in can leave an orphan machine or create a second one.
5. DONE is written even when the final upload failed.
6. The graphics-processor (GPU) code has never run; full-neighborhood embedding could exceed the L4's 24 GB.
7. The device setting defaults to the processor, so a missing argument trains a GPU machine on its processor.
8. A run's identity omits the code commit, and old resume files stay in the bucket, so a run can resume old weights.
9. Checkpoints are not written atomically, and a preemption between saves can skip a checkpoint for good.
10. Software versions on the machine are not pinned.
11. guard.py works on Linux (tested), but its swap check does nothing on Google machines (no swap) and its time limit counts one launch only.
12. Smaller costs: no preemption handler, and the zone loop stops at the first quota error.

## 2. The plan

### Phase 0: no training; hours, not days

0.1. Fix reviewer 2's findings 1-5 and 7-11 in the code, each with a test in the cloud workspace: watchdog on the machine, retry only after a preemption that made progress, a cap on total machine-hours, correct exit codes, delete-on-exit, "not found" as the only sign of a deleted machine, DONE only after the files are verified in the bucket, required `--device cuda`, the commit in the run identity, refusal of a non-empty results folder, atomic checkpoint writes, pinned versions, a timeout on waiting for a batch.

0.2. Report what the rules require and the pilot did not report: untrained Recall@10 by type, and the matched share per entity type for the distillation pairs (status jobs on the Mac mini).

0.3. Profile one step for the four switch combinations (citywide or small-area anchors; anchors-only first view on or off), and check on identical batches whether the anchors-only view changes the gradients beyond the gate-entropy term. The code needs separate switches for the two changes, with an equivalence test that both switches together reproduce the accelerated design.

0.4. Estimate the full program's cost under each design, as a range, using the Mac mini's step times and a stated assumption for the GPU ratio (measured later in the smoke test).

### Phase 1: decision runs on the Mac mini (free)

1.1. Speed-up attribution (check 5). Citywide anchors with the anchors-only view, seeds 1 and 2, 20 epochs, compared by gain over the untrained encoder with the original-design runs of the same seeds. If it falls within 0.014 of the original, adopt it and drop the small-area-anchor arm; otherwise run the small-area-anchor arm too. Each run's time follows from 0.3.

1.2. Training budget (check 2). The chosen design, Teacher and Common, to 160 epochs with a checkpoint every 20 epochs, logging current memory each minute. The output is one shared budget for all models. Under the accelerated design each run takes about 2.5 hours; under the original design about 29 hours.

1.3. H2 pipeline under the chosen design. Distilled Model and one H2 control (Common distilled from a second Common seed), checks 1-4 again, fidelity and the matched share per type.

1.4. Second seeds for the chosen design at the chosen budget.

### Phase 2: first cloud run (paid, needs Evangelos's approval)

One on-demand machine capped at 30 minutes (about $0.50) runs reviewer 2's twelve checks: no other spectra machine running and an empty results folder; the GPU works and versions are logged; step timing with six workers; flat GPU and host memory; checkpoint and resume; a killed worker stops the run and the launcher does not restart it; a forced failure exits non-zero and deletes the machine; embedding memory measured or embedding moved to the Mac mini; DONE only after verified upload; no machines or disks left; real hours and dollars recorded. A cost estimate for stage 3 follows before any longer run.

## 3. Decisions for Evangelos

1. Approve, change or reject this plan.
2. Under the anchors-only view, parameters without a gradient skip their weight-decay step (accepted on December 17, register version 19, item 4). Reviewer 1 recommends giving them zero gradients instead, which restores normal weight decay. Change it, or keep the accepted behavior?
3. Declare two secondary label-free scores before phase 1: Recall@10 against local pools (entities within 2 km), and a form-to-function score for curb types (for H1). Approve, change or reject?
4. The design is chosen on Teacher and Common criteria declared in advance (Recall@10 gain and the two secondary scores), never on the Distilled-versus-Common gap. Approve?
5. The stage 2 questions stay open: the check 1 reading, the check 5 design (informed by 1.1), and the budget (informed by 1.2).
