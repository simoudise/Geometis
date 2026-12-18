# Stage 0: task suite and baselines (plan, December 18, 2026)

INTERNAL. Build chat. DRAFT for Evangelos and the verification chat. Nothing in this plan has run. Stage 0 runs on the Mac mini (free) under register version 15. It must finish, and its frozen values (minimum gain part b, margin E) must be recorded, before any SPECTRA held-out result is read.

Sources: the evaluation rules (docs/three-model-evaluation-rules-2026-12-12.md), the design (docs/spectra-novelty-and-design-2026-12-12.md, section 4), the export specification, the December 7 baseline (analysis/baseline_sf on branch ontology-audit), and Test 2's evaluation code (09-demo/test2/features.py and evaluate.py). The counts come from status jobs s538 and s539 (read-only).

## 1. What stage 0 produces

1. One label table per task, with one row per scored unit, its fold role in each of the five folds, its 1 km block, and its label. The tables live on the Mac mini only.
2. One evaluation harness for every feature set (baselines now, embeddings later). It uses Test 2's head: scikit-learn histogram gradient boosting, 8 configurations drawn from Test 2's space with a fixed seed, and the configuration chosen by 5-group cross-validation over the source blocks. Only then are held-out labels read, once per feature set, fold and seed, and the harness refuses a second read (as in evaluate.py).
3. The baseline results: B0, M2, M2 restricted to common sources, AlphaEarth, random embeddings, and the past-crash ranking.
4. Frozen values: minimum gain part (b) and margin E for every task and measure, the fold-file hash (736a5b4d4e29dec1273667ed1ecdf3e5f14c5b78a2e6129283d624d1de365882), the analysis-script hash and the bootstrap seed. These go into the test plan's change log.

## 2. The task suite

The rules name five tasks. The crash task decides H2; the other four enter H2 only through its "no other task is worse" condition. The rules define the crash measure fully and the running-time measure partly. The other definitions below are this plan's proposals, marked PROPOSED.

| Task | Unit and count | Label | Head and primary measure |
|---|---|---|---|
| T1 crashes | street segments (Test 2's street classes, no ramps) and intersection nodes of kind "intersection" | TIMS injury crashes dated January 1, 2024 to December 31, 2025 (the outcome window) | Poisson; raw Poisson deviance within road-class strata, summed over the segment and intersection heads (R-TC); top-10% capture for segments by length and for intersections by count, reported separately |
| T2 traffic volume | HPMS sections (14,612 AADT values on segments) | PROPOSED: natural log of AADT per section | PROPOSED: squared error on log AADT, one row per section; segments of a section stay together (as in the December 8 volume work) |
| T3 tract attributes | census tracts in the fold file (254) | PROPOSED: four labels: log jobs (LODES), log median household income, zero-vehicle household share, and one commute mode share (question 3) | PROPOSED: squared error, shares on the logit scale; one head per label |
| T4 transit running times | stop segment × hour band × day type (38,907 rows on 3,565 stop segments) | log(observed median running time / scheduled running time) (rules, "Task suite change"); the 90th percentile secondary | squared error |
| T5 Bay Wheels | PROPOSED: origin-destination dock pairs (205,950 flows) | the rules leave the scoring rule open (correction 8c) | question 4 |

**How embeddings reach each unit (PROPOSED).** Passes use the 256-dimension relational block alone (rules, R-MG feature-set definition).
- T1: the segment's or intersection's own vector.
- T2: the length-weighted mean of the section's segment vectors.
- T3: the tract entity's own vector.
- T4: the length-weighted mean of the vectors of the road segments under the stop segment, plus hour band and day type as two extra columns that every feature set gets. Stop segments are task data and have no vectors of their own.
- T5: the origin dock's vector and the destination dock's vector, joined. Each dock takes the vector of its nearest intersection, because docks are not graph entities in the Teacher export. Every feature set gets the log straight-line distance.

**Folds for units that span space (PROPOSED).** Folds follow the fold file's tracts and the 1 km buffer, as for the encoders. A section, stop segment or dock pair counts as held out only when every part of it lies in the held-out area. It counts as source only when every part lies in the source area. Anything that straddles the two is not scored in that fold.

## 3. The baselines

- **B0.** The source mean by cell, as in Test 2's b0: road class by area type for T1 and T2, and the overall source mean for T3 and T4 (rules, R-MG). Area type uses Test 2's fixed cut points on tract population density (under 1,000, 1,000 to 5,000, over 5,000 people per square kilometer). Job 559 measured the T1 units: 34,468 in high-density tracts, 13,131 mid, 9,761 low and 5,617 outside any tract (area type "unknown"), in 41 cells. (An earlier draft of this plan guessed that almost every tract exceeds 5,000; that guess was wrong.) For T5, B0 is the source mean by distance band (PROPOSED).
- **M2, the hand-chosen GKG attributes.** See question 1. The December 7 list cannot be used unchanged.
- **M2-common.** M2 limited to attributes whose sources are in the common-source set (C1). Curb zones and the city inventories drop out (DataSF and SFMTA are outside C1).
- **AlphaEarth.** The 64 values for 2021, pooled within 15 m of each segment, as on December 7. PROPOSED: intersections take the mean of their incident segments; tracts take the length-weighted mean over their segments; the other units follow the embedding rules above.
- **Random embeddings.** 256 values per entity, drawn from a normal distribution, one draw per seed (seeds 1 to 5). They pass through the same unit rules as the SPECTRA vectors.
- **Past-crash ranking (T1 only).** Crashes dated 2022 to 2023, an equal-length window that ends before 2024 (correction 8d). Capture ranks by the past count with no model. Deviance passes the past counts through the same Poisson head (R-TC).
- **GraphSAGE and OSMGraphCLIP** are comparison sets, not stage 0 baselines. They run with the models.

## 4. Questions

1. **M2 under the input rules (for Evangelos).** The December 7 M2 used five inputs that the rules now keep out of every model:
   - HPMS traffic volume in the exposure term (a task, Q4);
   - curb-violation citations 2018 to 2021 (police and citation counts enter no model, December 12);
   - tract jobs, zero-vehicle share and median household income (task variables of T3).

   PROPOSED: M2 = the December 7 list without those five, with exposure as segment length and road class only. The same list serves every task, aggregated to the task's unit as in section 2. Keeping them would give M2 data that no embedding may see, and would make minimum gain part (b) and margin E larger than a fair comparison supports.
2. **T2 and T4 units and measures (for the verification chat).** These are the PROPOSED definitions in section 2.
3. **T3 mode share (for Evangelos).** The graph holds 10 commute mode shares per tract. Options: (a) one label, the drive-alone share; (b) one label, the transit share; (c) every mode as its own label. The build chat has not checked which share is largest or most stable across tracts; it will report those counts with the label tables. Each extra label adds a head per feature set and one more "no other task is worse" check.
4. **T5 Bay Wheels scoring rule (for Evangelos; the rules require it before any held-out result is read).** PROPOSED: Poisson deviance of trips per origin-destination dock pair over the data's period. Pairs with no trips are included up to a fixed number per origin, sampled with a fixed seed, so that the head learns where trips do not go. The capture-style secondary measure: the share of trips on the top 10% of pairs.
5. **Bootstrap seed (for the record).** PROPOSED: 20261218.

## 5. Order of work after approval

1. A label-table builder (main-queue job, read-only database connection) writes the five tables and a manifest of counts per task, fold and role.
2. The harness runs B0, M2, M2-common, AlphaEarth, random and past-crash on every task, fold and seed (heads only; about 160 Mac mini hours for the whole program, by the December 17 estimate, and a small share of that for stage 0).
3. A script computes and freezes minimum gain part (b) and margin E. The change-log entries go to the verification chat, then into the test plan.
