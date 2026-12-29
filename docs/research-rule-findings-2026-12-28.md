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
| Texas study, Sustainability 2022, 14(12), 7164; Austin, 19,194 intersections and 41,107 segments, 2010 to 2019 | The table was cut off; lanes, speed and one-way values not read | Open |
| NCHRP Research Report 1064 (Project 17-84), pedestrian and bicycle models for the next Highway Safety Manual | Section 7 | Read in full text |

## 5. Seattle Intersections, from Report 1064 (Checked Against the Page Images)

Tables 5 and 6 of Report 1064 (pages 28 and 29) reproduce the two Seattle intersection studies of Thomas et al. 2017, which sit behind a paywall. The studies cover 2007 to 2014, with 3,726 pedestrian and 3,120 bicycle crashes in the database; Table 6 prints a sample size of 1,753 for the bicycle model. They cover intersections with and without signals, and the models hold signals constant. The table below gives total crashes: the exponent of each coefficient, with the interval computed from the standard error.

| Search | Condition | Crash type | IRR |
|---|---|---|---|
| S1 | 7-8 total lanes at the intersection, against 3-6 | Pedestrian | 1.56 (1.22 to 1.98) |
| S1 | 9-26 total lanes, against 3-6 | Pedestrian | 1.61 (1.16 to 2.24) |
| S1 | 3-4 lanes on the largest leg, against 1-2 | Pedestrian | 0.9395 (0.7552 to 1.1688) (no effect shown) |
| S1 | 5-12 lanes on the largest leg, against 1-2 | Pedestrian | 1.50 (1.16 to 1.94) |
| S2 | Four legs, against three | Pedestrian | 1.83 (1.54 to 2.17) |
| S2 | Five or more legs, against three | Pedestrian | 1.96 (1.47 to 2.60) |
| S3 | Collector, against the lowest class | Pedestrian | 1.92 (1.39 to 2.66) |
| S3 | Minor arterial | Pedestrian | 3.23 (2.41 to 4.34) |
| S3 | Major arterial | Pedestrian | 3.36 (2.47 to 4.58) |
| S4 | Each daily bus within 150 feet | Pedestrian | 1.0016 (1.0010 to 1.0022) |
| S7 | Each commercial property within 0.1 mile | Pedestrian | 1.025 (1.018 to 1.032) |
| S11 | Average slope within 0.5 mile, per unit | Pedestrian | 0.9070 (0.8269 to 0.9949) |
| S1 | 3-4 lanes on the largest leg, against 1-2 | Bicycle | 1.01 (0.83 to 1.22) (no effect shown) |
| S1 | 5-12 lanes on the largest leg, against 1-2 | Bicycle | 1.36 (1.04 to 1.78) |
| S2 | Four legs, against three | Bicycle | 1.78 (1.53 to 2.07) |
| S2 | Five or more legs, against three | Bicycle | 1.97 (1.46 to 2.65) |
| S3 | Collector, against local | Bicycle | 1.35 (0.96 to 1.89) (no effect shown) |
| S3 | Minor arterial, against local | Bicycle | 2.48 (1.83 to 3.35) |
| S3 | Major arterial (table label: Major: Interstate), against local | Bicycle | 2.43 (1.77 to 3.34) |
| S7 | Each commercial property within 0.1 mile | Bicycle | 1.012 (1.004 to 1.020) |

- **Design rank.** The studies control for estimated pedestrian and bicycle volumes. Arterial class stands in for vehicle volume. By the protocol that is the third rank: control for one of the two volumes.
- **Local streets.** The share of local streets at the intersection goes with fewer crashes: from none to all, 0.35 (0.25 to 0.47) for pedestrians and 0.40 (0.28 to 0.58) for bicycles.
- **First source on bicycles.** These are the first bicycle values from a source that criterion 1 may accept.
- **Slope.** Steeper surroundings go with fewer pedestrian crashes. The extract does not state the unit of slope, so no rule can use the value yet. Total bicycle crashes show no slope term; crashes with a vehicle from the opposite direction rise with slope, 1.20 (1.01 to 1.41), and angle crashes fall, 0.81 (0.71 to 0.91).
- **Secondary source.** A rule must cite the original papers.
- **Same city as Quistberg and NCHRP 893.** The three studies overlap in place and years, so they do not confirm one another independently.

## 6. Leads from the Third Search (No Value Read in Full, None Checked)

| Lead | Conditions | What the extract shows |
|---|---|---|
| Mooney et al. 2016, American Journal of Public Health (AJPH.2015.302978); New York intersections | S4 | A bus stop goes with 120% more pedestrian injuries (51% to 220%), with estimated pedestrian volume in the model |
| London case-control study of cycling injuries (PMC6004034), 2013 and 2014, 6,244 injury and 6,046 control points, with modelled volumes of cyclists and vehicles | S3, S9 | Odds ratios in the final model: 30 mph against 20 mph 1.26 (1.12 to 1.42); 40 mph and above 0.64 (0.46 to 0.89); primary, secondary and tertiary roads against residential 1.52, 1.80 and 1.29, all three intervals above 1 |
| McArthur, Savolainen and Gates 2014 (Table 13 of Report 1064) | S5 | Models of child crashes near schools; every site is a school, so the study cannot show the effect of a school |
| Austin study (Sustainability 14(12), 7164), end of the regression table | S1, S4, S9, S10 | Lanes and transit stops raise pedestrian crashes. In one of the two models a higher speed limit and a one-way major street go with fewer crashes. The extract does not say which model covers intersections. |
| Clearinghouse, speed limits | S9 | Entry 11291: a lower limit on urban networks, 0.8273, fatal and serious crashes. It describes a change of limit, not a difference between streets. |

No source yet covers parks (S12). The search used 6 of its web calls in this round.

## 7. NCHRP Research Report 1064, Sections 3 and 5 (Checked Against the Page Images)

Evangelos supplied the whole report on December 28. Its models use streets and intersections of Minneapolis and Philadelphia. They control for vehicle volume and for pedestrian or bicycle volume, so the study takes the second design rank. The pedestrian and bicycle volumes are model estimates, and the Minneapolis estimates already use transit stops, road class and speed limit, which weakens the findings for S4 and S9. The table takes the expanded models of section 3, except the last row, which only a reduced model gives.

| Search | Kind of place | Condition | Crash type | IRR | Report table |
|---|---|---|---|---|---|
| S4 | Two-lane streets | Each transit stop within 1,000 feet | Pedestrian | 1.018 (1.006 to 1.030) | 86 |
| S4 | Two-lane streets | Each transit stop within 1,000 feet | Bicycle | 1.028 (1.008 to 1.049) | 99 |
| S5 | Four-lane streets | Each school within 1,000 feet | Pedestrian | 1.17 (1.03 to 1.34) | 88 |
| S5 | Two-lane streets | Each school within 1,000 feet | Bicycle | 1.16 (0.99 to 1.37), no effect shown | 99 |
| S5 | Four-leg signalized intersections | Each school within 1,000 feet | Bicycle | 1.12 (0.95 to 1.31), no effect shown | 119 |
| S6 | One-way streets | Each alcohol seller within 1,000 feet | Pedestrian | 1.013 (0.995 to 1.031), no effect shown | 91 |
| S6 | Four-leg signalized intersections | Each alcohol seller within 1,000 feet | Pedestrian | 1.019 (0.984 to 1.056), no effect shown | 112 |
| S6 | One-way streets | Each alcohol seller within 1,000 feet | Bicycle | 1.023 (1.007 to 1.039) | 103 |
| S6 | Four-lane streets | Each alcohol seller within 1,000 feet | Bicycle | 1.018 (0.998 to 1.038), no effect shown | 101 |
| S1 | One-way streets | Two lanes against one | Pedestrian | 0.62 (0.34 to 1.10), no effect shown | 91 |
| S1 | One-way streets | Three lanes against one | Pedestrian | 0.45 (0.23 to 0.88) | 91 |
| S1 | One-way streets | Two lanes against one | Bicycle | 0.40 (0.21 to 0.77) | 103 |
| S1 | One-way streets | Three lanes against one | Bicycle | 0.65 (0.32 to 1.30), no effect shown | 103 |
| S9 | Four-lane streets | Speed limit above 25 mph | Bicycle | 1.47 (0.62 to 3.50), no effect shown | 101 |
| S2 | Signalized intersections: four legs where a one-way street crosses a two-way street, against three legs | Four legs | Pedestrian | 2.72 (1.42 to 5.18) | 110 |

- **Sample.** 2,027 two-lane segments (413 pedestrian and 157 bicycle crashes), 550 four-lane segments (113 and 118), 982 one-way segments (129 and 80), and 127 four-leg signalized intersections (206 and 76). Table 65 of the report gives fewer segments and crashes (for example 1,357 two-lane segments with 250 pedestrian crashes) and does not explain the difference.
- **The likely successor to our codified place factors keeps one of the three.** For pedestrian crashes at four-leg signalized intersections, the model the authors recommend for the second edition holds no factor for bus stops or schools. It holds one for alcohol sellers, 1.019 each, whose interval includes no effect. The report proposes the model for inclusion; it does not decide the manual. The 2010 factors behind RC-01 to RC-03 are 2.78 and 4.15, 1.35, and 1.12 and 1.56. The alcohol factors use different units: 1.019 applies to each seller, so ten sellers give 1.21, while the 2010 factors apply to bands of 1 to 8 and of 9 or more.
- **Stop-controlled intersections.** The report gives no expanded model for them, and its authors do not recommend their pedestrian model, which rests on 4 crashes. They do recommend the bicycle model, which rests on 8.
- **Four printed inconsistencies.** The report's own adjustment factors differ from the exponents of its coefficients. Bicycle model: left-turn phasing 0.583 against 0.553, bicycle facilities 0.611 against 0.643. Pedestrian model: right turn on red 0.787 against 0.820, left-turn phasing 0.552 against 0.566. None enters a rule.
- **Section 5** models the chance of any crash without pedestrian or bicycle volumes. On one-way streets a speed limit of 30 mph or more goes with an odds ratio of 4.193 for bicycle crashes (p 0.005). It ranks third under the protocol.
- **Other results of the report.** S8: each doubling of the census tract's population goes with higher odds of a pedestrian crash, 1.281 on two-lane streets (p 0.021) and 2.519 at four-leg signalized intersections (p 0.008). S5: school density, bicycle crashes on two-lane streets, 1.015 (p below 0.001). S1: each foot of lane width goes with fewer crashes, 0.950 (pedestrian, two-lane), 0.931 (pedestrian, one-way) and 0.944 (bicycle, two-lane). Low has no lane width. S2: four legs against three, bicycle, 1.57 (0.67 to 3.67), no effect shown.
- **Dolatsara 2014**, a Michigan study reproduced in Tables 11 and 12: a bus stop at a signalized intersection goes with 2.56 times the pedestrian crashes (1.10 to 5.94) and 2.47 times the bicycle crashes (1.10 to 5.55). The build chat still has to check whether criterion 1 accepts the study.
- **Check.** An independent agent recomputed all 34 rows of sections 5 and 7 from page images and found every number right. It corrected parts of the text, and this version holds its corrections. Section 4 is in section 8 below.

## 8. NCHRP Research Report 1064, Section 4: a Published Risk Method (Checked; Stays Out of the Rule Set)

Section 4 adapts the crash model of the International Road Assessment Programme (iRAP) and its United States branch (usRAP) for the next Highway Safety Manual. It multiplies tabulated factors for pedestrian and bicycle crashes. Its urban version covers arterials only. An independent agent checked the values against page images and corrected the first draft of this section.

| Search | Factor for pedestrian crashes | Values | Report table |
|---|---|---|---|
| S1 | Lanes to cross, midblock and at intersection legs | Two 1.00; three 1.80; four 2.80; five 4.00; six 5.20; seven 6.60; eight 8.00 | 147 |
| S9 | Mean traffic speed | 20 mph 0.017; 25 mph 0.051; 30 mph 0.105; 35 mph 0.183; 40 mph 0.290 (parts of a formula, not ratios: 30 mph against 25 is 2.06) | 130 |
| S11 | Grade, crashes along the road | Under 7.5% 1.00; 7.5% to 10% 1.20; 10% and above 1.70 | 141 |
| S2 | Legs of the intersection | Three 1.10; four 1.20 | 153 |
| — | Type of crossing at midblock | From 0.00 (grade-separated, with fencing) to 6.70 (no facility) | 135 |

**Result: rejected under the approved criteria (register v67, D1).** The section is research that its authors propose for the manual, so the nine criteria apply.

- **Criterion 2 fails.** The tables give no interval and no standard error.
- **Criterion 3 fails in part.** The speed curve comes from Swedish data, and other sources come from Australia and New Zealand.
- **Nobody tested the method against crashes at single sites.** The authors compared it with existing manual models and scaled it to totals of California state highways. They say that it probably needs more calibration (page 273).
- **The report's own regressions point the other way on speed** for several road types (page 289).
- **Single factors mislead.** The method multiplies many factors, and Low lacks several of them: medians, crossing types, parking, lighting, and pedestrian and bicycle flows.
- **The case for it.** Its factors for lanes and grade would reach many more streets than RC-01 to RC-05. That low reach prompted the idea, and admitting the method now would bypass a criterion approved the same day.

The factors of RC-01 to RC-03 differ, because an adopted manual contains them. If the published second edition of the manual contains the section 4 factors, the question returns to Evangelos. Admitting them earlier would take a recorded exception by him before any training.

## 9. Studies Added at 23:40 UTC on December 28 (Checked and Corrected)

An independent agent fetched the sources again and recomputed every value. This version holds its corrections.

**Morency et al. 2012**, American Journal of Public Health (PMC3483951). Montreal Island, 1999 to 2003; 17,498 intersections; 19,568 injured people. The models control for traffic volume and income; for pedestrians and cyclists they also control for population density and commuting shares. The study ranks third. The outcome is people injured, from ambulance data, not crashes. The table gives event rate ratios: model 4, the last, for pedestrians and cyclists, and model 3, the last reported, for vehicle occupants.

| Search | Condition | Pedestrians | Cyclists | Vehicle occupants |
|---|---|---|---|---|
| S2 | Four legs against three | 3.44 (3.10 to 3.82) | 2.41 (2.18 to 2.66) | 4.72 (4.35 to 5.12) |
| S3 | At least one major road, against minor roads and collectors only | 2.39 (2.15 to 2.67) | 1.32 (1.17 to 1.50) | 3.52 (3.24 to 3.83) |

This is the first source for all three groups of road users. Injuries of vehicle occupants alone fail criterion 3 as written, so that column can give no rule. Whether its intersections with five or more legs are left out is not clear.

**Austin, Sustainability 14(12), 7164** (Tables 4 and 5). Negative binomial models of pedestrian crashes for Austin (19,194 intersections; 41,107 midblock segments) and for Texas (699,954 and 574,910). They control for vehicle miles and for modeled walking, so the study ranks second, a generous reading, because a travel survey stands behind the walking estimates. IRR, exponent of the coefficient:

| Search | Condition | Austin intersections | Austin midblock | Texas intersections | Texas midblock |
|---|---|---|---|---|---|
| S1 | Each lane of the major street | 1.45 (1.33 to 1.59) | 1.51 (1.41 to 1.61) | 1.14 (1.12 to 1.17) | 1.24 (1.22 to 1.27) |
| S2 | Each approach | Misprinted; probably 1.13 (0.99 to 1.29), no effect shown | — | 1.49 (1.43 to 1.55) | — |
| S3 | Arterial | 1.26 (0.95 to 1.66), no effect shown | 0.85 (0.72 to 0.9996), barely below no effect | 1.56 (1.45 to 1.68) | 1.22 (1.15 to 1.29) |
| S4 | Any transit stop within 0.25 mile | 1.46 (1.16 to 1.83) | 1.91 (1.60 to 2.28) | 1.69 (1.54 to 1.85) | 1.69 (1.59 to 1.81) |
| S8 | Residents, per 10,000 per square mile | 1.23 (1.07 to 1.43) | 1.70 (1.50 to 1.92) | — | — |
| S9 | Speed limit, per 5 mph | No effect shown | 0.84 (0.80 to 0.87) | 0.90 (0.89 to 0.92) | 0.94 (0.93 to 0.95) |
| S10 | One-way major street | 1.17 (0.83 to 1.65), no effect shown | 0.24 (0.17 to 0.33) | 1.10 (0.99 to 1.22), no effect shown | 0.40 (0.37 to 0.44) |

The Texas samples hold rural roads too, so criterion 3 fits only the Austin models. The first rows of the Austin intersection table are shifted up by one, which leaves the approaches row blank. The rows from vehicle miles down look sound, except one printed p-value (0.735, should be 0.364, one-way major street). Somebody must confirm the shift in the paper's PDF.

**Speed limits disagree.** NCHRP 893 reports more crashes in the dark at 30 and 35 mph. Austin's midblock model reports fewer crashes at higher limits, and both intervals exclude no effect. The two effects concern different crash types (crashes in the dark, all pedestrian crashes), so protocol section 3, point 5, does not settle the case by itself. The build chat will put it to Evangelos with the other open protocol point.

**Mooney et al. 2016** (PMC4880219), 532 intersections in New York City, 2007 to 2011: a bus stop goes with 2.20 times the pedestrian injuries (1.51 to 3.20). The model controls for estimated pedestrians, not for vehicles, so it ranks third.

**Not usable or not read.** FHWA-HRT-21-106 (corner radius; the brief gives no intervals for lanes or legs). Clearinghouse entry 3088 (Ukkusuri et al. 2011, New York; an equation, not read). A Los Angeles study of parks (PMC5512561) compares areas near and far from parks; the fetch service's limit kept the build chat from reading it.

### 9.1 Reach on Low (Status Job s720; No Outcome Read; Checked)

The core area of each Low draw holds 9,182 nodes where three or more streets meet, service roads left out. The other 31,040 nodes join two pieces of street, end one, or meet service roads. The rule-set note counts 8,986 intersections, probably because its count left out motorways. The core holds 36,539 street segments (1,920.5 km).

| Condition | Draw 1 | Draw 2 | Share of the 9,182 intersections or 36,539 segments |
|---|---|---|---|
| Four legs | 4,312 | 4,312 | 47% |
| Five or more legs | 226 | 226 | 2.5% |
| Largest leg with five or more tagged lanes, all nodes | 344 | 367 | — |
| One-way segments | 7,962 | 7,856 | 22% |
| Segments with four or more tagged lanes | 1,440 | 1,500 | 4% |
| Two-lane segments with a stop within 1,000 feet | 5,948 | 5,869 | 16% |
| Four-lane segments with a school within 1,000 feet | 797 | 835 | 2% |

The road-class counts and the stops near intersections in the log cover all 40,222 nodes, so they are not in the table. **Legs and one-way streets alone reach far more places than RC-01 to RC-05**, but the network already reads both.

**The leg counts are not counts of real intersections.** The code does not merge nodes, so a divided street that crosses another street gives two four-leg nodes, and a ramp merge counts as three legs. One-way segments include motorways and probably the halves of divided streets. Only 30% of the segments have a lane tag, so the lane counts are minimums. The school row leaves out the 260 preschools of Low.

## 10. Rules That the Findings Would Give, and Open Points

The independent agent applied the protocol to every study in this note. An asterisk marks a value that rests on a reprint in Report 1064.

| Search | Pedestrian crashes | Bicycle crashes |
|---|---|---|
| S1 | Each lane, Austin: 1.45 at intersections, 1.51 midblock | Two lanes against one on one-way streets, Report 1064: 0.40; largest leg with five or more lanes 1.36* |
| S2 | None: the best-ranked study shows no effect (misprinted row) | Four legs, Montreal: 2.41; Report 1064 ranks higher and shows no effect at signalized intersections |
| S3 | Arterial, Austin midblock: 0.85; intersections none | Major road, Montreal: 1.32 |
| S4 | A stop, Austin: 1.46 at intersections, 1.91 midblock | Each stop, two-lane streets, Report 1064: 1.028 |
| S5 | Each school, four-lane streets, Report 1064: 1.17 | None |
| S6 | None | Each alcohol seller, one-way streets, Report 1064: 1.023 |
| S7 | Each commercial property, segments, NCHRP 893: 1.025, if places may stand in for parcels | 1.012*, same condition |
| S8 | Density, Austin: 1.23 at intersections, 1.70 midblock | None |
| S9 | Per 5 mph, Austin midblock: 0.84; in the dark, NCHRP 893: 3.62 at 30 mph, 5.32 at 35 mph | None |
| S10 | One-way, Austin midblock: 0.24; in the dark, NCHRP 893: 0.55 | None |
| S11, S12 | None | None |

No study reports all injury crashes. **The protocol left eight points open.** Evangelos approved the most literal reading of the frozen text for each on December 28 (register v73). He knew the studies' values when he did so:

| No. | Point | Approved reading |
|---|---|---|
| 1 | The best-ranked study shows no effect. Does the next one step in? | No |
| 2 | Do ranking and the opposite-sign rule apply to each kind of place, or to the condition as a whole? | Each kind of place (section 3, point 7) |
| 3 | Are crashes in the dark a crash type of their own? | Yes |
| 4 | May a misprinted table give a value? | No, until the paper's PDF or its authors confirm it |
| 5 | Does a reprint in Report 1064 count as reading the primary source? | No; the build chat reads the original first |
| 6 | Full model or final model? | The authors' final model |
| 7 | May places stand in for commercial parcels? | No (criterion 5) |
| 8 | May injuries of vehicle occupants alone give a rule? | No (criterion 3) |

### 10.1 What the Approved Readings Leave Today

Evangelos supplied the Austin paper's PDF on December 28. An independent agent read its tables and measured the bars of Figure 6, which shows the effect of each variable.

**Intersections.** The PDF carries the same misprint. Figure 6 proves the shift: the bar for approaches (8.3%) fits the coefficient 0.123 and no other. The approaches value is therefore 1.13 (0.99 to 1.29), no effect shown. The text contradicts the table on lane width, minor-street medians, minor one-way streets and transit stops. The figure and the text both agree with the table on lanes (1.45). For density the figure agrees (7.4%) and the text does not (15%).

**Midblock.** The values for lanes, transit stops, density and one-way streets recompute correctly. The arterial value rounds to no effect, and the authors call it inconclusive, so it gives no rule. The one-way variable probably includes the halves of divided highways. Density is measured by traffic zone, while Low holds census tracts.

**Speed limits.** The paper gives a mean limit of about 57 mph in Austin, although about 71% of the roads are local. The variable cannot be the posted limit that Low holds, so criterion 5 rejects the finding (0.84). The conflict with NCHRP 893 disappears.

| Status | Findings |
|---|---|
| Can become rules after the search ends | Pedestrian, midblock (Austin): each lane 1.51, a transit stop within 0.25 mile 1.91, density 1.70 per 10,000 residents per square mile, one-way 0.24. Pedestrian: each school, four-lane streets 1.17 (Report 1064); in the dark, 30 mph 3.62, 35 mph 5.32, one-way 0.55 (NCHRP 893). Bicycle: two lanes on one-way streets 0.40, each stop on two-lane streets 1.028, each alcohol seller on one-way streets 1.023 (Report 1064); four legs 2.41 and a major road 1.32 (Montreal). |
| Decided on December 28 (register v74) | (K) Yes: Austin's lane value at intersections, 1.45 for each lane (pedestrian), can become a rule after the search ends. Density at intersections gives no rule. (L) No: New York's bus-stop value (2.20) does not step in, so no research rule covers stops at intersections. |
| No rule | Pedestrian: legs, major roads, density and transit stops at intersections, alcohol, commercial places. Slope and parks for both |

**One case still needs care.** Montreal's bicycle finding pools intersections with and without signals, while Report 1064 shows no effect of a fourth leg at signalized ones. The rule text must say which intersections it covers, and an independent agent checks it.

## 11. Last Searches (December 29, 01:00 UTC)

- **Parks (S12).** The Los Angeles study (PMC5512561) reports 1.52 times as many injuries per person near parks. Extracts show separate models for areas near and far from parks, not one adjusted effect of a park with an interval. The fetch service refused the full page four times. No other study with an interval came up, so S12 gives no rule unless the full text shows one.
- **Schools (S5).** The Toronto and Montreal studies cover children only and compare areas around schools. Report 1064 stays the only usable source.
- **Clearinghouse entry 3088** (New York, 2002 to 2006) gives an equation as a picture, for the share of one-lane streets in a census tract. The paper itself (Ukkusuri et al. 2012) is not open. Low's units are streets and intersections, so the build chat does not use it.
- **Originals.** The paper behind the Seattle pedestrian values is Transportation Research Record 2659, pages 212 to 223 (doi 10.3141/2659-23). The build chat found no open copy. The PDF of the Austin paper confirms its misprint (section 10.1).

## 12. Work Left Before the End Date

- The Los Angeles study's full text and the two Seattle papers, if Evangelos can supply them before December 30, 23:59 UTC.

---
*Synapse Partners, LLC — Confidential and Proprietary*
