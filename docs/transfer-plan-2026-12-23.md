# Distillation and fingerprint transfer: test plan (approved, December 23, 2026)

INTERNAL. Build chat. APPROVED by Evangelos on December 23, 2026, with no changes (register v37), after two devil's-advocate reviews (section 9). Nothing in this plan has run. It replaces the SPECTRA stages 3 to 6, which Evangelos stopped on December 23 (register v35). The evaluation rules of December 12 apply where this plan names them.

## 1. The two questions

- **D (distillation).** Can a model trained on San Francisco's detailed graph improve predictions in an area or city that has only open common data?
- **F (fingerprint distance).** Does an area's or a city's fingerprint distance from the training area predict how well a model transfers to it?

D asks which predictions transfer; F asks how well they transfer. D is tested with two kinds of student: gradient-boosted trees on each unit's attributes, and a graph neural network that also learns from the graph's structure. Together they match hypotheses A and B of the Waymo brief.

## 2. Models (no SPECTRA)

Every model uses the stage 0 harness: scikit-learn histogram gradient boosting with the task's head, configurations chosen by cross-validation over source blocks, and held-out labels read once. Segment crash heads predict crashes per kilometer with length as the sample weight (rules, R-TC); intersection heads predict counts.

- **Teacher.** The head on the full San Francisco attribute set: M2 under the input rules (stage 0 plan, question 1) plus every other attribute the input rules allow. The export specification's leakage rules apply unchanged.
- **Common model.** The same head on M2-common, the attributes whose sources are in the common-source set (C1).
- **Student.** The same head on M2-common, trained on a mixed target y* = (1 − w) · y + w · p, where p is the teacher's cross-fitted prediction and w = 0.5. For segments, y and p are rates (crashes per kilometer) with length as the weight; for intersections and other tasks they are on the task's own scale. Only w = 0.5 decides; 0.25 and 0.75 are reported as sensitivity runs. This is generalized distillation, which unifies distillation with learning using privileged information (Vapnik and Vashist 2009, Neural Networks 22(5-6); Lopez-Paz, Bottou, Schölkopf and Vapnik 2016, ICLR).
- **Control student.** The same as the student, with p taken from the common model's own cross-fitted predictions. A calibrated teacher cannot give the student a better target function on common features, only a less noisy one, and a smoothed target can help with no knowledge from the teacher. The control measures that smoothing effect, as the Born-Again control does in the December 12 rules (Furlanello et al. 2018, ICML).
- **Cross-fitting (no leakage).** Within each outer fold, the teacher and the common model are refit on cross-fit splits of the source blocks only, with the 1 km buffer between splits; their tuning runs inside each split. Each source block's p comes from a model that did not train on it. No model used to make p sees the held-out area. The student's inner cross-validation scores against y, not y*.
- **Graph neural network arm (added December 23 at Evangelos's request, register v36).** The tree models see each unit's own attributes only. A graph neural network also learns from the graph's structure: what lies next to a unit and along its corridor. The arm uses a typed GraphSAGE (Hamilton, Ying and Leskovec 2017, NeurIPS 30), one encoder per entity type with relation-specific neighbor aggregation, because the common-source graph mixes entity types. Node inputs are the M2-common attributes; the task's head sits on the output; no node input or edge is derived from crashes. It runs on the Mac mini processor. Three versions, five seeds each:
  - GNN-common: trained on the labels alone.
  - GNN-student: trained on the mixed target y* with p from the teacher.
  - GNN-control: trained on y* with p from GNN-common's own cross-fitted predictions (self-distillation). A second control with p from the tree common model is reported as a secondary run.
- **Graph neural network folds (no leakage).** In every outer fold, and in every inner and cross-fit split, edges between source and held-out areas are cut; buffer nodes keep passing messages to source nodes but add no loss; feature scaling is fit on source blocks only. GNN-common is refit on the cross-fit splits under the same rules to produce its p.
- **Graph neural network settings.** Layers (2), width (128) and neighbor sampling (15 and 10 neighbors) are fixed now. Only the learning rate (three values) and the epoch count (early stopping on the source split, scored against y) are tuned. T1 runs first, after one timed run; the other tasks follow only if the timing fits the Mac mini. The supervised runs train on the labeled units (about 110,000 segments and intersections for T1), not on every entity.
- **Baselines.** B0 and the past-crash ranking from stage 0.

## 3. Tasks and the range of predictions

A task can be tested in a target only if San Francisco has its label, the target publishes it openly, and it is not an input.

| Task | San Francisco label | Where a target can check it |
|---|---|---|
| T1 injury crashes, segments and intersections | TIMS 2024-2025 | California cities, if step 1 confirms comparable statewide records (see section 8) |
| T2 traffic volume | HPMS AADT | Any US city with HPMS counts |
| T3 commute mode share by tract | ACS | Any US city |
| T4 transit running time | observed against scheduled | Cities whose agency archives real-time feeds (step 1) |
| T5 bike-share flows | Bay Wheels | Cities whose system publishes trips (step 1) |

A task without a checkable label in a target is reported as "not testable there".

## 4. Steps

1. **Label inventory (desk work, free).** For each candidate city: which of T1-T5 have open labels, which years, which license, and whether the crash records come from the same reporting system as San Francisco's.
2. **Stage 0 baselines in San Francisco (Mac mini, free, about one day).** They give M2, M2-common, B0 and the frozen margins.
3. **D within San Francisco (Mac mini, free).** The common-source graph plays the data-poor area; the five spatial folds supply held-out areas.
4. **F within San Francisco (free).** Section 6.
5. **Gate: target-city graphs.** Evangelos's decision (section 8).
6. **D across cities.** The teacher, student and control trained in San Francisco predict in each target city from its common-source graph.
7. **F across cities.** Section 7.

## 5. D: pass rule (fixed before any result is read)

- **Teacher check.** The teacher must beat the common model in San Francisco by the rules' minimum gain (the larger of 2 × SE and part (b), with the rules' interval: block bootstrap plus seed variance). If it does not, the detailed graph adds nothing to distill, and D is reported as untestable on that task.
- **D passes on a task** when the student's gain over the common model minus the control student's gain has a 95% interval lower bound above part (b) of the minimum gain (10% of the B0-to-M2 gap, frozen from stage 0).
- **D fails** when the upper bound of that interval is below zero. Anything else is inconclusive.
- **Share of the teacher's gain.** The student's gain divided by the teacher's gain is reported beside the verdict, without a pass role. (The rules' share contrast for H2 is dropped, because the teacher is no longer an embedding.)
- **The graph neural network arm** has its own rule. D-GNN is untestable on a task if the teacher does not beat GNN-common by the rules' minimum gain. D-GNN passes when GNN-student minus whichever of the two controls scores better has a 95% interval lower bound above part (b) of the minimum gain; it fails when the upper bound is below zero; anything else is inconclusive. Gains and the teacher's share for this arm are measured against GNN-common. Reported beside it without a pass role: GNN-common against the tree common model (does graph structure help on common data?), and GNN-student against the tree student (which student carries more of the teacher's knowledge?).
- D is judged per task and never pooled. Within-city D gates cross-city D: a task that does not pass in San Francisco is not run across cities.

## 6. F within San Francisco

- **Unit:** each held-out tract with at least one scored unit, in the fold where it is held out.
- **Error:** the model's skill relative to B0 in that tract (B0 deviance minus model deviance, divided by B0 deviance), so tracts with more exposure or more crashes do not dominate.
- **Distance:** the mean Euclidean distance, on rank-standardized sf-tract-v2 components (13), from the tract to its 10 nearest source tracts of the same fold.
- **Statistic:** the partial Spearman correlation between skill and distance, controlling for network length, crash count, population density and distance to the fold's edge. F predicts a negative correlation: skill falls as distance rises.
- **Null:** a spatially constrained permutation (Moran spectral randomization) that keeps the spatial autocorrelation of the distances. Each fold is also reported alone.
- **Pass:** p below 0.05 after Holm's correction over tasks and the two models (common model and student).
- **Counts to reconcile in step 2:** the graph holds 261 tracts, the fold file 254 and sf-tract-v2 244. Tracts without a fingerprint are left out and counted.

## 7. F across cities, and the small set of Waymo cities

Waymo operates in a handful of cities, so a correlation across Waymo cities alone cannot establish the method. The plan tests the method where units are many and confirms it on Waymo cities.

1. **Many city pairs.** Every city with open labels, a common-source graph and a computed fingerprint can be a source or a target. N cities give N × (N − 1) directed pairs. Only San Francisco has a teacher, so pairs between other cities test transfer of the common model, not D.
2. **Transfer error as a gap.** For a pair (source A, target B), the error is the source-trained model's deviance in B minus that of a common model trained in B itself (on B's own folds). The gap removes differences in base rates and reporting between cities.
3. **Pair statistics.** The gap is regressed on fingerprint distance. Significance comes from the quadratic assignment procedure, which permutes city labels instead of pairs (Krackhardt 1988, Social Networks 10(4)); with other predictors, multiple-regression QAP with double semi-partialing (Dekker, Krackhardt and Snijders 2007, Psychometrika 72). A crossed random-effects model (source, target) is reported beside it.
4. **Waymo cities by pre-registered prediction.** Before any Waymo-city result is read, the plan records the predicted ranking of transfer gap from San Francisco to each Waymo city, from fingerprint distance alone. The bar is Spearman ρ ≥ 0.9 between predicted and observed rankings. With five cities the exact one-sided p is 5/120 = 0.042 at that bar, so only a near-perfect ranking passes; the report states this low power. Neighborhoods inside each Waymo service area add within-city points under section 6.
5. **Published outcomes as an outside check.** Fingerprint distance is tested against differences in published human-driver crash benchmarks across urban areas, which needs no graph. The source cited in the November 23 conclusions (Scanlon et al., Traffic Injury Prevention, 50 urban areas) is verified against the primary paper before use. The fingerprint factors used must contain no crash measure, or the check is circular.

## 8. Decisions for Evangelos

1. **Target-city graphs.** Approve building common-source graphs for other cities, which lifts the rule of November 22-23 (other cities' graphs wait for a funded Waymo project). Recommended: yes, after step 3 shows D in San Francisco, starting with the California graded cities (Oakland, Sacramento, Fresno, Riverside) if step 1 confirms their crash records.
2. **Fingerprint definition across cities.** The grader scored the eight graded cities but not San Francisco, and San Francisco's computed fingerprint uses a newer definition. City-level F needs one definition for all cities. Recommended: compute the computed factors for every city from public data, which needs no new grading and scales to many cities.

## 9. Review

A devil's-advocate agent reviewed the first draft on December 23. Its findings and the changes:
1. No self-distillation control: added the control student, and D now passes on the student's gain minus the control's gain.
2. Wrong Poisson scale: segment targets now mix rates with length weights.
3. Incomplete cross-fitting: section 2 now states the splits, the buffer, tuning inside splits, and that the student is scored against y; only w = 0.5 decides.
4. Confounds in within-city F: skill relative to B0, partial correlation with four controls, a defined distance, a spatially constrained null, Holm over tasks and models, tract counts to reconcile.
5. The pair test cannot test D, and transfer error must be a gap: both stated in section 7.
6. The 1/120 figure is not a test: replaced by a pre-registered ρ ≥ 0.9 bar with its exact p and stated low power; non-California Waymo cities need their own crash systems checked in step 1.
7. Doubtful claims: California's crash reporting moved from SWITRS to CCRS around 2023-2024, so "one reporting system" is now verified in step 1 rather than asserted; the 50-area Scanlon paper is verified against the primary source before use.
8. Contradictions: city-level F is now inferential through the pair test (section 7), with fail and inconclusive outcomes for D, and the teacher check uses the rules' full minimum gain. H1 (curb regulations) moves to a later plan; its margin E follows the December 12 rules when it does.
9. A second review covered the graph neural network arm: its control is now self-distillation from GNN-common; the fold rules for message passing, buffers, scaling and inner splits are stated; its gains are measured against GNN-common, with its own teacher check; the architecture is fixed and only two settings are tuned, with T1 first after a timed run, because an untrimmed design would have needed about 1,500 runs; the GraphSAGE citation is confirmed.

## 10. Clarifications after the verification report (December 23; no new decision)

The verification chat checked the approved text (commit 6ed2e63) in docs/verification-transfer-plan-2026-12-23.md. Its section 11 lists fixes that need no decision from Evangelos. This section makes them; where a fix conflicts with an earlier line of this plan, this section governs. Its questions 2 to 4 are settled by Evangelos in section 11.

1. **Cross-fitting nested in the student's tuning.** The student's inner cross-validation uses the same five source groups as the cross-fitting. For each inner split, the teacher and the common model are refit on the inner training groups only, so p on an inner training block never comes from a model that saw the inner validation block. The same nesting applies to GNN early stopping: GNN-common's p for the early-stopping split comes from refits that exclude that split.
2. **Graph folds.** In every outer fold and every inner split, edges between buffer nodes and held-out nodes are also cut, so no held-out attribute reaches a source node through a buffer node. Entities without a position take the strictest role among the entities they attach to (register v21, answer 2: held out if any attachment is held out, else buffer, else source). City-wide types stay as in register v21, answer 3.
3. **Attribute lists frozen before step 3.** The teacher list (M2 plus every other attribute the input rules allow) and the M2-common list are written to the repository, with their SHA-256 hashes recorded in the test plan's change log, before step 3 reads any held-out result. The stage 0 lists are features_m2.py's output report (job 587); the teacher's extra attributes are listed attribute by attribute with the rule that admits each.
4. **Scaling.** Scaling for the GNN is refit inside each inner split on that split's training groups. The trees need no scaling.
5. **Entity match for p.** The tree models run on the Teacher graph's units, and every T1 unit has a common-graph counterpart (job 587 matched all 62,977 by URN; M2-common is computed on the Common export for those URNs). The GNN runs on the common-source graph. A labeled unit whose URN has no common-graph counterpart is left out of every model in that comparison and counted in the report.
6. **GNN tuning is supervised.** The December 12 rules require label-free selection of training trials for every learned encoder. The GNN here is a supervised predictor, not an encoder, and its two settings are tuned against y on source splits. This is a departure from the rules, stated here.
7. **F within San Francisco, method details.**
   - Usable tracts: tracts in both the fold file and sf-tract-v2 with all 13 components (218 by the December 8 count); tracts with any missing component are left out and counted.
   - A tract enters the skill test only if its B0 deviance is at least 1.0 and it has at least 10 scored units; tracts below either floor are counted. (Approved by Evangelos, December 23, register v40.)
   - "Nearest" means nearest in fingerprint space, among the fold's source tracts.
   - The crash-count control is dropped, because it conditions on the outcome; the controls are network length, population density and distance to the fold's edge.
   - The test is one-sided (F predicts a negative correlation).
   - The spatial null randomizes the distances with Moran spectral randomization (1,000 draws per fold), recomputes the partial correlation for each draw, and pools folds by averaging the five folds' partial correlations, for both the observed and the randomized values. The pooled test decides; each fold is reported alone.
   - The Holm family covers the tasks and three models: the common model, the student and GNN-common. (Approved, register v40.)
   - Skill for B0 and for each model uses the same weighting (segments by length as in R-TC).
8. **Cross-fit counts and timing.** Five cross-fit splits (the five source groups); one seed per refit. Step 3 starts only after one timed GNN run on the Mac mini is reported to Evangelos with the resulting estimate for T1.
9. **Citations.** Section 7, item 5 cites Scanlon et al. 2024 (Traffic Injury Prevention, doi 10.1080/15389588.2024.2380522) and Scanlon et al. 2025 ("From Stoplights to On-Ramps", arXiv 2508.19425), which cover counties in four states; the check stays descriptive. The "typed" GraphSAGE is this plan's extension of Hamilton, Ying and Leskovec 2017. QAP itself is due to Hubert (1987) and Krackhardt (1987); Krackhardt 1988 is the multiple-regression form.

## 11. Evangelos's decisions on the verification report (December 23, register v40)

1. **F on T3.** F on the tract task drops the three fingerprint parts that are T3 labels or built from T3 data (median household income, share of households with no vehicle, jobs reachable on foot). F on T3 uses the other 10 parts; the other tasks keep all 13.
2. **Three December 12 rules restored for D.**
   - (a) The student's own gain: on a task, D passes only if, in addition to section 5's rule, the student's gain over the common model is at least the rules' minimum gain MG for that task (G_D >= MG, December 12 rules).
   - (b) No other task worse: D fails on the student if, on any other task, the student's gain over the common model has its whole 95 percent interval below -MG for that task (December 12 rules, item [8]).
   - (c) Crash proxies, reported without a pass role: the teacher also runs without crash-responsive inputs (safety countermeasures installed before the outcome window; camera counts enter no model), and the student's and teacher's top-10 percent capture is compared with the past-crash ranking (Patel's horizon-matched reference, register v39).
   The same three rules apply to the graph neural network arm, with GNN-common in place of the common model.
3. **Freeze.** Part (b) of the minimum gain, the full MG inputs and the teacher-check margin are recorded in the test plan's change log with the commit hash of the analysis script before step 3 reads any held-out result. Step 3 cannot start until that entry exists.
4. **Tract floors and Holm family.** The values in section 10, item 7 are approved.

**Correction (December 24, 2026).** The "50 urban areas" paper exists: Scanlon, Kusano, McMurry, Campolettano and Victor (2026), "High-resolution urban fatal crash rate benchmarks for automated driving system assessment", listed on Waymo's research page (https://waymo.com/research/high-resolution-urban-fatal-crash-rate-benchmarks/) as peer-reviewed; the November 23 note cites it as Traffic Injury Prevention 27(sup1):S251-S262. It sets fatal crash involvement rates per vehicle mile for the 50 most populous US urban areas, by road type. The statements above and in the verification report that it could not be found were wrong; the outside check can use its 50 areas, which makes it more than descriptive. The volume and page numbers still need a check against the journal before external use.
