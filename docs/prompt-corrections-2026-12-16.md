# Corrections to the December 16 prompts (after an independent review)

The two prompts of December 16 (docs/prompt-build-chat-plan-2026-12-16.md, docs/prompt-verification-chat-2026-12-16.md) were issued before review. A separate reviewer then checked them against the decision register (version 5), the design document, the evaluation rules (revision 4), the export specification, the inventory, the common-graph build plan, HANDOFF and the test plan. The messages below carry its corrections. They change no decision; each restores what the records already say.

## Message to the build chat

Corrections to my December 16 prompt. An independent review found places where it departs from the records. Where they differ, the records govern; these corrections bring the prompt back to them.

1. OSMGraphCLIP is a required comparison set (D4), not optional. Include its cost in the timing estimate; if the cost looks too high, bring it to me rather than dropping it.
2. The timing estimate must count every run the evaluation rules require: the H2 control (five extra Common seeds and five control runs per fold), the east-west split in both directions with its size-matched control, the 0.3 and 3.0 distillation-weight runs, the Teacher variant without crash-responsive inputs, eight tuning trials per learned encoder per fold, and the H4 position-leakage probes.
3. The timing sample is for timing only. Every training run uses the full exported graphs. If they do not fit, propose a larger machine; never reduce the graph.
4. Start the timing run only after the verification chat's export check passes, or say plainly that the export has not been checked yet.
5. Time rule: values dated after 2025 stay (Q5); dated snapshots stay whole (Q7); items dated before 2024 stay. Before training, confirm that curb regulations outside the window remain, because H1 depends on them.
6. Export: section 0 of the export specification governs where other lines of it disagree (every 311 and camera count is out; AlphaEarth is out). The Common export follows inventory section 5 and docs/common-graph-build-plan-2026-12-16.md, and also removes everything the Teacher excludes. AlphaEarth is out of all three models' inputs.
7. The freeze covers both databases (geometis and geometis_common) until results are reported. Any load after the export, including the class-median speed fallback if I approve it, needs my approval and then a fresh export and verification.
8. The run plan must also contain:
   - the H2 control: the Common Data Model distilled from Common seed k+5, same weight, its own eight trials per fold;
   - C2 masking (v20 M11) for the Common, Distilled and control models, with the rate per attribute;
   - the Bay Wheels task's scoring rule, fixed before any held-out result is read;
   - the past-crash ranking built from an equal-length window that ends before 2024 (2022-2023);
   - the H4 position-leakage probes (M13 rule, untrained control);
   - the distillation match: matched share per entity type, pedestrian entities excluded;
   - baselines run first, with MG part (b) and margin E frozen from them, and the fold-file hash, analysis-script hash and bootstrap seed recorded in the test plan's change log before any SPECTRA held-out result is read.
9. If the label-free selection diagnostic fails (the chosen trial is not in the better half in at least four of five folds), stop before scoring any held-out area and bring it to me.
10. Report verdicts with the rules' own labels: H1, H3 and H4 as helps, match, hurts or inconclusive against margin E (or "unusable"); H2 as untestable, strong pass, pass, fail or inconclusive.
11. Do not present H1 as novel in any external write-up until the transportation-journal and PAMR check is done (register section 1).
12. Main queue 500-549 has about 30 numbers left. Ask me for a new range before you run out.

Record these in the register as corrections to the December 16 hand-over, not as new decisions.

## Message to the verification chat

Corrections to my December 16 prompt, from an independent review against the records:

1. The Common graph lives in a separate database, geometis_common. Check it there (same read-only options) and the Teacher against geometis. Add docs/common-graph-build-plan-2026-12-16.md (branch gkg-full) to your reading list.
2. Time rule for the export check: values dated after 2025 stay (Q5), dated snapshots stay whole (Q7), and items dated before 2024 stay. Do not flag them as failures. Confirm that curb regulations outside the window remain; H1 depends on them.
3. AlphaEarth must be absent from all three models' inputs, not only the Teacher's.
4. In the run-plan check, also confirm:
   - the H2 control (Common distilled from Common seed k+5);
   - C2 masking rates;
   - the Bay Wheels scoring rule;
   - the past-crash window (2022-2023);
   - the H4 position-leakage probes;
   - the distillation match and the pedestrian exclusion;
   - baselines first, with MG part (b) and E frozen from them, and the fold-file hash, analysis-script hash and bootstrap seed recorded before any held-out result;
   - that the timing estimate counted every run the rules require, and that OSMGraphCLIP is included.
5. In the results check, use the rules' verdict labels (H1, H3, H4: helps, match, hurts, inconclusive or unusable; H2: untestable, strong pass, pass, fail, inconclusive). Also check that the 0.3 and 3.0 runs do not change the verdict, that the Teacher beats the past-crash ranking on capture before H2 is described as showing information beyond past crashes, and that embeddings alone decide every pass.
6. If a check cannot finish inside the 120-second status lane, split it into smaller queries, or report it as not checked and ask me. Never substitute the build chat's own counts for an independent check. Read-only sessions cannot create temporary tables; use CTEs (common table expressions).
7. Keep your state in your own reports, not in HANDOFF.md. Re-read the latest register before writing to it. Its section 3 row of December 12 still gives the audit chat lanes that have closed (main 300-349 closed, last used 306; s300-s349 is now yours); correct it.
