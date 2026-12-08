# San Francisco tile-embedding baseline: pre-registered design (December 7, 2026)

Written by the ontology audit chat before any model is fit. Evangelos asked for this baseline on December 7, 2026 (13:05 Pacific), after TomTom reported that tile embeddings from a public model predict road crash risk in New York and transfer well to Las Vegas. The results go to the Waymo proposal (early 2027). Nothing in this file may change after the first run without a dated entry in section 8.

## 1. Question

On San Francisco streets, how much do satellite tile embeddings (AlphaEarth, pooled along each segment) add to the prediction of injury crashes beyond exposure, and how does that compare with what the GKG's structured street, curb, land-use and transit data add?

## 2. Data (GKG on the Mac mini, read-only; release 2026-12-06)

- **Unit:** road segments in San Francisco whose road_classification is primary, secondary, tertiary, residential, unclassified, living_street or trunk (the catalog's street definition). Service roads, tracks, motorways and unknown classes are left out.
- **Outcome:** count of injury crashes (TIMS; every TIMS record is an injury or fatal crash) with collision dates from January 1, 2022 to December 31, 2025, attached to the segment through gkg.crash_attachment.segment_urn. Crashes without a segment attachment are dropped and counted.
- **Exposure features (model M0):** log segment length; AADT (Highway Performance Monitoring System) from the best-matching HPMS section where one exists, with a missing flag; road class.
- **Tile-embedding features (model M1):** the 64 AlphaEarth annual values for 2021 pooled over pixels within 15 m of the segment, plus their coverage. 2021 is the last year before the outcome window, so the embedding cannot see the outcome years.
- **Structured GKG features (model M2):** speed limits (posted and city), school zone, grade, bridge, tunnel, level of traffic stress bounds, pavement condition, bikeway classes, end-node degree, signals and pedestrian signals at either end, transit stops within 30 m, curb zones by source, loading rules, curb-violation citations in 2018 to 2021 (curb categories only), and tract population density, job density, zero-vehicle share and median household income.
- **Excluded inputs, by rule:** every crash-derived relation and table (crash_attachment, segment_crash_stats, risk profiles, High Injury Network); dangerous-driving enforcement counts; camera counts; red-light camera presence; NHTSA, DMV and CPUC records. Citations from 2022 onward are excluded because they overlap the outcome window.
- **Known time mismatch:** speed limits, curbs, pavement and signals are current values, not 2021 values. Results must say so.

## 3. Models

All models use scikit-learn's HistGradientBoostingRegressor with a Poisson loss and fixed settings: learning rate 0.05, at most 500 iterations with early stopping on a 10 percent inner validation split, 31 leaf nodes, at least 50 samples per leaf, L2 penalty 1.0, random seed 20261207.

- M0: exposure only.
- M1: exposure plus AlphaEarth (the TomTom-style tile baseline).
- M2: exposure plus structured GKG features.
- M3: exposure plus both.

## 4. Validation

- **Spatial block cross-validation:** tract centroids are grouped into 20 spatial blocks by k-means (seed 20261207); the blocks are assigned to 5 folds. Every segment in a test fold lies in blocks the model never saw. A segment takes the tract of its segment_within_tract row (the first, if several).
- **Transfer split:** train on the tracts east of the median tract-centroid longitude, test on the west, and the reverse. This is the closest within-city stand-in for city-to-city transfer.

## 5. Metrics (all on held-out segments)

- Poisson deviance explained (D squared) relative to a model that predicts the training mean crash rate per meter times segment length.
- Share of held-out crashes on the 10 percent of held-out segments ranked highest.
- Spearman rank correlation between predicted and observed counts.

Each metric is reported per fold, with the mean and standard deviation. M1 minus M0 measures what the tile embeddings add; M2 minus M0 measures what the GKG adds; M3 minus M2 measures what the embeddings add on top of the GKG.

## 6. What would count as a finding

- If M1 beats M0 by less than one fold standard deviation in D squared, the tile embeddings add nothing measurable beyond exposure in San Francisco.
- If M2 beats M1 by more than one fold standard deviation, the structured GKG carries information the tile embeddings miss.
- The transfer split tells whether either feature set holds up across the city; a large drop from cross-validation to transfer would argue for caution about TomTom's New York-to-Las Vegas claim.

## 7. Outputs and privacy

The job runs on the Mac mini (main queue, read-only database connection) and writes aggregate metrics only, to ~/geometis-data/gkg/exports/. TIMS crashes are public records. No per-segment predictions or crash records leave the Mac mini; no outputs are committed to the repository.

## 8. Changes after the first run

- December 7, 2026, 13:17 Pacific (job 305 failed in model M1, before any M1 result was seen): the embedding coverage value is empty for every segment in gkg.embedding, so it cannot be a feature. M1 and M3 use the 64 AlphaEarth values only.
- December 7, 2026, 13:17 Pacific: 2,671 of the 41,399 street segments have no segment_within_tract row, so they cannot be placed in a spatial block. Section 4 did not say what to do with them; they are left out of every model (38,728 segments remain). Of the 13,604 injury crashes in 2022 to 2025, 13,076 attach to a segment and 10,841 lie on the street classes in section 2 (before this exclusion).
- December 7, 2026, 16:59 Pacific (after the results): a per-fold paired comparison of the models was added as an exploratory analysis. It was not pre-registered, and the results file labels it so. Results: project doc claude/baseline-sf-results-2026-12-07.md and Drive SPECTRA (outputs stay out of git).
