# GeoMetis Architecture — Megapatch v21 to v22 (F1–F10): The Reasoning Layer

Base document: GeoMetis Architecture v21 (Google Doc 19eEP6Jhhv9znzav0hVDtSucUwny1DrWtZeH6fEHi6TU, Drive folder GEOMETIS ARCHITECTURE). Every FIND block below was copied from that document's text on December 27, 2026. A script confirmed that each FIND appears exactly once.
Scope: the architecture changes that the approved neurosymbolic design requires (docs/neurosymbolic-design-2026-12-26.md, revision 4, section 9; register v58 to v61).
Produces: v22 once folded in. No version string inside the body changes.
Review: a devil's-advocate agent reviewed the first draft, and its findings are applied.
Status: APPROVED by Evangelos on December 27, 2026 (register v62), with its three choices, and APPLIED the same day. Architecture v22 is the Google Doc 1CfIZ7tCQfZBCLI6FHqjKXYXr0NaiXj-3PD3MwgzSpwU, a copy of v21 with these edits. A script confirmed that v22's text equals v21's text with exactly these edits. The body's version line was not changed, as the conventions require.

## Choices This Patch Makes That the Design Does Not

The approved design does not settle three points. Evangelos should confirm or change each before fold-in:
1. **Where reasoned facts live.** Reasoned facts about road segments, intersections, places, spaces and stops are stored in Subgraph 1 (Road Network), which already holds derived safety scores. They are stored twice, as the TLP stores trip labels (Section 10.6.4): as reified mlo:LabelAssignment records, and as direct properties on the entity for query speed.
2. **Where the rule store lives.** The rule store is a versioned set of rule files. Its version is recorded in the GKG network version manifest and in each Configuration Snapshot, and the files are held with the other configuration artifacts in object storage.
3. **The Reasoning Layer's place.** The Reasoning Layer is a Knowledge Foundation component, beside the Knowledge Builder and the GKG Updater. Its rules run as Knowledge Builder Stage 6A, the Reasoning Pass, and the GKG Updater reruns them.

The rules' compile target in production stays open (R29). The San Francisco reference build compiles rules to SQL views on the Mac mini (design decision N5).

## How to Apply

Locate each FIND passage by a distinctive phrase and replace it with the REPLACE text. Minor differences in whitespace, smart quotes or escaped characters between the text extract and the live document do not matter. Edits F1, F2, F3, F5, F8 and F9 each touch several places, so they are split into lettered sub-edits with their section named. Outside Section 9.3, the patch always writes "Knowledge Builder Stage 6A", because Section 10 numbers TLP stages 1 to 6. The decisions behind F1 to F9 are settled (register v58 to v61), apart from the three choices above. F10 adds open questions to Section 9.9 and resolves none of them.

## F1 — Evangelos's Definition, the Four Roles of Reasoning and the Three Kinds of Answer (settled — propagate)

### F1a — Section 1.1, second paragraph
Rationale: Section 1.1 names the symbolic and neural parts but not how they combine. Evangelos defined that combination on December 26 (register v58), named the four roles of reasoning (v60) and the three kinds of answer (v61).

FIND:
> As a neurosymbolic system, GeoMetis incorporates **symbolic reasoning**, implemented through a Geospatial Knowledge Graph (GKG), and **neural prediction**, implemented through a family of discriminative and generative AI models.

REPLACE:
> As a neurosymbolic system, GeoMetis incorporates **symbolic reasoning**, implemented through a Geospatial Knowledge Graph (GKG) and the rules that reason over it, and **neural prediction**, implemented through a family of discriminative and generative AI models. The symbolic part performs the reasoning, the neural part performs the prediction, and the prediction capitalizes on the reasoning's efforts. Reasoning can make a prediction possible where data or labels are missing, reach a given accuracy with fewer local labels, improve a prediction's accuracy, and narrow its prediction intervals while naming the rules behind each prediction. Depending on the problem, the System's answer comes from the GKG alone, from a prediction alone, or from a combination of the two.

### F1b — Section 1.1, third paragraph
Rationale: The paragraph says the GKG supports logical inference, and v21 names no component that performs it.

FIND:
> The GKG supports formal semantic queries, causal reasoning, and logical inference.

REPLACE:
> The GKG supports formal semantic queries, causal reasoning, and logical inference. The Reasoning Layer performs the inference: validated rules draw conclusions over the GKG and write them back as reasoned facts (Section 9.3, Stage 6A).

### F1c — Section 3.5, "Neurosymbolic integration" principle
Rationale: The principle describes the two parts as constraining and enriching each other, which stops short of Evangelos's definition.

FIND:
> **Neurosymbolic integration.** The GKG and the AI models are not independent components that happen to coexist. The GKG provides the structured, causally grounded knowledge that constrains and verifies the models' outputs. The models provide the learned pattern recognition that populates and enriches the GKG. Every significant architectural decision in the platform reflects this integration.

REPLACE:
> **Neurosymbolic integration.** The GKG and the AI models are not independent components that happen to coexist. The symbolic part performs the reasoning: rules over the GKG's entities and relations draw conclusions, and each conclusion carries its rule, its source and its confidence. The neural part performs the prediction, and the prediction capitalizes on the reasoning's efforts. The models use the reasoning's conclusions in five ways: as inputs, as a training signal, as stand-ins for data a geofence lacks, as labels where measured outcomes are missing, and as a basis for calibrating prediction intervals (Section 9.3, Stage 6A). The GKG also constrains and verifies the models' outputs, and the models populate and enrich the GKG. Depending on the problem, an answer comes from the GKG alone, from a prediction alone, or from both, and the Orchestrator's task decomposition (Section 7.3) assigns each task to the agent that fits. Every significant architectural decision in the platform reflects this integration.

## F2 — Section 3.2, the Knowledge Foundation and Agent and Reasoning Layers (settled — propagate; placement is choice 3)

### F2a — Section 3.2, Knowledge Foundation layer
Rationale: The design adds a Reasoning Layer component, which belongs with the pipelines that build and maintain the GKG.

FIND:
> The GKG is built and maintained by two platform pipelines: the Knowledge Builder, which runs during Setup Mode, and the GKG Updater, which runs during Learning Mode.

REPLACE:
> The GKG is built and maintained by two platform pipelines: the Knowledge Builder, which runs during Setup Mode, and the GKG Updater, which runs during Learning Mode. The Reasoning Layer belongs to this layer. It holds the rule store and the expert validation workflow, and its rules run as Knowledge Builder Stage 6A, the Reasoning Pass, which writes reasoned facts into the GKG (Section 9.3).

### F2b — Section 3.2, Agent and Reasoning layer
Rationale: The GKG Reasoner Agent retrieves reasoned facts, and the layer description should say so.

FIND:
> The GKG Reasoner Agent constructs programmatic nGQL queries dynamically from task-level constraints encoded in the Task Description Language (TDL).

REPLACE:
> The GKG Reasoner Agent constructs programmatic nGQL queries dynamically from task-level constraints encoded in the Task Description Language (TDL), and it retrieves reasoned facts (Knowledge Builder Stage 6A) as it retrieves any other GKG property.

## F3 — The Reasoning Pass as a Knowledge Builder Stage (settled — propagate)

### F3a — Section 9.3, new Stage 6A after Stage 6
Rationale: Stage 5 computes a fixed list of derived attributes. No stage applies rules across entity types, records each conclusion's source and confidence, or supports expert-validated rules. Stage 6A runs after Stages 5 and 6 so that rules can read the computed analytics and the network measures.

FIND:
> Macroscopic flow parameters (Huff exponent, decay beta) are governed by mlo:SimulationParameter per the TKO v8.3 delegation of macroscopic concerns to MLO; the UNA pass reads them from MLO rather than hardcoding them.

REPLACE:
> Macroscopic flow parameters (Huff exponent, decay beta) are governed by mlo:SimulationParameter per the TKO v8.3 delegation of macroscopic concerns to MLO; the UNA pass reads them from MLO rather than hardcoding them.
>
> ### Stage 6A: Reasoning Pass
>
> The Reasoning Pass applies the Reasoning Layer's rule store to the GKG after Stages 5 and 6 and writes each rule's conclusions back into the graph as reasoned facts.
>
> **The rule store.** A rule may read any entity type and the relations among them: road segments and intersections, places and buildings, common spaces, transit stops and routes, curb zones and their policies, and populations. For example, a rule may conclude that a school whose frontage street has no marked crossing exposes children to crossing risk at arrival and dismissal times. Each rule records its identifier, its version, its source citation, the ontology terms it reads, the term it writes, the type of risk or decision it concerns, and its source class. Rules are written as SPARQL CONSTRUCT statements and compiled to queries over the substrate that holds the GKG (R29). Rules about events, such as congestion near a venue during its events, need event schedules, which the GKG does not yet hold (R26).
>
> **Source classes and validation.** A rule belongs to one of three source classes:
> 1. Codified rules come from published standards and research, such as the Highway Safety Manual, the FHWA crash modification factor clearinghouse, the MUTCD and state vehicle codes.
> 2. Expert-defined rules state knowledge that no public source states. Domain experts write them, with the reasoning behind each (R30).
> 3. System-generated rules are candidates that the System mines from the GKG and the training data, inside the training folds only. A candidate becomes a rule only after an expert accepts it and it holds on validation data inside the training area.
>
> An expert reviews every expert-defined and system-generated rule against its text, its inputs, and a sample of the entities where it fires, shown without outcomes. The review follows the same expert-curation path as the Causal Effect Library (Section 8.5) and the latent links that the PSEM surfaces (Section 7.7). A rule enters the store only in a validated state, and the store's version is frozen before any evaluation reads held-out results.
>
> **Reasoned facts.** Each conclusion is stored in Subgraph 1 twice, as the TLP stores trip labels (Section 10.6.4): as a reified mlo:LabelAssignment record and as a direct property on the entity. The record carries the value, the confidence, the inputs that produced it, the rule identifier, the rule's source class and the rule's version. Reasoned facts come in five kinds:
> - risk conditions, which link a combination of conditions to a named type of risk;
> - functional roles, which state the job a street, place, space or stop does;
> - inferred values, which fill attributes that the geofence's data does not map;
> - applicability records, which state the city types in which a rule was calibrated (no model reads them);
> - reasoned labels, which give an outcome label to entities that have no measured outcome.
>
> **Use by the models.** Models use reasoned facts in five ways: as inputs, as a rule-based training signal, as stand-ins for missing attributes, as labels where measured labels are scarce, and as a basis for calibrating prediction intervals by the strength of rule support. A reasoned label never enters as an input to a model that predicts the same outcome. A rule whose inputs a geofence lacks does not fire there, so the Reasoning Pass records which rules fired in each geofence.
>
> **Access to causal effects.** Rules that use crash modification factors read them through the Causal Query Agent (Section 5.4.3), which stays the only access path to Subgraph 3.
>
> **Crash-derived inputs.** No rule reads crash records. Rules that read attributes that follow past crashes (countermeasures, speed limits lowered on high-injury corridors, signals warranted by crash history) are marked, so that crash-prediction training can exclude them.
>
> **Versioning.** The Reasoning Pass records the rule-store version and each reasoned fact's rule version in the GKG network version manifest, as Stage 5 does for its analytics.

### F3b — Section 9.3, dependency-order sentence
Rationale: The sentence lists the build order, and rules must appear in it.

FIND:
> ontologies are validated before the graph is built; the road network is built before analytics that depend on it; analytics are complete before embeddings are generated;

REPLACE:
> ontologies are validated before the graph is built; the road network is built before analytics that depend on it; analytics are complete before the Reasoning Pass applies the rules (Stage 6A); the rules have run before embeddings are generated;

### F3c — Section 8.2, Phase 2 (GKG Construction), opening sentence
Rationale: Phase 2 invokes the build stages, and the sentence must include the new stage.

FIND:
> Invoke Stages 1 through 6 of the Knowledge Builder (Section 9.3) to build the GKG structure and its analytics. In dependency order:

REPLACE:
> Invoke Stages 1 through 6 and Stage 6A of the Knowledge Builder (Section 9.3) to build the GKG structure, its analytics and its reasoned facts. In dependency order:

### F3d — Section 8.2, Phase 2, stage list
Rationale: The stage list must name the new stage.

FIND:
> - The Urban Network Analysis pass (Stage 6).

REPLACE:
> - The Urban Network Analysis pass (Stage 6).
> - The Reasoning Pass, which writes reasoned facts from the validated rule store (Knowledge Builder Stage 6A).

### F3e — Section 8.2, Phase Summary table, Phase 2 row
Rationale: The table states what Phase 2 produces and when it passes.

FIND:
> | 2 GKG Construction | Section 9.3 Stages 1–6 | GKG structure and analytics | Stages 1–6 complete; analytics versioned |

REPLACE:
> | 2 GKG Construction | Section 9.3 Stages 1–6 and 6A | GKG structure, analytics and reasoned facts | Stages 1–6 and 6A complete; analytics and rule store versioned |

### F3f — Section 8.2, Gate 2
Rationale: Gate 2 checks that the build stages are complete, and it must cover the new stage and its rule-store version.

FIND:
> **Gate 2:** Stages 1–6 complete. Every contracted analytics column carries its producing-stage version in the manifest (Appendix A.6).

REPLACE:
> **Gate 2:** Stages 1–6 and 6A complete. Every contracted analytics column carries its producing-stage version in the manifest, and every reasoned fact carries its rule-store version (Appendix A.6).

### F3g — Section 8.2, Phase 0, schema emission
Rationale: The schema generator must admit the direct properties of reasoned facts (F6).

FIND:
> Runs the schema generator over the five ontology files plus the contracted analytics manifest in Appendix A.

REPLACE:
> Runs the schema generator over the five ontology files, the contracted analytics manifest in Appendix A and the rule store's declared output terms (Section 9.3, Stage 6A).

### F3h — Section 8.3, manifest contents
Rationale: The manifest must record the rule-store version, as it records analytics versions.

FIND:
> - The GKG network version and, per Appendix A.6, the producing-stage version of every contracted analytics column (Phases 2 and 4).

REPLACE:
> - The GKG network version and, per Appendix A.6, the producing-stage version of every contracted analytics column and the rule-store version of the Reasoning Pass (Phases 2 and 4).

### F3i — Section 8.4, exit criteria
Rationale: The exit criteria list the build stages.

FIND:
> - The GKG is built through Stages 1–6 and activated through Stage 8, meeting the configured coverage thresholds (Phases 2 and 4).

REPLACE:
> - The GKG is built through Stages 1–6 and 6A and activated through Stage 8, meeting the configured coverage thresholds (Phases 2 and 4).

### F3j — Section 8.5, rules after Setup
Rationale: Only codified rules exist at Setup. Expert-defined and system-generated rules arrive after Setup through curation, as the Causal Effect Library does.

FIND:
> ### Deferred application setup

REPLACE:
> ### Expert-Defined and System-Generated Rules
>
> Setup runs the Reasoning Pass with codified rules only, because expert-defined and system-generated rules need experts to write or accept them. Those rules join the rule store after Setup, through the same expert-curation path as the Causal Effect Library. Each addition creates a new rule-store version, and the GKG Updater reruns the Reasoning Pass for the new rules (Section 9.6).
>
> ### Deferred application setup

### F3k — Section 9.3, Stage 8, schema conformance
Rationale: Stage 8 checks that every materialized property is in the schema, and reasoned facts are materialized properties.

FIND:
> schema conformance (every materialized property is in the generated schema or Appendix A),

REPLACE:
> schema conformance (every materialized property is in the generated schema, Appendix A, or the rule store's declared output terms),

## F4 — Section 5.4.1, GKG Reasoner Agent Output (settled — propagate)
Rationale: The agent's output list does not mention reasoned facts or their provenance.

FIND:
> **Output.** Typed entity results conforming to the output schema specified in the TDL package. Results may include road segment profiles, intersection risk distributions, POI sets, causal effect instances, or trip history records, depending on the query.

REPLACE:
> **Output.** Typed entity results conforming to the output schema specified in the TDL package. Results may include road segment profiles, intersection risk distributions, POI sets, causal effect instances, trip history records, or reasoned facts with their rule, source class and confidence (Knowledge Builder Stage 6A), depending on the query. The agent reads reasoned facts; only the Reasoning Pass writes them.

## F5 — Causal Query Agent Consumers (settled — propagate)

### F5a — Section 5.4.3, field table
Rationale: The Reasoning Pass reads crash modification factors, and the table lists the Intervention Simulator Agents as the only consumers.

FIND:
> | \*\*Consumers\*\* | Intervention Simulator Agents only (TP and FM applications) |

REPLACE:
> | \*\*Consumers\*\* | Intervention Simulator Agents (TP and FM applications) and the Reasoning Pass (Knowledge Builder Stage 6A) |

### F5b — Section 5.4.3, key constraint
Rationale: The constraint must name the new consumer while keeping the single access path.

FIND:
> **Key constraint.** The Causal Query Agent is the only sanctioned access path to Subgraph 3. No other agent queries the Causal Effect Library directly. This access control ensures that causal reasoning is mediated through a single auditable interface.

REPLACE:
> **Key constraint.** The Causal Query Agent is the only sanctioned access path to Subgraph 3. No other agent or pipeline stage queries the Causal Effect Library directly; the Reasoning Pass reads crash modification factors through this agent. This access control ensures that causal reasoning is mediated through a single auditable interface.

### F5c — Section 9.7, query interfaces, item 3
Rationale: The query-interface summary names the Causal Query Agent's consumers.

FIND:
> provides controlled access to the Causal Effect Library (Subgraph 3) for the Intervention Simulator agents.

REPLACE:
> provides controlled access to the Causal Effect Library (Subgraph 3) for the Intervention Simulator agents and the Reasoning Pass (Knowledge Builder Stage 6A).

## F6 — Appendix A.6, Rule 5 and a New Rule 6 (settled — propagate; storage is choice 1)
Rationale: Rule 5 fails the build for any column that is neither a FORMAL ontology property nor a CONTRACTED entry, which would reject the direct properties of reasoned facts.

FIND:
> 5.  Single source of truth. This appendix, together with the five ontology files, is the complete input to the schema generator. No GKG column may exist that is neither a FORMAL ontology property nor a CONTRACTED entry here; Stage 8 (Validation and Activation) fails the build if it finds one.

REPLACE:
> 5.  Single source of truth. This appendix, together with the five ontology files and the rule store's declared output terms (Section 9.3, Stage 6A), is the complete input to the schema generator. No GKG column may exist that is neither a FORMAL ontology property, nor a CONTRACTED entry here, nor a declared output term of a validated rule; Stage 8 (Validation and Activation) fails the build if it finds one.
> 6.  Reasoned facts. A reasoned fact is stored as a reified mlo:LabelAssignment record and as a direct property on its entity (Section 9.3, Stage 6A). The direct property's column is emitted from the rule's declared output term. Once the ontology release of R25 declares that term, the column becomes a FORMAL property. Each reasoned fact records the rule-store version in the GKG network version manifest, as rule 3 requires of CONTRACTED columns.

## F7 — Section 10.6.2, Label Generation Mechanisms (settled — propagate)
Rationale: The TLP's rules-based mechanism is the System's existing case of reasoning that produces labels, and the Reasoning Pass extends it from trips to other entities.

FIND:
> Labels are generated by three mechanisms.

REPLACE:
> Labels are generated by three mechanisms. The rules-based mechanism, and the same mlo:LabelAssignment record, also serve the Reasoning Pass (Knowledge Builder Stage 6A), which applies rules to road segments, intersections, places, spaces and stops rather than to trips. Reasoned facts about those entities enter Stage 3 feature augmentation like any other GKG property, except that a reasoned label never enters as a feature of a model that predicts the same outcome.

## F8 — Section 9.6, GKG Updater (settled — propagate)

### F8a — Section 9.6, item 1
Rationale: The Updater ingests new data through the build stages, and the rules must rerun on it.

FIND:
> through the same Stage 1–6 logic,

REPLACE:
> through the same Stage 1–6 and Stage 6A logic,

### F8b — Section 9.6, item 3
Rationale: The Updater recomputes Stage 5 analytics when inputs change, but nothing reruns the rules.

FIND:
> 3.  Recomputes the analytics properties of Stage 5 whose inputs changed;

REPLACE:
> 3.  Recomputes the analytics properties of Stage 5 whose inputs changed, and reruns the Stage 6A Reasoning Pass for the rules whose inputs or versions changed;

## F9 — Subgraph 1 Holds Reasoned Facts (choice 1 — propagate)

### F9a — Section 1.5, subgraph list
Rationale: The subgraph list names Subgraph 1's contents.

FIND:
> 1.  **Road network**: road segments, intersection nodes, points of interest, transit infrastructure, segment safety scores, compound weather-condition risk maps, truck routing constraints, truck parking facilities, and cargo theft hotspot zones.

REPLACE:
> 1.  **Road network**: road segments, intersection nodes, points of interest, transit infrastructure, segment safety scores, compound weather-condition risk maps, truck routing constraints, truck parking facilities, cargo theft hotspot zones, and the reasoned facts that the Reasoning Pass writes about these entities.

### F9b — Section 9.1, subgraph table, row 1
Rationale: The table names Subgraph 1's contents.

FIND:
> truck parking, cargo theft hotspot zones | UKO v15.5 | NebulaGraph

REPLACE:
> truck parking, cargo theft hotspot zones, reasoned facts (Section 9.3, Stage 6A) | UKO v15.5 | NebulaGraph

### F9c — Section 4.10, storage summary, NebulaGraph row
Rationale: The storage summary must name where reasoned facts live.

FIND:
> | NebulaGraph | GKG Subgraphs 1–4 (stable, persistent); Labeled trips and archived dispatched trips |

REPLACE:
> | NebulaGraph | GKG Subgraphs 1–4 (stable, persistent), including reasoned facts and their mlo:LabelAssignment records in Subgraph 1; Labeled trips and archived dispatched trips |

### F9d — Section 4.10, storage summary, object storage row
Rationale: The rule store is a configuration artifact (choice 2).

FIND:
> moved to cold storage after labeling); Model artifacts and configuration snapshots |

REPLACE:
> moved to cold storage after labeling); Model artifacts and configuration snapshots; the versioned rule store of the Reasoning Layer |

## F10 — Section 9.9, New Flagged Issues (open — record, do not resolve)

Insert the following entries after the R24 entry, which ends Section 9.9.

FIND:
> **R24. Starting values (open).** The block weights, the batch size and the drop rates of missing-source augmentation have no starting values.

REPLACE:
> **R24. Starting values (open).** The block weights, the batch size and the drop rates of missing-source augmentation have no starting values.
>
> **R25. Ontology terms for reasoned facts (settled; release pending).** Reasoned facts need MLO terms for the rule identifier and source class, and REO terms for risk conditions and functional roles. No ontology in the 2026-12-09 release holds rules that write new facts about streets, places or spaces. TKO's class restrictions classify trips, and MLO's label definitions are text. The terms arrive as an ontology release for approval, as design decision N5 requires.
>
> **R26. Event schedules for planning (open).** The Event Layer (Subgraph 5) is ephemeral and serves only the Fleet Dispatcher (Section 9.1). Rules about events, such as congestion near a venue during its events, need event schedules as a lasting source for planning tasks. Public venue schedules are approved for one San Francisco evaluation only (register v61). Whether the System adds a lasting event-schedule source, and in which subgraph, is open.
>
> **R27. The city fingerprint across the three kinds of answer (open).** The fingerprint's role has been studied for predictions only: fingerprint distance from a data-rich city would set the confidence of a model applied in another city. Its role in answers from the GKG alone and in combined answers is undefined. Candidate roles: the fingerprint selects the rules whose applicability records match the target city's type, and the city's data level shows which GKG answers its data can support. These candidates are untested.
>
> **R28. Access to Subgraph 3 (open; pre-existing).** Section 5.4.1 lists Subgraphs 1–4, including causal effect instances, as the GKG Reasoner Agent's query target, while Section 5.4.3 makes the Causal Query Agent the only sanctioned access path to Subgraph 3. The two statements need one reading.
>
> **R29. Compile target for rules (open).** Rules are stored as SPARQL CONSTRUCT statements. The San Francisco reference build holds the GKG in PostgreSQL and compiles the rules to SQL views. NebulaGraph has no SPARQL support, so the production target needs either a SPARQL-to-nGQL compiler or rules written directly in nGQL.
>
> **R30. The experts who validate rules (open).** No experts are yet named to write expert-defined rules or to accept system-generated ones. Until they are named, the Reasoning Pass runs codified rules only (Section 8.5).
>
> **R31. Reasoned facts in the SPECTRA export (open).** If reasoned facts enter the graph as typed nodes and edges, the graph export of Section 9.4 and the ordering statement of Stage 7 ("only after Stages 1–6") need a matching change. SPECTRA training stopped on December 23, 2026, so this change waits for a decision to resume it.

## Coordination Checklist (verify after folding)

- **F1:** Sections 1.1, 3.5 and 7.3 — the three kinds of answer appear in 1.1 and 3.5, and Section 7.3's assignment of tasks to agents still matches.
- **F2/F3:** Section 3.2 (Knowledge Foundation) ↔ Section 9.3 Stage 6A ↔ Section 9.1 lifecycle ownership — 9.1 names the Knowledge Builder and the GKG Updater as the pipelines that build and maintain the GKG; Stage 6A is part of the Knowledge Builder, so 9.1 still holds.
- **F3/F5:** Section 9.3 Stage 6A ↔ Sections 5.4.3, 9.7, 4.6 and 8.5 — the Causal Effect Library is still populated only by expert curation, and the Reasoning Pass only reads it.
- **F3/F6:** Section 9.3 Stage 6A ↔ Appendix A.6 rules 3, 5 and 6 ↔ Section 8.2 Phase 0 (F3g), Gate 2 (F3f) and Stage 8 (F3k) — all name the rule store's output terms or version.
- **F3/F7:** Section 9.3 Stage 6A ↔ Sections 10.6.1, 10.6.2 and 10.6.4 — reasoned facts and trip labels share the mlo:LabelAssignment record and its confidence rules.
- **F3/F8:** Section 9.3 Stage 6A ↔ Section 9.6 — the Updater reruns the rules whose inputs or versions changed and records the rule-store version.
- **F9:** Sections 1.5, 9.1 and 4.10 — all three place reasoned facts in Subgraph 1.

## Resolution Record

Section 9.9 holds the corpus's flagged issues, and this megapatch resolves none of its earlier entries, so no entry is converted to a resolution log. The settled changes F1 to F9 come from the approved design (register v58 to v61), not from flags in Section 9.9.

## Out of Scope

- The ontology version tables in Sections 1.5 and 9.1 and the exit criteria of Section 8.4 still name older versions (for example UKO v15.5). The current release is 2026-12-09 (UKO 15.16.1, TKO 8.7.3, MLO 1.12.0, REO 1.8.17, FKO 1.2.16). Updating them belongs with the ontology release of R25.
- SPECTRA's sections (9.4, 9.5) and Stage 7 still describe a model whose training stopped on December 23 (register v35). This patch leaves them unchanged (R31).
- Section 4.6 describes the GKG in general terms and needs no change.
- The test design itself (experiments, pass rules, decision classes) lives in docs/neurosymbolic-design-2026-12-26.md and the test plan, not in the architecture.

---
*Synapse Partners, LLC — Confidential and Proprietary*
