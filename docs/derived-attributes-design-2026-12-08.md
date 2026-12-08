# Derived attributes for the San Francisco GKG: design for approval

December 8, 2026, revised the same morning after an independent review. Draft for Evangelos's approval. Nothing in this document has run. Branch gkg-full.

## 1. Why these attributes, and the rule for admitting one

Evangelos set two priorities on December 8 (07:23):
1. Learn as much as possible about the value of a detailed geospatial knowledge graph (GKG), with San Francisco as the first city, including whether the GeoMetis architecture makes sense.
2. Combine GeoMetis with the fingerprint work, extending the fingerprint definition where the data show a need.

He also asked (07:29) that derived attributes be few, justified and affordable. Combining base attributes without a reason adds cost and little knowledge.

An attribute enters this design only if it meets all four conditions:
1. It answers a question the GKG cannot answer today, not one a model could work out from the stored attributes on its own.
2. It adds information the GKG lacks, or a relation across many entities that no single entity's attributes show.
3. Its cost on the Mac mini fits its expected value, and a sample run gives the cost before any full run.
4. A check and a drop rule, written here before any result is seen, decide whether it worked.

Every input is public data. No trip table is read.

## 2. A repair needed first

relations/stats_build.py step fingerprints deletes every edge of uko:hasFactorValue, uko:valueOfFactor and six other fingerprint relations (build.reset), whatever source loaded them. Rerunning it today would remove the city fingerprint's edges, factor 18 included. Before any new fingerprint value is stored, that step must delete only its own sources (curbs.reset_source, as the comfort and curb loaders already do). This repair runs first and is checked by counting the city fingerprint's edges before and after a test rerun.

## 3. The attributes, in the order of work

### 3.1 Factor 18 (walking comfort) for each census tract

- **Question:** does walking comfort vary within San Francisco? A component that varies across tracts can inform tract fingerprints and later embedding tests. A component that does not vary may still separate cities, but tells us nothing inside one city.
- **Gap today:** factor 18 exists for the city only (jobs 434-437):
  - climb 0.701;
  - summer shade 0.523;
  - rest 0.357;
  - step-free crossing 0.670.
  
  Quiet and lit failed the 60% coverage guard: noise is known on 32.5% of network length, lit on 24.6%.
- **Definition:** the same components, formula (f18-v1), 60% coverage guard and 15 m ramp rule as the city value, computed for each 2020 census tract that holds a tract fingerprint (244 tracts).
- **Tract assignment:** each pedestrian edge counts toward the tract that contains its midpoint. Many tract boundaries follow street centerlines. An edge whose midpoint lies within 2 m of a boundary therefore counts half in each of the two tracts, and crosswalks follow the same rule.
- **Threshold:** a tract with less than 1 km of pedestrian network gets no value. The 1 km figure is a proposal to approve.
- **Storage:** the tract fingerprints are defined as nine components (version sf-tract-v1). Factor 18 values therefore go under a new fingerprint version, sf-tract-v2. Version v2 is defined as v1 plus factor 18 and has its own entity source, so either version can be rebuilt without touching the other.
- **Check and drop rule:**
  - Report each component's median, 10th and 90th percentiles, and the number of tracts that fail the coverage guard.
  - A component is dropped at tract level if more than half the tracts fail the guard.
  - A component is reported as "not varying within the city" if its 10th-to-90th percentile spread is under 0.05.
- **Cost:** small. The city computation took 7 seconds.

### 3.2 Overlap among fingerprint factors across tracts (an analysis; nothing is stored)

- **Question:** which computed factors duplicate each other, and which vary on their own? The answer bears directly on extending or pruning the fingerprint definition.
- **Inputs:**
  - the nine components of the tract fingerprints: factor 1 (orientation order, circuity, four-way intersection share, dead-end share, block shape), factor 3 (jobs reachable on foot in 30 minutes), factor 5 (residents within a 400 m walk of a frequent stop), factor 8 (median income, households without a vehicle);
  - the factor 18 components from 3.1;
  - for comparison only, the tract place statistics for jobs reachable by car and by transit in 30 minutes. These are place statistics, not fingerprint components.
- **Method:**
  - Spearman rank correlations for all pairs, over tracts with complete values.
  - Principal components on the rank-transformed values, reporting how many independent directions explain 90% of the variation.
- **Check:**
  - A pair with an absolute correlation of 0.8 or more is reported as overlapping, with a recommendation (keep one, keep both or combine). Any change to the fingerprint definition is Evangelos's decision.
  - A component that correlates below 0.3 with every other component is reported as carrying independent information.
- **Limit:** one city shows within-city variation only. Whether a factor separates cities cannot be tested here.
- **Cost:** small.

### 3.3 Traffic volume on every street segment (a predictive model)

- **Question:** how much motor-vehicle traffic uses each street. Crash, citation and 311 counts all rise with traffic. Without an exposure measure, any model or embedding can appear to predict those counts simply by learning where traffic is heavy.
- **Gap today:** federal volumes from the Highway Performance Monitoring System (HPMS, 2024) cover 14,611 of the 38,728 segments in the December 7 crash baseline, mostly arterials. Graph-wide, 14,612 segments carry an HPMS volume. Many HPMS values are themselves estimates from short counts. The 602 directional values with unknown direction are left out.
- **Why this meets condition 1:** the model carries HPMS's measured volumes, a label the graph holds for a minority of streets, onto the streets that lack one. No downstream model can do that without the labels. Its inputs, though, are attributes the graph already stores.
- **Inputs:**
  - road class, FHWA functional class, OSM lane count, one-way flag and segment length;
  - network betweenness on the vehicle network within 1 km and 5 km, computed on the current graph;
  - distance along the network to the nearest freeway ramp.
  
  These inputs are NOT independent of crash model M2. Traffic stress, an M2 feature, is computed from lanes and the one-way flag. Betweenness tracks intersection degree, and functional class tracks the speed limit. The design therefore reports how much M2's gain over M0 changes when M0 includes the modeled volume. That sensitivity result shows whether M2's advantage was partly a traffic effect.
- **Model:** gradient-boosted trees on log volume, trained on HPMS segments.
- **Validation:** spatial cross-validation on the same tract blocks as the December 7 baseline, with every segment of one HPMS section kept in the same fold. Segments within a section share a single volume, so splitting a section across folds would leak the answer. Error is reported by road class.
- **Local streets:** local streets are mostly absent from HPMS, so the model's local-street values are extrapolations. Validating them needs the city's own traffic counts (SFMTA). That download needs Evangelos's approval, and the dataset is still to be identified.
- **Check and drop rule:**
  - The model must beat the median volume of its road class on held-out sections in all five folds; otherwise it is dropped and the graph keeps HPMS volumes only.
  - Local-street values are not stored until city counts confirm them within a tolerance set when those counts are found.
- **Storage:** volume observations with uko:volumeMethod uko:VOLUME_MODEL_ESTIMATE (already in UKO 15.15.0) and derivation "computed", kept separate from the HPMS observations.
- **Cost:** moderate (betweenness on about 61,000 segments, then one model); a sample run measures the cost first.
- **Use:** under the architecture and Evangelos's decision of November 23 ("follow the architecture" on volumes), volume is an encoder input, held out only in the first transfer evaluation. The modeled volume follows the same rule unless Evangelos decides otherwise.

### 3.4 Low-stress cycling connectivity per tract

- **Question:** can people reach nearby places by bicycle using only low-stress streets? The GKG rates traffic stress link by link (December 6) but cannot say whether the low-stress links connect. Connectivity is a property of paths across many segments, so no single segment's attributes reveal it. Satellite images and census tables cannot produce it either, so this attribute tests directly what a detailed graph adds.
- **Definition:** Mekuria, Furth and Nixon (2012), Mineta Transportation Institute Report 11-19, adopted as written except where noted:
  - **Route rule:** a pair is connected if a route of acceptable stress is no longer than 1.25 times the shortest route on all streets, or no more than 1,760 ft (536 m) longer.
  - **Trip length:** trips shorter than 0.5 mile or longer than 6 miles are excluded.
  - **Route stress:** the most stressful link or crossing on a route sets the route's stress. Stress at intersection approaches and unsignalized crossings counts, as the report's crossing tables specify. The graph's stress values rate segments only, so a crossing-stress step must be added first, from signals (gkg.node_city_attr) and the lanes and speed of the street being crossed. Without it, the measure would overstate connectivity.
  - **Off-street paths:** cycleways and multi-use paths count as stress level 1.
  - **Departure, to approve:** the report weights pairs by a home-to-work trip table. The graph holds jobs by workplace (LODES 2024) and population by block, not trips between them. Pairs would be weighted by origin population times destination jobs, labeled as a proxy for the report's trip table.
- **Unknown stress levels:** 11,696 segments have no stress value and 8,483 have only bounds (lts_low, lts_high). The measure is computed twice: once with unknown links at their lowest possible stress, and once at their highest. Both values are stored, so the gap shows how much the result depends on missing data.
- **Check and drop rule:**
  - A sample of 20 tracts runs first. It logs the run time and the projected full cost for Evangelos before the full run.
  - The measure is not stored if the two bounds differ by more than 0.3 in more than half the tracts.
  - As a sanity check, tract connectivity should correlate positively (Spearman above 0.2) with the share of a tract's street length that carries a protected or separated bikeway (Class I or IV). A lower value is reported for review, not as proof of an error.
- **Ontology:** needs a new UKO variable, so a release, checked with the stack checker and HermiT as usual.
- **Cost:** moderate to high. The sample run fixes the estimate.

### 3.5 Excess crash risk per segment and intersection (outline only; not part of this approval)

- **Method:** a negative binomial crash model (Highway Safety Manual), with the empirical Bayes estimate of expected crashes. Excess equals the empirical Bayes estimate minus the model's prediction.
- **Separate models:** intersections are modeled separately, which needs volumes on both crossing streets. Crashes involving pedestrians or cyclists are modeled apart from vehicle-only crashes.
- **Rule:** the result is crash-derived and never becomes an input to crash prediction.
- **Next step:** a separate design, with its own check and drop rule, follows only if 3.3 passes.

## 4. Attributes held back from embedding inputs (proposal)

Evangelos's three-test plan for embeddings is not yet written in the project, so this list is a proposal to align with it. The following attributes would serve as targets only, never as embedding inputs:
- crash counts, crash types and excess crash risk (3.5);
- LODES jobs, and ACS income and car ownership by tract;
- Bay Wheels station flows, taxi flows and 511 running times;
- low-stress connectivity (3.4).

Traffic volumes are not on this list. Under the November 23 decision they are encoder inputs, held out only in the first transfer evaluation. The final list must be fixed before any embedding is trained.

## 5. Considered and rejected

- **Ratios of stored values** (for example, 90th-percentile over median transit time): a model can form them itself.
- **Observed against scheduled Muni times:** the observed times are from October 2026 and the stored timetables mostly from April 2024.
- **Tract detour ratio:** largely duplicates factor 1 and intersection counts. Revisit only if 3.2 shows a gap.
- **Curb pressure against AV pickup collisions:** CPUC redacts Waymo activity by tract, so no measure of Waymo activity exists.
- **Before-and-after studies of safety measures:**
  - The graph has no traffic volumes by year.
  - The camera data are monthly citation counts without installation dates, and speed cameras started only in March 2025.
- **Weather against crashes:** the weather set starts in 2024. That start is a loader default, and GHCNh could be extended back to 2021. Rain also reduces traffic.

## 6. Order, approvals and job numbers

1. The repair in section 2.
2. Then 3.1 and 3.2, both small.
3. Then 3.3, moderate. The SFMTA count download needs approval.
4. Then 3.4, moderate to high, after its crossing-stress step, its 20-tract sample and an ontology release.
5. 3.5 waits for a separate design.

Each long job is tested on a small sample first. Proposed job ranges for the new chat that will do this work: main queue 450-499, status lane s430-s479.

## 7. Decisions requested from Evangelos

1. Approve this design, or change it.
2. The 1 km minimum network for a tract value, and the 2 m boundary rule, in 3.1.
3. The new tract fingerprint version sf-tract-v2 in 3.1.
4. In 3.4, the population-times-jobs weighting as a proxy for the report's trip table.
5. Whether to identify and download SFMTA traffic counts for 3.3.

## Sources

- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19. https://transweb.sjsu.edu/sites/default/files/1005-low-stress-bicycling-network-connectivity.pdf (route and trip-length rules as reported by the reviewer; to be confirmed against the report before coding).
- AASHTO (2010). Highway Safety Manual, Part B (empirical Bayes and excess expected crashes).
- December 7, 2026 baseline: claude/baseline-sf-results-2026-12-07.md (GeoMetis project).

---
*Synapse Partners, LLC — Confidential and Proprietary*
