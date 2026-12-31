# Verification of Item B5: Step 0 and the New T1 Margins (December 31, 2026)

INTERNAL. Verification chat. Evangelos asked for check B5 on December 31 (docs/prompt-verification-chat-b5-2026-12-31.md). I read register versions 86 to 89 and the documents his prompt lists, on branch gkg-full at commit 5079cf6.

- I wrote my own code for every number: step0me.py, marg.py, extra.py, cmp.py and last.py, in ~/Geometis-mini/work/verify-b5 on the Mac mini.
- I opened docs/step0-results-2026-12-31.md and job 674's score file only after my own numbers stood in my logs.
- I used none of the build chat's counts or its agents' recounts (jobs 675 and 678) as evidence.
- I read the crash labels as allowed and printed only city totals, scores, ratios and counts of units.

**Terms.**
- **T1:** the injury-crash task on San Francisco's 52,118 street segments and intersections.
- **B0:** the mean crash rate of each cell, where a cell is a road class joined with a density class.
- **M2:** the model on hand-chosen attributes.
- **R5:** the reasoned label, which is B0's rate adjusted by the rules' published values.
- **Low:** the thinned map, in two draws.
- **Fold:** one of five splits into training, buffer and held-out areas. A source block is a 1 km block of a fold's training area.

## 1. Summary

**Passed.**
- The freeze came before any Step 0 crash label was read, and no rule, value or formula changed afterwards.
- No rule of the frozen set writes an inferred value.
- My own code gives the same numbers as the build chat's:
  - the crash labels by type, unit for unit;
  - every value and group behind R5, unit for unit on both draws;
  - every deviance and capture score of R5 and B0, to rounding error;
  - every ratio of observed to expected crashes.
- Held-out and buffer labels do not reach the scores. R5 enters no model input that exists today.
- The wrongly fired twins match section 3 of the results document. One-way access rules change that table by one to four units per rule.
- The new margin file matches to the last decimal. The label table holds exactly the city's 52,118 units. M2 differs from December 23 only in traffic-stress values with changes dated 2024 and 2025.

**Found.**
1. **Pre-freeze copy of r5_units.py.** The groups and rule values that Step 0 scored came from job 665. That job ran at 16:56 UTC, before the freeze, with an earlier copy of r5_units.py and with UKO 15.16.1. The copy differs from the frozen script only by three added assertions, and my own code reproduces its output exactly. The result therefore stands, but the run did not use the frozen script.
2. **freeze_t1.py is unlisted.** The script that computed the margins has not changed since December 23 (hash 744a3ab1…). Job 671 ran that same file. The freeze document does not list it.
3. **The zero-prediction effect is understated.** Units where B0 predicts zero add about 436 to the margin of 864.30, and the floor of 10⁻⁹ in the deviance sets most of that amount. The results document says "at most 504", which is true but leaves out the cause.
4. **Some statements in the results document are too strong** (section 3).

**My B4 report was wrong about the schools.** The build chat reads the field correctly. Section 5 states the correction.

**Status numbers.** I used s448 to s460. Numbers s461 to s479 remain. The status lane ran its first job on macOS 27.3.1 within 10 seconds.

## 2. Results by Item

### Order and freeze: CONFIRMED, with one discrepancy

- **Freeze before scoring.**
  - The rule set was committed and hashed in bde5dda (17:24 UTC). The R5 formula and the Step 0 scripts followed in 04bbe9b (17:54 UTC).
  - Job 674 read the first crash label of Step 0 at 21:04 UTC (labels_by_type.py, then r5_score.py).
  - Job 671 read the T1 labels from 18:50 UTC, after the freeze, to refit the two baselines.
  - Job 673 read the label table without its count columns (its script lists the columns it reads).
- **The scripts that ran equal the frozen hashes.**
  - Job 674 checked r673/sums.txt before it ran.
  - The copies in r673 have the frozen hashes: eval_t1.py f3dd6874…, labels_by_type.py 5f14e9f2…, r5_score.py bfe13327…, r5_units.py 979b5e1d… and twins_check.py ee4933a5….
  - The score file records the same hashes.
  - The rule files that job 665 used equal the 33 frozen hashes.
- **Nothing changed after the scores.** No file under the rules, step0, train or ontology folders changed between 04bbe9b and the head of gkg-full.
- **Discrepancy: job 665 ran before the freeze.**
  - The groups and values that job 674 scored (r665/r5-units-draw{1,2}.parquet and facts-draw{1,2}.parquet) came from job 665 at 16:56 UTC.
  - That job ran a copy of r5_units.py with hash 6b5f0c8f…, not the frozen 979b5e1d…. The two files differ only by three assertions that the frozen version adds: every fact names a known rule, and every rule of the label has a fact.
  - Job 665 read UKO 15.16.1. Its subclass trees for School, TransitStop, TransitStation and StationEntrance equal those of the released 15.17.0.
  - My own code, which shares nothing with r5_units.py, gives the same group and the same value on every unit of both draws. The scored inputs are therefore the frozen script's output in substance, but the record should say that job 665 ran before the freeze.

### Inferred values (R3): CONFIRMED that the check is void

The frozen rules write only R1 and R2 facts (risk conditions, roles and published values). RC-04 and RC-05 are marked "R5 input" and stay out of every input (register v86, Z; v89). No rule writes an inferred value.

### The reasoned label R5

**Formula, groups, fallbacks and scoring against sections 3 and 4: CONFIRMED.** r5_score.py and r5_units.py follow the specification in every respect:

- The label sums the expected crashes of three types (pedestrian; cyclist without a pedestrian; all others).
- Each expected count is exposure × the cell's rate × F ÷ the mean F of the same cell and group.
- The mean F falls back from cell to road class, to the whole group, and then to 1.
- The rates fall back from cell to road class, then to the city rate.
- The six groups and their rules follow the specification's table.
- RR-06, RR-07, RR-08, RR-13, the twins, RC-04 and RC-05 stay out.
- Each fold is cross-fitted over its five source-block groups, and both draws are scored.
- The scores by crash type pull each cell's rate toward its road class, and each class toward the city, with a weight of five crashes. The score for all injury crashes uses the plain rates.
- Capture shares ties evenly.
- The ratios count only units whose group can use the rule. The bootstrap resamples 1 km blocks with their folds and draws.
- The script also checks its B0 against eval_t1.b0 and checks that R5 with every F set to 1 equals B0.

The specification does not say whether the ratios use pulled or plain rates. The script uses the pulled ones, and so did I.

**Crash labels by type: CONFIRMED.**
- My query joins gkg.crash_attachment and gkg.tims_crash for San Francisco, 2024 to 2025. Each crash appears once in each table.
- It gives the same pedestrian, cyclist and other count on every one of the 52,118 units as step0/t1-by-type.parquet.
- The sum of the three types equals the frozen count y on every unit, and the y of the label file equals job 670's table.
- The city totals are 1,254 pedestrian, 845 cyclist and 3,532 other injury crashes.
- Another 1,174 attached crashes in the city lie on units outside T1, or on no unit.

**R5 and B0 recomputed: CONFIRMED.**
- I built the groups and the products F from my own B4 facts. On both draws they equal job 665's on every unit.
- My R5 and B0 predictions equal the frozen script's to within about 4 × 10⁻¹⁶ (relative).
- Each of the 160 deviance and capture values of job 674's score file matches mine to within 2 × 10⁻¹² in deviance and 10⁻¹⁶ in capture.
- Every ratio of observed to expected crashes matches to within 0.0005, with the same number of blocks. The interval bounds differ by at most 0.1, because my bootstrap used another seed.

Change of R5's deviance against B0 (my block bootstrap, 2,000 draws; R5 is better below zero):

| Crashes | Streets, draw 1 / 2 | Intersections, draw 1 / 2 | Both, draw 1 / 2 |
|---|---|---|---|
| All | −0.23% (−0.58 to +0.12) / −0.36% (−0.80 to +0.05) | −0.74% (−1.12 to −0.44) / −0.86% (−1.20 to −0.57) | −0.50% (−0.74 to −0.28) / −0.63% (−0.90 to −0.37) |
| Pedestrian | +1.58% (+0.17 to +2.99) / +1.64% (+0.03 to +3.24) | −1.72% (−2.76 to −0.82) / −2.13% (−3.15 to −1.20) | −0.13% (−0.99 to +0.69) / −0.32% (−1.14 to +0.50) |
| Cyclist | +0.17% / +0.03% | no rule | |

These values equal the results document's table, and my intervals lie within a few hundredths of a point of its intervals.

**Held-out and buffer units stay out: CONFIRMED.**
- My code keeps only a fold's source units before it computes anything.
- I also tested the frozen script itself. I replaced every held-out and buffer label with random numbers and reran r5_score.cross_fit on folds 0 and 3. The predictions did not change.

**R5 enters no input list: CONFIRMED for the code that exists.**
- No script outside the Step 0 folder reads an R5 file: not the loader gkgload.py, not features_m2.py, and not any job script.
- The feature files have no R5 column.
- The code that builds E2's inputs is not written yet, so this check must run again on that code before step 1 trains (pass-rule supplement, section 4).

### Rules that fire on missing data: CONFIRMED

I compared each twin's units on Low with the one-way tag in the full map:

| Rule | Units, draw 1 / 2 | One-way there (wrong) | Two-way there | No tag there either |
|---|---|---|---|---|
| RR-01m | 4,705 / 4,572 | 40 / 36 | 202 / 201 | 4,463 / 4,335 |
| RR-06m | 392 / 439 | 0 / 0 | 0 / 2 | 392 / 437 |
| RR-10m | 3,187 / 3,021 | 35 / 27 | 198 / 191 | 2,954 / 2,803 |

This table equals section 3 of the results document.

**One-way access rules change it only slightly.**
- Overture's access rules deny one direction of travel to all vehicles on 16,463 segments of the full map.
- Among the twins' units without a one-way tag, these rules make 4 (draw 2: 3) of RR-01m's units one-way, none of RR-06m's, and 2 (1) of RR-10m's.
- No unit tagged two-way carries such a rule.
- With the access rules, the wrongly fired counts rise from 40 to 44 and from 35 to 37 on draw 1. The share that nobody can judge stays at about 94%.

### The new T1 margins

**Label table: CONFIRMED.** stage0/city/t1-crash-b0.parquet holds exactly the 52,118 units that I select from the full export: core street segments of the T1 classes without ramps (35,478), and core intersections (16,640).

**M2 against its December 23 version: CONFIRMED.**
- On the city's units, only six columns differ: lts_low and lts_high on 664 and 619 segments, and four intersection columns derived from them on 350 to 422 intersections.
- The new stress file changes the stress of 718 segments. Every one of them carries a city speed-limit date or a bikeway date in 2024 or 2025.
- Every segment row of M2 that changes belongs to those 718.
- Every intersection row that changes lies at an end of one of them.
- The column set and order are unchanged.
- No city segment with a speed limit dated 2024 or 2025 keeps a city speed limit in M2 (0 of 1,303). The results document's statement on this point holds.

**Refit of M2: NOT CHECKED**, as instructed: a refit takes over an hour.

**freeze_t1.py: CONFIRMED unchanged, DISCREPANCY in the record.**
- The file has not changed since commit 73c9a81 of December 23. Its hash, 744a3ab161180800d80c7b1da066eda0cf39556572626ca19615c441e30ecbb2, equals the one in the December 23 margins document.
- Job 671 ran that same file from r670 and printed its hash.
- The freeze of December 31 does not list it, although it computed the margins.

**B0, deviance, capture and margins recomputed: CONFIRMED.**
- My B0, computed from the labels, equals the saved predictions on every held-out unit of every fold (largest difference 9 × 10⁻¹⁶). The saved units are exactly each fold's held-out units.
- From the saved predictions I get:

| Measure | B0 | M2 (mean of 5 seeds) | Gap | Margin (10%) |
|---|---|---|---|---|
| Poisson deviance | 31,439.33 | 22,796.32 | 8,643.02 | **864.30** |
| Deviance, intercept refit | 29,888.04 | 21,803.84 | 8,084.20 | 808.42 |
| Capture 10%, segments | 0.23717 | 0.34263 | 0.10546 | 0.01055 |
| Capture 5%, segments | 0.13582 | 0.21399 | 0.07817 | 0.00782 |
| Capture 10%, intersections | 0.21692 | 0.48769 | 0.27076 | 0.02708 |
| Capture 5%, intersections | 0.12599 | 0.28822 | 0.16223 | 0.01622 |

- Every value equals frozen-t1-city-2026-12-31.json.
- M2's deviance by seed runs from 22,594.90 to 22,994.32 (standard deviation 153).

**Differences from the December 23 procedure.** Beyond the three changes that version 88 names (city units, traffic stress, shared ties), the code changed in one more way, and it is the one that the build chat reports.

- eval_t1.py changed only in its capture function. freeze_t1.py did not change. The fold file (hash 736a5b4d…) and the seeds are the same.
- The new capture function shares ties evenly, and it also takes exactly 10% (or 5%) of the intersections, where the old one rounded down to whole intersections.
- I computed both versions on the same predictions:
  - Segments: the margin for the 10% capture is 0.0113 under the old rule and 0.0105 under the new one. Ties carry this change, because B0 gives whole cells one rate.
  - Intersections: the margin is 0.0270 under the old rule and 0.0271 under the new one.
- The deviance margins do not depend on capture.
- The December 23 run also scored M2-common, the past-crash ranking, AlphaEarth and random embeddings beside the margins. The new run scores only B0 and M2, so those side results are not renewed. They had no pass role.

**Units where B0 predicts zero.**
- 4,271 held-out units, over the five folds, fall in a cell whose source blocks hold no crash, so B0 predicts zero there.
- Most are intersections whose highest street is a service road (2,964). Most of the rest are low-density unclassified or secondary streets and intersections.
- These units carry 5,039.59 of B0's deviance (16%). M2's deviance on the same units is 676.80.
- The deviance function floors a prediction at 10⁻⁹, so each crash on such a unit adds about 2 × ln(10⁹) ≈ 41 to B0's deviance. The floor, not the data, sets that amount.
- The margin would change as follows:
  - Units left out of both sides: the margin becomes 428.02 instead of 864.30.
  - B0 taking its class rate (or the city rate) wherever a cell has no source crash: the margin becomes 558.41.
- The results document's "at most 504" is a correct upper bound for the first case only if M2 scored zero deviance on these units. The actual effect is 436.
- The effect is not new. The rule of December 23 worked the same way, and version 88 kept the rule.
- The effect makes the margin about twice as strict as it would be without the zeros, since the gate asks the teacher to beat Low by more than this margin.

## 3. Statements of the Results Document

| Statement | Verdict |
|---|---|
| The margin values, the city totals, the deviance changes and their intervals, the twins' table, the schools (721 direct matches, 18 on a taxonomy level) and RE-04's links (3,818 stops, 6,203 route links and 12,427 transfer links in both draws) | Correct. I reproduced each one. |
| "This raises the margin by at most 504" | Correct as a bound, but incomplete. The effect is 436 when both sides leave these units out, and 306 when B0 uses its class rate instead. The floor of 10⁻⁹ in the deviance, an arbitrary constant, sets most of it. |
| "Capture now takes exactly 10% of the intersections" | Correct. For segments, the shared ties move the capture margin more (0.0113 to 0.0105). |
| "Within its group R5 separates two-way from one-way streets about seven times" | Close. By length, the mean F of recorded two-way streets is 7.9 times that of one-way streets on both draws. |
| "Supported: RR-05 and RR-11" | Too strong. The intervals for firing and silent units do not overlap, but the comparison reuses the crashes behind the rates, crosses cells, and can follow traffic volume. It shows that the data agree with the rules' direction, not that the rules hold. |
| "R5 predicts slightly better overall" | True on source blocks, where every crash serves in several folds and both draws. The gain is 0.5% to 0.6% of deviance. It says nothing about held-out blocks, as the document's limits note. |
| "B0 underpredicts the whole group of signalized arterial intersections three to four times" | Correct, but the document misses one point. R5 divides by the mean F of the same cell and group, so it keeps each group's mean at B0's cell rate. R5 therefore cannot correct a group-level error like this one. The HSM group shows it: its observed-over-expected ratio is 3.5 under R5 and 3.6 under B0. |
| "M2 still reads 16 signals without a recorded year" | NOT CHECKED. |

## 4. Questions for Evangelos

1. **Job 665 before the freeze.** The scored groups and values came from a pre-freeze copy of r5_units.py that differs only by three assertions. My code reproduces them exactly.
   - *Recommendation:* accept the run and record the fact in the register. If C4 or E9 later reads these files, rerun job 665 with the frozen script first; the run takes about 15 seconds and should give the same groups and values.
2. **freeze_t1.py in the freeze record.**
   - *Recommendation:* add its hash (744a3ab1…) to docs/rule-set-freeze-2026-12-31.md and the test plan's change log as the script behind the margins. It is unchanged since December 23.
3. **B0's zero predictions.** They make the margin 864.30 instead of about 430 to 560, and an arbitrary floor sets much of that difference.
   - *Recommendation:* keep 864.30, because the rule is frozen and has not changed since December 23. State the sensitivity (428 and 558) and the floor's role in the gate's report. Decide before the gate runs, not after.
4. **Wording of the results document.**
   - *Recommendation:* change "Supported" to "in the rule's direction, with intervals that do not overlap".
   - Add that R5 cannot correct a group's level, because it divides by the group's mean F.
5. **R5 and E2's inputs.**
   - *Recommendation:* run this check again on the code that builds E2's inputs, before step 1 trains.

## 5. Correction to My B4 Report

My B4 report said that the graph set the class of all 739 school places in Low "from the place's name". That was wrong.

The function classify() in 07-gkg-builder/gkg/stage3_places.py receives only Overture's basic category and its taxonomy levels, never the place's name. "classified_by = name" means that the category matched a UKO class name.

The data agree: every school's uko_class_via reads name:<category>, for example name:elementary_school.
- For 721 schools the token equals the primary category.
- For the other 18 it equals a level of the taxonomy.

Item (i) of B4 has no discrepancy, and question 1 of B4 falls away, as register v89 recorded. I mark the B4 report with this correction.

## 6. What I Ran

- Status jobs s448 to s460 on the Mac mini, all read-only. s451 stopped on a fault in my code, and s452 ran before the corrected copy reached the Mac mini; s453 ran the corrected script. s454 found a second fault in my leg count, and s455 reran with the fix.
- Database queries ran with the read-only options.
- I trained nothing, changed nothing that I did not create, and propose no change to a rule, a value or the formula because of a score.

---
*Synapse Partners, LLC — Confidential and Proprietary*
