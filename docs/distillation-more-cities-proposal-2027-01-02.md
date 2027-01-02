# Distillation in more student cities: proposal for a new row 9

Status: draft of January 2, 2027, in review. Nothing runs before Evangelos approves it.

## Why

Hypothesis 2: "whether we can use a distillation process to enhance the model generated from the low fidelity version of the geospatial knowledge graph using as a teacher the high fidelity model of a different but similar city." One student city (Oakland) gave "undecided": the distilled model beat five of six rivals. One city also cannot test the word "similar". Eight other cities now have a checked low-fidelity graph, a crash table and a fingerprint: Sacramento, Fresno, Riverside, San Jose, San Diego, Long Beach, Stockton and Bakersfield.

## Test

- Teacher: high-fidelity San Francisco, unchanged. Student city: each of the eight in turn. Oakland stays out of the verdict, because its result is known.
- Same models, 24 settings, folds, mix weights, share (10% of the student city's crash records) and scaling as in row 6, with no change after seeing Oakland. Three draws per city instead of ten, to keep the run to about two days on the Mac mini.
- Rivals as in row 6. Three decide, one for each part of the hypothesis: the plain model (does distillation enhance the low-fidelity model?), the low-fidelity teacher (does the high fidelity matter?) and San Francisco's direct low-fidelity model (is distilling better than simply applying San Francisco's model?). The other three stand beside them.

## Reading, fixed in advance

- **Supports hypothesis 2:** the student has the lower error in at least seven of the eight cities against each of the three deciding rivals (one-sided sign test, p = 0.035 for each).
- **Another city helps, high fidelity does not:** at least seven of eight against plain, but fewer than seven against the low-fidelity teacher.
- **Against:** the student's mean error over the eight cities is equal to or higher than the plain model's.
- **Undecided:** everything else.
- **"Similar":** the rank correlation, over the eight cities, between the fingerprint distance to San Francisco and the student's gain over the plain model. It gets its own sentence and a one-sided permutation test at 0.05. With eight cities only a strong link can pass.

## Limits

- All cities are in California, and there is one teacher city. San Francisco is the only city with a high-fidelity graph.
- The crash tables of the eight cities were already used in the tests of hypothesis 1, which included San Francisco's direct model. No distilled model has used them.
- San Francisco's teachers learned from crashes of 2024 and 2025; the student cities' labels are 2023 and 2024.
- The models read attributes computed from the graph, not the whole graph.
- In Oakland the high fidelity added only 0.66%. The other cities are less similar to San Francisco, so the effect may be smaller.

Cost: Mac mini only, no cloud, no new data.
