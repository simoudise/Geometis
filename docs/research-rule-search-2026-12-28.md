# Search for Research Findings: Protocol (Frozen December 28, 2026, Before the Search)

INTERNAL. Build chat. Evangelos approved the criteria (register v67, D1; docs/rule-set-codified-2026-12-27.md, section 2). This part fixes what criterion 9 asks for. The results go into a second part below it, and this part does not change.

## 1. State of Knowledge at the Start

- **Reason for the search.** The codified rules reach 2% to 3% of Low's intersections, and the network already reads their inputs.
- **Results the team knows.** The December 25 teacher check gained 1,432 and 1,075, and the T1 margin is 1,460.71. No model of this design has trained.
- **Draft rule set at the start.** Five rules, RC-01 to RC-05, commit e3a74b1 of branch gkg-full.
- **Leads already seen in search extracts, none read in full:** Quistberg et al. 2015 (Seattle), Schneider et al. 2010 (Alameda County), Wier et al. 2009 (San Francisco), NCHRP Research Report 893 (Seattle models), Kumfer et al. 2024 (Montgomery County). The build chat had seen some effect sizes of the first two.

## 2. Searches

The build chat runs one search for each condition below, in this order, first for FHWA's Crash Modification Factors Clearinghouse and then for studies. Low holds the input for each condition.

| No. | Condition | Low's input |
|---|---|---|
| S1 | Number of lanes or street width | Lane tags, road class |
| S2 | Number of legs at an unsignalized intersection | Street network |
| S3 | Road class (arterial against local street) | Road class |
| S4 | Transit stops at unsignalized intersections or along streets | Stops |
| S5 | Schools | Places |
| S6 | Alcohol sales | Places |
| S7 | Shops, restaurants and other commercial places | Places |
| S8 | Population or housing density | Census tracts |
| S9 | Posted speed limit | Speed tags, statutory values |
| S10 | One-way streets | One-way tags |
| S11 | Slope | Elevation |
| S12 | Parks | Common spaces |

**End.** The search ends on December 30, 2026, at 23:59 UTC, or when all twelve conditions are done, whichever comes first. A study that turns up later does not enter step 1.

## 3. Choice Among Studies

1. A study must meet criteria 1 to 5. The table of results lists every study considered and the reason for each rejection.
2. For one condition and one crash type, the rule takes its value from the study with the strongest design, in this order: a before-after study with an empirical-Bayes comparison; a study of many sites that controls for both vehicle and pedestrian volume; a study of many sites that controls for one of them; any other.
3. Two studies of the same rank: the one with more sites. If the numbers are equal, the more recent one.
4. The size of an effect never decides, and neither does its sign.
5. If two studies of the best rank found for a condition report opposite signs, and both intervals exclude no effect, the condition gives no rule.
6. An effect whose interval includes no effect gives no rule. The table still lists it.
7. A study's effect applies only to the kind of place the study covers. A finding for signalized intersections does not become a rule for unsignalized ones.

---
*Synapse Partners, LLC — Confidential and Proprietary*
