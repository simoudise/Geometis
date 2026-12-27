# Codified Rule Set for Step 1 (Draft 1, December 27, 2026)

INTERNAL. Build chat. No rule has run on San Francisco's graph, and no model has trained. The rules are in 07-gkg-builder/spectra/nesy/rules (one SPARQL CONSTRUCT query per rule, with rules.json), branch gkg-full. An independent agent still has to check every rule against its source.

## 1. Main Finding

**The codified standards reach too little of Low to test the reasoning.** The build chat counted what the rules would touch in the two Low draws, without reading any crash (status job s666):

| Rules | What they can touch in Low | Share |
|---|---|---|
| RC-01 to RC-03, place factors at signalized intersections | 321 and 322 intersections of 16,640 with three or more legs | 2% |
| RC-04 and RC-05, crash-type shares on arterials | about 136 km of 2,391 km of streets | 6% |
| RC-06, speed limit in a residence or business district | at most 78 to 82 km where the value would change | 3% |

- **The place factors vary little.** 96% of those intersections have three or more stops, so RC-01 gives nearly the same value everywhere. 73% to 76% have a school.
- **RC-04 and RC-05 are not risk conditions.** They give the ratio of pedestrian or bicycle crashes to other crashes. They can shape a reasoned label (R5), and they cannot enter E2 as facts about risk.
- **Low already holds most of the inferred speeds.** Stage 5 of the graph build writes 25 mph on residential streets and 15 mph in alleys from the same statute, so E1 reads them too. The median posted speed fills other untagged streets and is already 25 mph on most arterials. RC-06 would change only primary and trunk-class values: primary streets go from 30 to 25 mph, and trunk streets already read 25.

**The consequence.** E2 must beat E1 by about 1,900 to 2,100 in deviance over all streets and intersections (HANDOFF, December 27). Facts on 2% of intersections are unlikely to produce that. A failure would then say that the standards cover few streets. It would not say whether reasoning helps prediction.

## 2. Ways to Widen the Reach

1. **Published research, which needs no new decision.** The codified class already covers "published standards and research" (design section 3.2). The build chat next collects findings with a stated effect that apply to unsignalized intersections and ordinary streets: schools, transit stops, alcohol sales, neighborhood commerce, wide streets and senior populations. A study that used San Francisco crashes from 2024 or 2025 stays out.
2. **Expert-defined rules, which need Evangelos (N9).** The design's rules on venues, senior housing, park paths and malls reach places and spaces across the city, and no standard states them. They enter step 1 only when a named expert accepts them.

**Recommendation.** Do both before the rule set is frozen. Evangelos could act as the first named expert, because the event rule is already his.

## 3. The Rules

| Rule | Condition | Value | Kind | Source |
|---|---|---|---|---|
| RC-01 | Bus stops within 1,000 feet of a signalized arterial intersection: one or two; three or more | 2.78; 4.15 | R1 | Highway Safety Manual (HSM), Table 12-28 |
| RC-02 | A school within 1,000 feet of such an intersection | 1.35 | R1 | HSM, Table 12-29 |
| RC-03 | Alcohol sales within 1,000 feet of such an intersection: one to eight; nine or more | 1.12; 1.56 | R1 | HSM, Table 12-30 |
| RC-04 | Pedestrian share on a two-way arterial, by lanes and by speed (30 mph or less; above 30) | 0.022 to 0.041; 0.005 to 0.023 | R5 input | HSM, Table 12-8 |
| RC-05 | Bicycle share, same conditions | 0.011 to 0.050; 0.002 to 0.012 | R5 input | HSM, Table 12-9 (values not yet confirmed) |
| RC-06 | An untagged street with 16 or more buildings per quarter mile | 25 mph | R3 | California Vehicle Code 22352(b)(1) and 515 |

**Correction.** docs/rule-inputs-low-2026-12-27.md says the place factors apply to four-leg signalized intersections. The sources read so far say signalized intersections. The rules use three or more legs until the check settles it.

**Limits of single rules**
- RC-03 counts bars, pubs, breweries, wineries, nightclubs and liquor stores. The manual also counts restaurants and groceries that sell alcohol, and the graph does not say which do.
- RC-06 approximates the law. The statute applies where no other limit is posted, and an untagged street may be posted. Step 0 scores the rule against the city's mapped limits.
- The factors come from other cities. They describe association at a site, and the manual asks for local calibration.

**Rules left out of step 1**

| Rule | Reason |
|---|---|
| Marked crosswalks on multilane roads (Zegeer et al. 2005) and the FHWA STEP guide | Both need proof that no signal or stop sign controls the crossing, and traffic volume. Low has neither. |
| School and senior-center speed limits (22352(b)(2) and (3)) | Both need a posted sign, and the school limit also needs children present. |
| Lighting factor (HSM chapter 12) | 2% of Low's roads carry a lighting tag, and a missing tag says nothing. |
| Alley limit of 15 mph (22352(a)(3)) | Stage 5 already writes it into every graph. |
| Red-light cameras, right turn on red, turn lanes, medians (HSM) | Low holds none of these. |

## 4. New Ontology Terms

rules/proposed_terms.ttl drafts them. They ship only as a release that Evangelos approves, after the rule set is complete, so that one release covers it.
- **MLO:** the class ReasoningRule; the class RuleSourceClass with three individuals; the properties producedByRule, ruleSourceClass, ruleSourceCitation, ruleVersion and firesOnMissingData.
- **REO:** the class RiskCondition with one individual per R1 rule; the properties riskCondition, inferredProperty and crashShareFor.

## 5. Tests

test_rules.py runs every rule on a small made-up graph and compares each fact with a value worked out by hand. The tests include an intersection without a mapped signal, where no rule may fire. All six rules pass. The compilation to SQL views on the Mac mini is not written yet.

## Sources

- AASHTO, Highway Safety Manual, 1st edition (2010), chapter 12. The build chat read Tables 12-8 and 12-28 in search extracts of the 2010 edition, not in the book itself. RC-02 and RC-03 rest on the April 2009 draft and on state manuals that apply the 2010 tables.
- California Vehicle Code sections 235, 515 and 22352. Section 22352 changes for school zones under Statutes of 2025, chapter 555, after the period this work predicts.
- Zegeer, C. V., et al. (2005). FHWA-HRT-04-100. FHWA (2018). FHWA-SA-17-072.

---
*Synapse Partners, LLC — Confidential and Proprietary*
