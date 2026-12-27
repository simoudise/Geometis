# Pass-Rule Supplement to the Neurosymbolic Design (Frozen, December 27, 2026)

INTERNAL. Build chat. APPROVED by Evangelos on December 27, 2026 (register v66) and frozen before any run. The verification chat's Part A report (docs/verification-neurosymbolic-design-2026-12-27.md, sections 2 and 6, question 4) found that claims C2 to C5 need choices that the approved design does not make. This supplement makes those choices before any run. A statistical devil's-advocate review of draft 1 found an invalid interval rule and two loopholes, and draft 2 applied its corrections. Draft 3 adds the rules that fire on missing data (register v63, item 5). The approved text is draft 3 with one correction, in section 5: speed limits lowered to 20 mph now leave the deciding run in both graphs (register v65). The test plan's change log holds the hash of this file.

**What stays.** The T1 deviance margin (1,460.71) and the 80% share (N6) stay.

**What changes (approved):**
1. The gate drops the December 25 condition on the second Common model (register v44, answer 4).
2. The build chat stops after the gate if E2 would have to recover more than half of the gap (section 2).
3. C2 gains a coverage floor, and units with at least one crash move from a test to a report.
4. C3 gains two conditions.
5. C4's part on quiet streets gains a power rule.
6. C5 weights rules equally.
7. E4 also runs at 10% of the labels.
8. Every Low experiment runs on both thinned versions of Low.
9. B0 and M2 are refitted to give C2 a margin.
10. One more experiment, E2m, reports the rules that fire on missing data (section 4).

## 1. Common Terms

- **T1** is the injury-crash task. **Low** is San Francisco's open data thinned to the 25th-percentile city. **B0** is the mean crash rate by road class and area type. **M2** is the table of hand-chosen attributes. **Deviance** measures prediction error for counts, and lower is better. **Capture** is the share of crashes on the top 10% of units.
- **The v44 rule.** A comparison passes when the lower end of the gain's 95% interval exceeds the margin, and the gain is at least the larger of the margin and twice its standard error. The interval comes from the block bootstrap within folds plus seed variance (9,999 resamples, seed 20261218), as in teacher_check_t1.py.
- **Margins for new measures** follow the rule that set the frozen margins: 10% of the gap between B0 and M2 on that measure, frozen before any model of this design trains. If M2 does not beat B0 on a measure, that measure is descriptive only.
- **The deciding run** leaves out the crash-following inputs (N7).
- **The two versions of Low.** Every experiment on Low runs on both thinned versions with the same five seeds. A seed's gain in a fold is its mean over the two versions. The bootstrap resamples the same blocks for both. A claim passes only if the mean gain passes and the gain's own 95% interval lies above zero in each version. Two versions cannot measure how much results vary across thinnings, so each verdict covers these two versions only.
- **Wording of results.** A gain whose interval lies above zero but does not clear the margin is reported as "positive, below the margin". It is not a pass.

## 2. The Gate

The gate compares E7 (Teacher) with E1 (Low) under the v44 rule with the T1 deviance margin. The December 25 check also required the teacher to beat the same recipe run on the Common export. E1 is already the same network run on the comparison graph, so this comparison takes the place of that condition. The gate's training runs are not step 1. They run after items B1 to B5 pass, and item B6 checks their result.

**What the gate does not show.** The gate shows that a gap exists. It does not show that E2 can pass C1. The standard errors of the December 25 check were about 230 to 330, so a gain passes only at about 1,900 to 2,100 or more. On December 25 the full attribute table gained 1,432 over the common table, and 1,075 over the same recipe on the Common export. After the gate, and before E2 to E6 and E9 train, the build chat reports the share of the E1-to-E7 gap that E2 would have to recover. If that share exceeds 50%, the build chat stops, and Evangelos decides whether step 1 continues.

## 3. The Claims

| Claim | Passes when | Reported beside it |
|---|---|---|
| C1 Accuracy | E2 beats E1, E4 and E5, each under the v44 rule with the T1 deviance margin. | Share of the E1-to-E7 gap recovered; E2 over E2s |
| C2 Confidence | E2's summed interval score is lower than E1's under the v44 rule, and E2's realized coverage over the held-out folds is at least 88%. If E2's coverage is below 88%, C2 fails. If only E1's is, C2 is "not testable". | Coverage and score by road class, fold and group; mean width; units with at least one crash; E2 over E2c |
| C3 Expedite | All three hold. (a) At 10% of the labels, E2 beats E1 under the v44 rule with the T1 deviance margin. (b) The gain of E2 over E1 at 10% minus the same gain at 100% has a 95% interval above zero. (c) At 10% of the labels, E2's gain over E4 has a 95% interval above zero. | The 25% runs |
| C4 Facilitate | Both parts pass. (a) E9 beats E6 under the v44 rule with the T1 deviance margin. (b) On segments with no crash in 2022-2023, E2's capture beats E1's and the empirical-Bayes rate's, each under the v44 rule with the subset margin. If part (b) lacks power, C4 is "not testable", and part (a) is reported as a separate result that does not pass C4. | Pedestrian and cyclist crashes |
| C5 Dependence | The mean over rules of the share of units that move in the rule's direction is at least 80% (N6), and the mean move of E2 minus E1 has a 95% interval above zero. | Results for each rule; the share over all units without weights |

**C2's intervals.** Each model's predicted distribution is a negative binomial with the unit's predicted mean. One dispersion for segments and one for intersections are fitted on the training blocks. F(y) is the predicted probability of a count of y or fewer. The score of a count y is the smaller of F(y) and 1 − F(y − 1). The cutoff is the k-th smallest score among the n calibration units, where k is 10% of n + 1, rounded down; the cutoff is never above 0.5, so no interval is empty. The interval holds every count whose score is at least the cutoff. Counts are whole numbers and mostly zero, so coverage will usually exceed 90%. The interval score adds the width and 20 times the distance by which a count falls outside.

**C2's calibration.** The validation blocks are split at random into two halves (seed 20261227). One half chooses settings and stops training. The other half calibrates the intervals. E1 and E2c use one group for segments and one for intersections. E2 divides each into four groups: no rule fires; one rule fires; two or more fire and agree; two or more fire and disagree. A group with fewer than 200 calibration units joins the group listed before it, and the first group joins the second.

**C3's label thinning.** The labels are thinned by whole 1 km training blocks. Each seed draws its own 10% of the blocks inside its own 25%, and every experiment uses the same blocks for that seed.

**C4's subset.** Segments are ranked by predicted crashes per km within each road class, and the top 10% of each class's held-out length counts. The margin comes from the saved stage 0 predictions. The empirical-Bayes rate for a segment with no earlier crash is m × φ / (φ + m × L), where m is the training-block rate per km for its road class, L is its length and φ is the dispersion fitted for that class. Part (b) has enough power when a true gain of twice the margin would pass at least 80% of the time.

**C5's changes.** Before the freeze, the build chat lists for each rule that fires on Low the one input it changes, the old and new values, and the expected direction. The change makes the rule fire on a unit where it did not fire. For each rule the build chat draws up to 1,000 held-out units at random (seed 20261227). A rule with fewer than 100 possible units is reported only. The move is the change in the logarithm of the predicted crash rate, averaged over seeds and versions of Low. An unchanged prediction counts as a miss. If fewer than three rules qualify, C5 is descriptive only.

## 4. The Harness Test

- **R5 stays out of the inputs** of every crash model, as architecture v22 Stage 6A requires. "All reasoned facts" in E2 means R1, R2 and R3.
- **E4's trees** are cross-fitted: within each outer fold, a training unit's mined fact comes from a tree that did not see that unit's block. At 10% of the labels the trees see only the same 10%. For each rule, the tree reads the numbers the rule itself computes before its thresholds, such as counts, distances and lane numbers.
- **E5 against E1.** If the 95% interval of E5's gain over E1 lies above zero, the moved facts carry information about context, and E2's gain does not count as reasoning. C1 is then reported as "accuracy gain, not attributed to reasoning".
- **Rules that fire on missing data.** Each such rule carries a mark. E2, and every claim, uses only rules that fire on present data. E2m is E2 plus the marked rules, and the report gives its gain over E2 separately. Without this split, part of a gain on Low could come from the thinning itself. E2m decides no claim.
- **E6 against E2.** E6 matches E2 when E2 does not beat E6 under the v44 rule.

## 5. Stated Limits

- OpenStreetMap speed tags carry no date and no reason. The deciding run removes the city's 20 mph limits from the full graph, and it removes the 20 mph tags on those same streets from both graphs (register v65). The build chat cannot mark a limit lowered under AB 43 (the 2021 California law that lets cities lower some limits) where the city's file does not show 20 mph, so such a tag stays unless Evangelos rules otherwise.
- Experts who know San Francisco's crash history may accept rules that fire where they remember crashes. This limit begins when expert-defined rules join.

---
*Synapse Partners, LLC — Confidential and Proprietary*
