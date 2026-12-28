# GeoMetis Neurosymbolic Design: Rules Reason, the Network Predicts (Revision 5, December 27, 2026)

INTERNAL. Build chat. APPROVED by Evangelos on December 27, 2026 (register v61): decisions N1 to N10 as recommended in section 10. Revision 4 adds his correction on the three kinds of answer (section 1) and states candidate roles of the city fingerprint in each kind (section 7). Revision 5 applies the verification chat's Part A report (docs/verification-neurosymbolic-design-2026-12-27.md, sections 6 and 7), whose five recommendations Evangelos approved on December 27 (register v63). No experiment of this design has run. The design replaces the plan that register v58 put on hold. Revision 3 answers Evangelos's comments of December 27 (register v60). Two independent agents then reviewed the draft of revision 3: a devil's-advocate reviewer, and a reviewer that checked it against his comments and against architecture v21, the TLP results, the GKG export specification and the vision demo. Section 11 lists the changes.

## 1. The Goal of the Work

**Evangelos's goal (December 26):** "Using neurosymbolic approaches on city data, the enhanced city fingerprint definition, and a set of cities about which I have at least Low Common Data, I can make predictions and establish their confidence based on the fingerprint distance from cities for which I know a lot."

**His definition (register v58):** "The symbolic performs the reasoning. The neural performs the prediction. The prediction capitalizes on the reasoning's efforts. Otherwise, the symbolic part becomes just another harness."

**His scope (register v59):** Many urban mobility decisions are not about crashes, and risk comes in several types. The work must also find the classes of decisions that the approach fits.

**The three kinds of answer (Evangelos, December 27; register v61).** Depending on the problem, the System's answer may come from the GKG alone, from a prediction alone (one of GeoMetis's predictive models), or from a combination of the two. This is an architecture decision. Architecture v21 carries it through the Orchestrator: the Orchestrator breaks a question into tasks and assigns each task to the agent that fits, such as the GKG Reasoner Agent for an answer from the graph or a predictor model for a prediction (sections 7.3 and 7.8). v21 does not state the three kinds as a design principle (section 3.5), so the v22 megapatch adds that statement (section 9). This design's experiments test the combined kind, in which reasoning over the GKG feeds a prediction. Answers from the GKG alone, such as the vision demo's program assembly, need no prediction, and the design does not test them.

**The four roles of reasoning (register v60).** Reasoning may facilitate, expedite, or improve the accuracy and the confidence of a prediction. The design measures each role:

| Role | Measure |
|---|---|
| Facilitate | The System predicts what it could not predict without the reasoning: an attribute the Low city never mapped, an outcome on a unit with no history, or an outcome where local labels are scarce. |
| Expedite | The System reaches a given accuracy with fewer local labels. |
| Accuracy | Held-out error falls. |
| Confidence | Prediction intervals, calibrated to the same coverage, are narrower. Each prediction also names the rules, sources and graph facts behind it. |

**The claims.**

| Claim | Statement | Tested in |
|---|---|---|
| C1 Accuracy | On San Francisco thinned to Low, the network that uses the reasoned facts beats the same network without them, with data-mined facts of the same inputs, and with the reasoned facts moved to the wrong streets and places. | Step 1 |
| C2 Confidence | With intervals calibrated to 90% coverage, the network that uses the reasoned facts gives narrower intervals than the network without them. | Step 1 |
| C3 Expedite | The gain from the reasoned facts grows as training labels are thinned. | Step 1 |
| C4 Facilitate | A network trained on reasoned labels beats the rules alone. On streets with no crashes in the earlier window, the reasoned facts improve the ranking of later crashes. | Step 1 |
| C5 Dependence | When a street's or place's conditions change, the prediction moves in the direction the rule states, and moves more than it does in the network without the rules. | Step 1 |
| C6 Decision classes | A description of the classes of decisions that gained and those that did not, judged against three criteria stated in advance. | Steps 1 and 2 |
| C7 Fingerprint confidence | Fingerprint distance sets confidence in a Low-data city. No experiment in this design tests C7, and a San Francisco verdict says nothing about it. | A later many-city test (section 7) |

## 2. The GeoMetis Work This Design Builds On

### 2.1 The Full GKG

The San Francisco GKG (geospatial knowledge graph) holds far more than a street network. The San Francisco geofence holds 8,241,147 entities in 203 classes and 86,381,732 edges in 134 relations with data, before any exclusion. The Teacher keeps about 4.43 million entities and 92.5 million edges, distance rows included, after the exclusion rules (docs/spectra-export-spec-2026-12-12.md, section 2). Its entity families:
- **Streets and paths:** 61,175 road segments, 49,521 intersections, rail segments and the pedestrian network with sidewalks, crosswalks and access points.
- **Places and buildings:** 78,789 places in 102 classes, among them 1,258 entertainment venues, 113 theaters, 6 concert halls, 14 stadiums, 1 arena, 170 hospitals, 423 schools (elementary, middle, high and other), 49 shopping malls and 1,022 parks. The family also holds 190,640 buildings, 6,528 city blocks, 1,817 entrances and 4,007 seats.
- **Spaces:** parks, plazas, natural areas and other common spaces.
- **Transit:** 3,849 stops, 170 routes, 12,733 scheduled trips, 385,120 stop times, transfers and 3,820 walksheds.
- **Curbs:** 390,190 curb zones, 23,603 policies, 12,979 rules and 30,480 meters.
- **Areas and people:** 261 tracts, 158 neighborhoods, 11 supervisor districts and place statistics.
- **Conditions:** 2,520,705 comfort observations (shade, grade, noise, surface, lighting), work zones, countermeasures and weather. Weather values attach to 2 stations and have no path to individual streets.

The relations among these families carry much of the reasoning:
- **Place to place:** uko:near, uko:sharesBuildingWith, uko:insideMall, uko:partOfChain.
- **Place to street:** uko:frontageOn, uko:servesAsMainAccess, uko:accessibleBySidewalk.
- **Place to transit:** uko:nearTransitStop, uko:hasTransitAccess.
- **Place to space:** uko:bordersCommonSpace, uko:adjacentToCommonSpace, uko:pathThroughCommonSpace, uko:crossesThroughCommonSpace.
- **Place to population:** uko:hasVulnerablePopulationNearby (245,374 edges), uko:nearVulnerablePopulation.
- **Street to curb:** uko:curbZoneOnSegment, uko:hasCurbPolicy.
- **Distances:** relation 74 holds 26,989,639 straight and walking distances from places, stops and intersections to landmarks and districts.

**The Low graph holds less.** Low (register v52-v56) keeps San Francisco's open data thinned to the 25th-percentile city and holds no city-published data. Curb zones, policies, rules and meters, curb ramps, countermeasures, work zones and the city's inventories are therefore absent from Low. Places, buildings, spaces, transit, tracts and the open-data pedestrian network remain, thinned where the survey requires. A rule that reads absent data cannot fire on Low (section 3.1 marks each rule).

The network reads the whole graph (register v45). Revision 2's rules reasoned over streets only, and its tests never measured what places, spaces and their relations contribute. Revision 3 adds rules over every entity family and an experiment that compares street-only rules with rules across all entity types (E2s, section 6.2).

### 2.2 The Trip Labeling Pipeline

**The TLP's Function.** The TLP (architecture v21, section 10) turns raw trips into labeled trips that every model in the System trains on. Its six stages are GPS ingestion, route reconstruction and stop extraction, feature augmentation from the GKG, intent classification, MLO label assignment and risk assessment.
- **Intent.** The Trip Intent Classifier assigns intent over the tko:TripIntent hierarchy. The Platform defines its label space, and each installation trains its weights (v21 section 6.3). Evangelos describes the classifier as proprietary and covered by his patent family.
- **Label mechanisms.** Labels come from scoring functions over GKG properties, from rule-based functions and from predictive models. A rule-based function returns confidence 1.0 when every input is present and less when inputs are missing.
- **Label records.** Every label carries a confidence score and the five features that most influenced it, stored as an mlo:LabelAssignment. Labels below confidence 0.5 are flagged for optional manual review, and each model's configuration may down-weight or exclude them (v21 section 10.6.1). A dependency graph orders the labels, and each label is ACTIVE, PASSIVE or INACTIVE for a given application.
- **Label families.** Trip, stop, segment, event, vehicle, driver, efficiency, compliance and cargo labels. The segment-level family (segment risk score, congestion profile, compound condition indicators) and the active-mobility labels (pedestrian and cycling infrastructure scores, active mobility route) already label streets by scoring and rules.
- **Risk.** Stage 6 builds the tko:TripRiskVector (R1-R9 scores with per-dimension confidence) and six outcome labels for fleet trips.

**The TLP's Candidate Claims (TLP plan, November 2026).**
- inferring a corpus's delivery form and timing basis from its own records;
- ranked attribution of trip ends to places, with the dwell between a device's trips as evidence;
- route labels on exposure-normalized crash risk;
- SPECTRA;
- trip-purpose inference that combines GKG context with learned trip features;
- intervention effects conditioned on network context, with a loop that turns refuted predictions into revision candidates for expert approval.

**The TLP's Assumptions.** The TLP assumes trips with observed positions or provider-matched segments, observed timing, trip ends accurate enough to attribute to a place, and repeated trips by each device. Demographic attributes come only from client traveler panels.

**The Contra Costa Findings (November 10-23, 2026).** The vendor's trips met few of those assumptions:
- A speed model produced the link times and speeds in every mode.
- A trip planner built the transit legs from GTFS schedules.
- A least-cost router computed the driving legs of drive-and-walk trips (38% of trips). Only driving-only trips (7%) carried route information beyond their two ends.
- Multimodal trips ended on the network, not at a place.
- Of single-mode trip ends, 14 to 24% fell inside a building footprint, and 36.6% recurred at exactly the same coordinates for the same device.
- Of the two planned reference sets for attribution, the transit-access set would have been circular, and the single-place footprint set shared footprint containment with the method.

Start times, trip ends (possibly shifted), mode labels and the panel stayed usable. Speeds, durations, and routes as evidence of choice did not. On November 23 Evangelos judged the trips' information content too poor to use. He dropped Contra Costa, and the trip tables were deleted. INRIX trips proved unaffordable (December 17), and SPECTRA stopped for lack of trajectories (December 23). No individual-trip corpus exists for San Francisco.

**The TLP's Consequences for This Design.**
1. The TLP is the System's existing case of Evangelos's definition: GKG reasoning produces labels, and the models learn from them. This design carries that idea from trips to streets, places, spaces and stops.
2. Every reasoned fact reuses the TLP's mlo:LabelAssignment record (value, confidence, top five inputs, mechanism and version). The design adds two fields: the rule's identifier and its source class (section 3.2).
3. The TLP's confidence handling (the 0.5 threshold and down-weighting) is the starting point for the confidence channel (section 4).
4. The TLP's stop-level and trip-level labels need trips: stop events come from dwell detection on traces (v21 section 10.3.2). They cannot run in San Francisco without a trip corpus. The public Bay Wheels trip records are the only San Francisco source of individual trips (section 8).

### 2.3 The Vision Demo

The vision demo (GeoMetis Vision Demo v5, synthetic data, CCTA FY2027 Vision Zero scenario) shows what a transportation planner expects from the System:
- **Latent risk.** It surfaces two corridors with no serious-crash history through their structural analogs: frontage, schools, senior housing, transit stations, and uncontrolled crossings on desire lines. The demo labels this capability discriminative AI and attributes it to a similarity engine, not to rules.
- **Exposure forecasts** for two school openings and a transit extension.
- **Effects** from the expert-curated causal library, applied to each corridor's own baseline, with intervals and overlap adjustment.
- **Trip labels** that the risk and exposure models learn from.
- **Feedback.** An effectiveness review, adjusted for regression to the mean, feeds observed results back into the library with expert review.
- **Decision support without prediction**, which the demo labels reasoning AI: plan decomposition, constraint checking (every city funded, both school openings covered), coordination finding (repaving bundles, HSIP eligibility) and data-readiness checks.

The experiments in section 6 test two of the demo's claims on San Francisco's real data. C4's no-history subset asks whether rules can do what the demo attributes to similarity. C2 tests intervals. The decision-support capabilities belong to the Orchestrator and its Task Description Language (v21 section 7). They help decisions without a prediction, and this design does not test them; section 5 lists them as a class.

### 2.4 The Architecture's Symbolic Parts (v21)

Architecture v21 already holds these symbolic components:
- **The GKG Reasoner Agent** builds nGQL queries from Task Description Language constraints and retrieves facts (section 5.4.1).
- **The computed analytics pass** (GKG build stage 5) writes derived facts into the GKG with a version for each: level of traffic stress, the composite segment risk score, and the overall, pedestrian, bicycle, child and senior safety scores. Appendix A.6 allows only ontology properties and the listed analytics columns.
- **The Causal Effect Library** (Subgraph 3) is expert-curated. The Causal Query Agent is the only sanctioned access path to it (section 5.4.3). The Intervention Simulator Agent applies its crash modification factors to an entity's baseline rate.
- **Latent link prediction** over the problem-solving episode memory surfaces candidate relationships for expert review (sections 4 and 7.7). It is v21's path for System-generated, expert-validated knowledge.
- **The TLP's label mechanisms** (section 10.6).
- **The Event Layer** (Subgraph 5) with its Event Feed Connectors, which only the Fleet Dispatcher queries.

**The gap.** v21 computes a fixed list of derived attributes at build time. It has no store of rules with source classes and validation states, no rules across entity types such as places, spaces and events, no per-fact confidence and attribution outside the TLP, and no path by which reasoned facts act as a training teacher, as labels, or as a basis for prediction intervals. Section 9 lists the changes a megapatch would fold into v21 to produce v22.

## 3. The Reasoning Layer

### 3.1 Rules Over All GKG Entities

Rules read any entity types and the relations among them. The table gives one example per pattern; the full rule set comes from the sources of section 3.2. "Fires on Low" says whether the rule's inputs exist in the Low graph.

| Pattern | Example rule | Graph facts it reads | Fires on Low | Decision class and risk type |
|---|---|---|---|---|
| Place, place and event | A {concert_venue} NEAR an {entertainment_district} results in congestion during an {event} at the {concert_venue}, even when the {road_network} has an {arterial_road}. (Evangelos's example.) The GKG has no district class, so a second rule first marks a cluster of venues within a fixed distance as an entertainment district (an R2 fact; register v63). | uko:EntertainmentVenue, uko:ConcertHall, uko:Stadium, uko:Arena, uko:near, road class, event schedules (not in the GKG; N8) | Yes, once schedules exist | Event congestion; risk of delay and of getting stuck |
| Place and street | A school whose frontage street has no marked crossing within a set distance exposes children to crossing risk at arrival and dismissal times. | school classes, uko:frontageOn, uko:Crosswalk, uko:near | Marked: it fires on missing data, so its results are reported separately (register v63) | Safety; child-pedestrian crash risk |
| Population and street | Senior housing or a hospital near an unsignalized crossing of four or more lanes exposes older and less mobile pedestrians to crossing risk. | uko:hasVulnerablePopulationNearby, uko:Hospital, uko:crosses, lane count, control type | No: Low holds no traffic control (docs/rule-inputs-low-2026-12-27.md; decision R1 is open) | Safety; vulnerable-road-user crash risk |
| Place and transit | A stop near a venue carries crowding and dwell delay during the venue's events. | uko:nearTransitStop, uko:servesStop, event schedules | Yes, once schedules exist | Service reliability; operating risk |
| Space and network | A path through a park gives walkers an alternative to a high-stress street. | uko:pathThroughCommonSpace, uko:bordersCommonSpace, traffic-stress level | Yes | Accessibility and comfort |
| Building and place | Places inside a mall with its own parking draw mostly driving access. | uko:insideMall, uko:hasParking, uko:servesAsMainAccess | Yes | Demand and exposure |
| Street and network | A street that gives the only crossing of a freeway or rail line between two neighborhoods concentrates walking and cycling. | uko:crossesOver, uko:inNeighborhood, the pedestrian network | No: Low holds no neighborhoods (register v63) | Safety and exposure |
| Place and curb | A place with high pickup demand (hospital, transit hub, venue) whose frontage curb zones forbid stopping forces pickups into travel lanes. | uko:frontageOn, uko:curbZoneOnSegment, uko:hasCurbPolicy, uko:hasCurbRule | No: curb data is city-published | Curb operations; risk of passenger injury at pickup and drop-off, and of tickets |

Level of traffic stress is already a derived fact (v21 stage 5; register C6) and is present in Low, so it serves as an input to rules, not as a new rule.

### 3.2 Sources of Rules

Each rule belongs to one of three source classes, and each reasoned fact records its rule's class:
1. **Codified rules** come from published standards and research: the Highway Safety Manual and the FHWA crash modification factor clearinghouse, the FHWA STEP guide, the MUTCD (Manual on Uniform Traffic Control Devices), the California Vehicle Code and NACTO guidance.
2. **Expert-defined rules** cover knowledge that no public source states, such as Evangelos's event-congestion rule. Experts write them, with the reasoning behind each.
3. **System-generated rules** come from the System, which mines candidate rules inside the training folds only. A candidate becomes a rule only after an expert accepts it and it holds on the validation blocks inside the training area.

**Validation.** An expert reviews each expert-defined or system-generated rule: its text, its inputs, and a sample of the streets and places where it fires, shown on maps that show no outcomes. The expert accepts, edits or rejects the rule. No client data reaches the expert. The Causal Effect Library's curation and v21's latent link prediction already work this way. Decision N9 names the experts.

**Freezing.** The rule set, with each rule's source class, is frozen and its hash recorded in the test plan's change log before any experiment reads a held-out result. System-generated rules are mined once per outer fold, so each fold has its own set and its own hash.

**Rules that read past crashes.** No rule reads crash records (register, December 9). Several attributes also follow past crashes: countermeasures, speed limits lowered under California AB 43 on high-injury corridors, signals warranted by crash history (MUTCD Warrant 7), and quick-build bike lanes on the High Injury Network. The build chat marks these inputs by installation date and reason where the data allow. Following register v57 D9, every experiment runs with and without them, and the run without them decides (N7).

**A rule whose inputs Low lacks** is left out of the Low experiments, not approximated. HPMS traffic volume may feed the T1 experiments and rules that need it (N10: v57 D1 governs over Q4), so Zegeer et al. (2005), who tie marked-crosswalk risk on multilane roads to traffic volume, can enter where HPMS covers the street. HPMS never feeds T2's own model.

### 3.3 The Reasoning Layer's Output

Each reasoned fact is an mlo:LabelAssignment with the two added fields of section 2.2. Reasoned facts come in five kinds:

| Kind | Content | Example |
|---|---|---|
| R1 Risk conditions | A combination of conditions that a rule links to a named type of risk, for any entity | The school-frontage rule of section 3.1 |
| R2 Functional roles | The job a street, place, space or stop does in the city | An entertainment district; a park path that serves as a walking route; a transit corridor |
| R3 Inferred values | A value for an attribute that the Low city did not map | A 25 mph limit on an untagged street in a residence district. The value is an approximation: California Vehicle Code 22352 applies "unless otherwise posted", and sections 235 and 240 define districts by frontage, which Low data cannot establish. |
| R4 Applicability | The city types in which a rule was calibrated | Safety performance functions need local calibration (Highway Safety Manual Part C). R4 is a record only; no model reads it, so fingerprint entities stay out of every model (register, December 12). |
| R5 Reasoned labels | An outcome label produced by rules for units without a measured outcome, as the TLP does for trips | An expected crash level on a segment: the training blocks' mean for its road class and area type, multiplied by the crash modification factors that its conditions trigger |

R5 is not label-free. Its base rate comes from the training blocks' crash counts by cell. The clearinghouse factors also measure the effect of treating a street, and R5 applies them across streets, which is an assumption. A fully label-free R5 needs a base rate from another city, which belongs to the many-city test (section 7).

### 3.4 Rules in the Current Ontologies

The release of 2026-12-09 (UKO 15.16.1, TKO 8.7.3, MLO 1.12.0, REO 1.8.17, FKO 1.2.16) holds no rule that writes new facts about streets, places or spaces:
- TKO holds about 130 OWL class restrictions, which classify trips.
- UKO holds the vocabulary that rules need, such as uko:CrashModificationFactor, uko:InstalledCountermeasure, uko:SegmentRiskProfile and the traffic-stress terms.
- MLO writes about 37 label definitions as text, which a reasoner cannot run.

The rule set must therefore be written. Rules are stored in the repository as SPARQL CONSTRUCT queries and compiled to SQL views on the Mac mini (N5). The rule identifier and source class need new MLO terms, and the R2 roles and R1 risk conditions need new REO terms; both come as an ontology release for Evangelos's approval. One read-only status job first checks whether the GKG holds any uko:CrashModificationFactor instances.

## 4. The Prediction's Use of the Reasoning

The network uses the reasoning through five channels:

| Channel | Mechanism | Role |
|---|---|---|
| Inputs | Reasoned facts enter the graph as typed nodes and edges. | Accuracy |
| Teacher | The training loss pulls the network toward a rule-adjusted version of its own predictions (Hu et al. 2016). | Accuracy, expedite |
| Stand-ins | R3 values fill attributes the Low city did not map. | Facilitate |
| Reasoned labels | R5 labels train the network where measured labels are scarce. | Facilitate, expedite |
| Confidence | Units are grouped by how many rules fire on them and how far those rules agree. Intervals are calibrated separately in each group (Mondrian conformal prediction), so units with strong rule support can get narrower intervals. | Confidence |

**The harness test.** A gain from reasoned facts could come from any hand-built feature. The design counts a gain as reasoning only when the reasoned facts beat facts of the same number mined from the same inputs (E4), beat the same facts moved to the wrong streets and places (E5), and gain more as labels are thinned. The stand-in and reasoned-label channels carry knowledge that the raw inputs do not hold, so their gains count most.

## 5. Classes of Decisions

The table groups urban mobility decisions by what they need predicted. The risk types include those Evangelos listed for Waymo on December 24: getting into an accident, getting a ticket, passenger injury at pickup or drop-off, and getting stuck in congested venues or streets.

| Class | Example decision | Predicted outcome (risk type) | Label in San Francisco | Task |
|---|---|---|---|---|
| Safety | Where to place a countermeasure | Injury crashes by type (crash risk) | TIMS 2024-2025 | T1 |
| Latent safety risk | Which quiet streets to treat before injuries cluster (vision demo) | Crashes on streets with none in the earlier window | TIMS, on that subset | T1 subset |
| Event congestion | Where to manage traffic and transit on event days | Transit delay near venues during events (risk of getting stuck). Road congestion has no label in San Francisco. | 511 running times; event schedules needed | T4 on event days (N8) |
| Curb operations | Where to add loading or pickup zones | Pickup conflicts (passenger-injury risk) | None allowed | None |
| Enforcement exposure | Where an operator risks tickets | Citations (ticket risk) | Citations exist but stay out of models (December 12) | None |
| Station access | Why some riders walk or bike to stations and others drive short distances (the CCTA investigation) | Mode to the station | Needs trips | None |
| Accessibility | Where to fix sidewalk gaps and curb ramps | Presence of an accessible path (risk of exclusion) | City inventories, held by the Teacher | A1, deferred (N4) |
| Demand and exposure | Where to add capacity or monitoring | Traffic volume (exposure) | HPMS | T2 |
| Service reliability | Where to add transit priority | Delay against schedule (operating risk) | 511 archive | T4 |
| Site selection | Where to place a depot or a service | Suitability of a place | None | None |
| Program assembly | Which package of projects meets the budget and the policy constraints (vision demo) | None: decision support without prediction | Not applicable | Not tested here |
| Neighborhood attributes | Equity screening | Jobs, income, vehicle ownership | ACS, LODES | T3, shelved (v55) |
| Shared mobility | Dock siting | Bike-share trips | Bay Wheels | T5, shelved (v55) |

**Three criteria, stated in advance.** Before any run, the build chat records for each class whether:
1. published or expert knowledge links the structure of streets, places, spaces and their relations to the outcome;
2. the Low city lacks inputs that rules can infer from what it has;
3. fixed structure, more than behavior on a given day, drives the outcome.

**The kind of answer each class needs.** Program assembly needs the GKG alone. Traffic volume, transit delay and neighborhood attributes need a prediction, which reasoning can improve. Safety, latent safety risk, event congestion, curb operations, accessibility, station access and site selection need both: the GKG supplies the conditions and their relations, and a prediction supplies the expected outcome.

The result for C6 is a table with one verdict per tested class (reasoning helped, no gain, or not testable), beside the three criteria. Only two or three classes can be tested in San Francisco, so the table describes the pattern; it cannot show that the criteria predict fit.

## 6. The Experiments

### 6.1 Step 0: Rule Validation (no training)

Step 0 costs a few hours of Mac mini jobs plus expert time:
1. **Inferred values.** The rules run on the Low graph. Each R3 value is scored against the Teacher's mapped value with balanced accuracy and compared with a class-median imputer. If R3 does no better, R3 leaves the design.
2. **Expert review** of every expert-defined and system-generated rule (section 3.2). Until experts are named, step 1 uses codified rules only and adds the others as experts accept them.
3. **Reasoned labels.** R5 labels are scored against measured outcomes on the training blocks only.
4. **Freeze.** The rule set is frozen and hashed (section 3.2).

### 6.2 Step 1: Crashes (T1), With Rules Over All Entity Types

**Gate.** This design adopts the gate of register v57 D8 as its own. Step 1 runs only if the Teacher beats Low on T1 under the register v44 rule. Otherwise no score difference exists for the reasoning to recover, and the build chat reports that.

**Units and rules.** The units are street segments and intersections. The rules read places, spaces, transit, populations and their relations, not streets alone. The report gives pedestrian and cyclist crash types separately, and it reports units by their context: fronting a school, near a venue, near senior housing or a hospital, beside a park.

**Power.** Before any training, the build chat estimates the statistical power of the no-history subset (C4) and of the context groups from their unit and crash counts. A comparison without enough power is reported as descriptive only.

**The experiments.** All experiments use the same typed network, v57 D1 to D6, the same budget and the same seeds.

| Experiment | Inputs and training | Purpose |
|---|---|---|
| E1 | Low graph | Network without reasoning |
| E2 | Low graph plus the reasoned facts R1, R2 and R3 (R5 never enters as an input to a crash model) | C1, C2, C5 |
| E2s | Low graph plus reasoned facts from street-only rules | What places, spaces and their relations add |
| E2c | E2 with intervals calibrated as one group (no confidence channel) | The confidence channel |
| E3 | E2 plus the rule-teacher loss | Teacher channel |
| E4 | Low graph plus data-mined facts: for each rule's input set, a tuned shallow decision tree, fitted once per outer fold at full labels on the training blocks and cross-fitted within them, gives the same number of binary facts | Harness test: knowledge against data-mined facts |
| E5 | Low graph plus the reasoned facts moved to other units of the same road class, keeping their frequency | Harness test: are the facts right for the units they describe? |
| E6 | Rules alone: R5 | Symbolic baseline |
| E7 | Teacher (full-detail graph) | Upper reference |
| E8 | Ranking by 2022-2023 crashes | Trivial baseline |
| E9 | Network trained on R5 labels only, with no unit-level crash labels | C4 |

E1 and E2 also train on 10% and 25% of the training blocks (C3).

**Measures and pass rules.** The v44 rule decides every comparison. docs/pass-rule-supplement-2026-12-27.md settles the details of C2 to C5, the interval method and the use of E5 against E1; Evangelos approved it on December 27 (register v66), and it is frozen.
- **C1 (accuracy):** E2 beats E1, E4 and E5 at full labels. The report also gives the share of the E1-to-E7 gap that E2 recovers, and E2's gain over E2s.
- **C2 (confidence):** Both E1 and E2 get split-conformal intervals calibrated to 90% coverage on validation blocks inside the training area. E2's intervals must be narrower than E1's, measured by the interval score within road class and separately on units with at least one crash. E2's gain over E2c measures the confidence channel.
- **C3 (expedite):** The gap between E2 and E1 is larger at 10% labels than at 100%. The report gives the share of labels E2 needs to match E1 at 100%.
- **C4 (facilitate):** E9 beats E6. On streets with no crashes in 2022-2023, E2 captures more of the 2024-2025 crashes in its top 10% than E1 does, within road class and against an empirical-Bayes rate for the road class. E8 gives those streets no signal.
- **C5 (dependence):** On held-out units, the build chat changes a rule's inputs (for example, a crossing from 2 lanes to 4, or a school added within the frontage distance) and reruns the rules. E2's prediction must move in the rule's direction for at least 80% of units (N6), and its mean move must exceed E1's. C5 is scored on E2 only, because the teacher loss in E3 forces the rule's direction by construction.
- If E6 matches E2, the network adds nothing beyond the rules, and the report says so.

### 6.3 Step 2: Event Congestion (T4 on Event Days)

Step 2 runs only after step 1 reports and Evangelos decides to continue. It also needs event schedules (N8). It tests Evangelos's event-congestion rule on transit running times (T4):
- **Units:** stop segments near venues, in event windows and in matched non-event windows.
- **Label:** the T4 ratio of observed to scheduled running time.
- **Experiments:** E1, E2, E4 and E5, as in step 1.
- **The arterial clause.** Results are reported by the road class under each stop segment, which tests the rule's "even when the road network has an arterial road" clause.
- **Leakage.** The rules and the list of event windows are frozen before the build chat splits the running times by event day.

The 511 archive covers October 2026, which limits the test to that month's events. San Francisco has no public road-congestion measure, so step 2 tests the rule on transit only.

### 6.4 Stop Point

After step 1 the build chat reports. Evangelos decides whether step 2 runs, and whether T2, T4 or A1 follow.

## 7. The City Fingerprint (C7)

**Candidate roles in the three kinds of answer.** Evangelos noted on December 27 that the work so far has discussed the fingerprint's role in predictions only. The build chat proposes the following roles for his review. None is tested yet.
- **Answers from the GKG alone.** The fingerprint could tell the System which of its rules and reasoning apply in a target city. A rule calibrated in one city type (R4) would apply in a city of the same type with more confidence than in a distant one. The fingerprint's data-level measures (the city's survey bucket) would also tell the System which GKG answers the target city's data can support at all.
- **Answers from a prediction alone.** Fingerprint distance from a data-rich city sets the confidence of a model trained there and applied in the target city. This is C7 as stated in section 1.
- **Combined answers.** Both roles apply. The fingerprint selects the rules that apply, and fingerprint distance sets the confidence of the prediction that uses them. The share of the Low-to-Teacher gap that reasoning recovers in each decision class, measured in San Francisco, is the quantity a many-city test would relate to fingerprint distance.

**The test of C7.** No experiment here tests C7. The design prepares for it in two ways. R4 records where each rule was calibrated. The share of the gap recovered, computed for each decision class, is the quantity that a many-city test would relate to fingerprint distance. Nippani et al. (2023) publish crash records for 8 states on OpenStreetMap roads. A test that uses them would build graphs outside San Francisco, which needs Evangelos's approval, and it waits for a San Francisco verdict (register v41).

## 8. Work Deferred

- **TLP trip stages on Bay Wheels trips.** The Bay Wheels trip records could let TLP stages 2, 4 and 5 run on real San Francisco trips, using destination places and time of day. Q8 (December 16) made Bay Wheels a task whose flows leave every model, and T5 is shelved (v55). Any use of the trips, even to produce place labels, reopens Q8 and needs Evangelos's decision. This work waits for step 1's result.
- **A1 (accessibility)** needs a Teacher export without the city inventories (register correction 7) and two checks first: where San Francisco's OpenStreetMap kerb tags came from, and a "crossing implies a ramp" baseline.

## 9. Architecture Changes for v22

The architecture needs a megapatch on v21 that produces v22. The megapatch would cover:
1. **Sections 1.1 and 3.5:** state Evangelos's definition, the four roles of reasoning, and the three kinds of answer (the GKG alone, a prediction alone, or both). The definition replaces or reconciles v21's "Neurosymbolic integration" principle, which says that the GKG constrains and verifies the models' outputs and that the models enrich the GKG.
2. **A new platform component, the Reasoning Layer:** a rule store with source classes and validation states, a rule engine that writes reasoned facts into the GKG as mlo:LabelAssignment records, and the expert validation workflow, joined to the Causal Effect Library's curation and to latent link prediction.
3. **Section 5.4.3:** the Reasoning Layer reads crash modification factors through the Causal Query Agent, which stays the only access path to Subgraph 3.
4. **Section 9.3 and appendix A.6:** a new build stage, Stage 6A (the Reasoning Pass), runs after Stages 5 and 6 so that rules can read the computed analytics and the network measures. Appendix A.6 admits reasoned facts, with rule identifier and version, so the schema contract does not reject them. The megapatch is docs/megapatch-v21-to-v22-2026-12-27.md.
5. **Section 5.4.1:** the GKG Reasoner Agent reads reasoned facts and their provenance.
6. **Section 10:** the TLP's label mechanisms extend to streets, places, spaces and stops (reasoned facts and R5 labels), not only trips.
7. **Section 9.9:** the ontology terms for reasoned facts and rule provenance, and the gap that no ontology holds rules today.
8. **Event schedules** (only if Evangelos approves N8): a non-ephemeral source of event schedules for planning tasks, and a wider access scope than today's Event Layer, which serves only the Fleet Dispatcher.

The build chat generates the megapatch with the house megapatch procedure after Evangelos approves this revision, so that v22 records the approved design. It then builds v22 in Drive's GEOMETIS ARCHITECTURE folder and leaves v21 untouched.

## 10. Decisions for Evangelos

Evangelos approved N1 to N7 on December 27, on the condition that his comments required no further changes. Revision 3 changed N1, N2, N3 and N6 and added N8 to N10. He approved all ten as recommended on December 27 (register v61):

| No. | Decision | Status | Recommendation |
|---|---|---|---|
| N1 | The definition, the four roles, the five channels and the harness test (sections 1 and 4) | Approved Dec 27 | — |
| N2 | Three source classes of rules (codified, expert-defined, system-generated), expert validation, and a rule set frozen before any held-out result | Approved Dec 27 | — |
| N3 | Step 1 on T1 with rules over all entity types, behind the v57 D8 gate, with experiments E1 to E9 | Approved Dec 27 | — |
| N4 | A1 deferred; its two checks run now | Approved | — |
| N5 | Rules stored as SPARQL and compiled to SQL; new REO and MLO terms as an ontology release | Approved | — |
| N6 | C5 share 80%. The revision 2 thresholds for C2 are replaced by calibrated intervals compared under the v44 rule. | Approved Dec 27 | — |
| N7 | The run without crash-following inputs decides | Approved | — |
| N8 | Lift the December 24 decision to skip event data (v42), for public schedules of San Francisco's large venues, for step 2 only | Approved Dec 27 | — |
| N9 | The experts who validate expert-defined and system-generated rules | Approved Dec 27: Evangelos names them; until he does, step 1 runs on codified rules | — |
| N10 | Two records disagree. Q4 (December 12) keeps HPMS traffic volume out of every model, while v57 D1 (December 26) lets one task's data feed another task's model. | Approved Dec 27: D1 governs; HPMS volume may feed T1, never T2's own model | — |

**Time.** Step 0 needs the Low graph build (v56), the rule set and a few hours of Mac mini jobs. The build chat has no measured training time on the Low graph yet, so it gives a step 1 estimate after E1's first fold. Step 1 trains eleven experiments plus four label-thinned runs, about five times the training of the v57 plan's T1 comparison.

## 11. Changes in Revision 3

| Source | Change |
|---|---|
| Evangelos: the design omitted the Trip Labeling Pipeline | Section 2.2: function, label mechanisms and families, candidate claims, assumptions, Contra Costa findings, consequences. Reasoned facts reuse its record; R5 and E9 carry its idea to streets and places |
| Evangelos: the design was fixated on street networks | Section 2.1; rules over all entity families (3.1); E2s measures what places, spaces and relations add; results by place context; event congestion (step 2) |
| Evangelos: reasoning may facilitate, expedite, or improve accuracy and confidence | Section 1 defines and measures the four roles; claims C1 to C4; the confidence channel (section 4) |
| Evangelos: headings must not read like questions | Headings, lead-ins and column names are noun phrases |
| Evangelos: "arm" is lazy writing | "Experiment" replaces it; experiments are numbered E1 to E9 |
| Evangelos: rules over other GKG elements, such as the venue and event rule | Section 3.1 opens with his rule, and an R2 rule supplies the entertainment district |
| Evangelos: experts define rules or validate the System's rules | Three source classes and the validation procedure (3.2); N9 |
| Evangelos: architecture v21 is the latest; a megapatch leads to v22 | Section 9 |
| Evangelos: the vision demo | Section 2.3; C4's no-history subset; the program-assembly class in section 5 |
| Reviewers: v21 already writes derived facts (stage 5) and surfaces candidate links for expert review | Section 2.4 corrected; the gap restated; megapatch items 3 and 4 |
| Reviewers: Low holds no city-published data | Section 2.1 note; "Fires on Low" column; the curb rule marked |
| Reviewers: stop-level labels need trips | Section 2.2 consequence 4 corrected |
| Reviewers: E5 adds only noise; E4 is weak; C3 favors E2 by construction; C5 cannot separate reasoning from monotone features | E5 moves facts to the wrong units; E4 tuned per input set at full labels; C3 measured on the E2-E1 gap; C5 compares E2's move with E1's |
| Reviewers: E9 is close to circular | E9 must beat E6; R5's dependence on training-block rates is stated |
| Reviewers: C2 is not defined for counts; the confidence channel lacks a mechanism | Split-conformal and Mondrian calibration; E2c |
| Reviewers: rules could be chosen on test data | Mining inside training folds; validation blocks only; freeze and hash; no outcomes on expert maps |
| Reviewers: settled decisions reopened without saying so | N10 (Q4 against D1); Q8 named in section 8; the D8 gate adopted explicitly |
| Reviewers: LTS repeats an existing derived fact | The street example replaced; LTS used as an input |

**Revision 5 (December 27, after the verification chat's Part A report; register v63):**
- Section 2.1 labels the counts as the geofence's; section 2.2 corrects the 0.5 threshold.
- Section 3.1 corrects the "Fires on Low" column and redefines the entertainment district.
- Section 3.2 freezes mined rules per fold. Section 6.2 keeps R5 out of the inputs and cross-fits E4's trees.
- Section 7 stays a proposal for his review, and so does the paragraph on the kind of answer in section 5.

**Limits stated after the report.** Low's speed tags carry no date, so speed limits lowered on high-injury streets cannot be marked there. Experts who know San Francisco's crash history may accept rules that fire where they remember crashes.

**Revision 4 (December 27, after Evangelos approved revision 3):**
- Section 1 states his correction: an answer may come from the GKG alone, from a prediction alone, or from both.
- Section 5 names the kind of answer each decision class needs.
- Section 7 proposes candidate roles of the city fingerprint in each kind of answer, for his review.
- Section 3.2 applies N10: HPMS traffic volume may feed the T1 experiments.
- Section 9 adds the three kinds of answer to the megapatch.
- Section 10 records his approvals.

Revision 2's changes, made after the first devil's-advocate review, still hold: the data-mined control, the Teacher-beats-Low gate, the corrected facts on calibration and on the crosswalk and speed rules, and the stated limits of C6 and C7.

## 12. Sources

- GeoMetis Architecture v21 (Google Doc 19eEP6Jhhv9znzav0hVDtSucUwny1DrWtZeH6fEHi6TU): sections 1.5, 4, 5.4, 6.3, 7, 9.3 (stage 5), 10 and appendix A.6.
- 02-tlp/phase2/README.md (TLP Phase 2 results, November 10-12, 2026) and the TLP implementation and test plan (Claude Docs artifact, revision 33, candidate claims).
- GeoMetis Vision Demo v5 (HTML mockup, synthetic data, CCTA scenario).
- docs/spectra-export-spec-2026-12-12.md (entity and relation counts, appendices A and B).
- Hu, Z., Ma, X., Liu, Z., Hovy, E., and Xing, E. (2016). Harnessing Deep Neural Networks with Logic Rules. ACL 2016, 2410-2420. arXiv:1603.06318.
- Gilpin, L. H., and Ilievski, F. Neuro-Symbolic Reasoning in the Traffic Domain. Neurosymbolic Artificial Intelligence (journal), paper 775.
- Knowledge Integration Strategies in Autonomous Vehicle Prediction and Planning: A Comprehensive Survey (2025). arXiv:2502.10477.
- Symbol Grounding in Neuro-Symbolic AI: A Gentle Introduction to Reasoning Shortcuts (2025). arXiv:2510.14538.
- Patel, M. (2026). Replication Failure and Trivial Baselines in Road-Level Crash Prediction. arXiv:2609.35917.
- Vovk, V., Gammerman, A., and Shafer, G. (2005). Algorithmic Learning in a Random World. Springer. (Conformal and Mondrian conformal prediction.)
- AASHTO (2010). Highway Safety Manual, first edition, Parts C and D.
- FHWA. Guide for Improving Pedestrian Safety at Uncontrolled Crossing Locations (STEP guide).
- Zegeer, C. V., et al. (2005). Safety Effects of Marked versus Unmarked Crosswalks at Uncontrolled Locations. FHWA-HRT-04-100.
- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19.
- California Vehicle Code sections 235, 240 and 22352; California AB 43 (2021); MUTCD (2009), section 4C, Warrant 7.
- Nippani, A., et al. (2023). 8-state crash dataset on OpenStreetMap roads. Cited from docs/novelty-check-transfer-2026-12-23.md.

**Still to check against the primary text before any text leaves Synapse:** SemanticFormer's gain, Nippani et al., Patel (2026), the author lists of arXiv:2510.14538 and arXiv:2302.07200, and the size of Hu et al.'s gains.

---
*Synapse Partners, LLC — Confidential and Proprietary*
