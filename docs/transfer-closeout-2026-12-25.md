# Distillation and fingerprint transfer: close-out report (December 26, 2026)

This report is for internal Synapse use only and does not circulate outside Synapse (register v43). The build chat wrote it. The report updates the approved plan of December 23 (docs/transfer-plan-2026-12-23.md) to record what was built, what was found, why the work stopped, and what a later restart would need.

## 1. The two questions

The plan asked two questions about San Francisco's geospatial knowledge graph (GKG):

- **D, distillation.** Can a model trained on the detailed San Francisco graph improve predictions in an area or a city that has only open, common data?
- **F, fingerprint distance.** Does an area's or a city's fingerprint distance from the training area predict how well a model transfers to it?

Published work already covers the general form of both questions (section 5). The plan therefore aimed at a narrower, first controlled measurement: street-level injury crashes, a teacher that sees municipal inventories, and a self-distillation control.

## 2. What was built

- **Two San Francisco graphs.** The full GKG (database geometis) holds every source the program loaded, including the city's inventories (curb regulations, signals, pavement, bikeways, countermeasures, work zones). The common-source graph (database geometis_common) rebuilds San Francisco from only the sources that the eight graded cities share (register C1: Overture, OpenStreetMap, the Census Bureau's TIGER boundaries and the American Community Survey, the General Transit Feed Specification (GTFS) transit schedules, weather, lidar, canopy and noise). Both were exported on December 17 and frozen.
- **Three pilot models of SPECTRA, Synapse's graph embedding model (stopped).** The December 21-22 pilot trained a Teacher on the full graph, a Common model on the common-source graph, and a Distilled model (the Common architecture trained to match the Teacher's vectors for 633,135 shared entities), one fold and mostly one seed. All three are graph neural networks. Evangelos stopped SPECTRA on December 23 because trip trajectories, the basis of its design, cannot be obtained (register v35). No SPECTRA model was tested on any prediction task.
- **Stage 0 task suite.** Labels for five tasks: T1 injury crashes on segments and intersections (2024-2025), T2 traffic volume, T3 commute mode shares by tract, T4 transit running times, T5 Bay Wheels flows. Feature tables and baselines exist for T1; T2-T5 have labels only.
- **Teacher attribute set (December 25).** 299 attributes from the full graph for each street segment and intersection: the 68 hand-chosen attributes (M2) plus every other attribute the input rules allow, each listed with the export entity or relation that admits it.

## 3. What was found

**T1 baselines (five spatial folds, five head seeds; lower deviance is better):**

| Feature set | Pooled deviance | Top-10% capture, segments | Top-10% capture, intersections |
|---|---|---|---|
| B0 (road class by area type) | 38,012 | 0.258 | 0.236 |
| M2, hand-chosen attributes, full graph | 23,405 | 0.360 | 0.530 |
| M2-common, the same recipe on the common-source graph | 24,281 | 0.340 | 0.500 |
| Past-crash ranking (2022-2023 counts) | 23,948 | 0.251 | 0.653 |
| AlphaEarth satellite embeddings | 33,002 | 0.224 | 0.257 |
| Random embeddings | 40,500 | 0.095 | 0.097 |

1. **Hand-chosen graph attributes predict crashes far better than satellite embeddings.** M2 cut deviance by 38 percent from B0; AlphaEarth cut it by 13 percent.
2. **The full graph's hand-chosen attributes add little over common-source data.** M2 beat M2-common by 875 deviance points, below the pre-set minimum meaningful gain of 1,460.7. Item 5 below means M2 lacked bikeways, a full-graph source, so this gap is a little smaller than the full graph's hand-chosen attributes could give.
3. **Past crashes beat every attribute set at intersections.** The past-crash ranking placed 65 percent of intersection crashes in its top 10 percent, against 53 percent for M2.
4. **The fingerprint's rated factors separate cities weakly.** The NYU grading of eight US cities scored three of six factors at 2 in every city; graded distances tracked missing evidence (r = 0.87) and showed no significant link to Scanlon et al.'s fatal crash rates (Fingerprint working paper, revised, December 24).
5. **A stage 0 defect.** The M2 bikeway column was 0 for every unit (a parsing error), so M2 carried no bikeway information. The frozen stage 0 values stand; the teacher set carries bikeways.

## 4. The teacher check: FAIL, so D is untestable on T1

The plan makes D testable on a task only if the teacher beats the common model by the minimum gain. Evangelos fixed the rule on December 25 (register v44), before any result was read. The minimum gain (MG part (b) of the evaluation rules) is 10 percent of the gap between the simplest baseline B0 and M2, frozen at 1,460.7 deviance points. The lower end of the gain's 95 percent interval must exceed 1,460.7, and the teacher must pass both against M2-common and against the same 299-attribute recipe run on the common-source graph. Countermeasures count only if installed before 2024, and work zones only if they ended before 2024.

Job 596 fitted 75 crash models (five spatial folds, five random seeds, three attribute sets) on the Mac mini between 16:11 and 00:16 UTC. The verdict is FAIL. The check could not show that the detailed graph improves crash prediction by as much as the margin set in advance, so the plan reports D as untestable on T1.

| Comparison (gain = deviance points saved) | Gain | 95% interval | Minimum gain | Role |
|---|---|---|---|---|
| Teacher vs M2-common | 1,432 | 783 to 2,081 | 1,460.7 | Decides; does not clear the margin |
| Teacher vs the same recipe on the common-source graph | 1,075 | 629 to 1,521 | 1,460.7 | Decides; does not clear the margin |
| Teacher without countermeasures vs M2-common | 1,336 | 674 to 1,998 | 1,460.7 | Reported only |
| Same recipe on the common-source graph vs M2-common | 357 | -100 to 815 | 1,460.7 | Reported only |
| M2 vs M2-common (stage 0) | 875 | 453 to 1,298 | 1,460.7 | Reported only |

| Attribute set | Pooled deviance | Top-10% capture, segments | Top-10% capture, intersections |
|---|---|---|---|
| Teacher (299 attributes, full graph) | 22,848 | 0.372 | 0.565 |
| Teacher without countermeasures | 22,944 | 0.372 | 0.561 |
| Same recipe, common-source graph (248 attributes) | 23,923 | 0.358 | 0.534 |
| M2 (68 attributes, full graph) | 23,405 | 0.360 | 0.530 |
| M2-common | 24,281 | 0.340 | 0.500 |
| Past-crash ranking | 23,948 | 0.251 | 0.653 |

What the numbers show:
1. **The detailed graph adds a real but modest gain.** Every interval for the teacher's gain lies above zero, so the full graph carries information about crashes that open data lack. The point gain is about 6 percent of M2-common's deviance. The lower ends of both deciding intervals (783 and 629) fall far below 1,460.7, and so do both point gains. The upper ends (2,081 and 1,521) lie above it, so the test cannot rule out a gain as large as the margin; it can only fail to show one.
2. **Most of the teacher's gain comes from sources that only the full graph holds.** The two steps add up: the 299-attribute recipe on the common-source graph saves 357 points over M2-common (interval -100 to 815), and the teacher saves a further 1,075 over that recipe, for 1,432 in all. About 75 percent of the gain therefore comes from sources only in the full graph (the city's inventories and other DataSF and SFMTA data), or from differences in how the two graphs build the layers they share.
3. **The 230 extra attributes add little beyond the 68 hand-chosen ones.** The teacher beats M2 by 557 points, and the recipe on the common-source graph (23,923) does worse than M2 (23,405).
4. **Countermeasures appear to matter little.** Removing them raised the teacher's deviance by 96 points (a point estimate; no interval was computed for this difference).
5. **Past crashes still rank intersections best.** The teacher placed 57 percent of intersection crashes in its top 10 percent; the past-crash ranking placed 65 percent.

What the teacher did not use, and why that matters for reading the result:
- **Traffic exposure.** The rules keep traffic volume (HPMS, the federal Highway Performance Monitoring System counts) out of every model, because volume is task T2. Crash counts rise with the number of vehicles that pass, so every model here predicts crashes without knowing how much traffic each street carries. A model with exposure could rank streets differently, and the detailed graph's attributes might add more or less once exposure is in.
- **Structure beyond one step.** The tree models see each street's own attributes and the entities linked to it directly. They do not see the street's corridor or neighborhood a few links away. The graph neural network arm of the plan, which would have used that structure, never ran.
- **Entities not tied to a street or an intersection.** Curb rule details beyond zone and meter counts, transit trips and stop times, walksheds, pedestrian-path comfort values off the street itself, and city-wide weather enter the teacher only where they attach to a street or an intersection, or not at all.

A note on the margin: the change log of December 25 states MG part (b) as 1,461.4, a typing error. The frozen file that the analysis reads holds 1,460.71. Neither value comes near any lower bound, so the error does not change the verdict; a dated note in the change log corrects it.

## 5. What published work already covers

- Cross-city crash prediction, including San Francisco (CARPG, CIKM 2023; Zhao et al., Transportation Research Part C, 2026; Nippani et al., NeurIPS 2023).
- A teacher with extra data and a student without it, used in other cities (MoRAX, 2026 preprint), and a measured share of value carried when data are withheld (Liu et al., 2026 preprint).
- Distance between places as a predictor of transfer error (Ben-David et al. 2010; Alvarez-Melis and Fusi 2020; Zhang et al. 2026; Zhou et al. 2026), and interpretable city similarity used for crash-model transfer (Nanni et al., GeoInformatica, 2022).
- Highway-safety practice: moving a crash model and fitting one local calibration factor (National Academies, 2024).

The review found no published test of one question, so its result would be new whatever its sign: an open-data student's gain on street-level injury crashes from a teacher that sees municipal inventories, beyond a self-distillation control. Full sources: docs/literature-review-transfer-2026-12-23.md and docs/novelty-check-transfer-2026-12-23.md.

## 6. Why the work stopped

- Synapse could not buy trip trajectories at an affordable price (the traffic-data company INRIX quoted $25,000 per month, register v20). SPECTRA, the graph embedding model, was designed around those trajectories, so Evangelos stopped it.
- Stage 0 showed that the full graph's hand-chosen attributes add little over common data on crashes.
- The novelty review narrowed what the work could claim to the item in section 5.
- Evangelos asked on December 24 whether the line was worth pursuing; the build chat's answer was that it is not worth pursuing as research beyond the teacher check.
- The teacher check failed on December 26 (section 4): the check could not show that, on crashes, the detailed graph adds as much over open data as the plan's margin requires.

## 7. What a restart would need

- **D on crashes.** The plan's rule makes D untestable on T1 with this graph. Whether to stop or reopen it is Evangelos's decision and is not yet recorded in the register. A reopened test would face a small target: a student on open data can learn only part of what the teacher knows, and the teacher's own gain over the matched open-data recipe is 1,075 points.
- **D on other tasks:** possible in principle. T2-T5 have labels; their feature tables, baselines and teacher checks would each need about a day on the Mac mini. The T1 result suggests modest expectations.
- **Value of the city inventories.** The teacher ranks crash-prone segments slightly better than M2-common (top-10 percent capture 0.372 against 0.340). At intersections it still trails the past-crash ranking (0.565 against 0.653). These are findings about the graph's content for San Francisco, not evidence for transfer.
- **F at scale:** needs a fingerprint computed from public data for many cities, and an outcome for each. Scanlon et al. (2026) publish fatal crash rates for the 50 largest US urban areas; Nippani et al. publish official crash records for 8 states on OpenStreetMap roads. Evangelos decided on December 23 that a many-city test waits for D's result (register v41).
- **Job numbers.** The build chat has used its main-queue numbers up to 596 (550-599 assigned) and all of its numbers for quick status jobs, so a restart needs new number ranges from Evangelos.

## 8. Where everything is

- Plan and rules: docs/transfer-plan-2026-12-23.md, docs/three-model-evaluation-rules-2026-12-12.md, docs/test-plan-2026-11.md (change log), docs/decision-register.md (branch ontology-audit).
- Stage 0: docs/stage0-t1-frozen-margins-2026-12-23.md, docs/stage0-labels-t2-t5-design-2026-12-24.md.
- Code: 07-gkg-builder/spectra/train (branch gkg-full): features_m2.py, features_teacher.py, eval_t1.py, freeze_t1.py, teacher_check_t1.py, labels_*.py, eval_task.py.
- Data and results (Mac mini only): ~/geometis-data/stage0 (labels, features, eval-t1, frozen margins, teacher check).

*Synapse Partners, LLC — Confidential and Proprietary*
