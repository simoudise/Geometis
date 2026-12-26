# Full-detail San Francisco GKG against the Common Data Model: plan (December 26, 2026, revision 2)

INTERNAL. Build chat. DRAFT for Evangelos. Nothing in this plan has run, and nothing runs until Evangelos approves it. Register v45 sets the rule this plan follows: the design uses the whole full-detail graph first, compares it with the Common Data Model on the same tasks, and puts any narrowing of the graph to Evangelos. Register v46 approved writing this plan and gave the build chat Mac mini jobs 600-699 and status jobs s600-s699. Revision 2 applies a devil's-advocate review; the review found that the code the first draft planned to reuse leaves part of the graph out (section 4). Section 12 explains the technical terms.

## 1. The question and the claim it can support

**Question.** On the same five San Francisco tasks, does a model that reads the complete full-detail GKG (geospatial knowledge graph) predict better than the same model reading the Common Data Model's graph?

**Claim it can support.** If the full-detail model wins by more than the margin fixed before any result, Synapse can say: "In San Francisco, the city's own datasets improved prediction on these tasks by this much, beyond what open data alone gave." One city cannot show the size of the gain in other cities.

**Distillation comes second.** Only on tasks where the full-detail model wins does the plan test whether a Common-graph model taught by the full-detail model recovers part of the gain (section 8).

## 2. What the two graphs hold

Both graphs come from the December 17 exports (r2), frozen since then. Appendices A to C list every entity class, relation and attribute table with its count and its status in each graph.

| | Full-detail graph | Common Data Model graph |
|---|---|---|
| Entities | 4,210,701 in 187 classes | 3,485,398 in 161 classes |
| Edges | 64,456,676 in 91 relations | 60,412,361 in 71 relations |
| Distance measurements (relation 74) | 26,989,639 | 24,001,275 |
| Attribute tables | 20 | 18 |

**What the full-detail graph adds.** The full graph has 26 entity classes (656,049 entities) and 20 relations (2,712,090 edges) that the Common graph lacks. Most come from the city's own datasets (DataSF and the SFMTA, the San Francisco Municipal Transportation Agency):
- curb zones, curb policies, curb rules and parking meters (about 457,000 entities and 1.2 million edges);
- work zones (156,636 in the export; 134,568 ended before 2024 and stay under register v44);
- curb ramps (35,680) and safety countermeasures (5,637 in the export; 3,914 installed before 2024 stay under v44);
- the city attribute tables: city speed limits, school-zone limits, pavement condition and bikeway classes on 36,461 segments; signal type, pedestrian signals, accessible pedestrian signals and red-light cameras at 1,226 intersections;
- neighborhoods and supervisor districts (relations 13-15, about 990,000 edges);
- 677 more place statistics (1,463 against 786).

Two additions come from other sources: Caltrans supplies the FHWA (Federal Highway Administration) functional class on 37,479 segments, and Lyft's bike-share feed (GBFS, the General Bikeshare Feed Specification) supplies the 410 bike-share stations.

**The full graph is not a strict superset.** The Common graph has more instances in seven transit classes, because its transit feeds come from a different source (for example 3,595 fare products against 2,585, and 39 transit stations against 15), and slightly more edges in seven relations (uko:near has 10,784 more).

**The Common graph is rich in San Francisco, and the raw counts overstate how rich.** It keeps 83 percent of the full graph's entities and 94 percent of its edges (92 percent when the distance measurements are counted). Computed content inflates both shares:
- About 2.5 million comfort observations are computed for both graphs from national sources (lidar, tree canopy, road noise). Without them, the Common graph keeps 61 percent of the full graph's entities (1,024,563 against 1,689,996).
- About 37 million proximity edges (uko:near and its relatives) are computed from positions in both graphs. Without them, the Common graph keeps 85 percent of the edges.

Counts also say nothing about predictive value. Section 2's figures describe San Francisco only. The open sources behind the Common graph (Overture, OpenStreetMap, Census, transit feeds) vary in completeness from city to city, so another city's Common graph can be thinner than this one.

**What the December 25 table check showed.** The same attribute recipe gained 1,075 deviance points on the full export over the Common export, with a 95 percent interval of 629 to 1,521. That gain failed the rule Evangelos set, because the lower end of the interval had to exceed 1,460.71. To pass the same rule, a graph model needs a gain of roughly 1,900 or more. A graph model may find more than the table did, because it reads the structure the table check ignored. Nothing guarantees it.

## 3. What the export leaves out, and why (for Evangelos to confirm)

Each item below was left out by a decision of Evangelos's, not by a choice of the build chat. The plan keeps each one unless he changes it.

| Left out | Size in the full graph | His rule | Why it matters here | Recommendation |
|---|---|---|---|---|
| Crash records, risk profiles, High Injury Network, CPUC collision counts and their 15 relations | 57,663 entities | Crash rule (Nov 20-22, Dec 9) | They are T1's labels or are computed from them | Keep out (a model may not read its own labels) |
| HPMS (Highway Performance Monitoring System) traffic volume, transit running times, held-back tract statistics | 306,663 entities | Task rule and Q6 (Dec 12): one model leaves out every task's data | Each is a label of T2, T3 or T4 | Decision D1 |
| Fingerprints, factor values, reference set, fingerprint distances | 33,043 entities | Fingerprint rule (Dec 12) | They would carry the fingerprint method into the model | Keep out |
| AlphaEarth embeddings | 552,865 entities | Q2 (Dec 12) | AlphaEarth is a comparison set | Keep out |
| Police, call, citation, 311 and camera counts | 2,645,994 entities | Dec 12 and Dec 16 decisions | Enforcement and complaints respond to crashes | Keep out |
| Taxi flows (June 2023-May 2024); weather, curb policies and city attribute changes dated 2024-2025; later countermeasures and work zones | 434,218 entities plus the v44 cuts | Time rule (Q5) and register v44 | They fall inside the outcome window | Keep out |
| Names and free text | text columns | Dec 12 design: the text head stays off | Text could add meaning that codes miss | Decision D2 |
| In-core flags | two columns | Register v19 | Coarse position information | Keep out |
| Coordinates as model inputs | geometry | v20 M3 | Position lets a model memorize places | Keep out; position still sets distances on edges |

## 4. What the existing code leaves out (found by the review)

The first draft planned to reuse the SPECTRA loader and encoder (gkgraph.py, sampler_model.py). The review checked that code against the export and found that it leaves part of the graph out. These omissions also applied to the SPECTRA pilot of December 18-22, which was described as reading the full graph and did not read all of it.

| What the code does | Effect |
|---|---|
| It never loads four attribute tables: crosswalk detail from OpenStreetMap (osm_crosswalk, 156,271 rows), the place-to-building table (place_building), the stop-to-road table (stop_road) and the scheduled stop times (transit_stop_time, 385,120 rows). It reads no column for access points, agencies or service calendars. | Crosswalk attributes and the timetable never reach the model. T4 depends on the timetable most. |
| It gives one input layer to each of about 51 export kinds, not to each of the 187 ontology classes. Place classes (restaurant, hospital, bar and so on), taxonomy and brand enter through columns, and a column with more than 32 values is hashed into 32 shared slots. | Unrelated place classes share a slot, so the model cannot tell them apart. |
| It drops every column or property key whose name contains a date word, and drops names that merely contain words such as "segment", "location", "position", "grid" or "block". It drops lts_inputs by mistake. | Pre-2024 dates (the age of a countermeasure, the duration of a work zone) never enter. Real attributes such as a curb zone's location precision and all three grid-cell values are lost. |
| It lets curb policy and work zone dates through when their key names lack a date word. | Dates inside 2024-2025 could leak into the model. |
| It reads one value per edge and only the value and variable of each measured value, not its unit or qualifier. | Smaller losses of detail. |
| Its neighbor sampling shares the 15/10/5 slots per hop across all relations, with at least one draw per relation. | The full graph's extra relations take slots from the shared relations in training, which works against the full graph. |

**The plan's default: build a loader that leaves nothing out.** The new loader reads every attribute table and every column the export holds, except the items section 3 lists. It gives every ontology class its own learned representation, with no hashing. It turns each date before 2024 into an age or a duration and removes every date inside the outcome window by an explicit list of fields, not by matching words in names. It samples neighbors per relation, so each relation gets its own slots.

Before any training run, the build chat publishes a feature manifest for each graph: every column and property key, and whether it enters. The manifest is compared line by line with the export specification's appendix C, and Evangelos approves it (decision D3). Anything still left out appears on it with its reason.

## 5. The model

**One architecture for both graphs.** Every ontology class has its own input, and every relation in each direction has its own message weights. The model therefore uses the graph's structure, not a flattened table. Distance and bearing between connected entities enter as edge features; an entity without a position gets a marker that says so, instead of a zero distance.

**Training.** The encoder trains end to end on each task's labels, with that task's output layer on top. A model that learns from labels directly is the most direct test of what each graph can predict.

**Reach.** The encoder passes messages over three hops. In training it samples a fixed number of neighbors per relation at each hop. At scoring, each unit reads its full three-hop neighborhood, as Evangelos approved for SPECTRA (register v18). Decision D4 asks him to confirm the reach and the sample sizes.

**Per task.** Each task gets its own model, trained separately for each graph, fold and seed.

| Task | Scored unit | How the unit reads the graph | Loss and primary measure |
|---|---|---|---|
| T1 injury crashes 2024-2025 | street segments and intersections | its own node | Poisson with segment length as exposure; Poisson deviance within road-class strata, summed over segments and intersections; top-10 percent capture secondary |
| T2 traffic volume | HPMS section (1,666) | length-weighted mean of its segments' outputs | squared error on log AADT (average annual daily traffic) |
| T3 tract attributes | census tract (254), 13 labels | the tract node | squared error, shares on the logit scale; one output per label |
| T4 transit running time | stop segment × hour band × day type (38,739 rows) | length-weighted mean of the road segments under it, plus hour band and day type | squared error on log(observed / scheduled) |
| T5 Bay Wheels | origin-destination dock pair | each dock through its nearest intersection, plus log distance (see decision D9 on stations) | Poisson deviance of trips per pair; top-10 percent share secondary |

The labels, units and measures are the stage 0 definitions Evangelos approved on December 18 (register v21-v22) and December 23 (v39). The label tables already exist on the Mac mini.

**Controls that show where a gain comes from.**
- The same architecture on the Common graph (the comparison that decides).
- The table baselines already defined: B0 (source mean by cell), M2 and M2-common (hand-chosen attributes), and for T1 the past-crash ranking (2022-2023) and the two December 25 attribute tables.
- A structure-only model: the same encoder on the full graph with each entity's attributes replaced by its class alone. It shows how much of the result comes from connections rather than attribute values. It is reported, never decisive.

## 6. Folds, leakage and fairness

**Fixed by the approved rules.**
- Folds: the five folds of the December 7 baseline (fold file SHA-256 736a5b4d...; folds numbered 0 to 4), with the 1 km buffer.
- Training uses the source area only: entities in the buffer and held-out area are removed and edges that cross into them are cut (rules, line 12; folds.py). Only source units give labels.
- Countermeasures count only if installed before 2024, and work zones only if they ended before 2024; those without a date are dropped. The cut removes 1,723 countermeasures and 22,068 work zones with their edges. The plan restates the counts after the cut before any run.

**New choices put to Evangelos.**
- **Scoring graph (decision D5).** The rules do not say which graph held-out units read at scoring. Option (a): each held-out unit reads the whole city's inputs. The exports hold no labels, and the table baselines already read held-out inputs the same way. Option (b): each held-out unit reads the held-out area only.
- **Hub entities.** Tracts, neighborhoods, supervisor districts, priority development areas and grid cells connect entities on both sides of a fold boundary, and most exist only in the full graph. The plan gives each hub the strictest role among the entities it touches, as register v21 answer 2 does for entities without a position, and reports T1 with hubs removed as well.
- **Settings and training length (decision D6).** Eight configurations per model and fold are drawn once with a fixed seed; both graphs use the same draws. Each configuration is compared by loss on validation blocks inside the source area, separated from the training blocks by a 1 km inner buffer. Each run stops when validation loss stops improving, with a cap of 80 epochs, the longest budget the pilot tested, so neither graph is stopped early by the cap. The approved rules chose SPECTRA's settings without labels and the table baselines use five-way cross-validation, which would multiply graph training time by five. That is why this choice needs his approval.
- **Possible stand-ins for labels (decision D9).** The full graph holds the 410 bike-share stations with their capacity, and Bay Wheels sizes stations to demand, so capacity can stand in for T5's labels. The FHWA functional class is assigned partly from traffic volume, so it can stand in for T2's labels. Countermeasures are placed after past crashes, so they can stand in for crash history in T1. The 677 extra place statistics need a check against T3's 13 label variables before any run.

## 7. How a task passes (proposed, frozen before any held-out result)

T1 is the primary task; T2-T5 are secondary.

For each task the plan applies the rule Evangelos chose for the teacher check (register v44) to the full-detail model against the Common model. The full graph wins a task when the lower end of the 95 percent interval of the gain exceeds that task's MG part (b), and the gain is at least the larger of 2 × SE and MG part (b). The interval comes from block bootstrap within folds (9,999 draws, seed 20261218) plus seed variance, as in teacher_check_t1.py. The Common graph wins when the same rule holds in the other direction. Every other outcome is "no clear difference". A task whose margin cannot be computed is reported as "not scorable".

T2-T5 and T3's 13 labels make many tests, so a chance win becomes likely. The secondary tasks therefore pass only after Holm's correction across them, and T3's 13 labels are combined into one score (the mean of standardized gains), so T3 counts as one test.

Margins for T2-T5 do not exist yet. Step 1 of section 9 runs their stage 0 baselines and freezes them. The rules call a margin unusable when M2 does not beat B0; this is likely for T3, which has only 85-168 source tracts per fold. T5 has no B0 defined yet; the plan proposes the source mean by distance band from the stage 0 plan. The bootstrap draws sections for T2, tracts for T3, stop segments for T4 and origin docks for T5. Folds 3 and 4 of T5 have too few held-out or source pairs; they are pooled with the other folds by weighting each fold by its number of held-out pairs, a rule set before any result.

## 8. Step two: distillation (only after step one, only where the full graph wins)

On each task the full-detail model wins, a Common-graph student trains on the labels plus a second loss that matches the full-detail model's predictions on source units. A control student learns from a second Common model instead, as the December 23 transfer plan required. The student passes if it beats the plain Common model by the task's margin and the control does not explain the gain. The build chat writes this step in detail, with its own review, only after step one reports; nothing in step two runs before Evangelos approves that write-up.

## 9. Order of work

1. **Baselines for T2-T5** (Mac mini, free, heads only); freeze their margins in the test plan's change log.
2. **Loader and feature manifest** (section 4), for both graphs, with unit tests on a synthetic graph and a code review by an independent agent. The manifests go to Evangelos (decision D3).
3. **Timing job** (one job, about two hours): one epoch per task on each graph, fold 1, no held-out label read. It also measures full-neighborhood scoring time and memory at three and four hops.
4. **Report to Evangelos** with the measured time and cost and the choice of machine (decision D7). Nothing in step 5 runs before he answers.
5. **Freeze** the code hash, configurations, stopping rule and pass rule in the change log; the verification chat checks the freeze.
6. **Training and scoring**, tasks in the order of decision D8, each reported as it finishes, after an independent agent recomputes every number.
7. **Step two** (section 8) on tasks where the full graph wins.

**Rough time, not measured.** The main runs number 250 (5 tasks × 5 folds × 5 seeds × 2 graphs). The configuration trials number 400 (8 × 5 folds × 5 tasks × 2 graphs, on one seed); they stop early and cost less each. A T1 run sees about 45,000 source units per epoch, about 90 steps of 512 units. At 2 to 4 seconds per step and 40 to 80 epochs, one T1 run takes 2 to 8 hours, so T1's 50 main runs and 80 trials take roughly 2 to 6 weeks on the Mac mini. The other tasks have fewer units and run faster. The timing job replaces these guesses with measurements; Google Cloud would shorten the time at a cost.

## 10. Known limits, stated before any result

- **T3** has 254 tracts, of which 85-168 are source tracts per fold. A graph model trained on so few labels may not beat simple baselines, whatever the graph holds.
- **T2's labels** cover 1,666 HPMS sections, most of them major roads.
- **Exposure.** T1 uses segment length and road class as exposure, because traffic volume is T2's label (decision D1).
- **Reach.** The model sees three hops; patterns that need four or more stay unseen (decision D4).
- **One city.** The result describes San Francisco's open data against San Francisco's own data. A city with poorer open data would likely gain more from collecting its own; this test cannot show how much more.

## 11. Decisions for Evangelos

| No. | Decision | Options | Recommendation |
|---|---|---|---|
| D1 | Other tasks' data as inputs. Q6 says one model leaves out every task's data at once. With separate models per task, each task's model could read the other tasks' data, never its own labels (for example traffic volume as exposure for T1). | (a) Keep Q6. (b) Allow other tasks' data dated before 2024 or kept by the snapshot rule. | (a) for the decisive comparison; a second T1 row with volume as exposure only if he wants it. |
| D2 | Names and free text. | (a) Keep the text head off. (b) Add a text encoder for names on both graphs. | (a): both graphs hold the same Overture and OpenStreetMap names, so text would add little to the comparison and much to the run time. |
| D3 | Feature manifest (section 4). | Approve the manifests, or name further changes. | The build chat brings both manifests to him before any training. |
| D4 | Reach and neighbor samples. | (a) Three hops, a fixed sample per relation in training, full neighborhoods at scoring. (b) Four hops. | (a), plus a four-hop T1 run on fold 1 if the timing job shows it fits in memory. |
| D5 | Scoring graph for held-out units. | (a) The whole city's inputs. (b) The held-out area only. | (a), because the table baselines do the same and the graphs hold no labels; (b) reported for T1. |
| D6 | Settings and stopping (section 6). | As proposed, or SPECTRA's label-free selection. | As proposed: label-free selection was written for a model trained without labels. |
| D7 | Machine. | Mac mini (free, weeks) or Google Cloud (faster; written estimate first). | Decide after the timing job. |
| D8 | Task order. | All five at once, or one at a time. | One at a time: T1, T4, T2, T5, T3. T1 is primary; T4 uses the timetable and street structure most. |
| D9 | Possible stand-ins for labels (section 6). | For each: (a) keep it and also report the task without it; (b) drop it for that task. | (a) for countermeasures (T1) and the FHWA class (T2); (b) for station capacity on T5, because capacity is set from demand. |
| D10 | C2 masking hides each Common attribute at the rate the weakest graded city lacks it; that rule was written for transfer to other cities. | (a) Decide on the unmasked Common model and report the masked one. (b) Mask the decisive Common model. | (a): the unmasked Common model is the stronger opponent, so a full-graph win against it is the harder test. |
| D11 | Pass rule (section 7). | As proposed, or another margin. | As proposed: he chose this rule on December 25, and the table check failed it. |

## 12. Glossary

- **GKG:** geospatial knowledge graph, the San Francisco graph of streets, places, transit, curbs and statistics.
- **Common Data Model graph:** a San Francisco graph built only from sources that all eight graded cities also have.
- **Hop:** one step along a relation from an entity to a neighbor.
- **Fold:** one way to split the city into a training area and a held-out area; folds 0 to 4 rotate which area is held out, and a 1 km buffer separates the two.
- **Deviance:** a measure of prediction error for counts; lower is better. A "gain" is the reduction in deviance.
- **MG part (b):** the minimum gain, frozen from the baselines before any result, that counts as a real improvement. For T1 it is 1,460.71.
- **SE:** standard error, the expected spread of the gain from chance.
- **Block bootstrap:** resampling whole 1 km blocks to estimate the 95 percent interval of the gain.
- **Logit:** a transform that puts shares between 0 and 1 on an unbounded scale.
- **Holm's correction:** a rule that raises the bar for each test when several are run, so that a chance win is unlikely.
- **Distillation:** training a smaller or poorer model to copy a richer model's predictions. A self-distillation control copies an equal model, to check that the copying itself does not explain a gain.
- **Q6, C2, v18, v44:** decisions recorded in the decision register under those labels.

## 13. Sources

- docs/spectra-export-spec-2026-12-12.md; the December 17 export manifests (r2) on the Mac mini (work/spectra/export-manifest-teacher-2026-12-17-r2.json and export-manifest-common-2026-12-17-r2.json); summary file work/spectra/inventory-teacher-vs-common-2026-12-26.csv (on the Mac mini only).
- 07-gkg-builder/spectra/train/gkgraph.py and sampler_model.py (the omissions in section 4).
- docs/stage0-task-suite-plan-2026-12-18.md and docs/stage0-labels-t2-t5-design-2026-12-24.md (tasks, units, labels).
- docs/three-model-evaluation-rules-2026-12-12.md (folds, bootstrap, measures).
- docs/stage2-pilot-results-2026-12-22.md (measured step times and memory).
- docs/transfer-closeout-2026-12-25.md and the test plan change log, Dec 25-26 rows (teacher check).
- docs/decision-register.md, versions 1-46 (branch ontology-audit).
## Appendix A. Every entity class (203)

Counts come from the December 17 export manifests (r2). "Full" is the Teacher export of database geometis; "Common" is the export of geometis_common. A Common count of 0 means the Common graph has no such entity. "Used" means the export keeps the entity; section 4 lists what the existing code then fails to read. Counts are before the register v44 cut of 22,068 work zones and 1,723 countermeasures.

| Entity class | Full, before rules | Full, used | Common, used | Status |
|---|---|---|---|---|
| mlo:Embedding | 552,861 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| mlo:EmbeddingModel | 1 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| mlo:PoolingRule | 3 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| reo:CollisionCausationFactor | 6 | 6 | 6 | Used, both graphs |
| reo:CollisionCountCategory | 2 | 2 | 0 | Used, full graph only |
| reo:CollisionType | 7 | 7 | 7 | Used, both graphs |
| reo:CrashTypeGroup | 11 | 11 | 11 | Used, both graphs |
| reo:CurbRightOfWayViolation | 14 | 14 | 0 | Used, full graph only |
| reo:DangerousDrivingCategory | 6 | 6 | 0 | Used, full graph only |
| reo:DayOfWeek | 7 | 7 | 0 | Used, full graph only |
| reo:HistoricalIncidentRecord | 41,517 | 0 | 0 | Left out: crash rule (labels of T1) |
| reo:IncidentCount | 2,656,064 | 0 | 0 | Left out: incident-count decisions (police, 311, camera); crash rule (labels of T1) |
| reo:KABCOSeverity | 5 | 5 | 5 | Used, both graphs |
| reo:LightingCondition | 5 | 5 | 5 | Used, both graphs |
| reo:RecordOrigin | 8 | 8 | 0 | Used, full graph only |
| reo:RoadSurfaceCondition | 5 | 5 | 5 | Used, both graphs |
| reo:ServiceRequestCategory | 5 | 5 | 0 | Used, full graph only |
| reo:WeatherCondition | 7 | 7 | 7 | Used, both graphs |
| tko:TripFlow | 424,303 | 0 | 0 | Left out: task rule (labels of T2-T5); time rule (dated in 2024-2025) |
| uko:AccessPoint | 21,556 | 21,556 | 21,556 | Used, both graphs |
| uko:Accommodation | 413 | 413 | 413 | Used, both graphs |
| uko:Airport | 24 | 24 | 24 | Used, both graphs |
| uko:AmusementPark | 27 | 27 | 27 | Used, both graphs |
| uko:Aquarium | 9 | 9 | 9 | Used, both graphs |
| uko:Arena | 1 | 1 | 1 | Used, both graphs |
| uko:ArtGallery | 658 | 658 | 658 | Used, both graphs |
| uko:AssistedLivingFacility | 20 | 20 | 20 | Used, both graphs |
| uko:AutoDealership | 136 | 136 | 136 | Used, both graphs |
| uko:AutoRepair | 795 | 795 | 795 | Used, both graphs |
| uko:Bakery | 335 | 335 | 335 | Used, both graphs |
| uko:Bank | 207 | 207 | 207 | Used, both graphs |
| uko:Bar | 952 | 952 | 952 | Used, both graphs |
| uko:Beach | 111 | 111 | 111 | Used, both graphs |
| uko:BedAndBreakfast | 30 | 30 | 30 | Used, both graphs |
| uko:BikewayClass | 4 | 4 | 0 | Used, full graph only |
| uko:BowlingAlley | 10 | 10 | 10 | Used, both graphs |
| uko:Bridge | 50 | 50 | 50 | Used, both graphs |
| uko:Building | 190,640 | 190,640 | 190,640 | Used, both graphs |
| uko:BuildingEntrance | 1,817 | 1,817 | 1,817 | Used, both graphs |
| uko:BusRoute | 132 | 132 | 128 | Used, both graphs |
| uko:BusStation | 128 | 128 | 128 | Used, both graphs |
| uko:BusStop | 3,339 | 3,339 | 3,240 | Used, both graphs |
| uko:Cafe | 466 | 466 | 466 | Used, both graphs |
| uko:CarWash | 34 | 34 | 34 | Used, both graphs |
| uko:Casino | 7 | 7 | 7 | Used, both graphs |
| uko:Cemetery | 3 | 3 | 3 | Used, both graphs |
| uko:CensusTract | 261 | 261 | 261 | Used, both graphs |
| uko:City | 14 | 14 | 14 | Used, both graphs |
| uko:CityBlock | 6,528 | 6,528 | 6,528 | Used, both graphs |
| uko:CityHall | 7 | 7 | 7 | Used, both graphs |
| uko:Clinic | 4,804 | 4,804 | 4,804 | Used, both graphs |
| uko:ClothingStore | 1,881 | 1,881 | 1,881 | Used, both graphs |
| uko:CoffeeShop | 554 | 554 | 554 | Used, both graphs |
| uko:ComfortObservation | 2,520,705 | 2,520,705 | 2,460,835 | Used, both graphs |
| uko:ComfortVariable | 8 | 8 | 6 | Used, both graphs |
| uko:CommunityCenter | 113 | 113 | 113 | Used, both graphs |
| uko:ConcertHall | 6 | 6 | 6 | Used, both graphs |
| uko:Condominium | 51 | 51 | 51 | Used, both graphs |
| uko:ConvenienceStore | 216 | 216 | 216 | Used, both graphs |
| uko:County | 5 | 5 | 5 | Used, both graphs |
| uko:Courthouse | 21 | 21 | 21 | Used, both graphs |
| uko:CoworkingSpace | 72 | 72 | 72 | Used, both graphs |
| uko:Crosswalk | 16,081 | 16,081 | 16,081 | Used, both graphs |
| uko:CurbActivity | 6 | 6 | 0 | Used, full graph only |
| uko:CurbColor | 6 | 6 | 0 | Used, full graph only |
| uko:CurbPolicy | 23,603 | 23,598 | 0 | Used, full graph only (part left out: time rule (dated in 2024-2025)) |
| uko:CurbRamp | 35,680 | 35,680 | 0 | Used, full graph only |
| uko:CurbRule | 12,979 | 12,975 | 0 | Used, full graph only (part left out: time rule (dated in 2024-2025)) |
| uko:CurbUserClass | 9 | 9 | 0 | Used, full graph only |
| uko:CurbZone | 390,190 | 390,190 | 0 | Used, full graph only |
| uko:Cycleway | 1,502 | 1,502 | 1,502 | Used, both graphs |
| uko:DataSource | 62 | 62 | 15 | Used, both graphs |
| uko:DentalClinic | 803 | 803 | 803 | Used, both graphs |
| uko:DepartmentStore | 30 | 30 | 30 | Used, both graphs |
| uko:DogPark | 76 | 76 | 76 | Used, both graphs |
| uko:EducationalFacility | 1,313 | 1,313 | 1,313 | Used, both graphs |
| uko:ElectronicsStore | 371 | 371 | 371 | Used, both graphs |
| uko:ElementarySchool | 173 | 173 | 173 | Used, both graphs |
| uko:EntertainmentVenue | 1,258 | 1,258 | 1,258 | Used, both graphs |
| uko:EstimationProcedure | 16 | 16 | 13 | Used, both graphs |
| uko:FHWAFunctionalSystem | 7 | 7 | 7 | Used, both graphs |
| uko:FactorValue | 5,268 | 0 | 0 | Left out: fingerprint rule |
| uko:FareProduct | 2,585 | 2,585 | 3,595 | Used, both graphs |
| uko:FarmersMarket | 71 | 71 | 71 | Used, both graphs |
| uko:FastFoodRestaurant | 145 | 145 | 145 | Used, both graphs |
| uko:FerryRoute | 15 | 15 | 12 | Used, both graphs |
| uko:Fingerprint | 489 | 0 | 0 | Left out: fingerprint rule |
| uko:FingerprintDistance | 27,261 | 0 | 0 | Left out: fingerprint rule |
| uko:FingerprintFactor | 24 | 0 | 0 | Left out: fingerprint rule |
| uko:FireStation | 67 | 67 | 67 | Used, both graphs |
| uko:FoodEstablishment | 1,409 | 1,409 | 1,409 | Used, both graphs |
| uko:Forest | 2 | 2 | 2 | Used, both graphs |
| uko:FurnitureStore | 260 | 260 | 260 | Used, both graphs |
| uko:Garden | 1,677 | 1,677 | 1,677 | Used, both graphs |
| uko:GasStation | 150 | 150 | 150 | Used, both graphs |
| uko:GolfCourse | 20 | 20 | 20 | Used, both graphs |
| uko:GovernmentBuilding | 400 | 400 | 400 | Used, both graphs |
| uko:GridCell | 173 | 173 | 0 | Used, full graph only |
| uko:GroceryStore | 437 | 437 | 437 | Used, both graphs |
| uko:HairSalon | 805 | 805 | 805 | Used, both graphs |
| uko:HardwareStore | 93 | 93 | 93 | Used, both graphs |
| uko:HealthcareFacility | 2,354 | 2,354 | 2,354 | Used, both graphs |
| uko:HighInjuryNetwork | 1,918 | 0 | 0 | Left out: crash rule (labels of T1) |
| uko:HighSchool | 59 | 59 | 59 | Used, both graphs |
| uko:HikingTrail | 68 | 68 | 68 | Used, both graphs |
| uko:HomeImprovementStore | 33 | 33 | 33 | Used, both graphs |
| uko:Hospital | 170 | 170 | 170 | Used, both graphs |
| uko:Hotel | 495 | 495 | 495 | Used, both graphs |
| uko:IceCreamShop | 100 | 100 | 100 | Used, both graphs |
| uko:InfrastructureInterventionType | 15 | 15 | 0 | Used, full graph only |
| uko:InstalledCountermeasure | 5,839 | 5,637 | 0 | Used, full graph only (part left out: time rule (dated in 2024-2025)) |
| uko:IntersectionControlType | 1 | 1 | 0 | Used, full graph only |
| uko:IntersectionNode | 49,521 | 49,521 | 49,521 | Used, both graphs |
| uko:IntersectionRiskProfile | 4,158 | 0 | 0 | Left out: crash rule (labels of T1) |
| uko:Lake | 28 | 28 | 28 | Used, both graphs |
| uko:Laundromat | 164 | 164 | 164 | Used, both graphs |
| uko:Library | 113 | 113 | 113 | Used, both graphs |
| uko:LightRailRoute | 10 | 10 | 10 | Used, both graphs |
| uko:Market | 28 | 28 | 28 | Used, both graphs |
| uko:MeasuredValue | 230,962 | 60,426 | 60,426 | Used, both graphs (part left out: time rule (dated in 2024-2025)) |
| uko:MiddleSchool | 35 | 35 | 35 | Used, both graphs |
| uko:Monument | 99 | 99 | 99 | Used, both graphs |
| uko:MovieTheater | 72 | 72 | 72 | Used, both graphs |
| uko:Museum | 199 | 199 | 199 | Used, both graphs |
| uko:NationalPark | 28 | 28 | 28 | Used, both graphs |
| uko:NaturalArea | 559 | 559 | 559 | Used, both graphs |
| uko:NatureReserve | 9 | 9 | 9 | Used, both graphs |
| uko:Neighborhood | 158 | 158 | 0 | Used, full graph only |
| uko:OfficeBuilding | 5,800 | 5,800 | 5,800 | Used, both graphs |
| uko:OperaHouse | 9 | 9 | 9 | Used, both graphs |
| uko:Organization | 1,618 | 1,618 | 1,606 | Used, both graphs |
| uko:Park | 1,022 | 1,022 | 1,022 | Used, both graphs |
| uko:ParkingGarage | 61 | 61 | 61 | Used, both graphs |
| uko:ParkingLot | 1,665 | 1,665 | 1,665 | Used, both graphs |
| uko:ParkingMeter | 30,480 | 30,480 | 0 | Used, full graph only |
| uko:PedestrianNetworkEdge | 37,522 | 37,522 | 37,522 | Used, both graphs |
| uko:PedestrianNetworkNode | 60,202 | 60,202 | 60,202 | Used, both graphs |
| uko:PediatricClinic | 137 | 137 | 137 | Used, both graphs |
| uko:Pharmacy | 130 | 130 | 130 | Used, both graphs |
| uko:PlaceStatistic | 6,185 | 1,463 | 786 | Used, both graphs (part left out: task rule (labels of T2-T5)) |
| uko:PlaceVariable | 13 | 13 | 11 | Used, both graphs |
| uko:Playground | 401 | 401 | 401 | Used, both graphs |
| uko:PointOfInterest | 9,745 | 9,745 | 9,745 | Used, both graphs |
| uko:PoliceStation | 57 | 57 | 57 | Used, both graphs |
| uko:PostOffice | 97 | 97 | 97 | Used, both graphs |
| uko:Preschool | 260 | 260 | 260 | Used, both graphs |
| uko:PriorityDevelopmentArea | 15 | 15 | 0 | Used, full graph only |
| uko:PrivateSchool | 56 | 56 | 56 | Used, both graphs |
| uko:RailRoute | 5 | 5 | 3 | Used, both graphs |
| uko:RailSegment | 1,658 | 1,658 | 1,658 | Used, both graphs |
| uko:ReferenceSet | 1 | 0 | 0 | Left out: fingerprint rule |
| uko:RegulatoryRoutingConstraint | 1,723 | 1,723 | 1,723 | Used, both graphs |
| uko:ReligiousBuilding | 905 | 905 | 905 | Used, both graphs |
| uko:Resort | 40 | 40 | 40 | Used, both graphs |
| uko:Restaurant | 5,391 | 5,391 | 5,391 | Used, both graphs |
| uko:RetailEstablishment | 1,200 | 1,200 | 1,200 | Used, both graphs |
| uko:River | 4 | 4 | 4 | Used, both graphs |
| uko:RoadSegment | 61,175 | 61,175 | 61,175 | Used, both graphs |
| uko:School | 156 | 156 | 156 | Used, both graphs |
| uko:Seating | 4,007 | 4,007 | 4,007 | Used, both graphs |
| uko:ServiceArea | 170 | 170 | 161 | Used, both graphs |
| uko:ServiceCalendar | 106 | 106 | 108 | Used, both graphs |
| uko:ServiceEstablishment | 25,069 | 25,069 | 25,069 | Used, both graphs |
| uko:ServiceException | 289 | 289 | 360 | Used, both graphs |
| uko:SharedMobilityStation | 410 | 410 | 0 | Used, full graph only |
| uko:SharedMobilitySystem | 1 | 1 | 0 | Used, full graph only |
| uko:ShoppingMall | 49 | 49 | 49 | Used, both graphs |
| uko:SidewalkSegment | 15,399 | 15,399 | 15,399 | Used, both graphs |
| uko:Spa | 393 | 393 | 393 | Used, both graphs |
| uko:SpecialtyStore | 2,386 | 2,386 | 2,386 | Used, both graphs |
| uko:SportsFacility | 1,584 | 1,584 | 1,584 | Used, both graphs |
| uko:Stadium | 14 | 14 | 14 | Used, both graphs |
| uko:StationEntrance | 52 | 52 | 55 | Used, both graphs |
| uko:StopLocation | 22 | 22 | 57 | Used, both graphs |
| uko:StopTime | 385,120 | 385,120 | 375,695 | Used, both graphs |
| uko:SubwayRoute | 8 | 8 | 8 | Used, both graphs |
| uko:SupervisorDistrict | 11 | 11 | 0 | Used, full graph only |
| uko:SwimmingPool | 29 | 29 | 29 | Used, both graphs |
| uko:TennisCourt | 42 | 42 | 42 | Used, both graphs |
| uko:Theater | 113 | 113 | 113 | Used, both graphs |
| uko:TireShop | 13 | 13 | 13 | Used, both graphs |
| uko:TrafficVolumeObservation | 14,612 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| uko:Trail | 1,978 | 1,978 | 1,978 | Used, both graphs |
| uko:TrainStation | 105 | 105 | 105 | Used, both graphs |
| uko:TransitAgency | 19 | 19 | 17 | Used, both graphs |
| uko:TransitRunningTimeObservation | 77,814 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| uko:TransitStation | 15 | 15 | 39 | Used, both graphs |
| uko:TransitStop | 421 | 421 | 427 | Used, both graphs |
| uko:TransitStopSegment | 3,565 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| uko:TransitTimeVariable | 2 | 2 | 0 | Used, full graph only |
| uko:TransitTrip | 12,733 | 12,733 | 12,519 | Used, both graphs |
| uko:TravelMode | 10 | 10 | 10 | Used, both graphs |
| uko:TruckRouteDesignation | 6,391 | 6,391 | 6,391 | Used, both graphs |
| uko:ValueDerivation | 2 | 2 | 2 | Used, both graphs |
| uko:VolumeMethod | 1 | 1 | 1 | Used, both graphs |
| uko:VolumeMode | 1 | 1 | 1 | Used, both graphs |
| uko:WalkShedArea | 3,820 | 3,820 | 3,786 | Used, both graphs |
| uko:Warehouse | 11 | 11 | 11 | Used, both graphs |
| uko:WeatherStation | 2 | 2 | 2 | Used, both graphs |
| uko:WeatherVariable | 9 | 9 | 9 | Used, both graphs |
| uko:WorkZone | 201,754 | 156,636 | 0 | Used, full graph only (part left out: time rule (dated in 2024-2025)) |
| uko:YogaStudio | 152 | 152 | 152 | Used, both graphs |
| uko:Zoo | 12 | 12 | 12 | Used, both graphs |

## Appendix B. Every relation (134 with San Francisco edges, plus relation 74)

| Relation | Full, before rules | Full, used | Common, used | Status |
|---|---|---|---|---|
| 1 uko:adjacentSegment | 122,350 | 122,350 | 122,350 | Used, both graphs |
| 2 uko:connectsTo | 77,856 | 77,856 | 77,856 | Used, both graphs |
| 3 uko:touches | 107,824 | 107,824 | 107,824 | Used, both graphs |
| 4 uko:withinCensusTract | 354,185 | 354,185 | 354,150 | Used, both graphs |
| 5 uko:within | 241,411 | 241,411 | 241,411 | Used, both graphs |
| 6 uko:overlaps | 1,324 | 1,324 | 0 | Used, full graph only |
| 7 uko:adjacentTo | 712 | 712 | 712 | Used, both graphs |
| 8 uko:near | 33,274,567 | 33,274,567 | 33,285,351 | Used, both graphs |
| 9 uko:crosses | 16,835 | 16,835 | 16,835 | Used, both graphs |
| 10 uko:crossesOver | 659 | 659 | 659 | Used, both graphs |
| 11 uko:intersectsRoad | 30,115 | 30,115 | 30,115 | Used, both graphs |
| 12 uko:hasJurisdiction | 383,972 | 383,972 | 383,941 | Used, both graphs |
| 13 uko:inNeighborhood | 661,704 | 661,704 | 0 | Used, full graph only |
| 14 uko:adjacentNeighborhood | 208 | 208 | 0 | Used, full graph only |
| 15 uko:inSupervisorDistrict | 330,806 | 330,806 | 0 | Used, full graph only |
| 16 uko:sharesWallWith | 118,315 | 118,315 | 118,315 | Used, both graphs |
| 17 uko:sharesBuildingWith | 1,396,967 | 1,396,967 | 1,396,967 | Used, both graphs |
| 18 uko:insideMall | 2,486 | 2,486 | 2,486 | Used, both graphs |
| 19 uko:continuesAs | 535 | 535 | 535 | Used, both graphs |
| 20 uko:branchesFrom | 492 | 492 | 492 | Used, both graphs |
| 21 uko:mergesInto | 486 | 486 | 486 | Used, both graphs |
| 22 uko:feedsInto | 27,256 | 27,256 | 27,256 | Used, both graphs |
| 23 uko:parallelTo | 3,708 | 3,708 | 3,708 | Used, both graphs |
| 24 uko:alongsideOf | 12,248 | 12,248 | 12,248 | Used, both graphs |
| 25 uko:onNorthSideOf | 3,131 | 3,131 | 3,132 | Used, both graphs |
| 26 uko:onSouthSideOf | 3,034 | 3,034 | 3,035 | Used, both graphs |
| 27 uko:onEastSideOf | 3,031 | 3,031 | 3,032 | Used, both graphs |
| 28 uko:onWestSideOf | 3,052 | 3,052 | 3,049 | Used, both graphs |
| 29 uko:servesStop | 6,404 | 6,404 | 6,203 | Used, both graphs |
| 30 uko:parentStation | 74 | 74 | 112 | Used, both graphs |
| 31 uko:atStop | 385,120 | 385,120 | 375,695 | Used, both graphs |
| 32 uko:hasStopTime | 385,120 | 385,120 | 375,695 | Used, both graphs |
| 33 uko:hasTrip | 12,733 | 12,733 | 12,519 | Used, both graphs |
| 34 uko:hasServiceCalendar | 12,733 | 12,733 | 12,519 | Used, both graphs |
| 35 uko:hasServiceException | 289 | 289 | 360 | Used, both graphs |
| 36 uko:gtfsOperatedBy | 170 | 170 | 161 | Used, both graphs |
| 37 uko:hasTransferTo | 12,990 | 12,990 | 12,429 | Used, both graphs |
| 38 uko:fareProductOfAgency | 2,582 | 2,582 | 3,595 | Used, both graphs |
| 39 uko:hasServiceArea | 170 | 170 | 161 | Used, both graphs |
| 40 uko:anchorStation | 10 | 10 | 0 | Used, full graph only |
| 41 uko:connectsToTransit | 3,828 | 3,828 | 3,799 | Used, both graphs |
| 42 uko:nearTransitStop | 3,071,070 | 3,071,070 | 3,051,922 | Used, both graphs |
| 43 uko:nearestTransitStop | 78,789 | 78,789 | 78,789 | Used, both graphs |
| 44 uko:hasTransitAccess | 5,669,979 | 5,669,979 | 5,644,529 | Used, both graphs |
| 45 uko:walkshedOrigin | 3,820 | 3,820 | 3,786 | Used, both graphs |
| 46 uko:operatedBySystem | 410 | 410 | 0 | Used, full graph only |
| 47 uko:hasAccessPoint | 43,112 | 43,112 | 43,112 | Used, both graphs |
| 48 uko:accessibleBy | 180,308 | 180,308 | 180,308 | Used, both graphs |
| 49 uko:frontageOn | 180,308 | 180,308 | 180,308 | Used, both graphs |
| 50 uko:providesAccessTo | 180,308 | 180,308 | 180,308 | Used, both graphs |
| 51 uko:servesAsMainAccess | 77,640 | 77,640 | 77,640 | Used, both graphs |
| 52 uko:accessibleByBikeLane | 2,718 | 2,718 | 2,718 | Used, both graphs |
| 53 uko:accessibleBySidewalk | 79,117 | 79,117 | 79,117 | Used, both graphs |
| 54 uko:hasParking | 70,944 | 70,944 | 70,944 | Used, both graphs |
| 55 uko:adjacentToCommonSpace | 5,014 | 5,014 | 5,014 | Used, both graphs |
| 56 uko:bordersCommonSpace | 10,238 | 10,238 | 10,238 | Used, both graphs |
| 57 uko:bordersNaturalArea | 406 | 406 | 406 | Used, both graphs |
| 58 uko:crossesThroughCommonSpace | 493 | 493 | 493 | Used, both graphs |
| 59 uko:hasTrailConnection | 1,580 | 1,580 | 1,580 | Used, both graphs |
| 60 uko:pathThroughCommonSpace | 17,473 | 17,473 | 17,473 | Used, both graphs |
| 61 uko:providesRecreationFor | 12,952 | 12,952 | 12,952 | Used, both graphs |
| 62 uko:partOfChain | 3,282 | 3,282 | 3,282 | Used, both graphs |
| 63 uko:operatedByOrg | 3,282 | 3,282 | 3,282 | Used, both graphs |
| 64 uko:inHighInjuryNetwork | 10,865 | 0 | 0 | Left out: crash rule (labels of T1) |
| 65 uko:hinSegmentOf | 9,184 | 0 | 0 | Left out: crash rule (labels of T1) |
| 66 uko:hasIntersectionRiskProfile | 4,158 | 0 | 0 | Left out: crash rule (labels of T1) |
| 67 uko:hasVulnerablePopulationNearby | 245,374 | 245,374 | 245,298 | Used, both graphs |
| 68 uko:nearVulnerablePopulation | 71,000 | 71,000 | 71,000 | Used, both graphs |
| 69 uko:hasTruckRoutingConstraint | 8,114 | 8,114 | 8,114 | Used, both graphs |
| 70 uko:constrainsSegment | 8,114 | 8,114 | 8,114 | Used, both graphs |
| 73 uko:hasDataSource | 1,012,385 | 966,640 | 565,074 | Used, both graphs (part left out: removed_endpoint_crash) |
| 75 reo:atIntersectionNode | 20,294 | 0 | 0 | Left out: crash rule (labels of T1) |
| 76 reo:hasCollisionCausationFactor | 16,999 | 0 | 0 | Left out: crash rule (labels of T1) |
| 77 reo:incidentCollisionType | 38,772 | 0 | 0 | Left out: crash rule (labels of T1) |
| 78 reo:incidentLighting | 39,596 | 0 | 0 | Left out: crash rule (labels of T1) |
| 79 reo:incidentRoadSurface | 39,667 | 0 | 0 | Left out: crash rule (labels of T1) |
| 80 reo:incidentWeatherCondition | 39,464 | 0 | 0 | Left out: crash rule (labels of T1) |
| 81 reo:onRoadSegment | 39,614 | 0 | 0 | Left out: crash rule (labels of T1) |
| 82 reo:hasKABCOSeverity | 39,669 | 0 | 0 | Left out: crash rule (labels of T1) |
| 83 uko:hasPlaceStatistic | 6,185 | 1,463 | 786 | Used, both graphs (part left out: task rule (ends on task data)) |
| 84 sosa:observedProperty | 2,835,666 | 2,582,594 | 2,522,047 | Used, both graphs (part left out: task rule (ends on task data); removed_endpoint_time) |
| 85 uko:valueSource | 6,134,840 | 3,158,655 | 2,522,047 | Used, both graphs (part left out: removed_endpoint_fingerprint; task rule (ends on task data); removed_endpoint_incident; removed_endpoint_time; removed_endpoint_crash) |
| 86 sosa:usedProcedure | 5,496,579 | 2,582,179 | 2,522,047 | Used, both graphs (part left out: removed_endpoint_fingerprint; task rule (ends on task data); removed_endpoint_time; removed_endpoint_incident; removed_endpoint_crash) |
| 87 uko:travelMode | 3,263 | 0 | 0 | Left out: task rule (ends on task data) |
| 88 uko:fingerprintOf | 489 | 0 | 0 | Left out: fingerprint rule |
| 89 uko:usesReferenceSet | 488 | 0 | 0 | Left out: fingerprint rule |
| 90 uko:hasReferenceMember | 234 | 0 | 0 | Left out: fingerprint rule |
| 91 uko:hasFactorValue | 5,268 | 0 | 0 | Left out: fingerprint rule |
| 92 uko:valueOfFactor | 5,268 | 0 | 0 | Left out: fingerprint rule |
| 93 uko:distanceFrom | 27,261 | 0 | 0 | Left out: fingerprint rule |
| 94 uko:distanceTo | 27,261 | 0 | 0 | Left out: fingerprint rule |
| 95 uko:factorSetUsed | 109,044 | 0 | 0 | Left out: fingerprint rule |
| 96 reo:incidentCrashTypeGroup | 39,306 | 0 | 0 | Left out: crash rule (labels of T1) |
| 97 uko:fhwaFunctionalSystem | 37,479 | 37,479 | 0 | Used, full graph only |
| 98 uko:hasVolumeObservation | 14,612 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 99 uko:volumeMode | 14,612 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 100 uko:volumeMethod | 14,612 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 101 uko:volumeSource | 14,612 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 102 mlo:embeddingOf | 552,861 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| 103 mlo:embeddingProducedBy | 552,861 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| 104 mlo:poolingRule | 1,105,722 | 0 | 0 | Left out: AlphaEarth decision (comparison set) |
| 105 reo:countCategory | 2,656,064 | 0 | 0 | Left out: incident-count decisions (police, 311, camera) |
| 106 reo:countPlace | 2,656,064 | 0 | 0 | Left out: incident-count decisions (police, 311, camera) |
| 107 reo:recordOrigin | 2,657,912 | 0 | 0 | Left out: incident-count decisions (police, 311, camera) |
| 108 reo:countDayOfWeek | 2,645,565 | 0 | 0 | Left out: incident-count decisions (police, 311, camera) |
| 109 uko:curbZoneOnSegment | 390,190 | 390,190 | 0 | Used, full graph only |
| 111 uko:hasCurbPolicy | 664,789 | 664,751 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 112 uko:meterOnZone | 30,480 | 30,480 | 0 | Used, full graph only |
| 113 uko:hasCurbRule | 46,000 | 45,976 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 114 uko:curbActivity | 12,979 | 12,975 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 115 uko:curbUserClass | 9,813 | 9,813 | 0 | Used, full graph only |
| 116 uko:ruleDayOfWeek | 40,388 | 40,364 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 117 uko:countermeasureType | 5,839 | 5,637 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 118 uko:countermeasureOn | 8,110 | 7,755 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 119 uko:hasControlType | 1,226 | 1,226 | 0 | Used, full graph only |
| 120 uko:bikewayClass | 8,533 | 8,327 | 0 | Used, full graph only (part left out: removed_time_bikeway_install) |
| 121 uko:workZoneOn | 547,474 | 427,250 | 0 | Used, full graph only (part left out: removed_endpoint_time) |
| 122 reo:reportedInPlace | 1,658 | 0 | 0 | Left out: crash rule (labels of T1) |
| 123 reo:avOperator | 1,848 | 0 | 0 | Left out: crash rule (labels of T1) |
| 124 uko:segmentFromStop | 3,565 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 125 uko:segmentToStop | 3,565 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 126 uko:segmentOfRoute | 4,838 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 127 uko:runningTimeOf | 77,814 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 128 uko:runningTimeRoute | 76,622 | 0 | 0 | Left out: task rule (labels of T2-T5) |
| 129 tko:flowOrigin | 424,303 | 0 | 0 | Left out: time rule (dated in 2024-2025) |
| 130 tko:flowDestination | 424,303 | 0 | 0 | Left out: time rule (dated in 2024-2025) |
| 131 tko:flowMode | 424,303 | 0 | 0 | Left out: time rule (dated in 2024-2025) |
| 132 tko:flowSource | 424,303 | 0 | 0 | Left out: time rule (dated in 2024-2025) |
| 133 uko:comfortValueOf | 2,520,705 | 2,520,705 | 2,460,835 | Used, both graphs |
| 134 uko:valueDerivation | 2,751,667 | 2,581,131 | 2,521,261 | Used, both graphs (part left out: removed_endpoint_time) |
| 135 uko:seatingNear | 257,688 | 257,688 | 257,688 | Used, both graphs |
| 136 uko:curbRampAt | 35,405 | 35,405 | 0 | Used, full graph only |
| 137 uko:entranceOf | 230 | 230 | 230 | Used, both graphs |
| 138 sosa:hasFeatureOfInterest | 230,962 | 60,426 | 60,426 | Used, both graphs (part left out: removed_endpoint_time) |
| 74 distance measurements (own table) | 26,989,639 | 26,989,639 | 24,001,275 | Used, both graphs |

## Appendix C. Attribute tables (20)

The existing SPECTRA loader never reads osm_crosswalk, place_building, stop_road or transit_stop_time, and reads no column of access_point, transit_agency or service_calendar (section 4). The new loader reads all of them.

| Table | Full rows used | Common rows used | Columns left out of the full graph |
|---|---|---|---|
| access_point | 21,556 | 21,556 | none |
| building | 190,638 | 190,638 | none |
| census_tract | 261 | 261 | households_100k_plus, households_below_35k, median_household_income, zero_vehicle_share |
| intersection_node | 49,521 | 49,521 | none |
| node_city_attr | 1,226 | 0 | none |
| osm_crosswalk | 156,271 | 156,271 | none |
| pedestrian_edge | 72,482 | 72,482 | none |
| pedestrian_node | 60,202 | 60,202 | none |
| place | 78,789 | 78,789 | none |
| place_building | 59,149 | 59,149 | none |
| rail_segment | 1,658 | 1,658 | none |
| road_segment | 61,175 | 61,175 | none |
| segment_city_attr | 36,461 | 0 | none |
| service_calendar | 106 | 108 | none |
| stop_road | 3,828 | 3,799 | none |
| transit_agency | 19 | 17 | none |
| transit_route | 170 | 161 | none |
| transit_stop | 3,849 | 3,818 | none |
| transit_stop_time | 385,120 | 375,695 | none |
| walkshed_area | 3,820 | 3,786 | none |
