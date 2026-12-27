# Pass-Rule Supplement to the Neurosymbolic Design (Draft 1, December 27, 2026)

INTERNAL. Build chat. DRAFT for Evangelos's approval. The verification chat's Part A report (docs/verification-neurosymbolic-design-2026-12-27.md, sections 2 and 6, question 4) found that claims C2 to C5 need choices that the approved design does not make. This supplement makes them, once, before any run. After approval it is frozen in the test plan's change log with its hash. It changes no claim, no experiment and no approved threshold.

## 1. Common Terms

- **The v44 rule.** A comparison passes when the lower end of the gain's 95% interval exceeds the margin, and the gain is at least the larger of the margin and twice its standard error. The interval comes from the block bootstrap within folds plus seed variance (9,999 draws, seed 20261218).
- **The T1 deviance margin** is 1,460.71 (frozen December 23).
- **Margins for new measures.** Each follows the rule that set the frozen margins: 10% of the gap between B0 and M2 on that measure, computed from the stage 0 runs that already exist, and frozen before any model of this design trains.
- **The deciding run** leaves out the crash-following inputs (N7). The run with them is reported beside it.
- **The two Low draws.** Every Low experiment runs on both draws. The gain is the mean over the draws, and a claim passes only if the gain is above zero in each draw.

## 2. The Gate

The gate compares E7 (Teacher) with E1 (Low) under the v44 rule with the T1 deviance margin. The December 25 condition that a second model on the Common export must also be beaten does not apply, because Low is the only comparison graph here. The gate's training runs are not step 1. They run after items B1 to B5 pass, and item B6 checks their result.

## 3. The Claims

| Claim | Passes when | Reported beside it |
|---|---|---|
| C1 Accuracy | E2 beats E1, E4 and E5, each under the v44 rule with the T1 deviance margin. | Share of the E1-to-E7 gap recovered; E2 over E2s |
| C2 Confidence | E2's mean interval score is better than E1's under the v44 rule, and both models' realized coverage on the held-out folds lies between 88% and 92%. If either misses that range, C2 is "not testable". | Mean width; units with at least one crash; coverage by group; E2 over E2c |
| C3 Expedite | The E2-over-E1 gain at 10% of the labels minus the same gain at 100% has a 95% interval above zero. No margin applies to a difference of gains. | The 25% runs; the same difference for E4 |
| C4 Facilitate | Both parts pass. (a) E9 beats E6 under the v44 rule with the T1 deviance margin. (b) On streets with no crash in 2022-2023, E2's top-10% capture beats both E1's and the empirical-Bayes rate's, with a margin computed on that subset. If the power estimate says part (b) cannot detect its margin, C4 rests on part (a) and part (b) is descriptive. | Capture for pedestrian and cyclist crashes |
| C5 Dependence | Over the changed units, at least 80% of E2's predictions move in the rule's direction (N6), and the 95% interval of E2's mean move minus E1's lies above zero. | Results for each rule |

**C2's intervals.** The crash counts are mostly zero, so an interval built from plain residuals would be [0, 0] for most units. The score is therefore taken from each model's own predicted distribution: the randomized cumulative probability of the observed count under a negative binomial with the unit's predicted mean, with one dispersion fitted on the training blocks. Calibration uses the validation blocks. A group in E2's confidence channel needs at least 200 calibration units; smaller groups merge with the next level of rule support.

**C5's changes.** The build chat changes every rule in the frozen set that fires on Low and states a direction. For each rule it draws up to 1,000 held-out units where the change is possible (seed 20261227). Each rule counts equally.

## 4. The Harness Test

- **R5 stays out of the inputs** of every crash model, as architecture v22 Stage 6A requires. "All reasoned facts" in E2 means R1, R2 and R3.
- **E4's trees** are cross-fitted: within each outer fold, a unit's mined fact comes from a tree that did not see that unit's block. E4 also runs at 10% of the labels, so that C3 has a data-mined control.
- **E5 against E1.** The harness test counts E2's gain only if E5 does not beat E1. If E5 falls below E1, the report states how much of E2's lead over E5 comes from that fall.

## 5. Stated Limits

- OpenStreetMap speed tags carry no date and no reason. Speed limits lowered on high-injury streets under AB 43 therefore cannot be marked on Low, and they stay in the deciding run.
- Experts who know San Francisco's crash history may accept rules that fire where they remember crashes. This limit begins when expert-defined rules join.

---
*Synapse Partners, LLC — Confidential and Proprietary*
