# Verification of the Neurosymbolic Design, the v22 Megapatch and the Build-Chat Prompt (Part A)

INTERNAL. Verification chat, December 27, 2026 (UTC). This report covers Part A of docs/prompt-verification-chat-2026-12-27.md.

## Documents Checked

- docs/decision-register.md, version 61 (branch ontology-audit, commit a6cd65a).
- docs/neurosymbolic-design-2026-12-26.md, revision 4 (branch gkg-full, commit 9a17f16).
- docs/megapatch-v21-to-v22-2026-12-27.md (commit 9a17f16).
- docs/prompt-build-chat-2026-12-26.md, revision 4 (commit 9a17f16).
- Architecture v21 (Google Doc 19eEP6Jhhv9znzav0hVDtSucUwny1DrWtZeH6fEHi6TU) and architecture v22 (Google Doc 1CfIZ7tCQfZBCLI6FHqjKXYXr0NaiXj-3PD3MwgzSpwU), each read live through the Google Docs connector (the document's JSON structure, not an export).
- Register version 62 (commit f07ce11, 17:21 UTC) and the updated prompts (commit 50a0a19). Evangelos approved the megapatch while this check ran, and the build chat built v22. Section 3.5 checks v22 against v21 and the edits.
- docs/spectra-export-spec-2026-12-12.md, 02-tlp/phase2/README.md, docs/sf-common-levels-definition-2026-12-26.md and docs/stage0-t1-frozen-margins-2026-12-23.md (branch gkg-full).

## Mac Mini Jobs

I ran two read-only status jobs, s347 and s348, in my lane. Each connected to geometis and geometis_common with the read-only options and wrote names and counts only. My lane had no number after s346, so the next free number in my lane is s349. The build chat's jobs and folders were not touched.

Each item below is marked CONFIRMED, DISCREPANCY (with the evidence) or NOT CHECKED (with the reason). Section 6 lists the questions for Evangelos, and section 7 lists fixes the build chat can make without a decision.

## 1. The Design Against Its Sources

### 1.1 GKG Statements Against the Export Specification

**CONFIRMED for the counts and relations. DISCREPANCY for one label and for two "fires on Low" marks.**

- Every count in design section 2.1 matches the export specification:
  - 8,241,147 entities in 203 classes, and 86,381,732 edges in 134 relations.
  - 61,175 road segments and 49,521 intersections.
  - 78,789 places in 102 classes: 1,258 entertainment venues, 113 theaters, 6 concert halls, 14 stadiums, 1 arena, 170 hospitals, 49 malls and 1,022 parks. The 423 schools are the elementary (173), middle (35), high (59) and "School" (156) classes added together.
  - 190,640 buildings, 6,528 blocks, 1,817 entrances and 4,007 seats.
  - 3,849 stops, which sum from the bus stop (3,339), transit stop (421), station entrance (52), stop location (22) and transit station (15) classes.
  - 170 routes (132 + 15 + 10 + 8 + 5), 12,733 trips, 385,120 stop times and 3,820 walksheds.
  - Curbs: 390,190 zones, 23,603 policies, 12,979 rules and 30,480 meters.
  - 261 tracts, 158 neighborhoods, 11 districts, 2,520,705 comfort observations, 245,374 vulnerable-population edges and 26,989,639 distance rows.
- Every relation named in section 2.1 exists in the specification's appendix B.
- **The label is wrong.** The design calls these the counts of "the Teacher export of December 17". The specification gives them for the whole San Francisco geofence before any exclusion. Its section 2 puts the Teacher Model at about 4.43 million entities and 92.5 million edges, after the crash, fingerprint, task, AlphaEarth, incident-count and time rules.
- **Neighborhoods are absent from Low (DISCREPANCY).** Job s348 found 0 uko:inNeighborhood edges and no uko:Neighborhood entities in geometis_common. The levels definition, section 3, also lists neighborhood boundaries as city-published, so Low cannot hold them. Two rules in section 3.1 read uko:inNeighborhood and are marked "Fires on Low: Yes":
  - The entertainment-district rule that feeds Evangelos's event rule. An R2 rule marks "a neighborhood with several venues" as a district.
  - The "only crossing between two neighborhoods" street rule.

  Both marks are wrong for Low as the graph now stands.
- Job s348 also confirmed the other inputs that section 3.1 reads in the Common graph, the source of Low:
  - frontageOn (180,308 edges), crosses (16,835), crossesOver (659), insideMall (2,486), hasParking (70,944), pathThroughCommonSpace (17,473) and bordersCommonSpace (10,238);
  - nearTransitStop (3,051,922), servesStop (6,203), hasVulnerablePopulationNearby (245,298) and near (33,285,351);
  - the venue, school, hospital, park and crosswalk classes.

  Curb zones, policies and rules have 0 edges in Common, as the curb rule's "No" mark says.

### 1.2 TLP Statements Against the Phase 2 README and v21 Section 10

**CONFIRMED, with one overstatement and one statement whose source I could not find.**

- **Contra Costa findings that match the README:**
  - a speed model produced the link times in every mode;
  - transit legs were built from GTFS (the General Transit Feed Specification);
  - a least-cost router computed the driving legs of drive-and-walk trips (38%), and only driving-only trips (7%) carried route information beyond their two ends;
  - multimodal trips ended on the network;
  - 14 to 24% of single-mode trip ends fell inside a footprint, and 36.6% repeated exactly;
  - the transit-access reference set was circular, and the footprint reference set shared containment with the method.
- **v21 section 10 statements that match:**
  - the six stages;
  - the three label mechanisms;
  - confidence 1.0 when every input of a rule is present;
  - the top five features (N = 5 by default);
  - the dependency graph and the ACTIVE / PASSIVE / INACTIVE states;
  - tko:TripRiskVector with R1-R9 and six outcome labels;
  - reified mlo:LabelAssignment records.
- **Overstatement.** The design says labels below 0.5 "are flagged and down-weighted in training". v21 section 10.6.1 says they are flagged for optional manual review, and that each model's configuration may down-weight or exclude them.
- **Not checked.** The README does not contain the sentence that start times, trip ends, mode labels and the panel "stayed usable". That statement comes from a later record that I did not trace.

### 1.3 v21 Statements (Design Sections 2.4 and 9)

**CONFIRMED.** The live v21 text supports each statement:
- the GKG Reasoner Agent builds nGQL (Nebula Graph Query Language) queries from TDL constraints (section 5.4.1);
- Stage 5 writes versioned analytics, including traffic stress, the segment risk score and the five safety scores;
- appendix A.6 rule 5 rejects any column outside the ontology and the contract;
- the Causal Query Agent is the only access path to Subgraph 3, and the Intervention Simulator applies crash modification factors to a baseline rate (section 5.4.3, and the effect-application text in the Intervention Simulator's section);
- latent link prediction sends candidates to expert review (sections 4.3.5 and 7.7.3);
- only the Fleet Dispatcher queries the Event Layer (section 4.6);
- section 3.5's "Neurosymbolic integration" principle reads as the design quotes it;
- sections 7.3 and 7.8 assign tasks to the GKG Reasoner Agent or to predictors, which supports the design's reading of the three kinds of answer.

### 1.4 Section 10 Against Register v60 and v61

**CONFIRMED.**
- v61 records approval of N1, N2, N3, N6, N8, N9 and N10, and v60 records N4, N5 and N7.
- The design's statuses match, and each approved text matches the register's wording.
- One note. The header says the design is approved, but revision 4 added text after his approval: section 5's "kind of answer" paragraph and section 7's candidate roles of the fingerprint. Section 7 is marked "for his review". Section 5's paragraph is not marked.

## 2. The Design's Tests

### 2.1 Pass Rules C1 to C5 Under the Register v44 Rule

The v44 rule: the lower end of the gain's 95% interval must exceed MG part (b), and the gain must be at least the larger of 2 × SE and part (b). The frozen T1 margins give part (b) as:
- 1,460.71 for deviance;
- 0.01027 for top-10% capture on segments;
- 0.02942 for top-10% capture on intersections.

No margin exists for interval scores, for movement shares or for differences between gaps.

| Claim | Can it be computed without a further choice? | Evidence |
|---|---|---|
| C1 | CONFIRMED, with one gap | Each pairwise deviance comparison (E2 against E1, E4 and E5) can use the deviance margin as frozen. The design does not say that all three must pass, or how the run without crash-following inputs and the run with them combine; N7 says only the first decides. |
| C2 | DISCREPANCY | The interval score has no frozen margin, so the v44 rule cannot be applied without one. The design names two measures (within road class, and units with at least one crash) and does not say whether both must pass. "Narrower" and "interval score" are different quantities: the interval score also penalizes misses. The design does not say whether E1 uses the same Mondrian groups. |
| C3 | DISCREPANCY | The test is a difference of two gaps, (E2 − E1) at 10% minus (E2 − E1) at 100%. The design does not say which margin applies to that difference, or what role the 25% runs play. |
| C4 | DISCREPANCY | "E9 beats E6" can use the deviance margin. The capture test on streets with no earlier crashes has margins frozen on all units, not on that subset. "Against an empirical-Bayes rate for the road class" can be read as a third experiment to beat or as an adjustment to the measure. The design does not say whether both parts of C4 must pass. |
| C5 | DISCREPANCY | The 80% share (N6) is fixed, but the v44 rule does not fit a share. The design does not fix which rules and units are changed, how many, or the margin for "mean move exceeds E1's". |

### 2.2 The Three Criteria for C6

**DISCREPANCY.** The build chat can record each criterion as yes or no for each class. However, each one needs a judgment that the design does not define:
- what counts as "published or expert knowledge links" structure to the outcome;
- what counts as "inputs that rules can infer";
- how to judge that fixed structure matters "more than" behavior on a given day.

If each yes or no carries one cited source or one stated reason, and the table is hashed before any run, the record needs no later choice.

### 2.3 Leakage Controls

| Control | Result |
|---|---|
| Rules mined inside training folds only | DISCREPANCY. Mining inside each training fold produces five rule sets, one per fold, yet the design freezes "the rule set" with one hash. No single mined set can avoid every held-out fold, because the five folds cover the city. The design should freeze one set per fold. This does not matter while step 1 uses codified rules only (N9). |
| Frozen and hashed before any held-out read | CONFIRMED (sections 3.2 and 6.1). |
| Reasoned labels scored on training blocks only | CONFIRMED for the step 0 scoring. **DISCREPANCY for inputs.** E2 adds "all reasoned facts", and R5 is one of the five kinds. R5's value for a training unit is the mean of its own road-class and area-type cell, which includes that unit's own label. The design does not keep R5 out of E2, E2s, E3, E4 or E5. The megapatch does keep it out ("a reasoned label never enters as an input to a model that predicts the same outcome"), so the design should say so too. |
| Inputs that follow past crashes out of the deciding run (N7) | CONFIRMED as a rule. One weakness: Low's speed limits come from OpenStreetMap tags, which carry no installation date or reason. Speed limits lowered under AB 43 therefore cannot be marked in Low, and "where the data allow" leaves them in the deciding run. The report should state this limit. |
| HPMS volume never feeds T2's own model (N10) | CONFIRMED. Design section 3.2 and prompt D1 both say so, and step 1 runs T1 only. |
| Expert maps show no outcomes | CONFIRMED as written. One residual path remains: experts who know San Francisco's crash history can accept rules that fire where they remember crashes. The design should state this limit for expert-defined rules. |
| Data-mined facts in E4 | DISCREPANCY. E4's trees are "fitted once at full labels on the training blocks" and then give facts to those same training units. Each training unit's fact then partly encodes its own label. A tree that fits its training labels this closely misleads the network, so E4 becomes a weaker competitor than intended, which favors E2. The trees must be cross-fitted within each fold. "Fitted once" must also mean once per outer fold, not once for the city. |
| Absence of data read as absence of infrastructure | DISCREPANCY (not on the prompt's list). The school-frontage rule fires where Low has "no marked crossing". Low thins crossings from 20.9 to 5.4 per road km, so the rule will fire where the crossing exists but was removed from the map. A rule that reads absence on thinned data reads the thinning, not the city. |

### 2.4 E4 and E5 as Controls for the Harness Test

**DISCREPANCY: both can work, but neither is strong enough as written.**

- **E5 (facts moved to other units of the same road class).** E2 can beat E5 because moved facts are wrong and pull the network below E1, not because the true facts carry knowledge. E2 > E5 then shows only that wrong facts hurt. The report should also give E5 against E1. The harness test should count E2's gain over E1 only where E5 is no better than E1. Moving facts within road class only, and not within area type or place context, also leaves the moved facts correlated with context.
- **E4 (data-mined facts).** E4 is a strong control in one sense: it sees labels, and the rules do not. It has three weaknesses:
  - It reads each rule's own input set, so the knowledge in choosing the inputs carries over to E4. E2 > E4 then tests only the rules' logic and thresholds.
  - It runs at full labels only, so C3, the thinned-label claim, has no data-mined control. Section 4's harness test requires the gain to grow as labels thin, but only against E1.
  - Relational rules, such as no crossing within a distance of a school frontage, need a fixed way to turn graph facts into tree inputs, which the design does not give.
- The rule-teacher experiment E3 has no harness control.

### 2.5 Split-Conformal and Mondrian Intervals for Crash Counts

**DISCREPANCY: mathematically defined, but degenerate as specified.**

- Split conformal prediction works with any nonconformity score, so it is defined for counts. Its coverage guarantee is marginal and assumes the calibration and test units are exchangeable.
- **Zeros.** Most segments have no crash in two years. When more than 90% of a group is zero, the 90% interval is [0, 0] for most units under either model. Widths then differ only on the few high-risk units, and the comparison loses power.
- **Discrete counts.** Coverage on integers is conservative because of ties. Without randomization, two models can differ in realized coverage at the same nominal 90%. Widths are comparable only at equal realized coverage.
- **Exposure.** An unscaled residual score treats a 20 m segment like a 500 m one. The score should be scaled by length or taken from the model's predictive distribution (Poisson or negative binomial quantiles, as in conformalized quantile regression).
- **Mondrian groups.** A group needs at least (1/α) − 1 = 9 calibration units for a finite 90% interval, and in practice hundreds. The design sets no minimum group size.
- **Spatial shift.** Calibration on validation blocks inside the training area and testing on held-out spatial folds breaks exchangeability, so realized coverage on the held-out folds must be reported by group.

## 3. The Megapatch Against v21

### 3.1 FIND Blocks in the Live Document

**CONFIRMED, with a note on table rows.**
- I read the live v21 document through the Google Docs connector and rebuilt its text from the paragraph and table-cell runs.
- All 29 FIND blocks (F1a to F10) appear exactly once:
  - 15 appear character for character;
  - 14 appear once after Markdown markup is removed, namely bold markers, escaped asterisks, list numbers, bullets and heading marks. The live document holds these as formatting, not as characters.
- The short FINDs (F7, F8a, F3j) are also unique in the live text.
- **Note on table rows.** F3e, F5a, F9b, F9c and F9d match table rows. F9b's FIND starts partway into the first cell of the row and runs on into the next two cells. A find and replace in Google Docs cannot cross cell boundaries, so these edits must be applied cell by cell.

### 3.2 Design Section 9 Items Mapped to the Edits

**CONFIRMED: every item has an edit.**

| Design item | Megapatch edits |
|---|---|
| 1. Definition, four roles, three kinds (sections 1.1, 3.5) | F1a, F1c (and F1b) |
| 2. Reasoning Layer component | F2a, F3a (rule store, rule engine, validation joined to Causal Effect Library curation and latent links) |
| 3. Section 5.4.3 | F5a, F5b, F5c |
| 4. Section 9.3 and appendix A.6 | F3a, F3b, F3k, F6 (and F3c-F3j propagating Stage 6A) |
| 5. Section 5.4.1 | F4, F2b |
| 6. Section 10 | F7 |
| 7. Section 9.9 ontology terms | F10, entry R25 |
| 8. Event schedules (N8) | F10, entry R26, recorded as open. This matches N8, which approves schedules for step 2 only. |

### 3.3 v21 Passages the Reasoning Layer Change Touches but the Patch Misses

**DISCREPANCY.**
1. **Configuration Snapshot.** Choice 2 says the rule-store version is recorded "in each Configuration Snapshot". No edit adds it to the six versioning dimensions of section 6.5 or to section 10.9's required dimensions. Section 9.2 also says the snapshot records the analytics-pass version, with no matching line for the rule store.
2. **Embedding order.** Section 8.2, Phase 3 ("This phase can run only after Stages 1–6 are complete") and section 9.3, Stage 7 ("only after Stages 1–6") still name Stages 1–6. F3b now says the rules run before embeddings are generated. R31 lists the Stage 7 sentence as open but not the Phase 3 sentence. F3b also decides the order that R31 says is open.
3. **Storage analogy.** F3a and choice 1 say reasoned facts are stored twice "as the TLP stores trip labels (Section 10.6.4): as reified mlo:LabelAssignment records, and as direct properties". Section 10.6.4 stores trip labels in two stores, NebulaGraph (as reified records) and TimescaleDB (as time-series records), not as a record plus a direct property. The design choice may be sound, but the citation does not support it.

### 3.4 Decisions Beyond the Three Listed Choices

Register v62 records his approval of the patch "in the way you structured it". That approval covers every edit, so the decisions below now stand in v22. They are listed so that he can see them, and items 1 and 2 are candidates for the next megapatch (section 6, question 1).

**DISCREPANCY: the patch makes at least five more decisions.**
1. **F3b:** Stage 6A runs before embedding generation, so SPECTRA embeddings would include reasoned facts. R31 says this is open.
2. **F7:** reasoned facts about streets and places enter TLP Stage 3 feature augmentation "like any other GKG property". The design does not say this.
3. **F3a:** SPARQL CONSTRUCT becomes the rule language for the whole architecture. N5 approved it for the San Francisco build; R29 leaves only the compile target open.
4. **F3j:** Setup runs codified rules only, and the GKG Updater reruns the Reasoning Pass for each new rule-store version. This follows from N9, but it is a new operational rule.
5. **F6, rule 6:** the column of a reasoned fact becomes a FORMAL property once the ontology release declares its term.

### 3.5 v22 Against v21 Plus the Edits

**CONFIRMED.**
- **Text.** I applied the 29 FIND and REPLACE pairs to v21's live text and compared the result with v22's live text. After markup was normalized (bold markers, list numbers, bullets, heading marks), the two texts are identical: 535,688 characters each.
- **Paragraph by paragraph.** A paragraph-level comparison of the two live documents finds exactly 29 changed blocks, one for each edit, and no other change. The only difference outside the REPLACE text is one trailing space removed from the end of "The Urban Network Analysis pass (Stage 6)." in section 8.2.
- **Styles.**
  - The heading "Stage 6A: Reasoning Pass" is HEADING_3, the same as the headings of Stages 5, 6 and 7.
  - The source-class list is a numbered list (decimal, indent 36/18 pt), and the five fact kinds are a bulleted list with the same indents as the other lists in section 9.3.
  - The bold labels ("The rule store.", "Source classes and validation.", "Reasoned facts.", "Use by the models.", "Access to causal effects.", "Crash-derived inputs.", "Versioning.") are bold, as the run-in labels of the surrounding sections are.
  - R25 to R31 carry bold labels in normal text, as R23 and R24 do.
  - The new section 8.5 heading "Expert-Defined and System-Generated Rules" is HEADING_3, like "Deferred application setup".
  - The new Phase 2 bullet sits in the same bulleted list as the Stage 6 bullet.
  - Appendix A.6's new rule 6 sits in the same numbered list as rule 5, with a bold label like rule 4's.
  - The bold words of F1a ("symbolic reasoning", "neural prediction"), F1c, F4, F5b, F9a and Gate 2 kept their bold.
- One note on a style that was already there. In appendix A.6, rule 5's label "Single source of truth." is not bold in v21 either, while rules 4 and 6 are. The patch did not cause this.

## 4. The Build-Chat Prompt

### 4.1 Task Steps Against the Design and the Register

**CONFIRMED in substance, with three DISCREPANCIES.**
- The steps follow design sections 3 to 6 and 9 in order: criteria, Low, rules, crash-following inputs, verification, step 0, power and gate, step 1, A1 checks, stop.
- Each stated v57 decision matches the register.
- The updated verification prompt (commit 50a0a19) numbers its Part B items 1 to 6, so the build prompt's "B1 to B6" can be matched to them.
- The prompt keeps the megapatch, N9's experts, step 2 and the fingerprint roles open.

Discrepancies:
1. **Unapproved thinning procedure.** The prompt states as settled a procedure that the register does not record as approved:
   - the Low targets of the levels definition, section 2 (that document is still a "DRAFT for Evangelos's approval", and its decisions 2 and 3 have no register entry);
   - two random draws;
   - "the two effects are assumed to multiply";
   - the cap-and-rescale rule for strata;
   - "downtown is the densest 1 km cell of places".

   v52 defines Low in principle, and v56 settles recomputation and the walking fallback. The procedure is the build chat's own.
2. **Gate training.** Step 6 says step 1 "trains nothing until items B1 to B6 pass". The gate in step 8 trains the Teacher and Low networks, and the last Part B item checks the gate's result. The gate therefore has to train before every Part B item passes. The prompt should say that the gate runs are not step 1 training.

### 4.2 Job Numbers

**CONFIRMED when the prompt was written. Both numbers have since been used.**
- When the prompt was written, the last main-queue job was 616 (613 to 616 in the logs) and the last status job was s604, so 617 and s605 were the next free numbers.
- A build chat has since started work:
  - status jobs s605-cmf-count, s606-export-schema, s607-export-start-values and s608-osm-ped-tags ran between 17:15 and 17:20 UTC;
  - main-queue jobs 617-low-validate and 618-low-draws were running when I looked, at about 17:29 UTC.
- The next free numbers are now 619 and s609.
- docs/HANDOFF.md's entry of 17:35 UTC ("Nothing ran on the Mac mini. Main queue: next 617. Status lane: next s605") is out of date.
- Job 618 is building the Low draws with the thinning procedure that section 6, question 2 asks about.

### 4.3 Whether a New Chat Can Follow the Prompt Without Guessing

**DISCREPANCY.** A new chat would have to guess at four points:
- the B1 to B6 numbering;
- whether gate training counts as step 1;
- the pass-rule details of C2 to C5 (section 2.1 above);
- which v44 element applies to the gate. The v44 rule also has a "common-full must also pass" part, and the prompt does not say whether it applies.

Otherwise each step names its input files, its paths and its stopping condition.

### 4.4 AlphaEarth (Correction V3)

**CONFIRMED for the Low source and the experiments. NOT CHECKED for the Low graph itself.**
- geometis_common holds no embedding table and 0 edges in relations 102 to 104 (mlo:embeddingOf, mlo:embeddingProducedBy, mlo:poolingRule) (jobs s347 and s348).
- No experiment in the design reads AlphaEarth.
- The Low graph has not been built yet, so I could not check it.
- E7, the Teacher, must read the December 17 Teacher export, which excludes AlphaEarth (export check of December 17). It must not read database geometis, which still holds the table gkg.embedding. The prompt implies this through "a new loader that reads every table and column the export holds", but it should say so for E7.

## 5. Summary

| Group | Result |
|---|---|
| Design against its sources | Counts, relations, TLP and v21 statements: CONFIRMED. The counts are mislabeled as the Teacher export's. Two "fires on Low" marks are wrong because Low has no neighborhoods. |
| Tests | C1 computable. C2 to C5 need further choices. C6 needs an evidence standard. Four leakage paths: R5 as an input, uncross-fitted E4 trees, one hash for per-fold mined rules, absence read on thinned data. E4 and E5 need strengthening. The conformal intervals are degenerate as specified. |
| Megapatch | All 29 FINDs appear once in the live document. All 8 design items have edits. 3 missed passages. 5 decisions beyond the 3 listed choices, all now approved with the patch (v62). |
| v22 | CONFIRMED: v22 equals v21 with exactly the 29 edits, and the new headings, lists and labels match the styles around them. |
| Build-chat prompt | Steps CONFIRMED. Job numbers were right when written; a build chat has since used them (next free: 619 and s609). It states the Low thinning procedure as settled without an approval record. The gate's training order is unclear. |

## 6. Questions for Evangelos

1. **Corrections to v22 for the next megapatch.** He approved the patch (v62), and v22 is built and matches it exactly. The check still found four points for the next megapatch. Recommendation: the build chat records them now as flags against v22, as its prompt directs, and they go into the next megapatch:
   - remove or make conditional F3b's "the rules have run before embeddings are generated", which decides the question that R31 leaves open, and add section 8.2 Phase 3's "only after Stages 1–6" to R31;
   - mark F7's sentence that reasoned facts enter TLP feature augmentation as open, unless he wants that now;
   - add the rule-store version to the Configuration Snapshot dimensions of sections 6.5 and 10.9, as choice 2 says;
   - correct the citation of section 10.6.4 behind choice 1.
2. **The Low thinning procedure and targets (urgent: job 618 is building the Low draws now).** The register does not record his approval of the Low column of the levels definition, the two draws, or the multiply-and-cap rules that the prompt states as settled. Recommendation: approve them as written, with the stated assumption that real gaps also cluster by neighborhood and mapper.
3. **Rules that read neighborhoods.** Low holds no neighborhoods (city-published). Recommendation: mark both neighborhood rules "No" for Low, and redefine the entertainment district by venue density within a fixed distance, which uses uko:near and needs no neighborhood. The alternative needs his approval because it adds a source: an open boundary source, such as OpenStreetMap neighborhood polygons.
4. **Pass-rule details for C2 to C5.** These rules need margins or choices that no record fixes. Recommendation: the build chat writes one pass-rule supplement and freezes it in the test plan's change log after he approves it and before any run. The supplement should cover:
   - the interval-score margin and which C2 measures must pass;
   - the C3 margin on the difference of gaps;
   - the C4 subset margin and the empirical-Bayes reading;
   - the C5 protocol: which rules, how many units, and the margin on the mean move;
   - whether every comparison in C1 must pass.
5. **Rules that read absence.** Recommendation: rules that fire on missing data ("no marked crossing") are marked, and their results are reported separately from rules that fire on present data. Without that, part of a gain on Low comes from the thinning itself.

## 7. Fixes the Build Chat Can Make Without a Decision

- Design 2.1: label the counts as the geofence's, and cite the Teacher totals of the export specification, section 2.
- Design 2.2: correct the 0.5-threshold sentence to v21's wording, and cite the source of "stayed usable".
- Design 6.2: keep R5 out of the inputs of every crash model, as the megapatch does.
- Design 6.2: cross-fit the E4 trees within each fold, and define how relational rules become tree inputs.
- Design 3.2: freeze one mined rule set per fold, with one hash per fold.
- Design 6.2: report E5 against E1, and count the harness test only where E5 is no better than E1.
- Design 6.2: specify the conformal score (length-scaled or distribution-based), a minimum Mondrian group size, and realized coverage by group on the held-out folds.
- Design 6.2: state the limits of the N7 control on Low (speed tags without dates) and the expert-memory limit.
- Design section 5: add one source or one reason to each C6 criterion, and hash the table.
- Megapatch: add the Phase 3 sentence of section 8.2 to R31, and note that the table-row edits are applied cell by cell.
- Prompt: state that the gate runs before every Part B item passes; say which elements of v44 apply to the gate; say that E7 reads the Teacher export, not the database.
