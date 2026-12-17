# GeoMetis decision register

Started December 16, 2026 by the ontology audit chat, at Evangelos's request. Version 14 (December 17, 2026, build chat: records Evangelos's approval of new Mac mini job ranges for the build chat). Version 13 (December 17, 2026, build chat: records Evangelos's two decisions on the plan step 3 timing report, docs/spectra-timing-2026-12-17.md: training runs on Google Cloud, and OSMGraphCLIP uses its full map-graph encoder). Version 12 (December 17, 2026, verification chat: records Evangelos's two decisions on the export check, docs/verification-export-check-2026-12-17.md: the Common graph's missing value edges are rebuilt, and the Digital Curb policies stay). Version 11 (December 17, 2026, build chat: records Evangelos's decision to keep three place statistics the export spec left unsettled). Version 10 (December 17, 2026, build chat: records Evangelos's decisions on the category-cut reading and the statutory speed defaults). Version 9 (December 17, 2026, build chat: records Evangelos's approval of the class-median speed fallback). Version 8 (December 17, 2026, build chat: adds the category-cut question to section 1, raised in the step 1 report). Version 7 (December 16, 2026, verification chat: corrects the December 12 job-lane row in section 3; records Evangelos's corrections to the verification chat's prompt in section 7; lists the class-median speed question in section 1). Version 6 (December 16, 2026, build chat: records Evangelos's corrections to his December 16 hand-over prompt, section 7; they restore the records and are not new decisions). Version 5 (December 16, 2026, build chat: records the standing rules Evangelos attached to the plan when he handed it to the build chat). Version 4 (December 16, 2026, ontology audit chat: records the plan of December 16, the chat roles, and the H1 literature check). Version 3 (December 16, 2026, GKG chat: records Evangelos's December 16 answer to Q10). Version 2 (December 16, 2026, architecture chat: records the December 16 decisions on Q8, Q9, C1, C2 and C6; keeps Q10 and the process rules the GKG chat added on December 16).

## How every chat uses this file

1. Read this file before asking Evangelos anything. If a question is settled here, do not ask it; cite the entry instead.
2. When Evangelos decides something, record it here in the same turn: the date, his words or a faithful summary, and where the fuller record lives. Then update other documents.
3. If two records disagree, do not choose between them. List the disagreement under "Conflicting records" and put one question to Evangelos.
4. An entry here outranks any chat's memory of a decision. The fuller documents named in each entry outrank this summary on detail.
5. Before recording that something is settled by an existing rule (rather than by Evangelos directly), say so in the entry, because that is an inference.

Each entry gives its source. "HANDOFF" means docs/HANDOFF.md on branch gkg-full as of commit a6ad34f (December 16, 2026, 02:11 UTC) for version 1 entries, and as of commit c585ef2 (December 16, 2026, 17:21 UTC) for the December 16 entries. Entries older than November 20 and the detailed GKG build rules are not copied here; see "Fuller records" at the end.

## 1. Open: waiting on Evangelos

No question is open as of version 3. Q8, Q9, C1, C2, C6 and Q10 were decided on December 16 (sections 2, 4 and 5).

DECIDED December 17, 2026 (version 9): Evangelos approved the class-median speed fallback for the Common graph ("1. yes", answering the build chat's step 1 report). The build chat loads it before the export, so correction 7's fresh export is not needed. The question as asked: the class-median speed fallback is a derived (Tier D) value that is not among the six items approved in C6, so R-CS needs Evangelos to approve or reject it for the Common graph. Until he answers, the Common graph stores posted speed only. Source: docs/common-graph-build-plan-2026-12-16.md section 4 (branch gkg-full). Under section 7, correction 7, approving it after the export needs a fresh export and a fresh verification.

DECIDED December 17, 2026 (version 10; section 5): the category cut uses the "source can express it" reading. The question as asked, version 8: how the R-CS category cut applies. The December 12 definition says "categories present in all eight; San Francisco copy cut to that subset" but does not say whether the cut removes the items that carry a missing value or keeps the items and drops the value (replacing it with a coarser level present in all eight where one exists). The counts (jobs 521-522; docs/HANDOFF.md, December 16, 16:05 Pacific) show the choice matters most for 269 trunk road segments, a class that Sacramento, Fresno and Riverside lack inside city limits; removing them would cut through the road network. Nothing is cut until he answers, and the export waits for both open answers. The ontology audit chat's earlier questions (test 1 cleanup, New York replication; December 7-8) are withdrawn: the three-model design approved December 12 replaced them.

Deferred, not open: item 5b of docs/next-tasks-2026-12-08.md (how factor 18 enters tract fingerprint distances) waits for the fingerprint work and does not block SPECTRA (Q10, December 16).

Not a question for Evangelos, but still to be set before the run: the scoring rule for the Bay Wheels task (recorded in v21, section 9.9). H1's December 16 wording was checked on December 16 (docs/h1-literature-check-2026-12-16.md): no direct precedent found on arXiv, so H1 stays a candidate claim; transportation journals and PAMR (Liang et al., AAAI 2026) remain to be checked before H1 appears in any external document.

## 2. Conflicting records

**Bay Wheels (Q8). RESOLVED December 16, 2026: task.**
- On December 12 Evangelos gave two answers. In the build chat he answered export-spec Q3 "task" at 11:25 Pacific (export spec section 0). In the architecture chat he answered "1. Input" to the first of six open points that chat listed with the first draft of the v21 megapatch; the architecture chat recorded that answer in HANDOFF December 12 17:15 and in the evaluation rules. Each record copied an answer he gave; neither was a copying error.
- December 16, Evangelos: "Bay Wheels stays a task, as I decided on December 12; reword H1 so that it tests curb rules (regulations), and correct the record that says 'input.'" v21, the evaluation rules, the design document and the export specification now say "task".
- Consequence: the 2024-2025 window removes every taxi flow, so no activity source remains as an input. H1's function view holds curb regulations only, and H1 is reworded to test them.

**Open items from December 8-10 (Q10). RESOLVED December 16, 2026.**
- Version 1 of this register said nothing else was open on any chat. docs/next-tasks-2026-12-08.md (branch gkg-full, commit d064754) listed six decisions for Evangelos in section A, and the GKG chat had asked on December 10 whether Gemini or Claude should run the literature-search brief in docs/papers-exoc2t-osmgraphclip-2026-12-10.md section 3.
- December 16, Evangelos: items 2, 3, 4 and 5a of next-tasks section A are withdrawn, because the three-model design and the December 12 evaluation rules replaced them. Item 5b (factor 18 in tract distances) stays open but is deferred to the fingerprint work; it does not block SPECTRA. The December 10 literature-search question is withdrawn, because Claude ran the check on December 12.
- Item 1 (lift the November 19 stop for standard graph embeddings in Gate 1) was not in Q10's list and Evangelos did not rule on it. This register treats it as replaced together with Gate 1 by the three-model design, under which D6 lifted the stop for that design. That reading is an inference; no chat should act on item 1 without asking.

**Items the architecture chat listed as open on December 15.** Version 1 of this register said that the approved evaluation rules settle six items the architecture chat's December 15 audit called "genuinely open". Both statements are true at different times. The architecture chat's audit table judged whether each question was open when the chat asked it on December 12, before the rules existed. Evangelos settled all six by approving the rules later that day. None is open now, and none should be asked again:
- H2 thresholds and minimum gain: rules R-MG and the pass and fail rules.
- East-west split: rule R-EW, with a size-matched control.
- Fingerprints in the Common Data Model's graph: fingerprint entities stay out of all three models.
- Label-free choice of training trials, and its diagnostic: approved December 12.
- Distillation weight: fixed at 1.0, with 0.3 and 3.0 as sensitivity runs.
- Common-source rule: settled by the December 12 definition ("one adapter maps it with no manual step to the same ontology class; categories present in all eight; overlapping years").

## 3. Standing process rules

| Date | Decision | Source |
|---|---|---|
| Standing | Code and ontologies only in the repository; no trip data, coordinates, geohashes, device identifiers, query outputs or credentials. Client data never leaves Synapse machines; trip tables are read only on the Mac mini through the job runner, which writes aggregates only. | CLAUDE.md; HANDOFF standing rules |
| Standing | Never handle Evangelos's logins or keys; he enters keys himself. Outside language-model APIs see no client data. | HANDOFF standing rules |
| Standing | Work follows the test plan (docs/test-plan-2026-11.md); nothing outside it without asking first. | Project instructions |
| Standing | Keep working on delegated tasks; stop only for exhausted resources, missing data, or a decision that is his. Schedule a check-in before ending a turn with open work. | Project instructions |
| Standing | Plain English: every sentence has a subject doing something; no consultant lingo; US spelling; explain acronyms. | Project instructions |
| Standing | Changed project files also go to Drive folder SPECTRA, with older copies titled "SUPERSEDED". | HANDOFF standing rules |
| Nov 15 | Every step that spends money must be needed to answer the question under test. | HANDOFF, test 1-2 entries |
| Dec 12 | Only the build chat uses the Mac mini (main queue 500-549, status lane s480-s529). The architecture chat works on documents only. (Corrected in version 7: the ontology audit chat's lanes are closed. Main queue 300-349 is closed, last used 306; status lane s300-s349 now belongs to the verification chat, last used s322. Source: Evangelos's corrections to the verification chat's prompt, December 16, and the December 16 role entry in section 4.) | HANDOFF Dec 12 afternoon; audit chat records; Evangelos, Dec 16 |
| Dec 15 | Put to Evangelos only what genuinely needs his decision, and verify claims before asking. | HANDOFF Dec 15 18:15 |
| Dec 15 | Export-spec questions Q1, Q2, Q5, Q6 and Q7 are answered (December 12, 11:25 Pacific); never ask them again. | Evangelos to the architecture chat, Dec 15; HANDOFF Dec 15 (architecture chat) |
| Standing | Before any deck draft reaches Evangelos, a separate devil's-advocate agent checks its logic and flow. | Evangelos's stated preference |
| Dec 16 | An independent check (a separate reviewer that did not build the work) runs before the full training run and before results reach Evangelos. | Evangelos approved the December 16 plan ("I'm fine proceeding with the plan you outlined"), audit chat |
| Dec 16 | This register is the single place where decisions are recorded and checked. | Evangelos, audit chat, Dec 16 |
| Dec 16 | Every chat reads this register before asking Evangelos anything, records each new decision of his here in the same turn, and lists any disagreement between records here as one question to him. | Evangelos, GKG chat ("Building the complete San Francisco GKG"), Dec 16 |
| Dec 16 | Never change a rule, an exclusion or a threshold on your own. If something in the export specification or the evaluation rules cannot be done as written, stop and say what and why. | Evangelos to the build chat, Dec 16 (plan hand-over) |
| Dec 16 | If a job fails, report the cause and the fix before rerunning a changed job. | Same |
| Dec 16 | Plan stops for the verification chat: after the export (step 2), after the run plan (step 4, before the full run) and after the results (step 5, before they reach Evangelos). After the timing run (step 3) the choice of machine and any spending are his. Each step ends with a short report to him; at each stop the build chat updates HANDOFF.md and names the project files to replace. | Same |
| Dec 17 | New job ranges for the build chat, after main queue 500-549 and status lane s480-s529: main queue 550-599 and status lane s530-s579. No job in either range had been used on the Mac mini by any chat (checked December 17). | Evangelos to the build chat, Dec 17 ("I agree", to the build chat's suggestion) |
| Dec 16 | The verification chat's read-only status jobs (lane s300-s349) are left alone by every other chat. | Same |
| Dec 16 | Only one chat changes the graph while the SPECTRA build chat exports it. Evangelos asked each chat to list its Mac mini jobs since December 12 so he can confirm this. (Recorded as his stated aim; the confirmation is his.) | Same |

## 4. Scope and priorities

| Date | Decision | Source |
|---|---|---|
| Nov 22, Nov 23 | San Francisco only until Waymo approves a project; Contra Costa ignored. | HANDOFF Nov 23; audit chat records |
| Nov 23 | Graphs and embeddings for other cities are built only if the Waymo project is approved and funded. | Audit chat records |
| Dec 1 | SPECTRA is left out of the Waymo study. | Project memory; design doc section 5 |
| Dec 8 | Two priorities: learn the value of a detailed city GKG, San Francisco first, and whether the architecture makes sense; combine GeoMetis with the fingerprint work. Derived attributes must be few, justified and affordable. | HANDOFF Dec 8 08:00 |
| Dec 11-12 | Three models: Teacher (SPECTRA on the full San Francisco GKG), Common Data Model (SPECTRA on a San Francisco graph from sources the eight graded cities share), Distilled (Common architecture trained to reproduce the Teacher's vectors). Hypothesis: Distilled beats Common. | HANDOFF Dec 12 morning |
| Dec 12 | D0-D6 approved (docs/spectra-novelty-and-design-2026-12-12.md section 6): export spec; Teacher departs from the v20 admission rule and v21 records it; activity sources split between function view and tasks; L_aux off in the Teacher; comparison sets include the past-crash baseline and OSMGraphCLIP; H1 and H2 are the candidate novelty claims, H3 and H4 tested choices; the November 19 stop on SPECTRA training is lifted for this design. | HANDOFF Dec 12 afternoon |
| Dec 12 | The eight graded cities: Kansas City, Pittsburgh, Seattle, Portland, Sacramento, Oakland, Fresno, Riverside. Using them for the common-source inventory is part of the approved design; it does not lift the San Francisco-only rule for building their graphs. (The second clause is an inference.) | HANDOFF Dec 12 afternoon |
| Dec 12 | The common-source set is fixed on the eight cities; a New York version would need a new Common and Distilled pair and a new H2 test. | Evaluation rules, status line; v21 section 9.9 |
| Dec 16 | Plan approved: (1) San Francisco common-source graph; (2) export of the Teacher and Common graphs, with the graph frozen; (3) timing run on a sample, after which Evangelos decides between the Mac mini and Google Cloud; (4) training and comparison of the Teacher, Common and Distilled models and the comparison sets; (5) independent check before the full run and before reporting; (6) results write-up for Waymo, TomTom and the SFMTA. | Evangelos, audit chat, Dec 16 ("I'm fine proceeding with the plan you outlined") |
| Dec 17 | Plan step 3 machine decision: "We should definitely do the training in Google Cloud." Evangelos has not used Google Cloud before and asked the build chat for detailed instructions (what to set up, what transfers). The size of the spending is not yet decided: the build chat brings the measured cloud cost of each training budget to him before the full run. | Evangelos to the build chat, Dec 17, answering docs/spectra-timing-2026-12-17.md section 5 ("1.") |
| Dec 17 | OSMGraphCLIP comparison set uses the full map-graph encoder of the published multiscale checkpoint (graph of OpenStreetMap features within 1 km plus band features at 2, 10 and 20 km), not the location encoder alone ("Use the full map-graph encoder"). | Evangelos to the build chat, Dec 17 ("2."); docs/spectra-timing-2026-12-17.md sections 1 and 5 |
| Dec 16 | Chat roles: the SPECTRA build chat carries the plan and is the only chat that sends main-queue jobs to the Mac mini. The architecture chat and the GKG chat stop work until the build chat reports results; one megapatch then records what was decided and found. A new verification chat does the independent checks and keeps this register; it runs read-only status jobs in the lane s300-s349 only, never main-queue jobs or training. The ontology audit chat hands over to the verification chat and stops. | Same approval. The three role decisions were part of the plan he approved, not separate answers; recorded as covered by that approval. |
| Dec 16 | The graph is frozen from the start of the export (plan step 2) until results are reported: no chat loads data or releases ontology changes that touch exported classes without Evangelos's approval. | Inference from the approved plan ("the graph stays frozen during the export"); ask before any exception. |
| Dec 16 | Q10: items 2 (second place for transfer tests), 3 (his three-test plan), 4 (exposure term) and 5a (held-back target list and equal inputs) of docs/next-tasks-2026-12-08.md section A are withdrawn; the three-model design and the December 12 evaluation rules replaced them. Item 5b (factor 18 in tract fingerprint distances) stays open, deferred to the fingerprint work; it does not block SPECTRA. The December 10 question on who runs the literature-search brief is withdrawn, because Claude ran the literature check on December 12. | Evangelos to the GKG chat, Dec 16 |

## 5. Data, leakage and evaluation rules for the three-model program

| Date | Decision | Source |
|---|---|---|
| Nov 20, Nov 22 | Crash-derived relations are built and tagged and never feed a crash-prediction test as inputs. Any crash-to-segment relation is crash-derived. | HANDOFF Nov 20-22 |
| Nov 22 | Dangerous-driving enforcement is a secondary outcome only, never a crash-prediction input. | Audit chat records; design note O4/O5 |
| Dec 9 | Crash-derived values may enter a crash-prediction input only from a window that ends before the predicted period. High Injury Network dropped from both segment risk scores. | HANDOFF Dec 9 09:55 |
| Dec 12, 11:25 | Export spec Q1: the fingerprint rule removes fingerprints, factor values, reference set and fingerprint distances; the City and the 261 tracts stay. | Export spec section 0 |
| Dec 12, 11:25 | Q2: AlphaEarth is excluded from the Teacher Model (it is a comparison set). | Export spec section 0 |
| Dec 12, 11:25 | Q4: HPMS volume is a task and leaves every model; v21 records the departure from v20 M7a. | Export spec section 0 |
| Dec 12, 11:25 | Q5: outcome window 2024-01-01 to 2025-12-31. Values dated inside it leave; values dated after it stay (no further rule). | Export spec section 0 |
| Dec 12, 11:25 | Q6: one Teacher Model leaves out the data of every task at once. | Export spec section 0 |
| Dec 12, 11:25 | Q7: the November 23 "kept by name" snapshot rule also covers the Overture and OSM base map, 2023 lidar, 2022 noise, ACS 2020-2024 and the undated city inventories. | Export spec section 0 |
| Dec 12 | Police, call and citation counts enter no model. | HANDOFF Dec 12 17:15; export spec section 0 |
| Dec 12 | Fingerprint entities stay out of all three models. | Evaluation rules, status line |
| Dec 12 | Evaluation rules approved, revision 4 (docs/three-model-evaluation-rules-2026-12-12.md): H2 pass and fail rules, minimum gain, equivalence margins, five folds of the Dec 7 baseline with 1 km blocks, five seeds, Teacher trained per fold, block bootstrap plus seed variance, Poisson deviance within road-class strata with length offset as primary crash measure, top-10% capture co-primary, distillation weight 1.0, label-free trial selection with the approved diagnostic, embeddings alone decide passes, running-time task scored as log(observed/scheduled), east-west split with size-matched control. | HANDOFF Dec 12 17:15 |
| Dec 12 | Common-source definition: one adapter maps a source with no manual step to the same ontology class; categories present in all eight cities; overlapping years; San Francisco copy cut to that subset; Tier S out; Tier D item by item with approval; sources that measure or feed a task variable out. | HANDOFF Dec 12 17:15 |
| Dec 15 | Global canopy v6 and lidar-derived elevation for all cities (C3), lidar treated as a snapshot (C4), transit reference day Wednesday December 9, 2026 (C5): settled by existing rules, as reported by the build chat. (Inference from existing rules, not a direct decision.) | HANDOFF Dec 15 18:15 |
| Dec 16 | Q8: Bay Wheels flows are a task and leave every model. H1 is reworded to test curb regulations (curb zones with their policies and rules). Every record that said "input" is corrected (section 2). | Evangelos, Dec 16; HANDOFF Dec 16 (build chat); v21 sections 9.5.1, 9.5.13, 9.5.14, 9.9 |
| Dec 16 | Q9: the 311 request counts and the 2026 red-light and speed camera counts stay out of every model. With the December 12 decision, every police, call, citation, 311 and camera count is out, in every month. | Evangelos, Dec 16; export spec section 0 |
| Dec 16 | C1: the common-source set of docs/common-source-inventory-2026-12-13.md section 5 is approved (Overture, OSM, TIGER/Census, ACS non-task, GTFS, GHCNh, 3DEP lidar, global canopy v6, BTS noise, values computed from them). It leaves out every DataSF dataset and the SFMTA Digital Curb, so the curb regulations reach the Teacher Model only. | Evangelos, Dec 16; inventory section 5 |
| Dec 16 | C2, option (a): keep every attribute; in training, mask each San Francisco attribute at the rate at which the weakest graded city lacks it (v20 M11, missing-source augmentation). | Evangelos, Dec 16; inventory section 7; v21 section 9.5.13 |
| Dec 16 | C6: all six derived (Tier D) items approved: network and nearest-stop distances; stop walksheds; slope and grade from lidar; shade from lidar and canopy; road-noise exposure; level of traffic stress from OSM tags only. | Evangelos, Dec 16; inventory section 6 |
| Dec 17 | Tier D item 7: the class-median speed fallback is approved for the Common graph (a segment without a posted speed takes the median posted speed of its road class, as in the full GKG's stage 5). | Evangelos to the build chat, Dec 17 ("1. yes"); HANDOFF Dec 17 |
| Dec 17 | R-CS "categories present in all eight" means the source can express the category in every city, not that every city holds such an object. Overture and OSM use one vocabulary everywhere, so no Overture or OSM value is cut and no road class is merged; only a variable that a source truly lacks in some city is cut. Two independent reviewers proposed and checked this reading; the item-removal and value-cut readings are rejected. The reading, the Overture release (2026-10-21.0) and the city polygons (TIGER 2024 places) go into the test plan's change log before any held-out result is read. | Evangelos to the build chat, Dec 17 ("1. yes" to the revised recommendation); HANDOFF Dec 17 |
| Dec 17 | Three place statistics stay in the Teacher Model: workers aged 16 and over (262 values), median weekday noon meter rate (173) and metered curb share (242). The export spec disagreed with itself (appendix A kept every non-task statistic; appendix B, relation 83, removed unnamed "fingerprint-only statistics"); none of the three is a task variable. | Evangelos to the build chat, Dec 17 ("Keep") |
| Dec 17 | Statutory default speeds enter the Common graph as one adapter with a table of each state's statutory default; San Francisco takes California's rule, as in the full GKG's stage 5. (This replaces the build chat's own Dec 16 reading that the statutory fallback fails the one-adapter condition; Evangelos never ruled on that reading before.) | Evangelos to the build chat, Dec 17 ("2. yes") |
| Dec 17 | Fix approved: the comfort and weather values in geometis_common get their sosa:observedProperty and sosa:usedProcedure edges, as in the full GKG. The export check found none on 2,460,835 comfort and 230,962 weather values (probable cause, an inference: job 518 ran statedges after the weather and comfort loads; HANDOFF "Known traps"). The load is an approved exception to the freeze; a fresh Common export and a fresh verification follow (section 7, correction 7). | Evangelos to the verification chat, Dec 17 ("1. approve"); docs/verification-export-check-2026-12-17.md section 3 |
| Dec 17 | The SFMTA Digital Curb policies stay in the Teacher Model. All 19,834 carry one START_DATE from the source, 2025-01-01, with no end date; the time rule treats that date like a dataset snapshot date (as Q7 does for dated snapshots), not as each policy's date, so the policies and their rules stay whole. A fresh Teacher export and a fresh verification follow. The other curb policies keep the time rule as written. (The last sentence is an inference from the question as asked, which named only the Digital Curb.) | Evangelos to the verification chat, Dec 17 ("2. keep the policies"); docs/verification-export-check-2026-12-17.md section 4 |

## 7. Corrections to the December 16 hand-over (recorded December 16, 2026)

An independent review found places where Evangelos's December 16 prompt to the build chat departs from the records. Evangelos: "Where they differ, the records govern; these corrections bring the prompt back to them." These corrections restore existing decisions; they are not new decisions. The build chat follows them for plan steps 2-6.

| No. | Correction | Record it restores |
|---|---|---|
| 1 | OSMGraphCLIP is a required comparison set, not optional. Its cost goes into the timing estimate. If the cost looks too high, the build chat brings it to Evangelos and does not drop it. | D4 (section 4, Dec 12) |
| 2 | The timing estimate counts every run the evaluation rules require: the H2 control (five extra Common seeds and five control runs per fold); the east-west split in both directions with its size-matched control; the distillation-weight runs at 0.3 and 3.0; the Teacher variant without crash-responsive inputs; eight tuning trials per learned encoder per fold; and the H4 position-leakage probes. | Evaluation rules, revision 4 |
| 3 | The timing sample measures time only. Every training run uses the full exported graphs. If they do not fit, the build chat proposes a larger machine and never reduces the graph. | Dec 11 rule (entire GKG); section 6, Nov 23 and Dec 11 |
| 4 | The timing run starts only after the verification chat's export check passes. Otherwise the build chat says plainly that the export has not been checked yet. | Section 3, plan stops |
| 5 | Time rule: values dated after 2025 stay (Q5); dated snapshots stay whole (Q7); items dated before 2024 stay. Before training, the build chat confirms that the curb regulations outside the window remain, because H1 depends on them. | Section 5, Q5 and Q7; v21 section 9.5.14 pre-run check |
| 6 | Section 0 of the export specification governs where other lines of the specification disagree: every 311 and camera count is out, and AlphaEarth is out. The Common export follows inventory section 5 and docs/common-graph-build-plan-2026-12-16.md, and also removes everything the Teacher export excludes. AlphaEarth is out of all three models' inputs. | Export spec section 0; Q2, Q9, C1 |
| 7 | The freeze covers both databases, geometis and geometis_common, from the start of the export until results are reported. Any load after the export, including the class-median speed fallback if Evangelos approves it, needs his approval and then a fresh export and a fresh verification. | Section 4, freeze entry (that entry's "graph" covers both databases) |
| 8 | The run plan also contains: (a) the H2 control, a Common Data Model distilled from Common seed k+5 at the same weight, with its own eight trials per fold; (b) C2 masking (v20 M11) for the Common, Distilled and control models, with the rate for each attribute; (c) the Bay Wheels task's scoring rule, fixed before any held-out result is read; (d) the past-crash ranking built from an equal-length window that ends before 2024 (2022-2023); (e) the H4 position-leakage probes (M13 rule, untrained control); (f) the distillation match: matched share per entity type, pedestrian entities excluded; (g) baselines run first, with MG part (b) and margin E frozen from them, and the fold-file hash, analysis-script hash and bootstrap seed recorded in the test plan's change log before any SPECTRA held-out result is read. | Evaluation rules, revision 4; C2; Dec 9 crash-window rule; section 1 (Bay Wheels scoring rule) |
| 9 | If the label-free selection diagnostic fails (the chosen trial is not in the better half in at least four of five folds), the build chat stops before scoring any held-out area and brings it to Evangelos. | Evaluation rules (label-free selection diagnostic) |
| 10 | Verdicts use the rules' own labels: H1, H3 and H4 as helps, match, hurts or inconclusive against margin E (or "unusable"); H2 as untestable, strong pass, pass, fail or inconclusive. | Evaluation rules, revision 4 |
| 11 | No external write-up presents H1 as novel until the transportation-journal and PAMR check is done. | Section 1 |
| 12 | Main queue 500-549 has about 30 numbers left (last used 519 on December 16). The build chat asks Evangelos for a new range before it runs out. | Section 3, Dec 12 job ranges |

**Corrections to the verification chat's prompt (Evangelos, December 16, 2026).** Like the corrections above, these restore existing records; they are not new decisions.

| No. | Correction | Record it restores |
|---|---|---|
| V1 | The Common graph lives in database geometis_common; the verification chat checks it there and the Teacher graph in geometis, with the same read-only connection options. | docs/common-graph-build-plan-2026-12-16.md section 1 |
| V2 | At the export check, values dated after 2025, dated snapshots and items dated before 2024 stay and are not failures. The check confirms that curb regulations outside the window remain. | Section 5, Q5 and Q7; correction 5 |
| V3 | AlphaEarth must be absent from all three models' inputs. | Correction 6; Q2, C1 |
| V4 | The run-plan check also confirms items 8(a)-(g) above, that the timing estimate counted every required run (correction 2), and that OSMGraphCLIP is included (correction 1). | Corrections 1, 2 and 8 |
| V5 | The results check uses the rules' verdict labels (correction 10), confirms that the 0.3 and 3.0 distillation runs do not change the verdict, that the Teacher beats the past-crash ranking on capture before H2 is described as showing information beyond past crashes, and that embeddings alone decide every pass. | Evaluation rules, revision 4 (R-W, R-H2 crash proxies, R-MG) |
| V6 | A check that cannot finish inside the 120-second status lane is split into smaller queries or reported as not checked, and the verification chat asks Evangelos. The build chat's own counts never replace an independent check. Read-only sessions use common table expressions, not temporary tables. | Section 3, independent-check rule |
| V7 | The verification chat keeps its state in its own reports, not in HANDOFF.md, and re-reads the latest register before writing to it. | Section 3, register rules |

## 6. Earlier decisions still in force (summary)

| Date | Decision | Source |
|---|---|---|
| Nov 17 | Test 1: the ontology stops being something the language model reads. | Test plan change log |
| Nov 19 | Test 2 verdict accepted; SPECTRA training stopped. Lifted for the three-model design on Dec 12 (D6). | Test plan; HANDOFF |
| Nov 23, Dec 11 | Test 2 did not test SPECTRA on the GKG: Claude trained it on a reduced export chosen without approval. Its result says nothing about SPECTRA on the full graph. | HANDOFF Dec 11 |
| Nov 29 | Embeddings are described in the ontology (MLO); vectors live in pgvector keyed by URN. | Audit chat records |
| Nov 30 - Dec 4 | Incident categories, curb design (O8) and Digital Curb loading, as recorded in docs/ontology-audit.md and docs/incident-category-mapping-sf.md on branch ontology-audit. | Those files |
| Dec 7 | ODbL: revisit only when work goes beyond Synapse. | HANDOFF Dec 7 |
| Dec 9 | Planner-label decisions (no composite pedestrian score; rely on the 2024 HIN, store no incident density; no crime index now) and ontology changes A-J. | docs/planner-labels-review-2026-12-09.md section 6 |

## Fuller records

- docs/HANDOFF.md (branch gkg-full): every dated decision since November 20, with context.
- docs/gkg-full-decisions.md: GKG build rules.
- docs/test-plan-2026-11.md: test plan and its change log.
- docs/next-tasks-2026-12-08.md (branch gkg-full): the December 8 task list; section A items 2, 3, 4 and 5a withdrawn and 5b deferred on December 16.
- docs/spectra-export-spec-2026-12-12.md, docs/common-source-inventory-2026-12-13.md, docs/three-model-evaluation-rules-2026-12-12.md, docs/spectra-novelty-and-design-2026-12-12.md.
- docs/ontology-audit.md (branch ontology-audit): ontology audit decisions, November 22 onward.
- Google Doc "GeoMetis Architecture v21" (id 19eEP6Jhhv9znzav0hVDtSucUwny1DrWtZeH6fEHi6TU) and its resolution log in Drive folder SPECTRA.
