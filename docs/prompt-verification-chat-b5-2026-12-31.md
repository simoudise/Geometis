# Prompt for the Verification Chat: Item B5 (December 31, 2026)

Paste everything below the line into the existing GeoMetis verification chat, after the macOS updates of the Mac mini and the MacBook are done and checked.

---

Run check B5 of Part B now: Step 0 (the reasoned label R5 and the rules that fire on missing data) and the new T1 margins. B4 is settled. B6 is not ready. Nothing trains until B5 and B6 pass.

**My answers to your B4 report** (register version 89):
- **Schools.** The build chat reads classified_by = "name" as a match between a UKO class name and the map's category or a level of its taxonomy, not the place's own name (07-gkg-builder/gkg/stage3_places.py, classify and its call in run). Check this in the code and the data. Correct your report if it holds; if not, say so.
- **RE-04 stays in E2** as a stated exception to section 4 of the pass-rule supplement.
- Your other recommendations stand. The register records the crash counts that you saw.

**Rules.** Follow the Method section of your December 27 prompt (docs/prompt-verification-chat-2026-12-27.md, branch gkg-full), with these changes:
1. **Status numbers.** Use s448 to s479 only.
2. **Access to the Mac mini.** If the shell tool on my MacBook does not start, copy each script to /Volumes/Geometis-mini/jobs/status-inbox and read its log from /Volumes/Geometis-mini/jobs/status-logs with the file tools.
3. **Independence.** Write your own code. Do not use the build chat's counts, or its agents' recounts (jobs 675 and 678), as evidence.
4. **Crash records.** For this item you may read the crash labels, because Step 0 is about them: gkg.tims_crash and gkg.crash_attachment for San Francisco, and the label files under ~/geometis-data/stage0. Print totals for the city, scores and ratios only. Print no crash count for a rule, a block, a fold, a street or a place. Counts of units are allowed.
5. **Limits.** Train no model of the neurosymbolic design, change nothing that you did not create, and propose no change to a rule, a value or the formula because of a score (register version 86, AA).

**Reading order.** Update your clone first.
1. The register, docs/decision-register.md, versions 86 to 89 (branch ontology-audit, or the project copy).
2. On branch gkg-full: docs/HANDOFF.md (newest entry); docs/step0-specification-2026-12-31.md; docs/rule-set-freeze-2026-12-31.md; docs/stage0-t1-frozen-margins-2026-12-23.md; docs/pass-rule-supplement-2026-12-27.md (frozen).

3. Open docs/step0-results-2026-12-31.md only after you have written down your own numbers. The logs of jobs 671, 674, 675 and 678 and the newest HANDOFF entry show some of its results too.

**Files on the Mac mini.** Under ~/geometis-data/stage0: the inputs in city/; the saved predictions in eval-t1-city/B0/f{0-4}-s0-pred.parquet and eval-t1-city/m2/f{0-4}-s{1-5}-pred.parquet; the margins in frozen-t1-city-2026-12-31.json; the labels by type and the scores in step0/. The rule facts and values for both Low draws are in ~/Geometis-mini/work/spectra/r665.

## B5. Step 0

**Order and freeze**
- Check that the rule set, the formula and the scoring scripts were frozen before job 674 read a crash label, and that the scripts that ran equal the frozen hashes. The logs are in jobs/logs on the Mac mini, and the job scripts are in 07-gkg-builder/spectra/nesy/checks.
- Check that no rule, value or formula changed after the scores.

**Inferred values (R3): this check is void.** No rule writes an inferred value, so Step 0 has nothing to score there. Confirm that no rule of the frozen set writes one.

**The reasoned label (R5)**
- Check that the formula, the groups, the fallbacks and the scoring of the scripts are those of sections 3 and 4 of the specification.
- Recompute the crash labels by type from the database and compare them with the label file.
- Recompute the scores of R5 and B0 and the ratios of observed to expected crashes, and compare them with docs/step0-results-2026-12-31.md.
- Check that a fold's held-out and buffer units enter neither its rates nor its scores.
- Check that R5 enters no input list of a crash model.
- Say which statements of the results document are too strong or wrong.

**Rules that fire on missing data**
- Recompute section 3 of the results document. Say whether one-way access rules, which the count does not read, change it.

**The new T1 margins** (register version 88)
- Check that the label table holds exactly the 52,118 units in the city, and that M2 differs from its December 23 version only in the traffic-stress values with changes dated 2024 and 2025.
- Do not refit M2, because a refit takes over an hour. Report the refit as NOT CHECKED.
- Say whether freeze_t1.py, which computed the margins, was fixed before job 671 ran. The freeze document does not list it.
- Recompute B0's predictions, the deviance and capture of B0 and M2 from the saved predictions, and every margin. The rule is 10% of the gap between B0 and M2.
- Say whether anything in the procedure differs from the December 23 freeze beyond the changes that version 88 names. The build chat reports one: capture now takes exactly 10% of the intersections instead of rounding down.
- Say how the units where B0 predicts zero affect the margin, and whether I need to know more about them before the gate.

## Report

Mark each item CONFIRMED, DISCREPANCY (with evidence) or NOT CHECKED (with the reason). Write the report as docs/verification-b5-2026-12-31.md on branch gkg-full, and put a copy in the project. Then tell me in plain English what passed, what failed, and which questions need my decision, each with a recommendation.
