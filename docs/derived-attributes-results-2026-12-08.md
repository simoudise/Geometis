# Derived attributes for the San Francisco GKG: results of December 8, 2026 (morning)

INTERNAL. Synapse Partners only. This note names the factor 18 components but not their scoring thresholds.

Design: docs/derived-attributes-design-2026-12-08.md, approved by Evangelos on December 8 at 07:59. Branch gkg-full. Jobs 450 to 454 on the Mac mini. Every input is public data, and no step read a trip table.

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

## Sources

- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19.
- Furth, P. G., Putta, T. V. V. K., and Moser, P. (2018). Measuring low-stress connectivity in terms of bike-accessible jobs and potential bike-to-work trips. Journal of Transport and Land Use 11(1), 815–831.
- Imani, A. F., Miller, E. J., and Saxe, S. (2019). Cycle accessibility and level of traffic stress: A case study of Toronto. Journal of Transport Geography 80.
- SFMTA (2016). SFMTA Traffic Count Data 1993-2015 (PDF list of 24-hour counts).

---
*Synapse Partners, LLC — Confidential and Proprietary*
