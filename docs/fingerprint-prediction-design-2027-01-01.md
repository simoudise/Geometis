# Predicting a city from other cities, guided by the fingerprint: design for approval

Status: approved by Evangelos on January 1, 2027 (register v94). Run by job 720a and recounted with separate code by job 720b; the result is at the end.

Hypothesis 1 asks whether knowledge and models of known cities, "combined with the city's fingerprint", predict the goal in a less-known city. The five-city test compared fingerprint distance with error afterward. It never used the fingerprint to make a prediction. This test does.

## The prediction

A new city plays the less-known city. No crash record of that city enters a prediction. The crash models of San Francisco, Oakland, Sacramento, Fresno and Riverside score its streets and intersections. The final score is the weighted mean of the five scores, and a source city's weight is 1 / distance squared, where distance is its fingerprint distance from the new city. The new city's crash total only scales the scores: we test where crashes concentrate, not how many occur.

## Comparisons

| Prediction | What the comparison shows |
|---|---|
| A. Fingerprint weights | |
| B. Equal weights | whether the fingerprint adds anything |
| C. Weights from distance on the map (1 / kilometers squared) | whether the fingerprint is more than closeness on the map |
| D. Simple crash rates pooled from the known cities | whether the models add anything |
| E. The new city's own simple crash rates (uses its records) | how close we come to a city that has records |
| F. The known city whose model carries over best among the known cities | whether similarity matters, or one good source city is enough |

## Why new cities are needed

The losses of the five known cities were known when this design was written. Averaging them by these weights gives about 9% for A, 12% for B, 8% for C and 5% for F. So the five cities already suggest that A beats B and that F beats A. Running A to F on them is exploratory only. The verdict comes from cities that no crash model has touched.

## Reading, fixed in advance (new cities only)

Five new cities. The weighting rule, the fingerprint scaling and the five source models are frozen first.
- **Supports hypothesis 1:** A has a lower error than B and than F in all five new cities (one-sided sign test for each, p = 0.031), and lower than D in at least four. If A does not also beat C, we add "not separable from geographic closeness".
- **Against:** A's mean error over the five new cities is equal to or higher than B's or F's.
- **Undecided:** everything else.
We report A against each rival per city with block intervals, and 1/distance, 1/distance to the fourth power and the nearest city alone beside it.

## Proposed cities

San Jose, San Diego, Long Beach, Stockton and Bakersfield. All are in California, because the crash files then have one format; the result would say nothing about other states. Evangelos would download the TIMS files of Santa Clara, San Diego, Los Angeles, San Joaquin and Kern counties.

## Corrections before the source models are frozen (found by job 707)

1. Crash years 2023 and 2024 for all cities in place of 2024 and 2025, because Riverside's reports stopped marking most intersections in February 2025. We first check the marking by city and month for 2023 and 2024.
2. The attribute "distance to the nearest station" leaves every model, because only San Francisco and Oakland have values.
3. The five-city test runs again with each correction, same settings, same reading. This is a sensitivity check, not a replication: it shares the year 2024 and all five cities.

Limit: the models read attributes computed from the graph, not the whole graph (register v92).

## Details fixed in the code before the freeze (January 1, 2027, after an independent review)

- Each source city's scores are first scaled to the same total, separately for streets and intersections, and then averaged. The text above says only "weighted mean of the five scores".
- "Mean error" in the reading is the mean percent by which the deviance exceeds that of the new city's own model, as in the figures of the section "Why new cities are needed".
- A fingerprint value that is missing in any known or new city leaves the distance of all cities.
- The code stops if the frozen models or the code change after the freeze.

## Result (job 720a, recounted by job 720b, January 1, 2027 Pacific)

**By the reading fixed in advance: supports hypothesis 1.** A has a lower error than B, C, D, E and F in all five new cities. The recount reproduced every figure and found no leak.

Percent by which each prediction's error exceeds that of the new city's own model:

| New city | A. Fingerprint | B. Equal | C. Map distance | D. Pooled simple rates | E. Own simple rates | F. Best single source (Sacramento) |
|---|---|---|---|---|---|---|
| San Jose | 1.62 | 1.63 | 3.18 | 8.65 | 8.49 | 3.70 |
| San Diego | 2.22 | 2.43 | 5.50 | 9.52 | 7.17 | 4.21 |
| Long Beach | 4.49 | 4.59 | 13.69 | 16.26 | 13.83 | 8.78 |
| Stockton | 0.18 | 0.76 | 1.21 | 7.06 | 7.08 | 1.43 |
| Bakersfield | 2.17 | 3.57 | 2.85 | 10.37 | 10.37 | 3.19 |
| Mean | 2.13 | 2.60 | 5.28 | 10.37 | 9.39 | 4.26 |

Percent by which A's error lies below B's (recount's 95% block intervals): San Jose 0.01 [-0.13, 0.15]; San Diego 0.21 [0.07, 0.35]; Long Beach 0.10 [-0.14, 0.34]; Stockton 0.58 [0.03, 1.09]; Bakersfield 1.34 [0.83, 1.85].

**How firm the result is**
- The margin over equal weights is small, and San Jose decides between "supports" and "undecided": A loses to B there in 42% of the resamples (Long Beach 20%).
- Beside the verdict: 1/distance supports; 1/distance to the fourth power is undecided (A beats B in four cities); the nearest fingerprint city alone is against (mean 5.30%). Leaving out one factor keeps "supports" without factor 5, 6, 9 or 13 and gives "undecided" without 1, 3, 4, 7, 8 or 17.
- Fingerprint distance and loss over the 25 known-new pairs, centered within each new city: rank correlation 0.745, one-sided p 0.025 (known cities relabeled). The mean of the five within-city correlations is weaker: 0.52, p 0.092. Map distance: -0.13, p 0.88.
- Most of the gain comes from averaging several known cities' models; the fingerprint adds about half a point to it.

**Limits**
- Five California cities and one set of five source cities. The test covers where crashes concentrate, not how many occur, and no other goal.
- The models read attributes computed from the graph, not the whole graph (register v92).
- The freeze came before any new city had a crash table by street and before any use of its crashes. But Long Beach's raw crash records had already been loaded into its database (about 17:10 UTC; the freeze was at 18:51 UTC).
- 36% to 59% of the crash records of 2023 and 2024 that were loaded for the new cities count for no unit and are not scored. The loaded area is larger than the city, and freeways and ramps are not units. Nobody has yet split that share by cause.
