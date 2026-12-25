# Distillation and fingerprint transfer: close-out report (DRAFT, December 25, 2026)

INTERNAL. Synapse Partners use only; not for circulation outside Synapse (register v43). Build chat. This report updates the approved plan of December 23 (docs/transfer-plan-2026-12-23.md) to record what was built, what was found, why the work stopped, and what a later restart would need. Section 4 waits for the teacher check (job 596).

## 1. The two questions

The plan asked two questions about San Francisco's geospatial knowledge graph (GKG):

- **D, distillation.** Can a model trained on the detailed San Francisco graph improve predictions in an area or a city that has only open, common data?
- **F, fingerprint distance.** Does an area's or a city's fingerprint distance from the training area predict how well a model transfers to it?

Published work already covers the general form of both questions (section 5). The plan therefore aimed at a narrower, first controlled measurement: street-level injury crashes, a teacher that sees municipal inventories, and a self-distillation control.

## 2. What was built

- **Two San Francisco graphs.** The full GKG (database geometis) holds every source the program loaded, including the city's inventories (curb regulations, signals, pavement, bikeways, countermeasures, work zones). The common-source graph (database geometis_common) rebuilds San Francisco from only the sources that the eight graded cities share (register C1: Overture, OpenStreetMap, TIGER and the American Community Survey, GTFS, weather, lidar, canopy and noise). Both were exported on December 17 and frozen.
- **Three SPECTRA pilot models (stopped).** The December 21-22 pilot trained a Teacher on the full graph, a Common model on the common-source graph, and a Distilled model (the Common architecture trained to match the Teacher's vectors for 633,135 shared entities), one fold and mostly one seed. All three are graph neural networks. Evangelos stopped SPECTRA on December 23 because trip trajectories, the basis of its design, cannot be obtained (register v35). No SPECTRA model was tested on any prediction task.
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
2. **The full graph's hand-chosen attributes add little over common-source data.** M2 beat M2-common by 875 deviance points, below the pre-set minimum meaningful gain of 1,461.
3. **Past crashes beat every attribute set at intersections.** The past-crash ranking placed 65 percent of intersection crashes in its top 10 percent, against 53 percent for M2.
4. **The fingerprint's rated factors separate cities weakly.** The NYU grading of eight US cities scored three of six factors at 2 in every city; graded distances tracked missing evidence (r = 0.87) and showed no significant link to Scanlon et al.'s fatal crash rates (Fingerprint working paper, revised, December 24).
5. **A stage 0 defect.** The M2 bikeway column was 0 for every unit (a parsing error), so M2 carried no bikeway information. The frozen stage 0 values stand; the teacher set carries bikeways.

## 4. The teacher check (job 596; result pending)

The plan makes D testable on a task only if the teacher beats the common model by the minimum gain. Evangelos fixed the rule on December 25 (register v44), before any result was read: the lower end of the gain's 95 percent interval must exceed 1,461, and the teacher must pass both against M2-common and against the same 299-attribute recipe run on the common-source graph. Countermeasures count only if installed before 2024, and work zones only if they ended before 2024.

RESULT: [to be filled from ~/geometis-data/stage0/teacher-check-t1-2026-12-25.json]

## 5. What published work already covers

- Cross-city crash prediction, including San Francisco (CARPG, CIKM 2023; Zhao et al., Transportation Research Part C, 2026; Nippani et al., NeurIPS 2023).
- A teacher with extra data and a student without it, used in other cities (MoRAX, 2026 preprint), and a measured share of value carried when data are withheld (Liu et al., 2026 preprint).
- Distance between places as a predictor of transfer error (Ben-David et al. 2010; Alvarez-Melis and Fusi 2020; Zhang et al. 2026; Zhou et al. 2026), and interpretable city similarity used for crash-model transfer (Nanni et al., GeoInformatica, 2022).
- Highway-safety practice: moving a crash model and fitting one local calibration factor (National Academies, 2024).

Not found in published work, and so a candidate claim whatever its sign: an open-data student's gain on street-level injury crashes from a teacher that sees municipal inventories, beyond a self-distillation control. Full sources: docs/literature-review-transfer-2026-12-23.md and docs/novelty-check-transfer-2026-12-23.md.

## 6. Why the work stopped

- Trip trajectories could not be obtained at an affordable price (INRIX quote, register v20), so SPECTRA lost its basis.
- Stage 0 showed that the full graph's hand-chosen attributes add little over common data on crashes.
- The novelty review narrowed what the work could claim to the item in section 5.
- Evangelos asked on December 24 whether the line was worth pursuing; the build chat's answer was that it is not worth pursuing as research beyond the teacher check.

## 7. What a restart would need

- **If the teacher check passes:** run D within San Francisco (plan step 3: tree student, control student, cross-fitting; graph neural network arm optional) on T1, about one to two days on the Mac mini. Run T2-T5 feature tables and baselines first if other tasks are wanted.
- **If the teacher check fails:** D cannot be tested on crashes with this graph. The detailed graph's value would have to come from other tasks (T2-T5) or from data it does not yet hold.
- **F at scale:** needs a fingerprint computed from public data for many cities, and an outcome for each. Scanlon et al. (2026) publish fatal crash rates for the 50 largest US urban areas; Nippani et al. publish official crash records for 8 states on OpenStreetMap roads. Evangelos decided on December 23 that a many-city test waits for D's result (register v41).
- **Job ranges:** the build chat's main queue (550-599) and status lane are used up; any restart needs new ranges from Evangelos.

## 8. Where everything is

- Plan and rules: docs/transfer-plan-2026-12-23.md, docs/three-model-evaluation-rules-2026-12-12.md, docs/test-plan-2026-11.md (change log), docs/decision-register.md (branch ontology-audit).
- Stage 0: docs/stage0-t1-frozen-margins-2026-12-23.md, docs/stage0-labels-t2-t5-design-2026-12-24.md.
- Code: 07-gkg-builder/spectra/train (branch gkg-full): features_m2.py, features_teacher.py, eval_t1.py, freeze_t1.py, teacher_check_t1.py, labels_*.py, eval_task.py.
- Data and results (Mac mini only): ~/geometis-data/stage0 (labels, features, eval-t1, frozen margins, teacher check).

*Synapse Partners, LLC — Confidential and Proprietary*
