# The 13 Research Rules (December 31, 2026)

INTERNAL. Build chat. **Draft: Evangelos has not accepted these rules.** The search ended on December 30, 2026, at 23:59 UTC. No new paper arrived after the last note, so the rules below cover exactly the findings that docs/research-rule-findings-2026-12-28.md, section 10.1, leaves. Nobody read a crash record, and nothing trained.

Two independent agents checked the first draft on December 31. All values were right, and a separate recount matched every fact on both draws. The agents also found that several rule texts strayed from their studies or from the protocol; this version holds the corrections (section 6).

Each rule is a SPARQL file in 07-gkg-builder/spectra/nesy/rules/research with the same logic as SQL (rules/sql/research.sql). One table in make_research_rules.py writes both.

## 1. The Rules

A value says how many times the crashes of the base case the study found, with the other conditions of the study's model held equal. RR-12 and RR-13 count injured cyclists for whom an ambulance was sent, not crashes.

| Rule | Condition | Outcome | Value | Base case | Source |
|---|---|---|---|---|---|
| RR-01 | A two-way street has two to six lanes | Pedestrian, midblock | 1.51 for each lane after the first (up to 7.81) | One lane | Austin |
| RR-02 | A transit stop lies within 0.25 mile of the street's middle | Pedestrian, midblock | 1.91 | No stop | Austin |
| RR-03 | The census tract has 10,000 or more residents per square mile | Pedestrian, midblock | 1.70 | No residents | Austin |
| RR-04 | The street is one-way | Pedestrian, midblock | 0.24 | Two-way | Austin |
| RR-05 | The major street at an intersection of three or more legs has two to six lanes | Pedestrian, intersection | 1.45 for each lane after the first (up to 6.52) | One lane | Austin |
| RR-06 | A four-lane two-way street has schools within 1,000 feet of its middle | Pedestrian, street | 1.17 for one, 1.38 for two or more | No school | Report 1064, Table 88 |
| RR-07 | The posted limit is 30 or 35 mph | Pedestrian, street, in the dark | 3.62 or 5.32 | 25 mph | NCHRP 893, Table 17 |
| RR-08 | The street is one-way | Pedestrian, street, in the dark | 0.55 | Two-way | NCHRP 893, Table 17 |
| RR-09 | A one-way street has two lanes | Bicycle, street | 0.40 | One lane | Report 1064, Table 103 |
| RR-10 | A two-lane two-way street has stops within 1,000 feet of its middle | Bicycle, street | 1.03 for one stop, up to 1.36 for 11 or more | No stop | Report 1064, Table 99 |
| RR-11 | A one-way street of one to three lanes has alcohol sellers within 1,000 feet of its middle | Bicycle, street | 1.02 for one, up to 1.26 for ten or more | No seller | Report 1064, Table 103 |
| RR-12 | An intersection without a mapped signal has four legs | Injured cyclists, intersection | 2.41 | Three legs | Montreal |
| RR-13 | An intersection of three or four legs has at least one major road | Injured cyclists, intersection | 1.32 | Only minor roads | Montreal |

These values describe associations between places. They do not show that a change to a street would change its crashes by the same factor.

**Rules that fire on missing data.** The frozen supplement (docs/pass-rule-supplement-2026-12-27.md, section 4) lets such rules enter experiment E2m only, and E2m decides no claim.
- RR-01, RR-06 and RR-10 need a two-way street, and Low records most streets without any one-way tag. Each therefore has two forms. The first fires where the map records the street as two-way and enters E2. The twin (RR-01m, RR-06m, RR-10m) fires where the tag is missing and enters E2m.
- RR-12 leaves out intersections whose mapped signal is known to stand before 2024. Low maps few of the city's signals, so a missing signal does not show that an intersection has none. RR-12 would enter E2m only, and only if Evangelos keeps it (question X).

## 2. Readings the Build Chat Chose

Each reading fills a gap between a study and the graph. The build chat made these readings before any training, but after it saw how the inputs spread over the Low draw. No crash outcome played a part.

1. **Counts stop at a limit.** RR-01 and RR-05 stop at six lanes, the most in Austin. Report 1064 does not say how far its counts go, so RR-06, RR-10 and RR-11 stop at the lowest count of the last class in its tables (two or more schools, 11 or more stops, ten or more sellers).
2. **Density stops at one step, well inside the study's range.** The study's segments average 3,775 residents per square mile (standard deviation 3,282, maximum 64,812). The middle San Francisco street lies in a tract of about 20,400. The formula would give a tract at the study's maximum 31 times the crashes of an empty one. The averages suggest that few Austin streets had such densities; the paper gives no distribution. RR-03 therefore gives 1.70 from 10,000 on and no more. Tracts just below 10,000 get nothing. **Evangelos decides (question U).**
3. **Only posted speed limits count in RR-07.** Low fills missing limits with the median of the road class, and nobody posted those (question V).
4. **Closed places do not count**, as in the expert rules. RC-02 and RC-03 still count them (question W).
5. **Preschools do not count in RR-06**, as in expert rule RE-03. Report 1064 does not define a school. RC-02 does count preschools.
6. **Four legs at signals (question X).** Report 1064, Table 117, ranks above Montreal. It shows no effect of a fourth leg at signalized intersections where a one-way street crosses a two-way street (1.57, 0.67 to 3.67). Under the approved readings 1 and 2 (register v73), Montreal's value does not step in for that kind of place. The report does not cover other signalized intersections. The present text of RR-12 goes further and leaves out every signal known to stand before 2024. It has another fault: it reads a missing signal as no signal, while decision R1 (register v64) lets only rules use signals that need a signal to be present.
7. **Lanes on one-way streets.** Report 1064, Table 91, finds fewer pedestrian crashes on one-way streets with three lanes than with one (0.45, 0.23 to 0.88). Austin finds more with each lane. Both studies rank second, and both intervals exclude no effect, so the protocol gives no rule there (section 3, point 5).
8. **Legs.** Service roads, tracks and unknown ways are not legs. Of the 16,640 intersections, 9,182 have three or more legs; 4,193 of the others join two street pieces and a service road, and 3,164 have at most one street piece. Austin and Montreal study intersections of three or more legs, so RR-05, RR-12 and RR-13 leave the others out.
9. **Major roads** are trunk, primary, secondary and tertiary streets, as in the expert rules. The codified rules leave out trunk. Montreal counts collectors as minor roads, and some tertiary streets may be collectors.
10. **The major street** of an intersection is the leg of the highest road class, without motorways and their ramps. If no leg of that class has a lane tag, RR-05 gives no fact.
11. **Ramps.** Montreal left out intersections joined to expressway ramps. RR-12 and RR-13 leave out nodes that touch a motorway or its ramp; ramps of other classes stay. Montreal also left out intersections with more than 80,000 vehicles a day, which the rules do not check.
12. **Divided roads.** Low does not map medians. A one-way street may be half of a divided road, and a divided road can show two four-leg nodes at one crossing.
13. **Trunk streets** count, although Austin leaves out freeways and highways.

## 3. Reach on Low

Job 661 ran the rules on both draws. SQL and separately written numpy code gave the same facts and values on the whole core. The SPARQL text agreed with both in nine small windows for each draw, and every rule fired in at least one.

| Rule | Draw 1 | Draw 2 | Share of streets or intersections (draw 1) | Experiment |
|---|---|---|---|---|
| RR-01 | 777 streets | 927 | 2.2% | E2 |
| RR-02 | 34,818 streets | 34,818 | 98.1% | E2 |
| RR-03 | 27,543 streets | 27,543 | 77.6% | E2 |
| RR-04 | 7,414 streets | 7,306 | 20.9% | E2 |
| RR-05 | 4,047 intersections | 4,016 | 24.3% | E2 |
| RR-06 | 61 streets | 57 | 0.2% | E2 |
| RR-07 | 1,666 streets | 1,731 | 4.7% | E2 |
| RR-08 | 7,414 streets | 7,306 | 20.9% | E2 |
| RR-09 | 2,229 streets | 2,203 | 6.3% | E2 |
| RR-10 | 516 streets | 644 | 1.5% | E2 |
| RR-11 | 3,501 streets | 3,426 | 9.9% | E2 |
| RR-13 | 4,744 intersections | 4,744 | 28.5% | E2 |
| RR-12 | 4,025 intersections | 4,040 | 24.2% | E2m |
| RR-01m | 4,705 streets | 4,572 | 13.3% | E2m |
| RR-06m | 392 streets | 439 | 1.1% | E2m |
| RR-10m | 3,187 streets | 3,021 | 9.0% | E2m |

About 30% of the streets carry a lane tag; the rules that read lanes are silent on the others.

**What the reach shows.**
- RR-02 marks almost every street, so it tells almost no streets apart. RR-03 marks three streets of four. The protocol does not drop a rule for its reach, so both stay.
- RR-04, RR-07, RR-08 and RR-12 mostly repeat one attribute that the network already reads. What they add is the published value and the comparison with the base case. Mined facts (E4) can copy such rules almost exactly, and moved facts (E5) can hardly move those of RR-02.
- RR-02, RR-06, RR-10 and RR-11 join a street to the places or stops around it.
- Every research rule speaks of pedestrians or cyclists only. The main test (claims C1 and C5) scores all injury crashes.

## 4. Use of the Values

**In reasoned labels (R5).** A model's values may be multiplied only with other values of the same model, because each study held its own other conditions equal. RR-01 to RR-04 share one model, RR-07 and RR-08 one, RR-09 and RR-11 one, and RR-12 and RR-13 one. The base rate of an R5 label is the mean of the road class and area type, which already includes streets with several lanes, stops and dense tracts. The label must therefore divide by the class's average factor. The specification for Step 0 will say so.

**In the confidence groups (claim C2).** E2 groups units by how many rules fire and whether they agree. Three points need a rule before the freeze (question Y):
- RR-04 and RR-08 mark the same streets, so one fact would count twice.
- Nothing says how a pedestrian rule and a bicycle rule agree or disagree.
- RR-02 fires on 98.1% of streets, so almost no street would stay in the group where no rule fires.

## 5. New Terms

The research rules need uko:speedLimitSource, uko:residentsPerSquareMile, mlo:baseCase, mlo:claimedLighting, 12 risk conditions and 16 rule individuals. The draft release (rules/proposed_terms.ttl) now holds 73 terms for all three rule sets. Every rule carries its source, version, claimed direction and mark for missing data; every rule that claims a direction also carries a crash type. The build chat dropped reo:inferredProperty from the draft, because no rule uses it. REO 1.8.17 already holds the two lighting terms that RR-07 and RR-08 need.

## 6. What the Check of December 31 Changed

| Rule | First draft | Now |
|---|---|---|
| RR-01 | All streets | Two-way streets only (reading 7), with a twin for missing tags |
| RR-02 | Distance from any point of the street | Distance from its middle, as in the study |
| RR-05, RR-13 | Any node | Three or more legs; three or four |
| RR-06, RR-10 | A missing one-way tag read as two-way | Split into two forms |
| RR-07 | All limits except class medians | Posted limits only; the same streets |
| RR-12 | All intersections | No signal known to stand before 2024; marked as firing on missing data; may leave the set (question X) |
| RR-12, RR-13 | Vehicle-bicycle crashes | Injured cyclists |

## 7. Questions for Evangelos

| Letter | Question | Recommendation |
|---|---|---|
| U | RR-03: one step of 1.70 from 10,000 residents per square mile on, or multiply up to the study's maximum? | One step. The study's streets rarely reach San Francisco's densities. |
| V | RR-07: leave out speed limits that Low fills with the median of the road class? | Yes. Nobody posted them. They cover 1,128 streets at 30 mph in draw 1. |
| W | RC-02 and RC-03: stop counting permanently closed places, as every other rule does? | Yes. RC-02 goes from 209 to 203 intersections (draw 1) and from 204 to 197 (draw 2). RC-03 does not change. |
| X | RR-12 (four legs, cyclists): drop it, keep it for all intersections as an exception, or keep it in E2m only? | Drop it. Low cannot tell which intersections have signals, and the rule only restates the count of legs. |
| Y | Confidence groups (C2): count RR-04 and RR-08 as one rule, compare directions only between rules for the same road user, and leave RR-02 out of the groups, although its facts stay in E2? | Yes to all three. |

After his answers the build chat puts the terms of rules/proposed_terms.ttl before him as one ontology release, freezes the rule set with a hash, and hands item B4 to the verification chat.

---
*Synapse Partners, LLC — Confidential and Proprietary*
