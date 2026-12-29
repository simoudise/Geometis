# Expert Rules for Step 1: Candidates for Evangelos's Decision (Draft 1, December 29, 2026)

INTERNAL. Build chat. Register v65 makes Evangelos the first rule expert, and he accepts each expert rule one by one. Register v67 (D3) asks him to write one line, before he accepts a rule, on the results he had already seen. This note holds the candidates. **Nothing here is accepted, coded or frozen.** The counts come from status jobs s741 and s742, which read public data and no crash record.

## 1. Origin of the Candidates

The build chat wrote these rules from the patterns in section 3.1 of the design, two of which are Evangelos's or came from his comments. RE-01, RE-07 and RE-09 come from his event rule. The other rules are the build chat's proposals. They become expert rules only if he agrees that they are true from his own knowledge. The build chat also chose every distance and count below. It chose them from common walking distances, without looking at any crash result, and he may change each one.

**What each rule must do.** Each rule joins at least two kinds of things: places, stops, spaces and streets. A network can learn from one street's own attributes. These rules state something that sits in the relation between things.

**No published value.** Each rule says "raises" or gives a role. None carries a number, because no source supports one. The reasoned fact is present or absent.

## 2. Candidates for Step 1 (Crashes, T1)

The counts are for the 36,220 streets in the core of each Low draw, freeways and service roads left out. Both draws give the same count unless two numbers appear.

| Rule | Condition | Claim | Kind and risk | Streets where it fires |
|---|---|---|---|---|
| RE-01 | A street lies within 50 m of a venue that has at least 10 bars and venues within 200 m, at least two of them stage venues (theaters, music venues, clubs) | The street belongs to an entertainment district | R2 role; no risk claimed | 2,340 (6.5%) |
| RE-02 | A street crosses the straight line from a large venue (theater, music venue, performing arts venue, stadium, arena) to its nearest transit stop, when the stop is within 400 m | Guests cross this street in groups, often at night | R1; pedestrian crashes, raises | 331 (0.9%) |
| RE-03 | A street crosses the straight line from a school to the nearest park or playground, when it is within 400 m | Children cross this street outside school hours | R1; pedestrian crashes, raises | 609 (1.7%) |
| RE-04 | A street crosses the straight line between two stops within 100 m of each other that riders change between | Riders hurry across this street to catch the next vehicle | R1; pedestrian crashes, raises | 1,361 (3.8%) |
| RE-05 | An arterial passes within 150 m of a hospital, an assisted living home or a senior service | Older and less mobile people cross a busy street slowly | R1; pedestrian crashes, raises | 2,398 (6.6%) |
| RE-06 | A city street meets the end of a freeway ramp | Drivers leave the freeway at speed and meet people walking and cycling | R1; all injury crashes, raises | 225 (0.6%) |
| RE-07 | A street in an entertainment district (RE-01) is an arterial | Fast through traffic meets people who walk between venues at night | R1; pedestrian crashes, raises | 1,530 (4.2%) |
| RE-08 | A street with traffic stress level 3 or 4 borders a park that has a path through it | Walkers and cyclists can use the park path instead of the street | R2 role; no risk claimed | 293 and 343 (0.8% and 0.9%) |

An arterial is a street that OpenStreetMap classes as trunk, primary, secondary or tertiary.

## 3. Candidates for Step 2 (Event Congestion)

Step 2 runs only after step 1 reports and Evangelos decides to continue. Both rules need event schedules, which the graph does not hold (register v61, N8).

| Rule | Condition | Claim |
|---|---|---|
| RE-09 (his rule) | A concert venue near an entertainment district (RE-01) holds an event | Transit and streets around the venue become congested, even where the road network has an arterial |
| RE-10 | A stop near a venue, during that venue's event | Crowds slow boarding, so vehicles leave late |

## 4. Terms Read and Written, and Caveats

| Rule | Reads | Writes | Fires on Low; fires on missing data | Main caveat |
|---|---|---|---|---|
| RE-01 | uko:placeCategory, geometry | reo:functionalRole reo:ROLE_ENTERTAINMENT_DISTRICT_STREET | Yes; no | The number of streets depends on the count: 5 venues give 3,005 streets, 15 give 1,603, 20 give 1,043. |
| RE-02 | uko:placeCategory, uko:TransitStop and its subclasses, uko:RoadSegment, geometry | reo:riskCondition reo:RC_BETWEEN_VENUE_AND_STOP | Yes; no | A straight line is not a walking route. Small music venues count as large, because the graph holds no capacity. |
| RE-03 | uko:School and its subclasses, uko:placeCategory, uko:RoadSegment, geometry | reo:riskCondition reo:RC_BETWEEN_SCHOOL_AND_PARK | Yes; no | A park is one point, not its edge. The research search found no usable value for parks. |
| RE-04 | uko:hasTransferTo, uko:RoadSegment, geometry | reo:riskCondition reo:RC_BETWEEN_TRANSFER_STOPS | Yes; no | The graph links stops of different routes that lie close together. It does not count riders. |
| RE-05 | uko:Hospital, uko:AssistedLivingFacility, uko:placeCategory, uko:roadClassification, geometry | reo:riskCondition reo:RC_FRAIL_WALKERS_NEAR_ARTERIAL | Yes; no | The design's version needs an unsignalized crossing of four or more lanes. Low cannot show that a signal is absent, and only 30% of streets have a lane tag. |
| RE-06 | uko:roadClassification and its link subclass, geometry | reo:riskCondition reo:RC_RAMP_MEETS_CITY_STREET | Yes; no | This rule reads streets only, so it also belongs to the street-only experiment E2s. |
| RE-07 | The fact that RE-01 writes, uko:roadClassification | reo:riskCondition reo:RC_ARTERIAL_IN_ENTERTAINMENT_DISTRICT | Yes; no | It stands or falls with RE-01. |
| RE-08 | uko:bordersCommonSpace, uko:pathThroughCommonSpace, uko:levelOfTrafficStress | reo:functionalRole reo:ROLE_PARK_PATH_ALTERNATIVE | Yes; no | A park also attracts walkers, so the effect on crashes can go either way. |

## 5. Rules Left Out

| Candidate | Reason |
|---|---|
| Places in a mall with its own parking draw drivers (design, section 3.1) | It fires on 13 streets. |
| A street that gives the only crossing of a freeway or railroad | It fires on 11 to 62 streets, depending on the distance to the next crossing. |
| Streetcar tracks and cyclists | Published studies exist, so this is not expert knowledge. The frozen search list does not cover it. |
| School frontage without a marked crossing | It fires on missing data, and the research search covers schools. |
| Curb rules for pickups | Low holds no curb data. |

## 6. Decision on Each Rule

Evangelos fills this table in the chat. A rule without both answers does not enter step 1.

| Rule | Accept, edit or reject | Results he had already seen that bear on the rule (one line) | Build chat's recommendation |
|---|---|---|---|
| RE-01 | | | Accept |
| RE-02 | | | Accept |
| RE-03 | | | Accept |
| RE-04 | | | Accept |
| RE-05 | | | Accept |
| RE-06 | | | Accept |
| RE-07 | | | Accept |
| RE-08 | | | Reject for step 1, because the effect can go either way |

After he answers, the build chat writes each accepted rule as a SPARQL query, an independent agent checks it, and he sees a map of a sample of streets where it fires, with no crash shown (design, section 3.2). The rule set freezes only after the research search ends on December 30, 23:59 UTC.

## 7. New Ontology Terms

rules/proposed_terms.ttl holds the draft. The terms ship only as a release that he approves, together with the terms of the codified rules.

| Ontology | New terms |
|---|---|
| UKO | placeCategory (already proposed). None for the expert rules. |
| MLO | One individual of mlo:ReasoningRule per accepted rule; the property claimedDirection ("raises", "lowers" or "none"), which claim C5 needs |
| REO | The class FunctionalRole and the property functionalRole; two roles (RE-01, RE-08); five risk conditions (RE-02 to RE-05, RE-07) and one for ramps (RE-06) |

**Correction to earlier records.** Register v63 and the design say that the GKG has no district class. The ontology has one, uko:EntertainmentDistrict (UKO 15.16.1), but the Low graph holds no instance of it. RE-01 marks streets instead of creating districts, because the unit of T1 is a street or an intersection.

**No overlap with uko:SafetyConcern.** That class records a concern that somebody reported or identified at a place. A risk condition is a rule's conclusion.

---
*Synapse Partners, LLC — Confidential and Proprietary*
