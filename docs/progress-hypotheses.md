# Progress on the two hypotheses

Evangelos, December 31, 2026: "Keep updating and displaying to me the table of tasks you generated for me before you started building the Oakland low-fidelity GKG. I want to ensure that a) we will be aligned on what you are working on and b) I can closely monitor the progress to prove or disprove my hypotheses, and nothing else."

**Rule for the build chat:** show this table, updated, in every reply to him. Work on nothing that is not a row of it. A new row needs his yes. Rows 1 to 7 are the table he was shown before the build; only the status changes.

Status at 8:00 am Pacific, January 2, 2027 (register v96):

| # | Piece | H1 (fingerprint) | H2 (distillation) | Status |
|---|---|---|---|---|
| 1 | Oakland's low-fidelity graph | yes | yes | Complete and checked (jobs 713ab, 713d, 719b, 719c, 719d) |
| 2 | Oakland's crash records, tied to its streets | yes | yes | Done and checked |
| 3 | Crash model trained on low-fidelity San Francisco, applied to Oakland | yes | yes | Done and recounted |
| 4 | Crash model trained on Oakland's own data | yes | yes | Done and recounted |
| 5 | Oakland's and San Francisco's fingerprints, computed the same way | yes | yes | Done and checked |
| 6 | Teacher from high-fidelity San Francisco, and a distilled model for Oakland | no | yes | Done at 10% of Oakland's records and recounted: undecided by the rule fixed in advance (five of six rivals beaten). Figures in docs/distillation-design-2027-01-01.md. The repeat without place attributes runs (732 to 741) |
| 7 | The same pieces for more cities (Sacramento, Fresno, Riverside) | yes | no | Complete and checked; five-city test recounted |
| 8 | Prediction guided by the fingerprint in five new cities | yes | no | Done and recounted (720a, 720b): supports H1 by the rule fixed in advance; the margin over equal weights is small. Figures in docs/fingerprint-prediction-design-2027-01-01.md |
| 9 | Does San Francisco's high-fidelity detail help in eight more cities? (step 1 only, approved January 2) | no | yes | Queued (job 739b) |

## Gap in the city graphs (job 713ac, January 1, 2027): closed the same day

Jobs 713d, 713e, 717a and 719a added the parts marked "add" to all nine cities. Job 719b compared every graph with geometis_common, and an independent agent checked them (719c, 719d): each city lacks only the parts left out on purpose and kinds that its sources do not hold. Not copied: the table census_block_2020, which only supports San Francisco's statistics. San Diego has no 1 m slope for 2.4% of its streets and walkways. The first check disagreed on slopes because the checker converted coordinates differently; with the database's coordinates all match.

The graphs of Oakland, Sacramento, Fresno, Riverside and Long Beach lack parts that San Francisco's low-fidelity graph (geometis_common) holds. Evangelos approved leaving out tree cover and road noise only (register v91). The build chat had marked the graphs as done without telling him.

| Part that is missing | In San Francisco's low-fidelity graph | Plan |
|---|---|---|
| Walkway slope, surface and lighting | 115,982 grade values (twice: maximum and signed), 62,603 surface, 31,511 lighting | add |
| Seating and its links | 4,007 places, 257,688 links | add |
| Building entrances | 1,817 | add |
| Level of traffic stress of streets | 33,548 streets | add |
| Tract statistics (population, households, land area) as graph nodes | 786 values | add |
| Crash details as graph nodes (severity, type, lighting, weather) | about 40,000 crashes | crash labels only; never a model input |
| Traffic volume and federal road class | 2,870 sections | task data under earlier rules; never a model input |
| Shade, road noise | 2,087,676 and 47,081 values | left out: shade needs tree cover (v91) |

The crash models of rows 3, 4, 7 and 8 read none of the missing parts, so their results do not change. A model that reads the whole graph would be affected.

## Corrected five-city test (job 711c, recounted by job 713a)

Crash years 2023 and 2024, no station attribute (register v94); same settings, same reading.

| Question | Before | Corrected | Reading |
|---|---|---|---|
| A. Does a crash model carry over better than the source city's simple crash rates? | 13 of 18 | 16 of 18 (15 in seven of ten other random draws) | Yes (14 needed) |
| B. Does it carry over better when the fingerprints are similar? | 0.614, p 0.067 | 0.656, p 0.067 | Undecided (0.05 needed) |

Failures: Oakland's model in Fresno and in Riverside. The model beats the target city's own simple rates in 5 of 18 pairs. Without scaling to the target's crash total 14 pass. The change from 13 to 16 comes from the crash years (two or three pairs) and not from the station attribute alone. This is a corrected rerun on the same cities and the shared year 2024, not a replication.

## Distillation, step 1 (job 712, main numbers recounted by job 713b)

| Comparison in Oakland, crashes of 2023 and 2024, no Oakland record used in training | Lower error |
|---|---|
| Bridge from the high-fidelity teacher against the bridge from the low-fidelity model (decides) | 2.26% [0.92, 3.85]: step 2 runs |
| The same on crashes of 2024 and 2025 (beside it) | 2.42% [0.99, 4.31] |
| Three other fold seeds (recount) | 1.66 [0.20, 3.32]; 2.08 [0.81, 3.56]; 1.51 [0.12, 3.08] |
| Against San Francisco's low-fidelity model learned directly from crashes | 0.27% [-2.22, 2.36] |
| Against Oakland's own simple rates | -1.14% [-3.59, 1.18] |

Some of the high-fidelity advantage reaches Oakland. Part of the 2.26% may come from a weak comparison bridge, because the direct low-fidelity model does as well. No Oakland model was trained with the teacher yet, so this does not show that distillation works. Evangelos approved the direct San Francisco model as a sixth rival in step 2 (register v95). The full recount (713b): the check passes under all six fold seeds, all five teacher seeds and 22 of 24 single settings; the two comparisons above are confirmed.

## Five-city test (jobs 706, 708, 709; reading fixed in advance)

| Question | Result | Reading |
|---|---|---|
| A. Does a crash model carry over to another city better than that source city's simple crash rates? | 13 of 18 new pairs pass; the rule asked for 14 | Mixed |
| B. Does it carry over better when the fingerprints are similar? | Correlation 0.61, p = 0.067; the rule asked for p of 0.05 or less | Undecided |

- All five home models beat their own simple rates (5% to 13%). In 6 of the 18 pairs the foreign model also beats the target city's own simple rates.
- The five failures: Oakland's model in Sacramento, Fresno and Riverside; Fresno's model in San Francisco and Oakland.
- The recount (job 708, own code) gives the same numbers; 10 other random draws give 13 pairs each time and p between 0.067 and 0.075.
- On streets alone 13 of 18 pass, on intersections alone 7 of 18. Without scaling to the target's crash total, 10 of 18 pass.
- Sacramento's model is the best or second-best source for every other city. Distance on the map gives 0.50, p = 0.092.
- The fingerprint was compared with the error afterward; it was never used to make a prediction. docs/fingerprint-prediction-design-2027-01-01.md proposes that test on five new cities.

Found by the check of the three graphs (job 707):
1. From February 2025, Riverside's police reports almost stop marking intersections (share of crashes at intersections 38% in 2024, 5% in 2025), so 2025 intersection crashes there count as street crashes. Not corrected; waits for his decision.
2. The attribute "distance to the nearest station" has values only in San Francisco and Oakland. Without it the count stays 13 of 18 and p is 0.058. Not corrected; waits for his decision.
3. Fresno's share of residents near a frequent stop was 0.0 because the code skipped times that start with a space. Corrected (job 709): 0.087. B changes from 0.614 to 0.608, p stays 0.067. Any relation in Fresno's graph that uses stop frequency still holds the old value (relations/stats_build.py is fixed for the next build).

## First look at rows 3 and 4 (San Francisco and Oakland, injury crashes of 2024 and 2025)

Percent by which the prediction error (Poisson deviance after scaling to the target's crash total) falls, with 95% intervals over 1 km blocks:

| Comparison | As planned (job 691b) | After eight smaller-tree settings were added (job 697) |
|---|---|---|
| San Francisco's model against San Francisco's simple rates, in Oakland | 1.0 [-1.7, 3.8] | 3.5 [1.0, 6.0] |
| Oakland's model against Oakland's simple rates, in San Francisco | 5.5 [2.8, 8.2] | 12.0 [9.7, 14.4] |
| Oakland's model against Oakland's simple rates, at home | 1.1 [-1.1, 3.6] | 5.2 [3.5, 7.2] |
| San Francisco's model against its simple rates, at home | 12.0 [8.2, 16.1] | 13.2 [9.7, 16.9] |
| San Francisco's model against Oakland's own simple rates, in Oakland | -2.5 [-5.3, 0.3] | 0.0 [-2.3, 2.4] |

Reading by the rule written before the run: San Francisco to Oakland decided nothing (Oakland's own model had no clear gain at home), Oakland to San Francisco passed. The independent recount found that the planned settings held only trees that overfit; with smaller trees, chosen inside the training city alone, both directions pass. The change came after the first result was seen, so the next cities must confirm it with the settings unchanged (transfer/transfer.py, 24 settings).
Limits: place data come from two Overture releases (October 21 for San Francisco, December 16 for Oakland), which alone changes place counts by about 19% in the area that both graphs cover. In job 697 the attributes of a street's surroundings made San Francisco's model worse in Oakland than the street's own attributes alone (-2.5 [-4.2, -0.7]); this row has not been recounted. One pair says nothing about the fingerprint.

Small defects to fix in row 1 (data unaffected): 32 provenance rows name the October Overture release instead of December's; uko:hasIntersectionRiskProfile (2,365 edges) is crash-derived and must stay out of any model that reads the whole graph.
Correction: San Francisco's stored transit value was not too low because of its street map; the corrected regional map (job 699) changes it from 236,582 to 239,948 jobs, 1.4%.

Approved (Evangelos, December 31: "yes to your question on rows 3 and 4"): the models of rows 3 and 4 read attributes computed from the graph, not the whole graph, as a first look only. A failure does not disprove hypothesis 1; the build chat then proposes a model that reads the whole graph.

Decision, December 31, 2026 (Evangelos): "We had previously determined that tree cover and road noise may not be necessary at this point, but weather does. Are we on the same page?" The build chat loads weather for Oakland and leaves tree cover and road noise out. It found no earlier written record of this decision, so this entry is the record. Weather is hourly and citywide (one airport station), so the models of rows 3 and 4, which predict crash counts per street over two years, cannot use it; it can matter between cities and by time.

## Fingerprints (job 699, after the independent check of job 698)

Fixed without a rule change: the transit map and car circle are now centered on residents (San Francisco's box had cut off downtown Oakland), and parallel walking edges keep the shorter length.
Decided by Evangelos on December 31 (register v93: "a) keep the cells whose center is in water, b) count public roads only"):
1. Employment centres (factor 4): the approved rule keeps only cells centred on land and drops 15% of Oakland's jobs and 7% of San Francisco's along the water. Keeping them changes Oakland's share of jobs in the largest centre from 0.331 to 0.383 and its distance ratio from 0.300 to 0.709 (San Francisco: 0.472 to 0.476; 0.503 to 0.513).
2. Shares of four-way intersections and dead ends (factor 1): counting only public roads, without service roads and tracks, changes San Francisco from 0.251 / 0.190 to 0.451 / 0.088 and Oakland from 0.141 / 0.238 to 0.305 / 0.121.
Not usable in a distance between these two cities: airport passengers and shuttle-driver wages (same metro area, same value). Bridge, tunnel and lodging counts depend partly on how the map is drawn.

The reading of the five-city test is fixed in docs/five-city-test-2026-12-31.md.
