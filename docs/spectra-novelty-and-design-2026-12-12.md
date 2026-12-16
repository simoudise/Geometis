# SPECTRA: novelty hypotheses, literature check and proposed design (December 12, 2026)

INTERNAL. Draft for Evangelos's approval. Nothing has been built or run.

Decisions this document rests on (Evangelos, December 11 and 12, 2026):
- Three models: the Teacher Model (SPECTRA trained on the San Francisco GKG), the Common Data Model (SPECTRA trained on a San Francisco graph built only from sources that the eight graded cities share), and the Distilled Model (the Common Data Model's architecture, trained to reproduce the Teacher Model's vectors).
- Hypothesis to test: the Distilled Model is more valuable than the Common Data Model.
- The Teacher Model reads the entire GKG. It excludes the fingerprint entities (the city fingerprint and the tract fingerprints).
- Test 2 trained SPECTRA on a reduced export, not on the GKG. Its result says nothing about SPECTRA on the GKG.

## 1. What the v20 architecture already says

- **v20's own novelty claim** (section 9.5.1) is the combination of six parts: multi-scale sinusoidal location encoding, Fourier shape descriptors kept as fixed sub-blocks, learned per-relation gating, a path head (reserved until observed trips exist), stakeholder projection heads, and a text head.
- **v20's input admission rule** (section 9.5.4) lets the encoder read only sources that any US geofence supplies (Tier P). Crash records, local counts, trip-derived flows and anything computed from them stay out of the encoder. They may shape the training loss through L_aux, the auxiliary crash head.
- **v20's export** (section 9.4) lists six node types and seven edge types.

Two consequences, flagged as gaps against v20:
1. The Teacher Model breaks the admission rule by design, because it reads the entire GKG, including city-only and regional sources. The rule was written for transfer. In the new design, the Common Data Model and the Distilled Model carry the transfer burden, and they still obey a version of the rule. A megapatch must record this change.
2. The section 9.4 export list is too small for the Teacher Model. An export specification covering every GKG entity type and relation replaces it (decision D0 below).

The Distilled Model also extends a principle v20 already holds: detailed data may shape the training loss but not the encoder's input where the model must transfer. L_aux applies that principle to crash counts. Distillation applies it to everything the full GKG holds.

## 2. Literature check, part by part

Method: alphaXiv searches on December 12, 2026, plus full reads of the closest papers. The check is a first pass, not a systematic review. "No direct precedent found" means this search found none, not that none exists.

| SPECTRA part | Closest published work | Verdict |
|---|---|---|
| Multi-scale sinusoidal location encoding | Space2Vec (Mai et al., ICLR 2020); CityFM uses a parameter-free sinusoidal location encoder (Balsebre et al., CIKM 2024) | Published. No novelty claim. |
| Fourier shape descriptors for polylines and polygons | Poly2Vec (Siampou et al.), Geo2Vec (Chu and Shahabi, AAAI 2026), Mai et al. 2023 on polygons | Published. No novelty claim. |
| Relation-typed, gated message passing | R-GCN, HAN, HGT; NARA (Kim et al., 2026) modulates attention by topological relation across roads, buildings and places. Lv et al. (KDD 2021) found that a properly tuned homogeneous graph attention network matches or beats most heterogeneous networks. | Published, and its benefit is in doubt. It must be tested, not claimed. |
| Contrastive road-segment embedding without trips, with distance-aware sampling | SARN (Chang et al., EDBT 2023) samples by spatial structure; Garner (Zhou et al., NeurIPS 2024) contrasts topology with street-view configuration and spatial proximity views | Partly published. Distance-band negatives alone are not a claim. |
| Form-versus-function training pairs | Common at region level: PURE (Liu et al., 2026) aligns AlphaEarth's physical view with a POI function view; multi-view region papers contrast POIs, land use and mobility. CityFM uses bus-route membership as a road "function" signal. | At street-segment level, with function measured from public activity data (taxi and bike-share flows, observed transit running times, curb rules, incident counts), this search found no direct precedent. **Candidate claim.** |
| Fixed location block kept apart from the learned block, with a leakage probe | Location recoverability has been measured in satellite embeddings (Zhang et al., 2026); no explicit split found | Weak candidate. It is an engineering choice more than a contribution. |
| Distilling a detailed city graph into a model that reads only common data | MoRAX (Wen et al., 2026): mobility-graph teacher, student reads AlphaEarth and distance only, tracts and hexagons. PURE (Liu et al., 2026): POI-aligned teacher, transfer to cities without POIs, grid cells. | Published at region level, starting from satellite embeddings. At street level, with an ontology-structured graph as teacher, this search found no direct precedent. **Candidate claim.** |
| An ontology-typed street-level graph with 138 relations | UrbanKG and UUKG (urban knowledge graphs, region level, Chinese cities) | The graph itself is a data asset, not a method claim. |

One evaluation finding changes the test design. Patel (2026) rebuilt a published crash-prediction graph network on London data and found that neither it nor the original beat a model-free ranking of segments by past crash counts over a matched number of years. Our comparisons therefore include that ranking as a baseline, and every network trains with several seeds.

## 3. Novelty hypotheses

Each hypothesis has a test that removes the part it claims. Only H1 and H2 are candidate novelty claims; H3 and H4 test design choices that v20 asserts.

- **H1. Function from public curb regulations** (reworded December 16, 2026, by Evangelos's decision). A Teacher Model trained with form-versus-function pairs, where the function view includes the curb regulations (curb zones with their policies and rules: parking, loading, no parking and no stopping, by hour and day), beats the same Teacher Model trained with two-view pairs only. A second removal test drops only the curb regulations from the function view. The earlier wording tested public activity aggregates; no activity source remains as an input (taxi flows leave with the 2024-2025 window, Bay Wheels flows are a task, and police, call, citation, 311 and camera counts enter no model). The literature check in section 2 covered function measured from activity data, not from regulations, so whether H1 still stands as a candidate novelty claim has not been checked.
- **H2. Distillation (Evangelos's hypothesis).** The Distilled Model beats the Common Data Model. Conditions, fixed before any run: "beats" means a pre-set margin on a fixed task suite, scored on San Francisco areas that neither model saw; both models share architecture, inputs and training budget, and only the Distilled Model sees the Teacher Model's vectors; the Teacher Model must first beat the Common Data Model, or the test cannot separate a failed distillation from a teacher with nothing to give; and a San Francisco result supports claims about San Francisco only.
- **H3. Typed relations.** The Teacher Model with typed, gated relations beats the same model with all relation types merged into one (v20 baseline B6). Lv et al. (2021) give a reason to expect a small or no difference.
- **H4. Location kept out of the encoder.** The fixed location block and distance-band negatives lower position leakage and improve the east-west transfer split, compared with feeding location into the encoder.

No claim is made for location encoding, shape descriptors, the text head, the stakeholder heads or the path head. They stay in the design, but none of them is new.

## 4. Proposed design

**Teacher Model.** SPECTRA as v20 section 9.5 specifies, with these changes:
- Input: the entire GKG, minus the fingerprint entities and minus the leakage exclusions already decided (crash records and crash-derived relations for the crash task; values dated inside the outcome window, per next-tasks item 7). The export specification lists every entity type and relation with "enters" or "excluded, because ...".
- Training: Phase 1 (contrastive) and Phase 3 (distance-band negatives) only. The text head, stakeholder heads, path head and L_aux stay off, so the Teacher Model learns without any task label.
- Function view: includes the curb regulations (H1, reworded December 16, 2026).

**Common Data Model.** The same SPECTRA, the same training phases and budget. Input: a San Francisco graph built by the same builder, ontology release and rules, from the sources all eight graded cities share. The source inventory comes first.

**Distilled Model.** The Common Data Model's architecture and inputs. Loss: the same contrastive loss plus a distillation term that pulls each entity's learned 256-dimension block toward the Teacher Model's learned block for the same entity. The location and shape blocks are fixed functions of geometry, so they are not distilled. The weight of the distillation term is fixed before the run.

**Comparison sets.** Every set feeds the same Poisson gradient-boosted tree head:
- the three SPECTRA models;
- the hand-chosen GKG attributes (M2) and M2 restricted to common sources;
- AlphaEarth;
- one standard graph embedding (GraphSAGE) on each graph;
- random embeddings;
- the past-crash ranking over a matched window (Patel 2026);
- optionally OSMGraphCLIP (cost unmeasured).

**Tasks.** A task's data can never be an input to any model. That rule creates a decision (D2): each activity source either feeds the function view or serves as a task, not both. A proposed split:
- inputs: taxi flows, curb rules and incident counts;
- tasks: injury crashes on segments and intersections, HPMS volume on held-out segments, held-back tract attributes (jobs, income, car ownership, mode share), and observed transit running times;
- Bay Wheels flows: either an input or a task; Evangelos decides.

Decided by Evangelos, December 16, 2026: Bay Wheels flows are a task; police, call, citation, 311 and camera counts enter no model; taxi flows leave with the 2024-2025 outcome window. Curb rules are the only input from this list.

**Evaluation.**
- Spatial folds: each model is retrained in every fold.
- Seeds: five per network.
- Minimum gain: set before the run.
- Co-primary measure: top-10% crash capture.
- Transfer: the east-west split.
- Leakage: probes for position.

**Compute.** No estimate yet. The GKG holds about 96.6 million edges against the small Test 2 export. A timing run on a sample comes before any full run. If the Mac mini cannot hold the full graph, Claude reports that and proposes Google Cloud for this public-data work rather than shrinking the graph.

## 5. What the same work gives the Waymo proposal, the TomTom evaluation and a possible SFMTA request

**Waymo (if Waymo asks for a full proposal).**
- Waymo wants safety results in New York, and New York has no detailed GKG. The Distilled Model is the mechanism that would carry San Francisco's detail into New York through New York's common-source graph.
- The common-source inventory for the eight graded cities is the same work a New York build needs. NYPD collision records and C2SMART's New York data would add labels and checks there.
- On December 1 Evangelos chose to leave SPECTRA out of the Waymo study. A passing H2 result would give a documented reason to put it back; a failing one confirms the choice.
- The San Francisco GKG already holds Waymo's CPUC collision counts by tract and the NHTSA and DMV automated-vehicle crash records. Explaining crash differences down to road segments is the gap Waymo's own papers name.
- The past-crash baseline and multi-seed reporting are the practices a transportation journal reviewer will expect. Waymo's goal is a paper in such a journal.

**TomTom evaluation.**
- TomTom described embeddings trained in New York and tested in Las Vegas, built from map tiles.
- AlphaEarth is our closest stand-in for tile embeddings. The comparison set measures, in one test on the same streets and tasks, how tile embeddings, the detailed graph and the Distilled Model compare.
- H2 is our version of TomTom's transfer claim. It would give Synapse its own numbers to set beside TomTom's once an NDA allows a direct comparison.
- Nobody outside TomTom has checked their Las Vegas result, and we cannot test their model.

**A possible SFMTA request.**
- The SFMTA has asked only for a description of GeoMetis. No request exists yet.
- The Teacher Model and the full GKG answer San Francisco questions directly: which streets rank highest for injury risk (scored by top-10% crash capture), and which street attributes explain the ranking.
- Idea 3's reasoning tests (explanation and what-if questions) are the part a planner uses.
- Before anything leaves Synapse, three licence items apply:
  - ODbL for any output derived from OpenStreetMap, which Evangelos deferred until work goes beyond Synapse;
  - Bay Wheels data, licensed for non-commercial publication only;
  - the required "data provided by 511.org" attribution.

## 6. Decisions for Evangelos

**Decided (Evangelos, December 12, 2026): D0 to D6 all APPROVED.** Additions:
- D1: generate and apply the megapatch, producing GeoMetis Architecture v21. v21 also names factor 18 (walking comfort, without its scoring method), records the weather source change (ISD to GHCNh) and records the dropped derived attributes (modeled traffic volume, low-stress connectivity) with their reasons.
- D4: OSMGraphCLIP is included in the comparison sets.
- D5: H2 is offered in addition to the Waymo-proposal hypothesis that fingerprint distance between two cities governs how well knowledge transfers between them. H2 tests whether anything useful transfers; the fingerprint-distance hypothesis predicts how well the Distilled Model transfers to a given city, and needs crash records in at least three target cities. Excluding the fingerprint from the Teacher Model keeps that test from being circular.

The original wording of each decision follows.

- **D0.** Approve the export specification for the Teacher Model (next deliverable; nothing is excluded without a stated reason).
- **D1.** Approve the Teacher Model's departure from the v20 admission rule, to be recorded in a megapatch.
- **D2.** Approve the split of activity sources between the function view (inputs) and the task suite.
- **D3.** Keep L_aux off in the Teacher Model, so that it learns without task labels.
- **D4.** Approve the comparison sets, including the past-crash baseline; decide on OSMGraphCLIP.
- **D5.** Approve H1 to H4 as the hypotheses, and the rule that only H1 and H2 are presented as candidate novelty claims.
- **D6.** Lift the November 19 stop on SPECTRA training for this design.

## Sources

- GeoMetis Architecture v20 (Google Doc), sections 9.4, 9.5 and 9.9.
- Balsebre, P., Huang, W., Cong, G., and Li, Y. (2024). City Foundation Models for Learning General Purpose Representations from OpenStreetMap. CIKM 2024. arXiv 2310.00583.
- Chang, Y., Tanin, E., Cao, X., and Qi, J. (2023). Spatial Structure-Aware Road Network Embedding via Graph Contrastive Learning (SARN). EDBT 2023, 144-156.
- Kim, J., Mai, G., Zhao, L., Shafique, K., and Chiang, Y.-Y. (2026). NARA: Anchor-Conditioned Representation Learning for Heterogeneous Vector Geoentities. arXiv 2605.12276 (preprint).
- Liu, J., Wang, X., Dong, G., et al. (2026). Urban functional knowledge transfer through global representations amid uneven data (PURE). arXiv 2611.01327 (preprint).
- Lv, Q., Ding, M., et al. (2021). Are we really making much progress? Revisiting, benchmarking, and refining heterogeneous graph neural networks. KDD 2021.
- Mai, G., et al. (2020). Multi-Scale Representation Learning for Spatial Feature Distributions using Grid Cells (Space2Vec). ICLR 2020.
- Patel, M. (2026). Replication Failure and Trivial Baselines in Road-Level Crash Prediction. arXiv 2609.35917 (preprint).
- Wen, Y., Zhou, Y., Cai, J., and Kirkley, A. (2026). MoRAX: Mobility-based Representation Augmentation for Geospatial Foundation Models. arXiv 2608.17848 (preprint).
- Zhang, P., et al. (2026). Recoverable Geographic Location Information in Earth-Observation Embeddings. arXiv 2609.29151 (preprint).
- Zhou, H., Huang, W., Chen, Y., He, T., Cong, G., and Ong, Y.-S. (2024). Road Network Representation Learning with the Third Law of Geography (Garner). NeurIPS 2024. arXiv 2406.04038.
- Cited from summaries or other papers, not read in full here: Poly2Vec (Siampou et al.), Geo2Vec (Chu and Shahabi, AAAI 2026), Mai et al. 2023 on polygons, UrbanKG and UUKG, R-GCN, HAN, HGT.

---
*Synapse Partners, LLC — Confidential and Proprietary*
