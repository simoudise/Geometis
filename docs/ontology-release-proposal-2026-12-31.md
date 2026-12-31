# Ontology Release for the Reasoning Rules: Proposal (December 31, 2026)

INTERNAL. Build chat. **Evangelos approved this release on December 31 (register v87).** The build chat built it the same day: UKO 15.17.0, TKO 8.7.4, MLO 1.13.0, REO 1.9.0 and FKO 1.2.17 in 01-ontologies.

## 1. What the Release Adds

The rules read some map values and write facts that the released ontologies cannot name. The release adds 71 terms: 6 to UKO (the urban knowledge ontology), 27 to REO (the route event ontology) and 38 to MLO (the mobility label ontology). Of these, 26 are the rules themselves and 19 are the risk conditions they write. The release changes and removes no released term.

- **Reading.** The new UKO attributes name values that the graph's source tables already hold, such as a place's category, or values that a job computes, such as residents per square mile.
- **Writing.** Each reasoned fact is an mlo:LabelAssignment, the record that the Trip Labeling Pipeline already uses. The new terms add which rule produced the fact and what the fact says: a risk condition, a functional role or a share of crash types.
- **Tracing.** Each rule carries its source, so a reader can go from a fact to the rule and from the rule to the study, the manual or the expert behind it.

**Terms that step 1 does not use.** The class for system-generated rules stands ready for later. RC-04, RC-05 and their relation reo:crashShareFor stay in the rule store, but no experiment of step 1 uses them (register v86).

**Effect on the frozen graphs.** The release adds terms only. Neither geometis nor geometis_common changes. The facts stay in files on the Mac mini.

**Checks.** On December 31 independent agents compared the terms with the released ontologies and with the headers of all rules. They found no duplicate of a released term. The last check found a circular dependency: two relations in MLO pointed to REO, which itself imports MLO. The build chat moved both to REO.

## 2. The Terms

### 2.1 UKO, 15.16.1 to 15.17.0

| Term | Kind | Meaning |
|---|---|---|
| uko:buildingClass | attribute | The use that the source gives a building (Overture: class), for example hospital (from uko:Building to string) |
| uko:operatingStatus | attribute | Whether the source marks a place as open or closed (Overture: operating_status) (from uko:PointOfInterest to string) |
| uko:placeCategory | attribute | The most specific category that the source gives a place (Overture: taxonomy primary) (from uko:PointOfInterest to string) |
| uko:reachesIntersection | relation | Computed. The intersection where a street segment ends, or the first intersection up to 20 m on along the street where the map only splits the street (from uko:RoadSegment to uko:IntersectionNode) |
| uko:residentsPerSquareMile | attribute | Computed. The tract's population divided by its area, which may include water (from uko:CensusTract to decimal) |
| uko:speedLimitSource | attribute | Where the speed limit value comes from: posted (a map tag), statutory (set by law for the road class), class_median (the median of the road class, used where no limit is known), or none (from uko:Road to string) |

### 2.2 REO, 1.8.17 to 1.9.0

| Term | Kind | Meaning |
|---|---|---|
| reo:FunctionalRole | class | The job that a street, place, space or stop does in the city, as a rule concludes it (fact kind R2) |
| reo:ROLE_ENTERTAINMENT_DISTRICT_STREET | individual | Street in an entertainment district |
| reo:RiskCondition | class | A combination of conditions that a rule links to a named type of risk (fact kind R1) |
| reo:claimedCrashType | relation | The crash type that the rule speaks of. A rule without this property makes no claim about one crash type (from mlo:ReasoningRule to reo:CrashTypeGroup) |
| reo:claimedLighting | relation | The light in which the crashes that the rule speaks of happen. Two or more values mean any one of them. A rule without this property speaks of crashes in any light (from mlo:ReasoningRule to reo:LightingCondition) |
| reo:crashShareFor | relation | The crash type whose ratio to other crashes the value gives. Used only inside a reasoned label (R5), never as a risk condition (from mlo:LabelAssignment to Class) |
| reo:functionalRole | relation | Functional role (from mlo:LabelAssignment to reo:FunctionalRole) |
| reo:riskCondition | relation | Risk condition (from mlo:LabelAssignment to reo:RiskCondition) |

Risk conditions, one for each kind of place that a rule marks:

| Term | Meaning |
|---|---|
| reo:RC_ALCOHOL_SALES_NEAR_ONE_WAY_STREET | one-way street of one to three lanes with an alcohol seller within 1,000 feet of its middle |
| reo:RC_ALCOHOL_SALES_NEAR_SIGNAL | alcohol sales within 1,000 feet of a signalized four-leg arterial intersection |
| reo:RC_ARTERIAL_IN_ENTERTAINMENT_DISTRICT | arterial in an entertainment district |
| reo:RC_BETWEEN_SCHOOL_AND_PARK | street between a school and the nearest park or playground |
| reo:RC_BETWEEN_STOPS_OF_TWO_ROUTES | street between two nearby stops that share no route |
| reo:RC_BETWEEN_VENUE_AND_STOP | street between a venue and its nearest transit stop |
| reo:RC_DENSE_NEIGHBORHOOD | street in a tract of 10,000 or more residents per square mile |
| reo:RC_MAJOR_ROAD_AT_INTERSECTION | intersection of three or four legs with at least one major road |
| reo:RC_MAJOR_STREET_LANES | intersection of three or more legs whose major street has two or more lanes |
| reo:RC_MORE_THAN_ONE_LANE | street with two or more lanes |
| reo:RC_OLDER_WALKERS_NEAR_ARTERIAL | arterial near a hospital building, assisted living home, senior service or retirement home |
| reo:RC_ONE_WAY_STREET | one-way street |
| reo:RC_SCHOOLS_NEAR_FOUR_LANE_STREET | four-lane two-way street with a school within 1,000 feet of its middle |
| reo:RC_SCHOOL_NEAR_SIGNAL | school within 1,000 feet of a signalized four-leg arterial intersection |
| reo:RC_SPEED_LIMIT_30_OR_35 | street with a posted speed limit of 30 or 35 mph |
| reo:RC_STOPS_NEAR_TWO_LANE_STREET | two-lane two-way street with a transit stop within 1,000 feet of its middle |
| reo:RC_TRANSIT_STOPS_NEAR_SIGNAL | transit stops within 1,000 feet of a signalized four-leg arterial intersection |
| reo:RC_TRANSIT_STOP_WITHIN_QUARTER_MILE | street with a transit stop within 0.25 mile |
| reo:RC_TWO_LANE_ONE_WAY_STREET | one-way street with two lanes |

### 2.3 MLO, 1.12.0 to 1.13.0

| Term | Kind | Meaning |
|---|---|---|
| mlo:RULE_CODIFIED | individual | Published standard, statute or research |
| mlo:RULE_EXPERT_DEFINED | individual | Written or accepted by a named expert. The rule source citation names who proposed the rule |
| mlo:RULE_SYSTEM_GENERATED | individual | Mined by the System and accepted by a named expert |
| mlo:ReasoningRule | class | A rule that writes facts about streets, intersections, places, spaces or stops from other facts of the graph. Stored as a SPARQL CONSTRUCT query with an identifier and a version |
| mlo:RuleSourceClass | class | Where a rule comes from |
| mlo:baseCase | attribute | The condition against which the rule's value compares crashes or injured people. A value of 1.51 means 1.51 times as many as in the base case (from mlo:ReasoningRule to string) |
| mlo:claimedDirection | attribute | Whether the rule says that its condition raises or lowers the named risk, or claims neither: raises, lowers, none (from mlo:ReasoningRule to raises, lowers or none) |
| mlo:firesOnMissingData | attribute | True when the rule can fire because a map feature is not recorded. Results of such rules are reported separately (register v63) (from mlo:ReasoningRule to boolean) |
| mlo:producedByRule | relation | Produced by rule (from mlo:LabelAssignment to mlo:ReasoningRule) |
| mlo:ruleSourceCitation | attribute | Rule source citation (from mlo:ReasoningRule to string) |
| mlo:ruleSourceClass | relation | Rule source class (from mlo:ReasoningRule to mlo:RuleSourceClass) |
| mlo:ruleVersion | attribute | Rule version (from mlo:ReasoningRule to string) |

The 26 rules, each as one individual with its title, source class, source and version (1.0). REO holds the statements about crash type and lighting.

| Rule | Title | Direction | Crash type | Base case | Fires on missing data |
|---|---|---|---|---|---|
| RC-01 | Bus stops near a signalized intersection | raises | pedestrian | no transit stop within 1,000 feet | no |
| RC-02 | School near a signalized intersection | raises | pedestrian | no school within 1,000 feet | no |
| RC-03 | Alcohol sales near a signalized intersection | raises | pedestrian | no alcohol seller within 1,000 feet | no |
| RC-04 | Pedestrian share of crashes on an arterial segment | none | none | none | yes |
| RC-05 | Bicycle share of crashes on an arterial segment | none | none | none | yes |
| RE-01 | Entertainment district street | none | none | none | no |
| RE-02 | Street between a venue and its stop | raises | pedestrian | none | no |
| RE-03 | Street between a school and a park | raises | pedestrian | none | no |
| RE-04 | Street between stops of two routes | raises | pedestrian | none | no |
| RE-05 | Arterial near older walkers | raises | pedestrian | none | no |
| RE-07 | Arterial in an entertainment district | raises | pedestrian | none | no |
| RR-01 | Lanes of a street | raises | pedestrian | one lane | no |
| RR-01m | Lanes of a street (no one-way tag) | raises | pedestrian | one lane | yes |
| RR-02 | Transit stop within a quarter mile of a street | raises | pedestrian | no stop within 0.25 mile | no |
| RR-03 | Dense neighborhood | raises | pedestrian | no residents; the rule gives the value of one full step of 10,000 | no |
| RR-04 | One-way street | lowers | pedestrian | two-way street | no |
| RR-05 | Lanes of the major street at an intersection | raises | pedestrian | one lane | no |
| RR-06 | Schools near a four-lane street | raises | pedestrian | no school within 1,000 feet | no |
| RR-06m | Schools near a four-lane street (no one-way tag) | raises | pedestrian | no school within 1,000 feet | yes |
| RR-07 | Posted speed limit of 30 or 35 mph, in the dark | raises | pedestrian, in the dark | 25 mph | no |
| RR-08 | One-way street, in the dark | lowers | pedestrian, in the dark | two-way street | no |
| RR-09 | Two lanes on a one-way street | lowers | cyclist | one lane | no |
| RR-10 | Transit stops near a two-lane street | raises | cyclist | no stop within 1,000 feet | no |
| RR-10m | Transit stops near a two-lane street (no one-way tag) | raises | cyclist | no stop within 1,000 feet | yes |
| RR-11 | Alcohol sales near a one-way street | raises | cyclist | no seller within 1,000 feet | no |
| RR-13 | Major road at an intersection | raises | cyclist | only minor roads | no |

The full citation of each rule stands in 07-gkg-builder/spectra/nesy/rules/proposed_terms.ttl. RC-01 to RC-05 cite the Highway Safety Manual of 2010, with values read in its April 2009 text. State reports confirm RC-01 to RC-03 and part of RC-04 and RC-05 (docs/rule-set-codified-2026-12-27.md, section 3).

## 3. The Release's Build

1. The build chat adds the terms to copies of the ontologies with a script in 01-ontologies/tools, as in earlier releases. It reissues all five ontologies, because TKO (trips) and FKO (freight) import the versions that change. TKO and FKO get no new term.
2. The script check_stack.py checks the whole stack, and a second test loads MLO without REO to confirm that no circular dependency remains.
3. An independent agent compares the released files with this list.
4. The build chat freezes the rule set with a hash in the test plan's change log and marks item B4 ready for the verification chat.

## 4. Evangelos's Decisions

| Letter | Question | Answer |
|---|---|---|
| DD | Approve the release as listed in section 2? | Yes |
| EE | Confirm the research rules as final: RR-01 to RR-11 and RR-13, plus the three twins for streets without a one-way tag (RR-01m, RR-06m, RR-10m)? | Yes |

---
*Synapse Partners, LLC — Confidential and Proprietary*
