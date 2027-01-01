# Predicting a city from other cities, guided by the fingerprint: design for approval

Status: draft of January 1, 2027, revised after a devil's-advocate review. Nothing runs before Evangelos approves it.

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
