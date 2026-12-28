# Codified Rule Set for Step 1 (Draft 2, December 28, 2026)

INTERNAL. Build chat. No model has trained, and no rule has been compared with a crash. The rules are in 07-gkg-builder/spectra/nesy/rules (one SPARQL CONSTRUCT query per rule, with rules.json), branch gkg-full. An independent agent checked draft 1 and advised against freezing it. This draft applies its corrections. Section 2 needs Evangelos.

## 1. Main Findings

**First finding: these rules add published weights, not new data.** The network without reasoning (E1) already reads the signals, stops, schools and places that the rules use. E2 must beat E1 by about 1,900 to 2,100 points of deviance. On December 25 the full attribute table gained only 1,432 over the common table. A larger rule set does not remove this difficulty by itself.

**Second finding: the rules reach little of Low.** Job 629 ran the queries on both draws of the Low graph (r4). Separate pandas code returned the same facts for every rule. The table gives draw 1; draw 2 has 230, 189, 194 and 3,304 facts.

| Rule | Facts in draw 1 | Share |
|---|---|---|
| RC-01, bus stops | 242 intersections (234 with the top value) | 2.7% of the 8,986 intersections with three or more legs that are not service roads or tracks |
| RC-02, schools | 186 intersections | 2.1% |
| RC-03, alcohol sales | 209 intersections | 2.3% |
| RC-04 and RC-05, crash-type shares | 3,280 segments, 135 km | 8% of the 1,794 km of streets without service roads, tracks, motorways and unclassified ways of unknown type |

- **The place factors concern pedestrian crashes only.** C1 is scored on all injury crashes.
- **Part of the small reach comes from Low's design.** Thinning cut the marked intersections from 1,351 to 350.
- **RC-04 and RC-05 are not risk conditions.** They give the ratio of pedestrian or bicycle crashes to other crashes, so they cannot enter E2 as facts about risk. They also fire on missing data: 120 of the 135 km carry no one-way tag, and the rules read such a street as two-way.
- **The build chat tested two sources, not every codified standard.** It has not searched FHWA's Crash Modification Factors Clearinghouse, the MUTCD or NACTO's guides.

**What follows.** These five rules alone cannot give the reasoning a fair test. It does not follow that more rules will. **Claim C5 cannot pass with these rules alone.** C5 needs three rules with at least 100 intersections where each could newly fire. Draw 1 has 258 four-leg marked intersections, which leaves at most 16, 72 and 49. C5 would then be descriptive only.

## 2. Decisions for Evangelos

**D1. Criteria for choosing research findings.** The build chat has much freedom in this choice, so the criteria should be fixed before the search continues. Four leads were found on December 27, and none has been read in full. Proposed criteria:
1. The study is peer reviewed, or a report of NCHRP or FHWA, and the build chat reads the primary source.
2. The study states a numeric effect with an interval or a standard error.
3. The effect concerns pedestrian, bicycle or all injury crashes on urban streets or intersections in the United States or Canada.
4. The study does not use San Francisco crashes from 2024 or 2025. Studies that use earlier San Francisco crashes are marked.
5. Low, or HPMS traffic volume under N10, holds every input the rule needs.
6. The build chat lists every finding it considers, including those it rejects, those with no effect and those with the opposite sign.
7. No rule is added or dropped after any held-out result of experiments E1 to E9. The team already knows the December 25 results, and the report says so.
8. The report separates four groups: standards, published research, expert-defined rules and system-generated rules.
9. The list of searches and their end date are fixed first. Where studies conflict, the report shows all of them, and the rule for choosing among them is written in advance.

Recommendation: approve. The search starts with the Clearinghouse, because it rates the quality of each study.

**D2. A comparison on the streets the rules reach.** The report would also give E2's gain over E1 on only the units where a rule fires. The same units also compare E2 with E4 and E5, so that the comparison does not favor E2. It decides no claim. It shows whether reasoning helped where it could. The frozen supplement does not contain it, so it needs approval before any run. Recommendation: yes.

**D3. A record for the expert's rules.** Evangelos is the first named expert, and he already knows earlier results. Before he accepts a rule, he would write one line on what he had seen. Recommendation: yes.

## 3. The Rules

| Rule | Condition | Value | Kind |
|---|---|---|---|
| RC-01 | Stops within 1,000 feet of a four-leg signalized arterial intersection: one or two; three or more | 2.78; 4.15 | R1 |
| RC-02 | A school within 1,000 feet of such an intersection | 1.35 | R1 |
| RC-03 | Alcohol sales within 1,000 feet of such an intersection: one to eight; nine or more | 1.12; 1.56 | R1 |
| RC-04 | Pedestrian share on a two-way arterial, by lanes and by speed (30 mph or less; above 30) | 0.022 to 0.041; 0.005 to 0.023 | R5 input |
| RC-05 | Bicycle share, same conditions | 0.011 to 0.050; 0.002 to 0.012 | R5 input |

**Sources.** The checking agent confirmed every value in the April 2009 text of the Highway Safety Manual (HSM), chapter 12, through a tool that summarizes pages. Nobody has read the 2010 edition, so its table numbers (12-8, 12-9, 12-28 to 12-30) and values are not confirmed. The rules need that check before the freeze.

**Limits of single rules**
- **Four legs.** The 2009 text limits the place factors to four-leg signalized intersections. A summary of the same text also mentions three legs, so only the 2010 edition can settle it.
- **RC-02** measures to a point, not to the edge of the school grounds, and can miss a school.
- **RC-03** counts bars, pubs, lounges, breweries, wineries, beer gardens and liquor stores. The manual also counts restaurants and groceries that sell alcohol, and the graph does not say which do. The rule leaves out dance clubs and distilleries.
- **RC-04 and RC-05** read every four-lane street as undivided. The manual gives other values for divided streets.
- The factors come from other cities, and the manual asks for local calibration.

## 4. Corrections Since Draft 1

| Fault in draft 1 | Correction |
|---|---|
| RC-01 to RC-03 used uko:connectsTo, which joins streets to streets. On the real graph they returned nothing, and the made-up test graph hid it. | They use uko:adjacentSegment, and run_rules_on_low.py runs every rule on the real graph. |
| Three or more legs | Four legs; service roads and tracks are not legs |
| RC-03 counted juice, salad and hookah bars (135 of 1,418 places). | The rule names each category it counts. |
| Signals from 2024 on, or without a year, could fire. | The rules run after the loader removes them. |
| RC-04 and RC-05 said that they do not fire on missing data. | They carry the mark that register v63 requires. |
| RC-06 (25 mph in a residence district) | Removed. It changed only 14 to 15 km. Where posted limits allow a test, its value was right on 28% of the length, and the value it replaces on 30% to 34%. |

## 5. Rules Left Out of Step 1

| Rule | Reason |
|---|---|
| Marked crosswalks on multilane roads (Zegeer et al. 2005) and the FHWA STEP guide | Both need proof that no signal or stop sign controls the crossing, and traffic volume. Low does not show the control; HPMS could supply the volume. |
| Speed limit in a residence district (Vehicle Code 22352(b)(1), 515) | See section 4. |
| School and senior-center speed limits (22352(b)(2) and (3)) | Both need a posted sign. |
| Lighting factor (HSM chapter 12) | 2% of Low's roads carry a lighting tag, and a missing tag says nothing. |
| Red-light cameras, right turn on red, turn lanes, medians (HSM) | Low holds none of these. |

## 6. New Ontology Terms

rules/proposed_terms.ttl drafts them. They ship only as a release that Evangelos approves, after the rule set is complete.
- **UKO:** the property placeCategory.
- **MLO:** the classes ReasoningRule (one individual per rule) and RuleSourceClass (three individuals); the properties producedByRule, ruleSourceClass, ruleSourceCitation, ruleVersion and firesOnMissingData.
- **REO:** the class RiskCondition with one individual per R1 rule; the properties riskCondition, inferredProperty and crashShareFor.

The compilation to SQL views is not written yet.

## Sources

- AASHTO, Highway Safety Manual, chapter 12, text marked "1st Edition, Current as of April 6, 2009": https://ftp.granit.unh.edu/submissions/NHDOTOUT/craig/HSM/Chapter%2012_Urban_Suburban_Arterials.pdf
- California Vehicle Code sections 22352 (https://california.public.law/codes/vehicle_code_section_22352) and 515 (https://codes.findlaw.com/ca/vehicle-code/veh-sect-515/).
- Zegeer, C. V., et al. (2005). FHWA-HRT-04-100. FHWA (2018). FHWA-SA-17-072.

---
*Synapse Partners, LLC — Confidential and Proprietary*
