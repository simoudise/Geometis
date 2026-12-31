# Expert Rules for Step 1: Candidates for Evangelos's Decision (Draft 2, December 29, 2026)

INTERNAL. Build chat. Register v65 makes Evangelos the first rule expert, and he accepts each expert rule one by one. Register v67 (D3) asks him to write one line, before he accepts a rule, on the results he had already seen. **Evangelos accepted all six rules on December 29 (register v75 to v85). Section 12 gives their final form, which replaces the conditions of section 2 where they differ. Nothing is frozen.** A devil's-advocate agent reviewed draft 1 and recounted its rules, and this draft applies its corrections. The agent then matched every number of draft 2 to the job logs; it did not recount RE-03 without closed schools or the intersections. The build chat read no crash record. On December 29 Evangelos named one San Francisco crash of May 2024 in the chat (register v78).

**Terms.** T1 is the crash-prediction task. Low is the San Francisco graph thinned to the data that a data-poor city has. GKG is the geospatial knowledge graph. An arterial here is a street that OpenStreetMap classes as trunk, primary, secondary or tertiary. The codified rules leave out trunk streets. C1 to C5 are the design's claims, and E1 to E9 are its experiments. C1 tests accuracy, C2 confidence, and C5 whether predictions follow the rules. E2 gives the network the rules' facts. E4 replaces them with facts mined from the data, and E5 moves them to the wrong streets.

## 1. Origin of the Candidates

The build chat wrote these rules. Only the event rule RE-09 is Evangelos's own. RE-01 defines the entertainment district that RE-09 needs, by the density of venues that he approved in register v63. RE-07 uses that district, but its claim about crashes is the build chat's. The report will say that the build chat proposed the rules and that Evangelos accepted, edited or rejected them.

The build chat also chose every distance and count. It saw how many streets several values would reach before it chose, and it saw no crash result. No source supports the values.

**Meaning of "raises".** A rule that raises crashes says that the street has more crashes, not that each person runs a higher risk. Most of these rules mark places where many people walk, and they cannot tell the two apart. No rule carries a number, because no source gives one.

**Limit.** Each rule joins at least two kinds of things: places, stops and streets. A network that reads the whole graph can also learn these relations. Experiments E4 and E5 test whether the rules add anything.

## 2. Candidates for Step 1

Evangelos should judge each claim from his own knowledge before he reads the counts in section 4.

| Rule | Condition | Claim |
|---|---|---|
| RE-01 Entertainment district | A street lies within 50 m of a venue that has at least 10 bars and venues within 200 m, itself included. At least two of them are stage venues: theaters, music and performing-arts venues, dance and comedy clubs, nightlife, karaoke, jazz or cabaret venues. | The street belongs to an entertainment district. The rule claims nothing about crashes. |
| RE-02 Venue and stop | A street crosses the straight line from a music, theater or performing-arts venue of any size, a stadium or an arena to its nearest transit stop (station entrances left out), when the stop is within 400 m. | Guests cross this street in groups, often at night, which raises pedestrian crashes. |
| RE-03 School and park | A street crosses the straight line from a school (preschools left out) to the nearest park or playground, when it is within 400 m. | Children cross this street outside school hours, which raises pedestrian crashes. |
| RE-04 Two routes | A street crosses the straight line between two stops that the graph links as a transfer (uko:hasTransferTo), that share no recorded route and that lie within 100 m of each other. | Riders who change vehicles cross this street in a hurry, which raises pedestrian crashes. No data show that riders change there. |
| RE-05 Older walkers | An arterial passes within 150 m of the map point of a hospital, an assisted living home or a senior service. | Older and less mobile people cross a busy street slowly, which raises pedestrian crashes. |
| RE-07 District arterial | An arterial belongs to an entertainment district (RE-01). | Through traffic meets people who walk between venues at night, which raises pedestrian crashes. If Evangelos rejects RE-01, RE-07 leaves too. |

RE-01, RE-02, RE-03 and RE-05 leave out places that the source marks as permanently closed. A place without a status counts as open: 333 of the 1,753 bars and venues have none. Every rule fires on Low. No rule fires because a street, stop or place is missing. (Correction, December 31, register v89: RE-04 can fire because a route link is missing. It stays in E2 as a stated exception.)

## 3. Overlap with the Research Search

The research search (docs/research-rule-findings-2026-12-28.md) already covered some of these conditions. All values are for pedestrian crashes.

| Rule | What the search found |
|---|---|
| RE-01, RE-07 | No rule for alcohol sellers, commercial places or arterials |
| RE-02, RE-04 | A stop within a quarter mile raises crashes on streets between intersections (1.91). No research rule covers stops at intersections (register v74). |
| RE-03 | No rule for parks. Each school raises crashes on four-lane streets (1.17). |
| RE-05 | No rule for arterials. The search did not cover hospitals or senior homes. |

## 4. Reach on Low

(Correction, December 31: these are T1's units inside the city. T1's label table also holds 10,859 units outside it; see docs/step0-specification-2026-12-31.md, section 4.) Status job s746 counted T1's units: 35,478 street segments and 16,640 intersections in the core. Freeways, ramps, link pieces, service roads, tracks and ways of unknown type are left out. T1 counts a crash at an intersection for the intersection, not for the street. Both draws of Low give the same counts.

| Rule | Streets | Intersections at the ends of those streets |
|---|---|---|
| RE-01, 10 venues | 2,077 (5.9%) | 874 (5.3%) |
| RE-01, 5 venues; 20 venues | 2,832; 920 | 1,225; 376 |
| RE-02 | 316 (0.9%) | 249 (1.5%) |
| RE-02, stadiums and arenas only | 38 (0.1%) | 31 (0.2%) |
| RE-03 | 592 (1.7%) | 442 (2.7%) |
| RE-04 | 1,325 (3.7%) | 890 (5.3%) |
| RE-05 | 2,317 (6.5%) | 1,092 (6.6%) |
| RE-07, 10 venues | 1,358 (3.8%) | 650 (3.9%) |

## 5. Terms and Caveats

| Rule | Terms read | Term written | Main caveat |
|---|---|---|---|
| RE-01 | uko:placeCategory, uko:operatingStatus, geometry | reo:ROLE_ENTERTAINMENT_DISTRICT_STREET | The reach depends strongly on the count of venues. |
| RE-02 | uko:placeCategory, uko:operatingStatus, uko:TransitStop and its subclasses without uko:StationEntrance, geometry | reo:RC_BETWEEN_VENUE_AND_STOP | A straight line is not a walking route. The graph holds no venue capacity. |
| RE-03 | the school classes without uko:Preschool, uko:placeCategory, uko:operatingStatus, geometry | reo:RC_BETWEEN_SCHOOL_AND_PARK | The graph gives the park as one point here, not as its edge. |
| RE-04 | uko:hasTransferTo, the routes of each stop, geometry | reo:RC_BETWEEN_STOPS_OF_TWO_ROUTES | The graph computed almost all of these links from distance. The rule mostly marks places with many stops. |
| RE-05 | uko:Hospital, uko:AssistedLivingFacility, uko:placeCategory, uko:operatingStatus, uko:roadClassification, geometry | reo:RC_OLDER_WALKERS_NEAR_ARTERIAL | Of the 221 places, 169 are tagged as hospitals, and some are probably departments or offices. The design's version also needs a crossing of four or more lanes without a signal, which Low cannot show. |
| RE-07 | the fact that RE-01 writes, uko:roadClassification | reo:RC_ARTERIAL_IN_ENTERTAINMENT_DISTRICT | It rests on the same evidence as RE-01. |

**Effect on the approved tests.** Claims C1 and C5 use all injury crashes, while these rules speak of pedestrian crashes only. RE-01 claims no direction, so it cannot count in C5. No rule here belongs to the street-only experiment E2s.

## 6. Rules Left Out

| Candidate | Reason |
|---|---|
| RE-06: a freeway exit ramp ends at a city street | It reads streets only. The travel direction is missing on 77 and 70 of the 283 ramp pieces in the two draws, so nobody can say reliably which ramps are exits. The pieces with a known direction give about 79 and 73 streets. |
| RE-08: a park path beside a high-stress street (design, section 3.1) | It claims no crash effect, because a park also attracts walkers. It fires on under 1% of streets, and Low lacks the stress level for 37% of them. |
| Places in a mall with its own parking (design, section 3.1) | Only 13 streets meet a mapped driveway or parking aisle and lie near a place in a mall. |
| The only crossing of a freeway or railroad | It fires on 11 to 62 streets, depending on the distance to the next crossing. |
| Streetcar tracks and cyclists | This is a question for published research, and the frozen search list does not cover it. |
| School frontage without a marked crossing | It fires on missing data. |
| Curb rules for pickups | Low holds no curb data. |

Counts in this table other than RE-06 include link pieces. Evangelos can bring any of these rules back.

## 7. Candidates for Step 2 (Event Congestion)

Step 2 runs only after step 1 reports and Evangelos decides to continue. Both rules need event schedules, which the graph does not hold (register v61, N8). He does not need to decide on them now.

- **RE-09, his rule (register v60):** "a {concert_venue} NEAR an {entertainment_district} results-in congestion during {event} in {concert_venue} even when the {road_network} has {arterial_road}".
- **RE-10, from the design:** A stop near a venue has slow boarding during the venue's event, so vehicles leave late. The rule still needs a distance and a time window.

## 8. Decisions

**Each rule.** Evangelos gives four answers for RE-01 to RE-05 and RE-07:

| Rule | Accept, edit or reject | Reason from his own knowledge | His distances and counts | Results he had already seen (one line) |
|---|---|---|---|---|
| RE-01 | Accept as stated, provisional (December 29, register v75) | Nashville, Austin and New York have such districts. | No change; the distances appear right to him | As for RE-03 |
| RE-02 | Accept as stated, provisional (December 29, register v76 and v77) | He often goes to the SAP Center in San Jose and to the Opera at the War Memorial in San Francisco, and he sees the risk of accidents there. | No change | Two incidents near the SAP Center in San Jose; for San Francisco, as for RE-03 |
| RE-03 | Accept as stated, provisional (December 29, register v78 and v79) | He has seen children crossing in Menlo Park and San Francisco. He has not witnessed a crash there. | No change | One San Francisco crash inside T1's outcome window (May 2024, near Francisco Middle School) and two in San Jose. He found them in a database of incidents that his firm maintains, while he judged the rules. It is the only San Francisco crash of 2024 or 2025 that he saw there (register v82). |
| RE-04 | Accept as stated, provisional (December 29, register v82) | He has seen riders hurry across Mission Road and McLellan Drive between the BART (Bay Area Rapid Transit) station and the buses, in both directions. | No change | As for RE-03 |
| RE-05 | Accept as stated, provisional (December 29, register v80 and v82) | He has seen older people cross slowly near Kensington Place, a memory-care home in Redwood City. | No change | A crash at a hospital in Santa Clara; for San Francisco, as for RE-03 |
| RE-07 | Accept as stated, provisional (December 29, register v81 and v82) | He has seen people walk between venues across a busy street at night, on Broadway near Times Square in New York. | No change | A crash in Orlando in 2021; for San Francisco, as for RE-03 |

The last column should name any crash map of San Francisco he remembers, the December 25 teacher check, and the research values he read on December 28, where they bear on the rule.

These answers are provisional. The build chat then writes each rule as a SPARQL query (SPARQL is a query language for graphs), and an independent agent checks it. Evangelos sees a map of a sample of streets where the rule fires, with no crash shown. He then gives his final answer, and only that answer lets the rule enter step 1. The rule set freezes only after the research search ends on December 30, 23:59 UTC.

**Three questions for all rules, answered on December 29: yes to M, N and O (register v82).** For N, his reasons in the table above say what each rule adds.

| No. | Question | Build chat's recommendation |
|---|---|---|
| M | T1 scores many crashes at intersections. Should each rule also mark the intersections at the ends of its streets? This widens the rules, because the end of a street can lie farther away than the rule's distance. Section 4 gives the number of intersections. | Yes |
| N | May an expert rule use a condition that the research search left without a rule, such as parks or arterials? | Yes, if he writes what the rule adds beyond that condition |
| O | The frozen pass-rule supplement groups units by how many rules fire and whether they agree (claim C2). It does not say how a rule without a direction counts. Should only rules that claim a direction count? The answer changes only these groups. RE-01's facts still enter experiment E2. The frozen text does not change; the test plan's change log records the answer before any run. | Yes. RE-01 and RE-07 then do not count the same evidence twice. |

## 9. New Ontology Terms

rules/proposed_terms.ttl holds the draft. The terms ship only as a release that he approves, together with the terms of the codified rules. UKO is the urban ontology, MLO the label ontology and REO the event ontology.

| Ontology | New terms for the expert rules |
|---|---|
| UKO | The property operatingStatus (whether the source marks a place as open or closed), and placeCategory, which the codified rules already need |
| MLO | One individual of ReasoningRule per accepted rule; the properties claimedDirection and claimedCrashType |
| REO | The class FunctionalRole and the property functionalRole; one role; five risk conditions |

- **District classes.** Register v63 and the design say that the GKG has no district class. The ontology has uko:EntertainmentDistrict and uko:NightlifeDistrict (UKO 15.16.1), but no node of Low uses either. RE-01 marks streets instead of creating districts, because T1 scores streets and intersections, and because it counts theaters and bars together.
- **Safety concerns.** uko:SafetyConcern records a concern that somebody reported or identified. As a precaution, UKO also marks it as derived from crash data, so no rule may write it.

## 10. Queries and Maps (December 29)

The six rules are written as SPARQL queries (rules/expert) and as SQL views (rules/sql/expert.sql). Job 648 ran them on both draws of Low. The SQL views and separately written code gave the same streets and intersections for every rule, and the counts equal section 4. The SPARQL text agreed with both in five areas of 500 m by 500 m; it is too slow in our test tool for the whole city. An independent agent recounted every rule on draw 1 with its own code and got the same numbers. It read the queries against section 2 and found that they follow the accepted wording.

**Readings that the queries make.** A stop comes from the transit schedules; a station that only the place data list does not count. RE-02 also reads tennis and track stadiums, which changes no count. RE-04 reads only pairs that the graph links as a transfer, which leaves out 13 streets.

**Three questions that the maps raised.**

| No. | Question | Build chat's recommendation |
|---|---|---|
| P | The map cuts streets into short pieces, often a few meters before a crossroads. A marked piece then does not touch the crossroads, and the rule misses it. Should the rule go on along the street to the next intersection, up to 20 m? | Yes. This is what "the intersections at the ends of its streets" means to a reader. |
| Q | RE-02 does not read the place category for opera and ballet (7 places). Should it? | Yes. It adds one street piece, and the Opera is his own example. |
| R | RE-05 does not read retirement homes (79 places). Should it? | Yes. Older people live there. It adds 748 street pieces to 2,317. The category "nursing" (55 places) stays out, because it does not say whether it means a home or a service. |

| Rule | Intersections now | With P |
|---|---|---|
| RE-01 | 874 | 1,065 |
| RE-02 | 249 | 453 |
| RE-03 | 442 | 835 |
| RE-04 | 890 | 1,220 |
| RE-05 | 1,092 | 1,263 |
| RE-07 | 650 | 770 |

The maps show the whole city and four places drawn at random for each rule, with no crash.

## 11. Evangelos's Answers on the Maps (December 29, Register v83)

He confirmed RE-02 and RE-04 and said yes to P, Q and R. He named two faults, and the build chat looked for their causes (jobs 650 and 651). Neither change below is made before he decides. RE-03 has no answer on the map yet.

**S. The Tenderloin in RE-01 and RE-07.** He said that the Tenderloin is not an entertainment district. No count of venues separates it from the districts he accepts, because it is one of the densest parts of the city: RE-01 marks 256 of its 562 street pieces, and it still marks 198 with 15 venues and 149 with 20. The city's outline of the Tenderloin also holds the theater district: the Geary, Curran, Golden Gate and Warfield theaters and the Great American Music Hall. Options:
- *S1, recommended:* keep the rule. It then says that venues are dense there, not that the neighborhood is known for entertainment. The report states his objection.
- *S2:* leave out every street inside the city's outline of the Tenderloin. The theaters leave too. Low holds no neighborhoods (register v63), so the outline would be a fixed exception for San Francisco that no other city can reuse.

**T. The hospitals in RE-05.** He was right about close-up 2. The listings tagged as hospitals there include "V1 Private Jets" and a listing of St. Jude Children's Research Hospital, whose hospital is in Memphis. Of the 169 such listings in Low, 72 lie more than 100 m from any building that the map marks as a hospital. Proposal: read the 44 buildings mapped as hospitals instead of the listings. With decision R the rule then marks 2,271 street pieces instead of 3,065. The proposal has two costs: the building layer lacks some real hospitals (Laguna Honda, St. Mary's and the Van Ness campus of California Pacific Medical Center), and some doubtful senior listings stay. Near the Embarcadero, within 500 m, the marks fall from 173 to 73 street pieces. The rest come from "Overcoming The Challenge", "Verne S Doxey Inc", "Seniorly" and On Lok Senior Health Services.

**His reasons (register v84).** The Tenderloin "is a dangerous area", and the other area "is inside a mall (The Embarcadero center)".
- *Danger.* A rule must not leave out a place because of its known crashes, since the test predicts those crashes. If he means crime, the reason does not concern venues. Either way, S1 stands as the recommendation.
- *Mall.* The graph links none of these listings to a mall, and they lie 236 to 573 m from the listings of the Embarcadero Center (job 653). A condition on malls would therefore change nothing; proposal T removes the hospital listings.

An independent agent recounted the numbers of this section with its own code (job 652).

## 12. Final Form of the Six Rules (December 29, Register v85)

He decided S1 (keep the Tenderloin) and T (hospital buildings), and he confirmed RE-03 on its map. These changes against section 2 apply:
- **Every rule (M, P)** marks its streets and the intersections that they reach: the intersection where a street piece ends, or the first one up to 20 m on along the street where the map only splits the street.
- **RE-02 (Q)** also reads opera and ballet venues.
- **RE-05 (R, T)** reads buildings that the map marks as hospitals, assisted living homes, senior services and retirement homes. The listings tagged as hospitals no longer count.
- **RE-01 and RE-07 (S)** do not change. They mark dense venues. The report says that Evangelos does not consider the Tenderloin an entertainment district.

Job 654 ran the final form on both draws. The SQL views and separately written code agree for every rule on the whole core, and the SPARQL text agrees with both in six windows. Both draws give the same counts. An independent agent recounted draw 1 with its own code and marked exactly the same streets and intersections (job s800).

| Rule | Street pieces, of 35,478 | Intersections, of 16,640 |
|---|---|---|
| RE-01 | 2,077 | 1,065 |
| RE-02 | 317 | 455 |
| RE-03 | 592 | 835 |
| RE-04 | 1,325 | 1,220 |
| RE-05 | 2,271 | 1,244 |
| RE-07 | 1,358 | 770 |

Two more terms join the proposed release: uko:buildingClass and uko:reachesIntersection.

---
*Synapse Partners, LLC — Confidential and Proprietary*
