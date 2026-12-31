# Codified Rule Set for Step 1 (Draft 2, December 28, 2026)

INTERNAL. Build chat. No model has trained, and no rule has been compared with a crash. The rules are in 07-gkg-builder/spectra/nesy/rules (one SPARQL CONSTRUCT query per rule, with rules.json), branch gkg-full. An independent agent checked draft 1 and advised against freezing it. This draft applies its corrections.

## 1. Main Findings

**First finding: these rules add published weights, not new data.** The network without reasoning (E1) already reads the signals, stops, schools and places that the rules use. E2 must beat E1 by about 1,900 to 2,100 points of deviance. On December 25 the full attribute table gained only 1,432 over the common table. A larger rule set does not remove this difficulty by itself.

**Second finding: the rules reach little of Low.** Job 640 ran the queries on both draws of the Low graph (r4). Separate pandas code and the SQL views returned the same facts for every rule. The table gives draw 1; draw 2 has 230, 204, 194 and 3,304 facts. (Job 629 gave 186 and 189 for RC-02, because the test runner left the preschools out of both the graph and the pandas check. The rule did not change.)

| Rule | Facts in draw 1 | Share |
|---|---|---|
| RC-01, bus stops | 242 intersections (234 with the top value) | 2.7% of the 8,986 intersections with three or more legs that are not service roads or tracks |
| RC-02, schools | 203 intersections (209 before register v86) | 2.2% |
| RC-03, alcohol sales | 209 intersections | 2.3% |
| RC-04 and RC-05, crash-type shares | 3,280 segments, 135 km | 8% of the 1,794 km of streets without service roads, tracks, motorways and unclassified ways of unknown type |

- **The place factors concern pedestrian crashes only.** C1 is scored on all injury crashes.
- **Part of the small reach comes from Low's design.** Thinning cut the marked intersections from 1,351 to 350.
- **RC-04 and RC-05 are not risk conditions.** They give the ratio of pedestrian or bicycle crashes to other crashes, so they cannot enter E2 as facts about risk. They also fire on missing data: 120 of the 135 km carry no one-way tag, and the rules read such a street as two-way.
- **The build chat tested two sources, not every codified standard.** It has not searched FHWA's Crash Modification Factors Clearinghouse, the MUTCD or NACTO's guides.

**What follows.** These five rules alone cannot give the reasoning a fair test. It does not follow that more rules will. **Claim C5 cannot pass with these rules alone.** C5 needs three rules with at least 100 intersections where each could newly fire. Draw 1 has 258 four-leg marked intersections, which leaves at most 16, 49 and 49. C5 would then be descriptive only.

## 2. Decisions, Approved December 28 (Register v67)

**D1. Criteria for choosing research findings.** The build chat has much freedom in this choice, so the criteria should be fixed before the search continues. Four leads were found on December 27, and none has been read in full. Criteria:
1. The study is peer reviewed, or a report of NCHRP or FHWA, and the build chat reads the primary source.
2. The study states a numeric effect with an interval or a standard error.
3. The effect concerns pedestrian, bicycle or all injury crashes on urban streets or intersections in the United States or Canada.
4. The study does not use San Francisco crashes from 2024 or 2025. Studies that use earlier San Francisco crashes are marked.
5. Low, or HPMS traffic volume under N10, holds every input the rule needs.
6. The build chat lists every finding it considers, including those it rejects, those with no effect and those with the opposite sign.
7. No rule is added or dropped after any held-out result of experiments E1 to E9. The team already knows the December 25 results, and the report says so.
8. The report separates four groups: standards, published research, expert-defined rules and system-generated rules.
9. The list of searches and their end date are fixed first. Where studies conflict, the report shows all of them, and the rule for choosing among them is written in advance.

Approved. The search starts with the Clearinghouse, because it rates the quality of each study.

**D2. A comparison on the streets the rules reach.** The report would also give E2's gain over E1 on only the units where a rule fires. The same units also compare E2 with E4 and E5, so that the comparison does not favor E2. It decides no claim. It shows whether reasoning helped where it could. The frozen supplement does not contain it, so the test plan's change log records it. Approved.

**D3. A record for the expert's rules.** Evangelos is the first named expert, and he already knows earlier results. Before he accepts a rule, he writes one line on what he had seen. Approved.

**Change of December 31 (register v86).** RC-02 and RC-03 no longer count places marked as permanently closed. RC-02 now marks 203 and 197 intersections in draws 1 and 2 (209 and 204 before). RC-03 marks the same 209 and 194, but its higher value of 1.56 falls from 100 to 91 in draw 1 and from 90 to 83 in draw 2. Jobs 663 and 664 agree. RC-04 and RC-05 enter no experiment of step 1.

## 3. The Rules

| Rule | Condition | Value | Kind |
|---|---|---|---|
| RC-01 | Stops within 1,000 feet of a four-leg signalized arterial intersection: one or two; three or more | 2.78; 4.15 | R1 |
| RC-02 | A school within 1,000 feet of such an intersection | 1.35 | R1 |
| RC-03 | Alcohol sales within 1,000 feet of such an intersection: one to eight; nine or more | 1.12; 1.56 | R1 |
| RC-04 | Pedestrian share on a two-way arterial, by lanes and by speed (30 mph or less; above 30) | 0.022 to 0.041; 0.005 to 0.023 | R5 input |
| RC-05 | Bicycle share, same conditions | 0.011 to 0.050; 0.002 to 0.012 | R5 input |

**Sources.** The checking agent confirmed every value in the April 2009 text of the Highway Safety Manual (HSM), chapter 12. On December 28 the build chat looked for the 2010 edition's values in state reports that reproduce them, and a second reader checked the result. No source contradicts a rule value. Both readers used a tool that summarizes web pages.

| Rule | 2010 edition | Where |
|---|---|---|
| RC-01 (2.78; 4.15), RC-02 (1.35), RC-03 (1.12; 1.56) | Confirmed | Kansas DOT calibration report (rosap 57024), Tables 3.2 to 3.4, pages 27 and 28. It credits chapter 12 of the manual, not a page. The Illinois DOT user guide gives the manual's own pages for 4.15 (12-46) and 1.12 (12-47). |
| RC-04, three lanes (0.041; 0.013) | Confirmed | Illinois DOT user guide, note citing HSM page 12-27 |
| RC-05, three lanes (0.027; 0.007) and four lanes undivided (0.011; 0.002) | Confirmed | Illinois DOT user guide, notes citing HSM page 12-28 |
| RC-04, two, four and five lanes; RC-05, two and five lanes | Not confirmed; they rest on the 2009 text | — |

The rows not confirmed belong to RC-04 and RC-05, which cannot enter E2 as facts about risk. **The missing book no longer blocks RC-01 to RC-03.** The New Jersey manual is not used as a source, because its extracted text is scrambled.

**The second edition.** FHWA expected the second edition of the manual in 2026, and the build chat has not found it. NCHRP Research Report 1064 recommends new pedestrian and bicycle models for it. For pedestrian crashes at four-leg signalized intersections, the recommended model has no factor for bus stops or schools, and its alcohol factor shows no clear effect. RC-01 to RC-03 may therefore disappear from the manual or change. They stay for now as rules of the 2010 edition (docs/research-rule-findings-2026-12-28.md, section 7).

**Limits of single rules**
- **Four legs.** The 2009 text limits the place factors to four-leg signalized intersections. The Kansas report and the Illinois example also use them for four legs. No source read states that they apply to three legs. Report 1064 (page 26), however, names "no bus stops, schools or alcohol sales" as a base condition of the three-leg model too, which hints that they may. The rules keep four legs.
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

rules/sql/codified.sql holds the five codified rules as SQL views (design decision N5). Jobs 640 and 641 confirmed on both draws that each view gives exactly the facts of its SPARQL text on these inputs. An independent agent recounted RC-01 to RC-03 and compared the views with the texts on made-up graphs. It found three differences that Low does not contain, and the views were corrected before job 641. The views run in DuckDB on the exported graph; the database geometis does not change.

## Sources

- AASHTO, Highway Safety Manual, chapter 12, text marked "1st Edition, Current as of April 6, 2009": https://ftp.granit.unh.edu/submissions/NHDOTOUT/craig/HSM/Chapter%2012_Urban_Suburban_Arterials.pdf
- California Vehicle Code sections 22352 (https://california.public.law/codes/vehicle_code_section_22352) and 515 (https://codes.findlaw.com/ca/vehicle-code/veh-sect-515/).
- Zegeer, C. V., et al. (2005). FHWA-HRT-04-100. FHWA (2018). FHWA-SA-17-072.

---
*Synapse Partners, LLC — Confidential and Proprietary*
