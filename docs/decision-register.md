# GeoMetis decision register

Started December 16, 2026 by the ontology audit chat, at Evangelos's request. Version 1.

## How every chat uses this file

1. Read this file before asking Evangelos anything. If a question is settled here, do not ask it; cite the entry instead.
2. When Evangelos decides something, record it here in the same turn: the date, his words or a faithful summary, and where the fuller record lives. Then update other documents.
3. If two records disagree, do not choose between them. List the disagreement under "Conflicting records" and put one question to Evangelos.
4. An entry here outranks any chat's memory of a decision. The fuller documents named in each entry outrank this summary on detail.
5. Before recording that something is settled by an existing rule (rather than by Evangelos directly), say so in the entry, because that is an inference.

Each entry gives its source. "HANDOFF" means docs/HANDOFF.md on branch gkg-full as of commit a6ad34f (December 16, 2026, 02:11 UTC). Entries older than November 20 and the detailed GKG build rules are not copied here; see "Fuller records" at the end.

## 1. Open: waiting on Evangelos

| ID | Question | Asked by | Notes |
|---|---|---|---|
| Q8 | Bay Wheels flows: input or task? | Build chat, export spec section 7 | **Conflicting records, see section 2.** Either answer is Evangelos's; neither record is an error that a chat can fix by itself. |
| Q9 | Do the 311 request counts and the 2026 camera counts stay out of every model? | Build chat, export spec section 7 | Under the 2024-2025 window, 572,426 311 values before 2024, 178,552 from 2026, and 2,380 camera values from 2026 would otherwise enter. v21 (Dec 15) says the window removes every camera count; that is true only if Q9 is answered "out". |
| C1 | Approve the common-source set (Overture, OSM, TIGER/Census, ACS non-task, GTFS, GHCNh, 3DEP lidar, global canopy v6, BTS noise, values computed from them). | Build chat, docs/common-source-inventory-2026-12-13.md section 7 | Rests on the reading "a city's own dataset needs its own adapter, so city datasets leave". |
| C2 | Sparse attributes: (a) keep all and mask during training at the weakest city's missing rate, (b) keep only attributes above a coverage threshold, (c) keep all, no masking. | Same, section 7 | The build chat recommends (a). |
| C6 | Approve or reject each of six derived values: network and nearest-stop distances; stop walksheds; slope and grade from lidar; shade from lidar and canopy; road-noise exposure; level of traffic stress from OSM tags. | Same, sections 6 and 7 | |

| Q10 | Are the open items in docs/next-tasks-2026-12-08.md section A (items 2, 3, 4, 5a, 5b) and the GKG chat's December 10 question (who runs the literature-search brief in docs/papers-exoc2t-osmgraphclip-2026-12-10.md section 3) withdrawn by the three-model design, or still open? | GKG chat, Dec 16 | **Conflicting records, see section 2.** |

Nothing else is open on any chat as of this version, apart from Q10, which the GKG chat added on December 16. The ontology audit chat's earlier questions (test 1 cleanup, New York replication; December 7-8) are withdrawn: the three-model design approved December 12 replaced them.

## 2. Conflicting records

**Bay Wheels (Q8).**
- Build chat, export spec section 0: Evangelos answered Q3 "task" on December 12 at 11:25 Pacific.
- Architecture chat, HANDOFF December 12 17:15 and docs/three-model-evaluation-rules-2026-12-12.md (status line): "DECIDED by Evangelos (Dec 12, after D0-D6): Bay Wheels flows are a function-view INPUT."
- The architecture chat's record is later in the day and says it is his decision. Neither record can be shown to be a copying error from the documents alone. Correction: on December 16 the ontology audit chat told Evangelos that the "input" record was the architecture chat's error; that statement was not supported by the records and is withdrawn.
- Consequence either way: the 2024-2025 window removes every taxi flow. If Bay Wheels is an input, hypothesis H1's function view holds Bay Wheels flows and curb rules. If it is a task, the function view holds curb rules only, which are regulations rather than observed activity.

**Open items from December 8-10 (Q10).**
- This register (version 1) says nothing else is open on any chat.
- docs/next-tasks-2026-12-08.md (branch gkg-full, commit d064754) lists six decisions for Evangelos in section A. Item 1 (lift the November 19 stop) looks settled by D6 on December 12, but D6 lifts the stop "for this design", and item 1 asked about standard graph embeddings in Gate 1; whether that is the same question is an inference, so it is not marked settled here. Items 2 (second place for transfer tests), 3 (his three-test plan), 4 (exposure term), 5a (held-back target list and equal inputs) and 5b (how factor 18 enters tract distances) have no answer in any record the GKG chat has found.
- The GKG chat asked on December 10 whether Gemini or Claude should run the literature-search brief; no answer is recorded.
- The three-model design (Dec 11-12) may have replaced Gate 1 and with it some of these items. Neither record says so.

**Items the architecture chat listed as open on December 15 but the approved evaluation rules already settle.** The architecture chat's audit (December 15) called these "genuinely open". docs/three-model-evaluation-rules-2026-12-12.md, approved December 12, settles each one. This register treats the approved rules as authoritative and does not re-ask them:
- H2 thresholds and minimum gain: rules R-MG and the pass and fail rules.
- East-west split: rule R-EW, with a size-matched control.
- Fingerprints in the Common Data Model's graph: fingerprint entities stay out of all three models.
- Label-free choice of training trials, and its diagnostic: approved December 12.
- Distillation weight: fixed at 1.0, with 0.3 and 3.0 as sensitivity runs.
- Common-source rule: settled by the December 12 definition ("one adapter maps it with no manual step to the same ontology class; categories present in all eight; overlapping years"); C1 asks only whether the resulting set is approved.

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
| Dec 12 | Only the build chat uses the Mac mini (main queue 500-549, status lane s480-s529). The architecture chat works on documents only. The ontology audit chat keeps main queue 300-349 and status lane s300-s349. | HANDOFF Dec 12 afternoon; audit chat records |
| Dec 15 | Put to Evangelos only what genuinely needs his decision, and verify claims before asking. | HANDOFF Dec 15 18:15 |
| Standing | Before any deck draft reaches Evangelos, a separate devil's-advocate agent checks its logic and flow. | Evangelos's stated preference |
| Proposed Dec 16, not decided | Extend the devil's-advocate check to any design before work that costs days or money. | Audit chat proposal, Dec 16 |
| Dec 16 | This register is the single place where decisions are recorded and checked. | Evangelos, audit chat, Dec 16 |
| Dec 16 | Every chat reads this register before asking Evangelos anything, records each new decision of his here in the same turn, and lists any disagreement between records here as one question to him. | Evangelos, GKG chat ("Building the complete San Francisco GKG"), Dec 16 |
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
| Dec 15 | Global canopy v6 and lidar-derived elevation for all cities (C3), lidar treated as a snapshot (C4), transit reference day Wednesday December 9, 2026 (C5): settled by existing rules, as reported by the build chat. | HANDOFF Dec 15 18:15 |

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
- docs/spectra-export-spec-2026-12-12.md, docs/common-source-inventory-2026-12-13.md, docs/three-model-evaluation-rules-2026-12-12.md, docs/spectra-novelty-and-design-2026-12-12.md.
- docs/ontology-audit.md (branch ontology-audit): ontology audit decisions, November 22 onward.
- Google Doc "GeoMetis Architecture v21".
