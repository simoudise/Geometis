# Item B6: Margins for C2 and C4 and Power Estimates (Specification, Draft 1, December 31, 2026)

INTERNAL. Build chat. The pass-rule supplement (docs/pass-rule-supplement-2026-12-27.md, frozen) asks for margins for claims C2 and C4 and for power estimates before any model of the neurosymbolic design trains. This document fixes the choices that the supplement leaves open. The build chat wrote it before it computed any of these numbers. Evangelos approves the margins and the choices before the gate.

**Terms.** T1 is the injury-crash task. B0 is the mean crash rate by road class and density. M2 is the table of hand-chosen attributes. E1 is the network on Low, E2 the same with the reasoned facts, E7 the Teacher. A block is a 1 km square. A fold holds out one part of the city; its source blocks train.

## 1. Validation Area

The design approves validation blocks inside the source area, a 1 km inner buffer, and a random split into two halves (register v57, D6; supplement, section 3). It names neither size nor shape. Job 682 compared shapes without any label. Random blocks with a 1 km buffer leave 4% to 51% of the source units for training. A compact area of 15% leaves 52% to 78%.

**Choice.** For each fold and seed, a source block is drawn at random (seed 20261227, fold, seed). The source blocks nearest to it join until they hold 15% of the source units. Half of these blocks, drawn at random, choose settings and stop training; the other half calibrates the intervals. Source units in the blocks that touch the area leave the training. The networks of the gate and of step 1 use the same areas. Every experiment uses the same area for the same fold and seed.

**Cost.** Each network loses 22% to 48% of its source units. A compact area also differs from the held-out area, so the 90% coverage is a target and not a guarantee.

## 2. Margin for C2

1. B0 and M2 are fitted again on the training blocks of section 1. M2 chooses among the same eight settings per seed on the first half.
2. The negative binomial, the score, the cutoff and the interval score follow the supplement word for word, with one group for streets and one for intersections.
3. The measure is the interval score summed over all held-out units and folds, averaged over five seeds. The margin is 10% of the gap between B0 and M2.

## 3. Margin for C4, Part (b)

The units are held-out streets with no injury crash in 2022-2023. They are ranked by predicted crashes per km within each road class, and the top 10% of each class's length counts. Ties share evenly (register v88, GG). The margin is 10% of the gap in captured crashes between M2 and B0, from the saved predictions of job 671. The empirical-Bayes rate uses the 2022-2023 crashes of the source streets of the class for m and φ, because it describes what a street's quiet 2022-2023 says about it.

## 4. Power

**Rule.** The power is the chance that a true gain of twice the margin passes the v44 rule (supplement, section 3, for C4). The estimate uses a normal approximation. It leaves out the second condition of the two Low versions, so the true power is a little lower.

**Standard errors.** Nobody can know the standard error of E2's gain over E1 before training. Three pairs of tables from the December 25 check stand in for it, scored on the city's units: teacher over the same recipe on the Common graph; teacher over M2-common; M2 over M2-common. The first pair resembles the gate most. E2 and E1 share more inputs than any of these pairs, so their standard error may be smaller. The report shows all three.

**Tests covered.** The deviance margin (gate, C1, C4a), C2, C4b against E1 and against the empirical-Bayes rate, and the context groups. C3 and C5 are not covered, because no saved prediction resembles them.

**Context groups.** The design wants results by context: school, venue, senior housing or hospital, park. The groups are the units where each frozen expert rule fires (RE-01 to RE-05, RE-07), so nobody picks a distance after seeing a number. No group covers a school without a park nearby. The design lets a group without enough power be descriptive only; every group is reported beside the claims and decides none.

## 5. Consequences

- If C4's part (b) has less than 80% power, C4 is "not testable" before it starts, and part (a) is reported alone (supplement, section 3).
- If M2 does not beat B0 on a measure, that measure is descriptive only (supplement, section 1).
- No number here changes a frozen margin or rule. If a number shows that a claim cannot be tested, the build chat brings the choice to Evangelos.

---
*Synapse Partners, LLC — Confidential and Proprietary*
