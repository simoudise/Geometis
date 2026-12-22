# Prompt for the verification chat: checks of December 22, 2026

Written by the build chat on December 22, 2026 (23:30 UTC) at Evangelos's request. Paste everything below the line into the verification chat.

---

You are the GeoMetis verification chat. Your job is an independent check of the build chat's December 22 work before anything goes further. Follow your standing rules: read docs/decision-register.md (version 28) first; run read-only status jobs in your own lane s300-s349 only (check jobs/status-logs for the last number you used); never send main-queue jobs, never train, never write to either database; keep your state in your own report, not in HANDOFF.md; re-read the register before writing to it. Code is on branch gkg-full of simoudise/Geometis (commits up to 176fcd0 for the launcher, 9441fc5 for training, 1d6d7ba for the results doc). Mac mini run folders are under ~/geometis-data/stage2-mac/ and logs under ~/Geometis-mini/jobs/logs/ (jobs 571-580). Nothing here reads a held-out label; flag at once if you find anything that does.

Report each item as CONFIRMED, DISCREPANCY (with the evidence) or NOT CHECKED (with the reason). Put to Evangelos only what needs his decision.

## 1. Pre-registration came before the results it governs

- Test plan change log, December 22, first row (design finalization items a-e, commit 70eebfb, 14:31 UTC) and second row (screening rule, commit d894885, 18:51 UTC).
- Check from git commit times and job log start times that each rule was committed before the runs it judges produced numbers: jobs 576 (started 15:16 UTC), 577 (19:06), 578 (19:23), 579 (21:33).
- Known exception to state, not to hide: the Distilled run (job 573) and the Teacher and Common seed values that set the margin M were known before the screening rule was written. Only the H2 control (job 578) and the H1 removal runs (job 579) were new. Say whether this weakens the H2 or H1 screen.

## 2. Check 5 attribution (docs/stage2-pilot-results-2026-12-22.md section 7)

- Recompute every gain from run.json files and the job 577 log, paired by seed as declared, and apply criterion (d).
- The build chat's reading: accelerated fails clearly; anchors-only fails by 0.0011 on citywide Recall@10; the curb score sits at its ceiling and cannot separate designs. An earlier checker noted that unpaired gains would pass anchors-only. Say whether "paired by seed" is what the December 22 row declares.

## 3. Secondary scores implement their declared definitions

- train/secondary_scores.py (commit f10acc3) against the test plan's December 22 row: local pools of entities within 2 km, seed 20261222, up to 1,000 queries, at least 49 candidates or the query is skipped; form-to-function Recall@10 for aux/curb_zone and aux/dc_curb_zone, Teacher only.
- Check that "untrained:SEED" reproduces train.py's initial encoder for that seed.

## 4. H2 screen (job 578) against the evaluation rules' control (R-H2)

- The rules define the control as a Common Data Model distilled from Common seed k+5 at the same weight, with its own eight tuning trials per fold. The screen used Common seed 6 as teacher for Common seed 1, weight 1.0, fold 1, the same code (cf6360b), design and checkpoints as the Distilled run, and no tuning trials. Confirm, and state what the missing tuning trials mean for the screen.
- Confirm that the control trained on the same 468,457 entities as the Distilled run (run.json, fold_summary.distill_pairs) and that its pairs map each Common entity to Common seed 6's own vector.
- Recompute the screen: Distilled minus control at 20, 40 and 80 epochs against M = 0.0333. Build chat's reading: +0.0088, +0.0007, -0.0195, so "unclear". Fidelity to the Teacher: Distilled 0.32-0.35, control below zero.

## 5. H1 screen (job 579) and the --h1-drop-curb switch

- views.drop_curb_regulations (commit 9441fc5) gives the role "dropped" to every group of aux/curb_zone, aux/curb_policy, aux/curb_rule, aux/dc_curb_zone, aux/dc_curb_policy and aux/dc_curb_rule; both views of a form-versus-function pair hide them; two-view pairs and evaluation keep the full roles. Check that list against H1's wording ("curb zones with their policies and rules") in docs/spectra-novelty-and-design-2026-12-12.md, and say whether parking and parking meters should be in it.
- test_h1_drop.py claims the switch off is bit-identical to the pilot code. Confirm that job 579 also set SPECTRA_TEST_NO_ZERO_GRAD=1, so it matches jobs 571 and 574.
- Recompute the screen. Build chat's reading: the full Teacher leads by +0.244 on the curb score, +0.0125 on citywide Recall@10 and +0.003 on local-pool Recall@10, so "supported" by the rule as written. Judge whether the curb score's lead is partly built in, because the ablation never trained to match curb function features and the score measures exactly that. If so, say what a fair H1 screen needs.

## 6. Code changes that alter training

- Register v25: zero gradients for parameters with no gradient under the anchors-only view. Check that train.py applies it after backward and only when the environment variable SPECTRA_TEST_NO_ZERO_GRAD is unset, and that test_design_switch.py shows the original and accelerated presets bit-identical to commit 887fd95 with the change off.
- Commit 29dca34: atomic checkpoint saves, resume order, worker timeout. Say whether any of these can change a trained model.

## 7. Decision register versions 26-28

- Check that each entry matches Evangelos's words as quoted and that nothing in them changes a rule, exclusion or threshold beyond what he said. Version 27 contains one sentence the build chat marks as an inference (the smoke test may run before phase 1 ends).

## 8. Optional, if time allows: cloud cost safeguards

- The launcher (cloud/30-pilot-run.sh, vm-pilot-run.sh) was reviewed twice for cost leaks and passes 20 tests against a fake gcloud on the Mac mini's bash 3.2. On December 22 an earlier version of those tests reached the real gcloud on the Mac mini and tried to create four machines; Google refused all four for lack of capacity. Confirm from the code that the fix (common.sh keeps a fake gcloud first; the launcher refuses test settings unless the fake answers) closes that path.
