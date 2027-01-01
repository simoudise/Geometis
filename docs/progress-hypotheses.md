# Progress on the two hypotheses

Evangelos, December 31, 2026: "Keep updating and displaying to me the table of tasks you generated for me before you started building the Oakland low-fidelity GKG. I want to ensure that a) we will be aligned on what you are working on and b) I can closely monitor the progress to prove or disprove my hypotheses, and nothing else."

**Rule for the build chat:** show this table, updated, in every reply to him. Work on nothing that is not a row of it. A new row needs his yes. Rows 1 to 7 are the table he was shown before the build; only the status changes.

Status at 10:15 pm Pacific, December 31, 2026:

| # | Piece | H1 (fingerprint) | H2 (distillation) | Status |
|---|---|---|---|---|
| 1 | Oakland's low-fidelity graph | yes | yes | Done and independently checked (jobs 686, 687, 694, 694b); weather loaded (job 694z), values not yet checked; tree cover and road noise left out for now |
| 2 | Oakland's crash records, tied to its streets | yes | yes | Done and independently checked |
| 3 | Crash model trained on low-fidelity San Francisco, applied to Oakland | yes | yes | First look done and recounted (jobs 691b, 695, 695b, 697) |
| 4 | Crash model trained on Oakland's own data | yes | yes | First look done and recounted |
| 5 | Oakland's and San Francisco's fingerprints, computed the same way | yes | yes | Done and independently checked (jobs 698, 699); his two rules (register v93) apply at the next run |
| 6 | Teacher from high-fidelity San Francisco, and a distilled model for Oakland | no | yes | Not started |
| 7 | The same pieces for more cities (Sacramento, Fresno, Riverside) | yes | no | Approved (register v93). Sacramento built (job 701), check to do; Fresno (702) running; Riverside (703), tables (704), fingerprints (705) and five-city test (706) queued |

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
