# Research Findings Considered (Interim, December 28, 2026)

INTERNAL. Build chat. This is the results table for docs/research-rule-search-2026-12-28.md (the frozen protocol). The search is open until December 30. The build chat read the sources through a tool that summarizes pages, and an independent agent confirmed the values the same way. Its corrections are applied. No rule is written from this table until the search ends. No crash of San Francisco was read.

## 1. Studies Read

| Study | Place, years, sample | Volumes controlled | Design rank |
|---|---|---|---|
| Quistberg et al. 2015, Accident Analysis and Prevention (PMC4598311) | Seattle, 2007 to 2013; 15,363 intersections and 21,997 mid-blocks; 2,695 pedestrian collisions | None directly; density, bus ridership and road class stand in | Last ("any other") |
| NCHRP Research Report 893, contractor's report, Table 17 (Thomas et al. 2018; Kumfer et al. 2019) | Seattle, 2007 to 2014; 23,147 and 23,298 segments; 802 crashes of vehicles going straight, 404 crashes in the dark | Both, as estimates; pedestrian volumes come from a model built on counts at 50 intersections | Second, a generous reading |
| Schneider et al. 2010 | Alameda County, 1998 to 2007; 81 intersections, 50 of them signalized | Both | Second |
| Nesoff et al. 2018 (PMC6167150) | Baltimore, 2014 to 2015; 653 census block groups | Vehicle volume; Walk Score stands in for pedestrians | Third |

## 2. Effects on Pedestrian Crashes

IRR is the incidence rate ratio: 1.20 means 20% more crashes. For NCHRP 893 and Schneider the table gives the exponent of the coefficient, with the interval computed from the standard error.

| Search | Condition | Quistberg (all locations) | NCHRP 893 (segments) | Other |
|---|---|---|---|---|
| S1 | Street width, per 10 feet | 1.09 (1.04 to 1.14) | — | — |
| S1 | Four through lanes against one; five or more | — | 1.76 (1.05 to 2.94); 2.31 (1.20 to 4.43); two and three lanes: no effect shown | Schneider: candidate, not retained |
| S2 | Three legs; four; five or more, against mid-block | 0.96 (0.83 to 1.14); 2.28 (2.00 to 2.61); 2.41 (1.78 to 3.26) | — | — |
| S3 | Principal arterial meeting other streets, against local streets | 4.98 (4.02 to 6.17) | — | — |
| S3 | Minor arterial or collector mixes, against local streets | 2.47 to 3.19 | — | — |
| S3 | Highway mixes, against local streets | 3.83 (2.43 to 6.03) | — | — |
| S4 | A bus stop | 1.19 (1.04 to 1.35) | 1.0014 per daily bus within 150 feet (1.0008 to 1.0020); dark: 1.0013 | Schneider: candidate, not retained |
| S5 | Schools | Not in the final model | — | Schneider: candidate, not retained |
| S6 | Each alcohol outlet for off-premise sale, per block group | — | — | Nesoff: 1.123 (1.065 to 1.184) |
| S6 | Each outlet for on-premise sale (bars) | — | — | Nesoff: 0.972 (0.940 to 1.004), no effect shown; 1.055 (1.033 to 1.081) without the other shops in the model |
| S7 | Each commercial property within 0.1 mile | — | 1.025 (1.017 to 1.034); dark: 1.030 (1.019 to 1.042) | Schneider: 1.038 (1.009 to 1.067) |
| S8 | Residents, per 100 nearby | 1.07 (1.03 to 1.12) | — | — |
| S8 | Homes, per 5 per acre | 1.10 (1.02 to 1.18) | — | — |
| S9 | 30 mph against 25; 35 against 25 | Not in the final model; full model 1.08 (0.35 to 3.34) and 1.05 (0.34 to 3.32), no effect shown | 3.62 (2.55 to 5.14); 5.32 (3.14 to 9.02), crashes in the dark only; 40 mph and above, no effect shown | — |
| S10 | One-way street | 0.65 (0.56 to 0.76) | 0.55 (0.38 to 0.80), crashes in the dark only | — |
| S11 | Slope | Not in the final model; full model 0.86 (0.75 to 0.99) | A negative sign for intersections in an earlier Seattle study, no value read | — |
| S12 | Parks | Not in the final model | — | — |

## 3. First Reading

- **These findings reach ordinary streets.** Both Seattle studies cover the whole street network of the city.
- **They concern pedestrian crashes only**, like the codified place factors.
- **The bar result disagrees with the codified rule.** RC-03 raises the risk near bars, and the Baltimore study shows no effect for them once other shops are counted. The studies measure different things: intersections against neighborhoods.
- **NCHRP 893's income variable stays out**, because median income is a label of the shelved tract task.
- **The main objection stands.** The network already reads lanes, legs, road class, stops and places.

- **Low cannot hold every condition as the study defines it.** Low has lanes but no street width; places but no parcels; census tracts but no blocks; and no homes per acre. Legs, road class, stops, daily buses, speed and one-way streets can be computed.
- **Missing volumes may explain part of the effects.** Quistberg had no direct count of pedestrians or vehicles for all places. In NCHRP 893 the speed limit follows the road class closely, so its speed effect may be one of road class.
- **Signals.** Quistberg pools intersections with and without signals, so protocol rule 7 allows a rule for all intersections, not one for unsignalized intersections only.

**Open point in the protocol.** It does not say which model counts when a study reports a full and a final one. Slope is the only case so far where the answer matters. The build chat will put the question to Evangelos when the search ends, and proposes the authors' final model.

## 4. Studies Added After the First Check (Values Not Checked Yet)

| Study | Finding | Status |
|---|---|---|
| Michigan Department of Transportation, RC-1603 (2013), Table 5-7; 101 signalized intersections in four cities, 2004 to 2012; both volumes controlled | Each bar within 0.25 mile: 1.047 (1.022 to 1.072) pedestrian crashes, computed from coefficient 0.04557 (SE 0.01199) | Rejected under criterion 1: a state report, neither peer reviewed nor from NCHRP or FHWA. It agrees with RC-03. |
| Same report, intersections and mid-blocks, bicycle crashes | Bus stops raise bicycle crashes; no value read | Rejected, same reason |
| Texas study, Sustainability 2022, 14(12), 7164; Austin, about 41,000 intersections and 20,000 segments, 2010 to 2019 | The table was cut off; lanes, speed and one-way values not read | Open |
| NCHRP Research Report 1064 (Project 17-84), pedestrian and bicycle models for the next Highway Safety Manual | The site refused the page | Open; the most relevant source left |

## 5. Work Left Before the End Date

- The Clearinghouse returned nothing usable in the first search. The build chat still has to search it condition by condition.
- Sources for S5, S9, S11 and S12, and any study of bicycle crashes or of all injury crashes.
- The full texts of Thomas et al. 2017 and Kumfer et al. 2019, which sit behind a paywall.
- An independent check of every value added later.

---
*Synapse Partners, LLC — Confidential and Proprietary*
