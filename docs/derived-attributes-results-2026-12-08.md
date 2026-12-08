# Derived attributes for the San Francisco GKG: results of December 8, 2026 (updated 11:30)

INTERNAL. Synapse Partners only. This note names the factor 18 components but not their scoring thresholds.

Design: docs/derived-attributes-design-2026-12-08.md, approved by Evangelos on December 8 at 07:59. Branch gkg-full. Jobs 450 to 462 on the Mac mini. Every input is public data, and no step read a trip table.

## 1. The fingerprint reset is repaired (design section 2; job 450, commit 39d8a0d)

The step `relations/stats_build.py fingerprints` had three faults, and the repair fixes all three:
1. It deleted every edge of eight fingerprint relations, whatever loader had written them. This fault is the one design section 2 names; it would have removed the city fingerprint's edges, factor 18 included.
2. Its factor-value edge queries read every factor value in the graph. A rerun would therefore have given the city's values a second set of edges.
3. It deleted the tract entities but left other loaders' edges pointing at them. Step statedges had written uko:valueSource, sosa:usedProcedure and three more relations for the tract values.

The step now deletes only the edges it wrote itself (by provenance source and method), then any edge that touches an entity it is about to delete. It writes its own five value edges for its own values. `relations/build.py` gains the two helper functions `reset_source` and `drop_edges_of_src`.

Test (job 450): a full rerun of the step.
- All 29,665 tract values (factor values, walking reach statistics and fingerprint distances) matched their earlier values to within 1.2e-14.
- Every edge count matched, and the total stayed at 96,601,948.
- The city fingerprint kept its 38 factor edges, factor 18's 4 included.
- No edge in the fingerprint or value relations points at a missing entity.

The rerun takes about 2 minutes; most of that time goes to the deletes.

Still open, and not part of this design:
- Step statedges still deletes uko:valueSource and four other relations from every loader (HANDOFF, known traps).
- The 4 city factor 18 values have no uko:valueSource or sosa:usedProcedure edge, because step statedges has not run since job 434 stored them.

## 2. Factor 18 for each census tract (design 3.1; jobs 451 to 453, commit f3a753a)

The module `relations/tract_f18.py` computes factor 18 for each tract with the city's formula (f18-v1), the 60% coverage guard and the 15 m curb-ramp rule.

**Self-check.** The same per-edge table, summed over the whole city, reproduces the four stored city values exactly.

**Tract assignment.** All 67,581 core pedestrian edges fall within 2 m of at least one tract:
- 714 edges lie on a shared boundary and count half in each of the two tracts.
- 3 edges lie at a corner, within 2 m of three or more tracts, and count 1/n in each. The design did not mention this case.

**Network per tract.** 227 of the 244 fingerprint tracts hold at least 1 km of core pedestrian network. The median tract holds 6.2 km, the 10th percentile 1.8 km and the 90th percentile 19.9 km. The 17 tracts below 1 km get no factor 18 value:
- 2 are water tracts.
- 15 are residential tracts where OpenStreetMap maps little pedestrian network (for example 06075015300 with 35 m and 06075026303 with 50 m).

Mapped pedestrian network therefore measures mapping effort as well as streets. Mapped length per tract correlates with the rest share (Spearman 0.27) and inversely with the step-free share (-0.27).

**Components across the 227 eligible tracts:**

| Component | Tracts that pass the coverage guard | 10th percentile | Median | 90th percentile | Result |
|---|---|---|---|---|---|
| climb | 226 | 0.36 | 0.73 | 0.99 | stored |
| summer shade | 226 | 0.30 | 0.59 | 0.77 | stored |
| rest | 227 | 0.00 | 0.22 | 0.66 | stored |
| step-free crossing | 225 | 0.32 | 0.69 | 0.95 | stored |
| quiet | 49 | | | | dropped: 178 tracts fail the guard |
| lit | 29 | | | | dropped: 198 tracts fail the guard |

Every stored component varies within the city; each one's 10th-to-90th percentile spread far exceeds 0.05. Quiet and lit fail at tract level for the same reason they fail for the city: the noise and lighting inputs cover too little of the network.

**Storage (job 453).**
- Version sf-tract-v2 has 244 fingerprints and 3,067 factor values: the 2,163 copied sf-tract-v1 values and 904 factor 18 values.
- Its entity sources are fp:fingerprint_v2 and fp:factor_value_v2, and its edges carry their own provenance ("GKG tract fingerprint v2"), so either version can be rebuilt without touching the other.
- The new edges are fingerprintOf 244, usesReferenceSet 244, and 3,067 each of hasFactorValue, valueOfFactor, valueSource and usedProcedure. gkg.edge now holds 96,614,704 rows.
- No fingerprint distances are computed for v2. Weighting factor 18 into a distance is a separate decision.

## 3. Overlap among fingerprint components (design 3.2; job 454, commit 19c4e16)

The analysis covers 218 tracts with complete values on all 13 components: the nine sf-tract-v1 components and the four stored factor 18 components. Nothing is stored. The output is in work/gkg-full/factor-overlap-2026-12-08.json on the Mac mini.

**Findings:**
- No pair of fingerprint components reaches the overlap threshold (|Spearman ρ| ≥ 0.8). The closest pair is factor 3, jobs reachable on foot, against factor 8, households without a vehicle (ρ 0.78).
- Two components carry independent information (|ρ| < 0.3 with every other component): factor 18 climb (largest |ρ| 0.23) and factor 18 rest (0.25).
- Principal components of the ranks need 9 of 13 directions to explain 90% of the variation, so the fingerprint components carry little redundancy within San Francisco.
- The first direction (30%) combines a gridded street pattern (high orientation order, low circuity) with walking access to jobs, frequent transit and households without a vehicle. Step-free crossing joins it.
- The second direction (21%) separates four-way intersections from dead ends.
- The third direction (11%) pairs climb with median income and shade.

**Comparison statistics (not fingerprint components):**
- Jobs reachable by transit in 30 minutes overlaps with factor 3, jobs reachable on foot (ρ 0.88).
- Jobs reachable by car correlates with factor 3 at 0.72.
- Summer shade correlates with transit job access (0.67). Downtown buildings probably cause this, not trees: the shade model counts building shadow. That reading is an inference and has not been tested.

**Recommendation on the fingerprint definition** (the decision is Evangelos's): keep all 13 components. None duplicates another within San Francisco. Climb and rest add information that no older component carries. Whether any component separates cities cannot be tested with one city.

## 4. Ontology release 2026-12-08 (commit c417c9b)

Evangelos asked at 08:30 to "update/enhance the ontologies as appropriate". The release (UKO 15.16.0; TKO 8.7.2, MLO
1.11.2, REO 1.8.16 and FKO 1.2.15 change their imports only) adds:
- uko:levelOfTrafficStress, uko:levelOfTrafficStressLowerBound and uko:levelOfTrafficStressUpperBound on road segments.
  The graph has stored these values since December 6, and MLO 1.10 already named the term, but no UKO version declared it.
- uko:crossingTrafficStress and its two bounds on intersection nodes (Mekuria, Furth and Nixon 2012, Table 7).
- Four place variables for low-stress connectivity: bike-accessible jobs at stress level 2 (GC_2) and relative
  accessibility (GC_2 / GC_4) of Furth, Putta and Moser (2018), each with unknown inputs at their lowest and at their
  highest stress; and uko:PROC_LOW_STRESS_CONNECTIVITY.

The stack checker reports 0 problems. HermiT finds the set consistent, alone and with the witness file. Three negative
controls are inconsistent, as intended: stress level 5, crossing level 0, and two stress values on one segment. The relation
catalogue is unchanged (138 relations, 4,147 closure rows).

## 5. Low-stress connectivity per tract (design 3.4; jobs 455 to 459; nothing stored)

Method: Furth, Putta and Moser (2018), equations 3 and 4 and relative accessibility (p. 829), read from the paper's PDF:
L_crit 4 mi, alpha 0.231 per mile, detour factors d1 1.2, d2 1.333, d3 2.0. Segment stress comes from the December 6
values (MTI Report 11-19, Tables 2 to 4). Crossing stress comes from MTI Report 11-19, Table 7, and is checked for each
pass through an unsignalized node against the streets the route crosses. Code: relations/lowstress.py (all rules in its
docstring). A full city run takes about 90 seconds.

My first crossing rule was wrong. It rated a node by its most stressful street and so blocked riders in protected lanes
on arterials at every side street (jobs 455 to 458). Job 459 uses the corrected rule.

Result under the pre-written rules (job 459): the city's relative accessibility is 0.81 with unknown inputs at their
lowest stress and 0.06 at their highest. The two bounds differ by more than 0.3 in 237 of 241 tracts, so the drop rule
holds and nothing is stored. The cause (job 457) is 8,188 service roads, alleys and segments of unknown class (294 km)
that have no speed or lane data. At their highest stress, each counts as a level-4 segment and a level-4 crossing.

With a proposed default for those segments (2 lanes at 25 mph, not approved), the city value is 0.81 at lowest and 0.52
at highest. The median tract gap is 0.26, and 84 of 241 tracts exceed 0.3, so the drop rule would not hold. The
design's sanity check fails in both runs: tract connectivity does not rise with the share of Class I or IV bikeway
(Spearman -0.04 and -0.15; the design expects above +0.2). The design treats that as a matter for review, not as proof
of an error.

Investigation (job 462, relations/lowstress_diag.py; added after the results, not pre-registered). Lane count does not
matter for these segments: MTI Tables 4 and 7 give the same level for 1, 2 or 3 lanes, so only speed decides. California
Vehicle Code 22352 sets prima facie limits of 15 mph in alleys and 25 mph in business and residence districts. None of the
8,188 segments is an alley. Removing all 73 km of Class I and IV bikeways lowers city relative accessibility from 0.81
to 0.74, and the loss is largest where those bikeways are densest (0.12 in the top tenth of tracts against 0.06
elsewhere; Spearman +0.24), so the measure responds to protected bikeways as it should. The cross-sectional check fails
because protected bikeways lie nearer downtown and in tracts with more arterial streets; after adjusting for both, the
correlation is still -0.12.

Decision (Evangelos, December 8): the design rules stand. No default is applied, the drop rule holds, and 3.4 is not
stored. The code and the UKO 15.16.0 terms remain available if a source of service-road speeds appears.

## 6. Modeled traffic volume (design 3.3; jobs 460 and 461; nothing stored)

Code: relations/volume_model.py; its docstring fixed every rule before any result was seen. The model predicts the
natural log of HPMS 2024 AADT from road class, FHWA functional system, OSM lanes, one-way flag, length, edge
betweenness within 1 km and 5 km, and network distance to the nearest freeway ramp. It trains on 14,018 labeled
segments in 1,580 HPMS sections. The 594 one-way HPMS facilities matched to two-way segments are left out. The folds
are the five spatial folds of the December 7 baseline, with each HPMS section kept whole.

Check (design 3.3): at section level, the model must beat the road-class median ln(AADT) in all five folds.

| Fold | Sections | Model error | Class-median error | Model wins |
|---|---|---|---|---|
| 0 | 383 | 0.528 | 0.588 | yes |
| 1 | 319 | 0.469 | 0.483 | yes |
| 2 | 357 | 0.566 | 0.571 | yes |
| 3 | 133 | 0.291 | 0.285 | no |
| 4 | 388 | 0.428 | 0.409 | no |

The model fails the rule, so it is dropped and the graph keeps HPMS volumes only. The network inputs add little to
road class: within a class, HPMS volumes vary in ways that betweenness, lanes and ramp distance do not explain. The
model does better on trunk roads in all four folds that hold trunk sections, and the class median does better on primary streets in every
fold. Consequences under the design: the sensitivity check of the December 7 model M2 against a modeled volume does not
run; the SFMTA counts (downloaded, 7,321 dated 24-hour counts from 1993 to 2015) are not needed for validation; and
3.5 (excess crash risk) does not start, because the design starts it only if 3.3 passes.

## Sources

- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19.
- Furth, P. G., Putta, T. V. V. K., and Moser, P. (2018). Measuring low-stress connectivity in terms of bike-accessible jobs and potential bike-to-work trips. Journal of Transport and Land Use 11(1), 815–831.
- Imani, A. F., Miller, E. J., and Saxe, S. (2019). Cycle accessibility and level of traffic stress: A case study of Toronto. Journal of Transport Geography 80.
- SFMTA (2016). SFMTA Traffic Count Data 1993-2015 (PDF list of 24-hour counts).
- Federal Highway Administration, Highway Performance Monitoring System (HPMS) 2024, California sections (public domain).

---
*Synapse Partners, LLC — Confidential and Proprietary*
