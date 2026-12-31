# Step 0 Results and New T1 Margins (December 31, 2026)

INTERNAL. Build chat. T1 is the crash-prediction task on San Francisco's 52,118 street segments and intersections. B0 is the simple baseline (crash rates by road class and density). M2 is the model on hand-chosen attributes. R5 is the reasoned label: B0's rate, adjusted by the published values of the rules. Low is the San Francisco graph thinned to a data-poor city's detail, in two random draws.

## 1. New Margins

Jobs 670 and 671 refit B0 and M2 on the city's units (register v88). Job 675, an independent agent's own code, gives every value of the margin file again. File: ~/geometis-data/stage0/frozen-t1-city-2026-12-31.json, SHA-256 9f1ff13a8fd9cbc7ccb8a13797d53891b285dc3d14179cab44ed9588943aa394.

| Measure | B0 | M2 | Gap | Margin (10%) |
|---|---|---|---|---|
| Poisson deviance (main measure; lower is better) | 31,439.33 | 22,796.32 | 8,643.02 | **864.30** |
| Crashes on the top 10%, streets | 0.2372 | 0.3426 | 0.1055 | 0.0105 |
| Crashes on the top 10%, intersections | 0.2169 | 0.4877 | 0.2708 | 0.0271 |

864.30 replaces 1,460.71. Points to state with it:
- 16% of B0's deviance (5,040) comes from units where B0 predicts zero because its training blocks hold no crash in that cell. December 23 worked the same way. This raises the margin by at most 504.
- Capture now takes exactly 10% of the intersections; December 23 rounded down to whole ones.
- M2 still reads 16 signals without a recorded year. No city speed limit dated 2024 or 2025 is left in it.
- The recount does not refit M2.

## 2. Facts Behind Register v89

- **Schools (jobs 672, 676):** all 739 school places in Low got their class from the map's category or a level of its taxonomy, never from the place's own name. For 721 of them the data show the match directly; for the other 18 it rests on the code's step through the taxonomy.
- **RE-04 (job 672):** both Low draws hold all 3,818 stops, 6,203 route links and 12,427 transfer links of the unthinned open-data graph. Thinning cannot make RE-04 fire.

## 3. Wrongly Fired Twins (Job 673)

The twins fire where Low holds no one-way tag. Compared with the unthinned open-data map:

| Rule | Units, draw 1 / 2 | One-way there (wrong) | Two-way there | No tag there either |
|---|---|---|---|---|
| RR-01m | 4,705 / 4,572 | 40 / 36 | 202 / 201 | 4,463 / 4,335 |
| RR-06m | 392 / 439 | 0 / 0 | 0 / 2 | 392 / 437 |
| RR-10m | 3,187 / 3,021 | 35 / 27 | 198 / 191 | 2,954 / 2,803 |

For about 94% of the rule firings (93% to 100% by rule) nobody can say, because the full map has no tag either. The check reads the one-way tag only, not one-way access rules.

## 4. The Reasoned Label R5 Beside B0 (Job 674)

The scripts were frozen before they read a crash label. Only source blocks are scored. Job 678, an independent agent's own code, gives the same values. The city totals for 2024 and 2025 are 1,254 pedestrian, 845 cyclist and 3,532 other injury crashes. Change of R5's deviance against B0; below zero means that R5 is better; 95% intervals are descriptive:

| Crashes | Streets, draw 1 / 2 | Intersections, draw 1 / 2 | Both, draw 1 / 2 |
|---|---|---|---|
| All | -0.23% / -0.36% (intervals include 0) | -0.74% / -0.86% | -0.50% (-0.76 to -0.28) / -0.63% (-0.93 to -0.36) |
| Pedestrian | +1.58% (0.15 to 3.16) / +1.64% (0.08 to 3.49) | -1.72% (-2.77 to -0.83) / -2.13% (-3.32 to -1.10) | -0.13% / -0.32% (intervals include 0) |
| Cyclist | +0.17% / +0.03% | no rule | |

- R5 predicts slightly better overall. About three quarters of the gain comes from intersections; the interval for streets includes zero.
- On streets R5 predicts pedestrian crashes slightly worse, and the share of these crashes on its top 10% falls from 0.287 to 0.268.
- **Probable main cause:** within its group R5 separates two-way from one-way streets about seven times; the data show about 1.8 times. R5 expects about three times too many pedestrian crashes where RR-01 fires (observed over expected 0.33, 0.20 to 0.51).

**Directions of the rules, read from B0's ratios where a rule fires and where it is silent**
- Supported: RR-05 (1.64 against 0.19) and RR-11 (1.16 against 0.24).
- In the rule's direction, but open: RR-01 and RR-04 (one contrast, 1.69 against 0.92), RR-02, RR-03, RR-09, RR-10, RC-03.
- Against the rule's direction, but open: RC-02 (3.31 against 5.01).
- No test: RC-01 (two silent blocks).
- B0 underpredicts the whole group of signalized arterial intersections three to four times, so the high ratios of RC-01 to RC-03 confirm nothing.

**Limits.** The spec sets no pass rule, and no score changes a rule, a value or the formula (register v86, AA). The two draws and the five folds reuse the same crashes. Nothing here speaks about held-out blocks; claim C4 decides there. The ratios are associations inside one study group.

---
*Synapse Partners, LLC — Confidential and Proprietary*
