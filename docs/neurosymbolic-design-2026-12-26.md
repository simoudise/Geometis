# GeoMetis neurosymbolic design: rules reason, the network predicts (December 26, 2026, revision 2)

INTERNAL. Build chat. DRAFT for Evangelos's approval. Nothing in this design has been built or run. It replaces the plan that register v58 put on hold (Teacher vs Low on T2, then distillation, register v57). Revision 2 answers an independent devil's-advocate review; section 11 lists what changed.

## 1. What the work must show

**Evangelos's goal (December 26, as he restated it):** "Using neurosymbolic approaches on city data, the enhanced city fingerprint definition, and a set of cities about which I have at least Low Common Data, I can make predictions and establish their confidence based on the fingerprint distance from cities for which I know a lot."

**His definition (register v58):** "The symbolic performs the reasoning. The neural performs the prediction. The prediction capitalizes on the reasoning's efforts. Otherwise, the symbolic part becomes just another harness."

**His addition (register v59):** Many urban mobility decisions are not about crashes, and risk comes in several types. The work must therefore also find the classes of decisions that the approach fits.

**Why the reasoning should matter for his goal.** A city with Low data has few mapped attributes and, usually, no local outcome labels to train on. Published engineering knowledge needs no local labels. If the reasoning carries that knowledge into the prediction, the reasoning should help most exactly where data and labels are thinnest. The tests below check that.

| Claim | Statement | Tested in |
|---|---|---|
| C1 | On San Francisco thinned to Low, a network that uses the reasoned facts scores better than the same network with facts mined from the same data, and the advantage grows as training labels become scarcer. | Step 1 |
| C2 | A change in a street's conditions changes the prediction through the rules: the rule-using network responds as the rule states, and the network without rules does not. | Step 1 |
| C3 | A description of which classes of decisions gained and which did not, with three criteria stated in advance. San Francisco gives too few classes to validate the criteria; the result describes, it does not prove. | Steps 1 and 2 |
| C4 | Fingerprint distance sets confidence in a Low-data city. **No run in this design tests C4.** A San Francisco verdict says nothing about it. | A later many-city test (section 8) |

## 2. What "neurosymbolic" means in GeoMetis

**The symbolic part.** A set of written rules reads the GKG (geospatial knowledge graph) through the ontology terms and writes new facts into it. Each new fact is a *reasoned fact*. Each reasoned fact records the rule that produced it, the graph facts the rule read, the rule's published source, and the type of risk or decision it concerns. A person can trace every reasoned fact to a street and a published standard.

**The neural part.** A typed graph neural network predicts the task's label.

**How the prediction uses the reasoning.**
1. **As inputs.** Reasoned facts enter the graph as typed nodes and edges.
2. **As a teacher during training.** Following Hu et al. (2016), the training loss also pulls the network toward a rule-adjusted version of its own predictions.
3. **As stand-ins for missing data.** Rules infer attributes that the Low city did not map (section 3, R3).

**The harness test.** Reasoned facts are, in part, functions of attributes the graph already holds. A gain from them could therefore come from any hand-built feature, with no help from published knowledge. The design counts a result as reasoning, not a harness, only when all three hold:
- the reasoned facts beat facts of the same number and inputs mined from the training data (arm L+D, section 7);
- the reasoned facts beat the same rules with inverted or random thresholds (arm L+P);
- the advantage over L+D grows when training labels are thinned.

## 3. What the reasoning layer produces

| Kind | What a rule concludes | Example (source) |
|---|---|---|
| R1 Hazard patterns | A combination of street conditions that published guidance links to a named type of risk | A street with four or more lanes or a speed of 35 mph or more, without a separated bike facility, has traffic stress level 4 for cyclists (Mekuria, Furth and Nixon 2012) |
| R2 Functional roles | The job a street or place does, inferred from its neighbors | A segment with three or more transit stops within 100 m serves as a transit corridor (the threshold must come from a published source before use) |
| R3 Unmapped features | A value for an attribute the Low city did not map, with a confidence | A street with no posted-speed tag in a district that Overture places mark as residential gets 25 mph. California Vehicle Code 22352 sets that limit "unless otherwise posted", and a district counts as residence or business by its frontage (sections 235 and 240). Low data cannot establish frontage, so this rule is an approximation and is scored as one. |
| R4 Applicability | The city types in which a rule was calibrated | Safety performance functions need local calibration (Highway Safety Manual Part C); crash modification factors come from Part D and from studies in named states. R4 only records applicability. No model reads it, so the December 12 rule that keeps fingerprint entities out of every model still holds. |

**Rule sources.** Rules come only from codified, published knowledge: the Highway Safety Manual and the FHWA crash modification factor clearinghouse, the FHWA STEP guide, the MUTCD (Manual on Uniform Traffic Control Devices), the California Vehicle Code, the level-of-traffic-stress method and NACTO design guidance. A rule whose source needs an input that Low lacks is left out, not approximated. One example: Zegeer et al. (2005) tie the risk of marked crosswalks on multilane roads to traffic volume, and volume is the T2 label, so that rule is left out. Every rule names its source, and a reviewer checks each rule against that source before any run.

**Inputs that follow past crashes.** Rules never read crash records (register Dec 9 crash rule). Several street attributes also follow past crashes: countermeasures, speed limits lowered under California AB 43 on high-injury corridors, signals warranted by crash history (MUTCD Warrant 7) and quick-build bike lanes placed on the High Injury Network. The build chat marks these inputs by installation date and reason where the data allow. Following register v57 D9, every arm runs with and without them and both are reported. Decision N7 asks which run decides C1.

## 4. Which rules the ontologies hold today, and which must be written

The build chat read the release of 2026-12-09 (UKO 15.16.1, TKO 8.7.3, MLO 1.12.0, REO 1.8.17, FKO 1.2.16):
- No ontology holds SWRL rules, SHACL rules or property chains that would write new street facts.
- TKO holds about 130 OWL class restrictions. A description-logic reasoner can run them, but they classify trips, and trips play no part in the first test.
- UKO holds the vocabulary that rules need (uko:CrashModificationFactor, uko:InstalledCountermeasure, uko:SegmentRiskProfile, uko:InfrastructureEffect, uko:UnsafeHazard, the traffic-stress terms) but no rules.
- MLO writes about 37 label definitions as text. A reasoner cannot run text.

**Gap.** Whether the GKG holds any uko:CrashModificationFactor instances is unknown. One read-only status job answers that.

**What must be written.**
1. A rule file in the repository, one rule per entry, with its identifier, source citation, risk type, the ontology terms it reads and the term it writes.
2. Rules written as SPARQL CONSTRUCT queries for the record and compiled to SQL views on the Mac mini, where the GKG lives in PostgreSQL.
3. New REO terms for reasoned facts and their provenance. This is an ontology release and needs Evangelos's approval.
4. A first set of 20 to 30 rules for the classes in section 6 that have labels.

## 5. Lessons from published work

- **Repeat.** Hu et al. (2016) added one or two intuitive rules to a network and gained about 1 to 3 points of accuracy on sentiment and named-entity tasks. A few strong rules can therefore help, though the gains were modest.
- **Avoid brittle hand-built rules.** Gilpin and Ilievski name the brittleness of rules and data quality as the main limits of neurosymbolic reasoning in traffic. A survey of autonomous-vehicle prediction finds that manual ontology engineering limits scale. Section 3's source rule answers both.
- **Avoid reasoning shortcuts.** A neurosymbolic predictor can reach correct answers through the wrong concepts (arXiv:2510.14538). The C2 test checks for this.
- **Do not claim the graph.** Urban knowledge graphs exist already (UrbanKG, UUKG).
- **Beat trivial baselines.** Patel (2026) reported that a ranking of segments by past crashes matched a published graph network on London data. The past-crash ranking stays in every T1 comparison.

## 6. Classes of decisions

"Label" says whether a measured outcome exists in San Francisco to score a prediction.

| Class | Example decision | What must be predicted (risk type) | Label | Task |
|---|---|---|---|---|
| Safety | Where to place a pedestrian countermeasure | Injury crashes by type: pedestrian, cyclist, vehicle (crash risk) | TIMS 2024-2025 | T1 |
| Accessibility | Where to fix sidewalk gaps and curb ramps | Presence of an accessible path (risk of exclusion) | City curb-ramp and sidewalk inventories | A1, needs decision N4 |
| Demand and exposure | Where to add capacity or monitoring | Traffic volume (exposure) | HPMS | T2 |
| Service reliability | Where to add transit priority | Transit delay against schedule (operating risk) | 511 archive | T4 |
| Curb operations | Where to add loading zones | Double parking and blocked lanes (conflict risk) | Citations exist, but register Dec 12 keeps them out of models | None; Evangelos's decision |
| Automated-vehicle operations | Where an operator can run or pick up riders | Difficulty of a street for automated driving (operational risk) | None in public data | None |
| Neighborhood attributes | Equity screening | Jobs, income, vehicle ownership | ACS, LODES | T3, shelved (v55) |
| Shared-mobility demand | Dock siting | Bike-share trips | Bay Wheels | T5, shelved (v55) |

**A1 and the Teacher export.** The frozen Teacher holds the curb-ramp and sidewalk inventories as inputs. Q6 says one Teacher model leaves out the data of every task, so A1 would need the inventories removed from a new Teacher export. Register correction 7 requires approval, a fresh export and a fresh verification for that. Two further checks come first. One finds out whether San Francisco's OpenStreetMap kerb tags were imported from the city inventory, which would put the A1 label into Low's inputs. The other compares the rules with a one-line baseline, "a crossing implies a ramp", because such a rule would predict much of the label directly.

**Three criteria, stated in advance.** For each class, the build chat records before any run whether:
1. published engineering knowledge links street structure to the outcome;
2. the Low city lacks inputs that rules can infer from what it has;
3. fixed street structure, more than time of day or behavior, drives the outcome.

The C3 result is a table with one verdict per tested class (reasoning helped, no gain, or not testable), beside the three criteria. With three or four testable classes, the table describes; it does not show that the criteria predict fit.

## 7. The test

**Step 0: the stand-in gate (no training; a few hours of jobs).** The rules run on the Low graph. Each R3 conclusion is scored against the Teacher's mapped value for the same street, using balanced accuracy, and compared with a class-median imputer (the median value for the street's road class). Step 0 gates only the stand-in channel. If R3 does no better than the class-median imputer, R3 leaves the design and steps 1 and 2 use R1 and R2 only. Step 0 does not decide C1. The class-median speed fallback already awaits Evangelos's approval (register correction 7); step 0 reports the two side by side and decides nothing about that fallback.

**Step 1: one task.** Step 1 runs only if the Teacher beats Low on the task under the register v44 rule (as v57 D8 already requires for T1). Otherwise no reasoning has a score difference to recover, and the build chat reports that. All arms use the same typed network, v57 D1 to D6, the same budget and the same seeds.

| Arm | Inputs | Purpose |
|---|---|---|
| L | Low graph | Network without reasoning |
| L+R | Low graph plus reasoned facts | C1, C2 |
| L+R+T | L+R plus the rule-teacher loss (Hu et al. 2016) | Second channel; not used for C2 |
| L+D | Low graph plus the same number of binary facts, built from the same input attributes and mined by a shallow decision tree on the training blocks | Harness test: published knowledge against data-mined facts |
| L+P | Low graph plus the same rules with inverted or random thresholds | Harness test: are the rule's thresholds what helps? |
| R only | HSM crash modification factors applied to the B0 rate for the street's road class and area type, without and with a local calibration factor | Symbolic baseline. HSM's full method needs traffic volume, which Low lacks. |
| F | Teacher (full-detail graph) | Upper reference |
| Past crashes | Ranking by 2022-2023 crashes (T1 only) | Trivial baseline |

Arms L, L+R and L+D also train on 10%, 25% and 100% of the training blocks (the label-thinned runs).

**Measures and pass rules.**
- *Share of the gap recovered* = (score of L+R − score of L) ÷ (score of F − score of L), on held-out blocks.
- **C1 passes** when L+R beats both L+D and L+P under the v44 rule at full labels, and the L+R minus L+D difference is larger at 10% labels than at 100%.
- **C2 passes** when, on held-out streets, the build chat changes a rule's inputs (for example, 2 lanes to 4), reruns the rules, and L+R's prediction moves in the rule's direction for at least the share N6 sets, while L's response is reported beside it. C2 is scored on L+R only, because the teacher loss in L+R+T forces the rule's direction by construction.
- If R only matches L+R, the network adds nothing beyond the rules, and the result says so.

**Which task first.** The build chat recommends **T1** (injury crashes; pedestrian and cyclist crash types reported separately). Published engineering knowledge about crashes is the richest of any task, so a T1 failure would count heavily against the approach after a single task. T2 tests reasoning poorly: FHWA assigns functional class partly from traffic volume, so rules about functional class would partly restate the label (register v57 D9). This choice replaces the v57 order (T2 first) for this design, so it needs Evangelos's decision (N3).

**Stop point.** After step 1, the build chat reports. Evangelos decides whether step 2 runs T4, T2 or A1.

## 8. Confidence from fingerprint distance (C4)

No run here tests C4. The design prepares for it in two ways. R4 records where each rule was calibrated. The share of the gap recovered, computed per class, is the quantity a many-city test would relate to fingerprint distance. Nippani et al. (2023) publish crash records for 8 states on OpenStreetMap roads. A test that uses them would build graphs outside San Francisco, which needs Evangelos's approval, and it waits for a San Francisco verdict, as register v41 requires.

## 9. Decisions for Evangelos

| No. | Decision | Recommendation |
|---|---|---|
| N1 | The definition and the three-part harness test of section 2 | Approve |
| N2 | Rules come only from codified, published sources; a rule whose inputs Low lacks is left out | Approve |
| N3 | First task T1, after step 0; this replaces the v57 order | Approve |
| N4 | A1 (accessibility): needs a new Teacher export without the inventories (correction 7) and the two checks of section 6 | Defer A1 to step 2; run the two checks now because they cost one status job each |
| N5 | Rules stored as SPARQL and compiled to SQL; new REO terms for reasoned facts (an ontology release) | Approve |
| N6 | The C2 share of streets that must respond in the rule's direction | 80% |
| N7 | Which run decides C1: with or without the inputs that follow past crashes | The run without them decides; the run with them is reported |

v55 (T3 and T5 shelved) and v56 (recompute derived values on the thinned graph; walking routes fall back to centerlines) stay in force. v57 D1 to D7 and D9 to D11 apply to the network in every arm. N3 replaces v57 D8's task order but keeps D8's condition that the Teacher must beat Low.

**Gaps against the architecture document.** CLAUDE.md names architecture v19, while the register names v21 as current. Neither version describes a rule layer that writes reasoned facts into the GKG. If Evangelos approves this design, the architecture needs a patch for that layer.

**Time.** Step 0 needs the Low graph build (v56), the rule set and a few hours of Mac mini jobs. The build chat has no measured training time on the Low graph yet. It will give a step 1 estimate after the first arm's first fold. Step 1 has seven trained arms plus six label-thinned runs, about four times the training of the v57 plan's T1 comparison.

## 10. Sources

- Hu, Z., Ma, X., Liu, Z., Hovy, E., and Xing, E. (2016). Harnessing Deep Neural Networks with Logic Rules. ACL 2016, 2410-2420. arXiv:1603.06318.
- Gilpin, L. H., and Ilievski, F. Neuro-Symbolic Reasoning in the Traffic Domain. Neurosymbolic Artificial Intelligence (journal), paper 775.
- Knowledge Integration Strategies in Autonomous Vehicle Prediction and Planning: A Comprehensive Survey (2025). arXiv:2502.10477.
- Symbol Grounding in Neuro-Symbolic AI: A Gentle Introduction to Reasoning Shortcuts (2025). arXiv:2510.14538.
- Mobility Prediction via Rule-enhanced Knowledge Graph. ACM, doi:10.1145/3677019.
- Neurosymbolic AI for Reasoning over Knowledge Graphs: A Survey (2023). arXiv:2302.07200.
- Patel, M. (2026). Replication Failure and Trivial Baselines in Road-Level Crash Prediction. arXiv:2609.35917.
- AASHTO (2010). Highway Safety Manual, first edition, Parts C and D.
- FHWA. Guide for Improving Pedestrian Safety at Uncontrolled Crossing Locations (STEP guide).
- Zegeer, C. V., et al. (2005). Safety Effects of Marked versus Unmarked Crosswalks at Uncontrolled Locations. FHWA-HRT-04-100.
- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19.
- California Vehicle Code sections 235, 240 and 22352; California AB 43 (2021).
- MUTCD (2009 edition), section 4C, Warrant 7 (crash experience).
- Nippani, A., et al. (2023). 8-state crash dataset on OpenStreetMap roads. Cited from docs/novelty-check-transfer-2026-12-23.md.

**Still to check against the primary text:** SemanticFormer's reported gain (cited from the arXiv:2502.10477 survey); Nippani et al. (cited from a project document); Patel (2026); the author lists of arXiv:2510.14538, arXiv:2302.07200 and doi:10.1145/3677019; the size of Hu et al.'s gains. The build chat checks these before any text leaves Synapse.

## 11. Changes in revision 2 (from the devil's-advocate review)

1. Arms L+D (data-mined facts) and label-thinned runs were added, and the placebo now inverts thresholds. Without them, the test could pass while the rules acted only as hand-built features.
2. C2 is scored on L+R only, by changing a rule's inputs; the teacher loss forces the rule's direction, so L+R+T cannot test it.
3. A1 is deferred. It needs a new Teacher export, and its label may already sit in Low's inputs.
4. Crash-following inputs now include speed limits lowered under AB 43, signals warranted by crash history and quick-build bike lanes, not only countermeasures.
5. Step 0 now gates only the stand-in channel, scores balanced accuracy against a class-median imputer, and has no fixed accuracy threshold.
6. Step 1 now requires the Teacher to beat Low first.
7. "R only" is now the HSM crash-modification method on a base rate.
8. Facts corrected: calibration applies to safety performance functions; the crosswalk rule needs volume and was replaced; the speed rule is marked as an approximation; Hu et al.'s gains are stated as modest; TKO's class restrictions are described.
9. The reference to v57 D9 now matches D9: every arm is reported with and without the crash-following inputs.
10. C3 is described as descriptive, and C4 is stated as untested.

---
*Synapse Partners, LLC — Confidential and Proprietary*
