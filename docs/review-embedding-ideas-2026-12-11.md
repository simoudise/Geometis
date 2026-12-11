# Review of Evangelos's three embedding ideas (December 11, 2026)

INTERNAL. Draft for Evangelos. Inputs read: the next-tasks memo (docs/next-tasks-2026-12-08.md), the papers memo (docs/papers-exoc2t-osmgraphclip-2026-12-10.md), the Drive note "Geospatial Embedding", the test plan with the Test 1 and Test 2 results, and the December 7 tile-embedding baseline. Nothing was computed for this review.

## 1. What the evidence says today

- **Test 2 (November 20) did not test SPECTRA on the GKG.** Claude trained SPECTRA on a reduced export that Claude designed without Evangelos's approval: six node types (road segments, intersections, places, pedestrian edges, transit stops, tracts) with a few attributes each, no geometry, and no buildings or land use. The full GKG now holds 138 relations and about 96.6 million edges built on five coordinated ontologies. Evangelos concluded on November 23 that Test 2 was not performed properly. Its result (S-pub worse than hand-built features in every fold) describes that reduced export only. It is not evidence about SPECTRA on the GKG, which has never been trained.
- **December 7 baseline.** Hand-chosen GKG attributes (M2) explained 0.417 of crash deviance against 0.372 for AlphaEarth tile embeddings (M1). M2 beat M1 in all five folds (an exploratory comparison). M2 put 40.1 percent of crashes in its top 10 percent of segments against 31.3 percent for M1. Trained on the east half of the city and tested on the west, M2 found 36.6 percent against 23.4 percent. Once the GKG attributes were in the model, AlphaEarth added nothing consistent.
- **Test 1.** The ontology as language-model input failed. The written data description helped constrained questions by about 30 points, mostly on Evangelos's own templates.

The evidence so far favors the content of the detailed graph. Whether SPECTRA embeddings learned from that full graph carry the same advantage is untested; idea 1 is the first test of it.

## 2. Idea 1: SPECTRA embeddings without trips beat standard embeddings

**The premise is untested, because SPECTRA has never been trained on the GKG.** The test must use the entire GKG: every entity type and relation, including the curbs, incident counts, comfort values, HPMS volumes, observed transit running times, 218,353 taxi flows between tracts and 205,950 Bay Wheels flows. Restarting SPECTRA training needs your decision, because you stopped it on November 19.

**The export from the GKG to SPECTRA is the step where Test 2 went wrong, so Evangelos approves it before any code runs.** No export from the full GKG to a training format exists yet. Claude will write an export specification that lists every entity type and relation in the GKG with one of two marks: enters the encoder, or is excluded for a named reason. The only reasons Claude will propose are leakage rules already decided (crash records and crash-derived relations for the crash task; values dated inside the outcome window). Nothing else is dropped or summarized without Evangelos's approval. The specification also states the memory and time the Mac mini needs; if the full graph does not fit, Claude reports that and proposes options (GCP, which the public-data compute rule allows) rather than shrinking the graph.

**The comparison must include the hand-chosen attributes (M2), not only standard embeddings.** If SPECTRA beats other embeddings but loses to M2, a reviewer or a buyer will conclude that a table of attributes does the job. The arms I recommend, all on the time-cut graph of next-tasks item 7:
1. M2 (hand-chosen GKG attributes) and M2 restricted to data every US city has (next-tasks item 9).
2. AlphaEarth (already in the graph).
3. OSMGraphCLIP, an embedding from OpenStreetMap alone (public checkpoints).
4. Two standard graph embeddings fixed in advance, plus random embeddings.
5. SPECTRA without trips on the full GKG, with and without the flow data.
6. Each embedding combined with M2.

**One task is not enough to show a general embedding.** An embedding's value lies in serving many tasks without new feature work. I recommend a task suite fixed in advance: injury crashes on segments and on intersections; HPMS traffic volume on held-out segments; held-back tract attributes (jobs, income, car ownership, mode share); observed transit running times; Bay Wheels flows. Each task needs its own leakage rule. For example, the taxi flows (June 2023 to May 2024) fall inside the 2022 to 2025 crash window, so the crash task must decide whether they stay.

**The second half of the idea, predicting other cities, needs a graph of the other city.** SPECTRA produces a vector for each San Francisco segment and intersection. To predict in another city, the trained encoder must run on that city's own graph. SPECTRA is designed to allow this (it computes a vector from a node's features and neighbors). The other city therefore needs a graph built from inputs that city has, and crash records to score the predictions. This turns the second half of idea 1 into the alternative you named in idea 2.

## 3. Idea 2: SF GKG plus SF fingerprint, predict a target city from its fingerprint

**As stated, the idea cannot work at the street level.** The city fingerprint is one vector per city. With San Francisco as the only training city, the fingerprint has the same value for every training example, so no model can learn how its predictions should change with the fingerprint. A city vector also says nothing about which street in the target city is dangerous.

**Two versions can work.**
- **(a) Tract fingerprints.** The tract fingerprint (sf-tract-v2, 244 tracts) varies inside San Francisco, so a model can learn from it. The target city's tracts would need the same factors computed from public data. Only factors that every US city can supply qualify.
- **(b) Fingerprint plus an open-data graph** (your alternative): OpenStreetMap or Overture, GTFS, Census and ACS tables, LODES jobs, HPMS. This is the version I recommend, with one addition, a teacher and a student. The full San Francisco GKG trains the teacher embedding. A student model learns, in San Francisco, to produce the teacher's embedding from the open-data graph alone. In the target city only the student runs. If the student beats an embedding trained on the open-data graph alone, then the detailed San Francisco GKG improves predictions in cities that lack one. That result answers your first priority (the value of a detailed city GKG) beyond San Francisco. Your research note cites MoRAX (Wen, Zhou, Cai and Kirkley, arXiv 2608.17848; venue not stated) for this design. I checked that paper: its graph-free student reproduces a mobility-trained teacher from AlphaEarth embeddings and distance alone, and it transfers to New York and Chicago tracts. MoRAX works on tracts and hexagons; using the design on street segments is our extension and must be tested.

**The city fingerprint's role.** With one source city, the city fingerprint can describe how far the target city lies from San Francisco, but no test can show that the distance predicts transfer error. That claim (the Test 3 pairwise hypothesis of November 16) needs several source cities. Until then, the city fingerprint can enter as a context input, as ExoC2T does with its five city-level numbers.

**A second city with crash records is required.** Options: Contra Costa (already in the database, the same TIMS crash source, cheapest); New York (public NYPD collision records; TomTom's training city and Waymo's interest). Both break your November 23 rule that other cities need Waymo funding, so this is your decision.

## 4. Idea 3: how far embeddings go compared with GeoMetis

The full GeoMetis (GKG, predictive models inside agents, fingerprint) is not built, so the comparison needs a definition I can test. I propose two parts.
- **(a) Prediction.** Embeddings alone against GKG attributes against both, on the task suite of section 2. This part runs with idea 1 at no extra cost. The December 7 baseline already gives a first answer for AlphaEarth: once the GKG attributes are present, it adds nothing.
- **(b) Questions embeddings cannot answer.** Explanations, what-if questions (close a street), questions with a stated definition, and statements of data limits. The Test 1 code (templates, reference answers, scoring) can run again with one new arm that gives the model an embedding-retrieval tool. This part spends API money, so it waits until part (a) reports and you approve the spending.

Together the two parts mark the boundary between what an embedding does and what the GKG does. That boundary is a claim TomTom's and Google's tile embeddings cannot make.

## 5. What "state of the art" requires

A state-of-the-art claim needs results against the best published methods, on shared tasks, in more than one city. Results in one city against our own baselines support a narrower claim. One example: in San Francisco, a detailed graph ranks dangerous streets better than satellite and OpenStreetMap embeddings, and the gain holds when the model trains on one half of the city and predicts the other. The December 7 baseline already supports half of that claim. To reach a claim others recognize:
- include the published comparators: AlphaEarth (in hand), OSMGraphCLIP (public), the Population Dynamics model (access applied for November 30), standard graph embeddings;
- add a second city (section 3);
- read CITYREP (arXiv 2605.26036, cited in your note as a cross-city benchmark). I have not read it. If its tasks cover US tracts, running our tract embeddings on its San Francisco tasks gives a comparison reviewers know.

The citations in your research note came from a search assistant. I verified only MoRAX. The others need checking before any of them goes into a document.

## 6. On losing the edge

The record so far shows an advantage in the detailed graph and in the fingerprint concept. SPECTRA on that graph has not yet been tested. TomTom's New York to Las Vegas result is their own statement; nobody outside TomTom has checked it. The teacher-and-student design of section 3 uses the detailed graph as the asset that open-data methods lack. If it works, it shows the SF GKG's value inside San Francisco and in cities without a GKG.

## 7. Proposed order and the decisions it needs

1. **Stage 1, San Francisco** (idea 1 and idea 3a): the export specification of section 2 for Evangelos's approval; then the pre-registration (arms, tasks, time cut, decision rules); then a timing run on the full graph (about 96.6 million edges).
2. **Stage 2, transfer** (idea 2b with teacher and student): needs a second city.
3. **Stage 3, the reasoning boundary** (idea 3b): only after stage 1 reports.

Decisions for Evangelos:
- D0. Approve the export specification (every GKG entity type and relation, with any exclusion and its reason).
- D1. Lift the November 19 stop on SPECTRA training (and on standard graph embeddings) for stage 1.
- D2. Approve the task suite in section 2, or name the tasks you want.
- D3. Choose the second city (Contra Costa, New York or neither yet).
- D4. Include OSMGraphCLIP. Its cost on the Mac mini is unmeasured, and its outputs stay inside Synapse under the ODbL decision of December 7.
- D5. Which next-tasks decisions still apply: A4 (exposure term) and A5a (held-back targets) are needed by stage 1.

Nothing runs until you approve the stage 1 pre-registration.

## Sources

- Test plan, change log of November 20 (Test 2 results) and November 15 (Test 1 results): docs/test-plan-2026-11.md.
- December 7 baseline: claude/baseline-sf-results-2026-12-07.md (GeoMetis project).
- Wen, Y., Zhou, Y., Cai, J., and Kirkley, A. MoRAX: Mobility-based Representation Augmentation for Geospatial Foundation Models. arXiv 2608.17848 (preprint; read through the arXiv HTML page).
- Michail, D., et al. (2026). OSMGraphCLIP. arXiv 2606.08046. Yu, H., et al. (2026). ExoC2T. NeurIPS 2026. Both as summarized in docs/papers-exoc2t-osmgraphclip-2026-12-10.md.
- Not read: CITYREP (arXiv 2605.26036) and the other references in the Drive note "Geospatial Embedding".

---
*Synapse Partners, LLC — Confidential and Proprietary*
