# Row 9: distillation in more student cities

Status: Evangelos approved step 1 on January 2, 2027 (register v96): "I approve performing #1 above. We can then revisit whether #2 makes sense." Step 2 is not approved.

**A condition is not met.** The approved row 6 design says that more student cities come "if Oakland passes and Evangelos agrees". Oakland did not pass; it was undecided. He waived that condition for step 1 by approving it.

## Why

Hypothesis 2: "whether we can use a distillation process to enhance the model generated from the low fidelity version of the geospatial knowledge graph using as a teacher the high fidelity model of a different but similar city." In Oakland the distilled model beat five of six rivals, and the sixth comparison missed the line narrowly. One city cannot settle that, and it cannot test the word "similar". Eight other cities have a checked low-fidelity graph, a crash table and a fingerprint: Sacramento, Fresno, Riverside, San Jose, San Diego, Long Beach, Stockton and Bakersfield. Oakland stays out of every verdict, because its result is known.

## Step 1: the bridge check in the eight cities (minutes)

The same check as in row 6: the high-fidelity San Francisco bridge against the low-fidelity bridge, scored in each city without any of its records.
- **Stop** if the mean gain over the eight cities is zero or negative: San Francisco's detail then does not reach other cities this way.
- **Otherwise** we bring step 2 back to Evangelos with the result; he decides. We report the gain of each city beside its fingerprint distance from San Francisco, without a verdict.

## Step 2: distillation in the eight cities (about three days on the Mac mini)

- Before it runs, both San Francisco teachers and the direct model learn again from crashes of 2023 and 2024, with attributes dated before 2023, so that all cities share the years.
- Models, 24 settings, folds, mix weights and scaling stay as in row 6. Ten draws per city. Every city keeps the same expected number of crashes (about 240, one tenth of the smallest city's), because a city with fewer crashes would gain more for that reason alone.
- Three rivals decide, one for each part of the hypothesis: the plain model (does distillation enhance it?), the low-fidelity teacher (does the high fidelity matter?) and San Francisco's direct low-fidelity model (is it better than simply applying San Francisco's model?). We chose these three after seeing Oakland. The other three stand beside them.

## Reading of step 2, fixed in advance, in this order

1. **Against hypothesis 2:** the student's mean error over the eight cities is equal to or higher than the plain model's.
2. **Supports:** the student has the lower error in at least seven of the eight cities against each of the three deciding rivals (one-sided sign test, p = 0.035 each), and its mean error is below that of each of the other three.
3. **Another city helps, high fidelity does not:** at least seven of eight against plain, and the whole 95% interval of the mean gain over the low-fidelity teacher lies below 0.3%.
4. **Undecided:** everything else.

"Similar" gets a description and no verdict: we show the gain over the plain model and over the low-fidelity teacher against the fingerprint distance. Eight cities give too little power for a test.

## Limits

- All eight cities lie farther from San Francisco by fingerprint than Oakland. A failure in the least similar cities would fit the hypothesis.
- The reviewer simulated three draws per city. If every city behaves like Oakland, the chance of "supports" is 94%; if the gain is half of Oakland's, it is 29%. Ten draws raise these chances somewhat.
- One teacher city: the result speaks only of this San Francisco teacher. San Francisco is the only city with a high-fidelity graph. All cities are in California.
- The tests of hypothesis 1 already used these cities' crash tables, including San Francisco's direct model. No distilled model has used them.
- The models read attributes computed from the graph, not the whole graph (register v92).

Cost: Mac mini only, no cloud, no new data.
