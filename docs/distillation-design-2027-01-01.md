# Row 6: test of hypothesis 2 (distillation), design for approval

Status: approved by Evangelos on January 1, 2027 (register v94). Step 1 passed (job 712: 2.26% [0.92, 3.85], recounted). He added a sixth rival to step 2 before any of its models was trained (register v95).

The hypothesis, in his words: "whether we can use a distillation process to enhance the model generated from the low fidelity version of the geospatial knowledge graph using as a teacher the high fidelity model of a different but similar city."

Goal predicted: injury crashes of 2023 and 2024 (corrected January 2; register v94 changed the years) per street segment and intersection, as in rows 3 and 4.
Target city: Oakland, whose fingerprint is the nearest to San Francisco's.

## Models

1. **Teacher.** The crash model on the high-fidelity San Francisco graph (the 299 attributes of December 25).
2. **Bridge.** The teacher cannot score Oakland's streets, because Oakland lacks the detailed attributes. A second San Francisco model reads only low-fidelity attributes and learns to reproduce the teacher's predictions. That model can score Oakland's streets.
3. **Student.** Oakland's low-fidelity model, trained on a mix of Oakland's recorded crashes and the bridge's scores.

Both are crash models that read attributes computed from the graphs, not the whole graphs. Evangelos allowed that for rows 3 and 4 (register v92); approval of this design would extend it to row 6. A failure would not disprove hypothesis 2.

## Step 1: a cheap check that can stop the test

The teacher's held-out predictions from job 596 exist already, and so do those of the same recipe on the low-fidelity graph. We fit the same bridge to each, and score both bridges in Oakland without using any Oakland record.
- If the high-fidelity bridge has a lower error than the low-fidelity bridge (95% interval above zero), step 2 runs.
- If not, we stop and report it: the detailed San Francisco graph then adds nothing that reaches Oakland this way.

Units: the teacher scored single street pieces; the transfer test joins them. We sum the teacher's predicted crashes over each joined unit's pieces and the junctions that the joining drops, and report the units without a match.

## Step 2: the student and its rivals

| Model | Learns from | What the comparison with the student shows |
|---|---|---|
| Student | Oakland's crashes + bridge from the high-fidelity teacher | |
| Plain | Oakland's crashes | whether distillation helps at all |
| Low-fidelity teacher | Oakland's crashes + bridge from the low-fidelity San Francisco model | whether the high fidelity matters |
| Self-teacher | Oakland's crashes + its own predictions | whether the gain is only smoothing |
| Bridge alone | no Oakland crashes | whether Oakland's records add anything |
| Oakland's simple rates | Oakland's crashes | whether any model is needed |
| San Francisco's low-fidelity model (added, v95) | San Francisco's crashes, no Oakland crashes | whether the teacher adds anything to simply applying San Francisco's ordinary model |

- Shares of Oakland's crash records: 10%, 25% and 100%. We keep every street and keep each crash with that probability, in 10 draws that all models share.
- Every prediction used as a training target comes from a model that did not see that block; for the self-teacher this also holds inside each tuning split. Mix weight and settings are chosen together on inner blocks, against recorded crashes only. Both teachers use the same units, folds, 24 settings, cross-fitting and bridge.
- Teacher scores are scaled to the training crash total, for streets and intersections separately.
- Scoring: five spatial folds of Oakland, all recorded crashes in the held-out fold, Poisson deviance averaged over the draws, 95% block-bootstrap intervals.

## Reading, fixed in advance

- We test the 10% share first, then 25%, then 100%, and stop at the first share that fails.
- **Supported** at a share: the student beats all six rivals, each interval above zero.
- **Another city helps, high fidelity does not:** the student beats the plain model but not the low-fidelity teacher.
- **Not supported:** at the 10% share, the whole interval of student against plain lies below 1%.
- **Undecided:** every other case.
- "Similar" gets no verdict: one student city cannot test it. Sacramento, Fresno and Riverside as student cities come later, if Oakland passes and Evangelos agrees.

## Limits known in advance

- Inside San Francisco the detailed graph cut the crash error by about 4% against the same recipe on open data (job 596, with older settings). Only part of that can reach Oakland.
- The two low-fidelity graphs use different Overture releases (October, December). This affects both teachers alike, so it does not favor one, but it may weaken both. We repeat the result without place attributes.

Cost: Mac mini only, no cloud, no new data.

## Result at the 10% share (jobs 720 to 729, recounted by jobs 730 and 731, January 2, 2027)

**By the reading fixed in advance: undecided.** The student beats five of the six rivals. Its interval against San Francisco's direct low-fidelity model includes zero. The test therefore stops; the 25% and 100% shares do not run. The recount reproduced every number and found no leak.

| The student (distilled model) against | Lower error by | 95% interval |
|---|---|---|
| Plain: Oakland's model on the same 10% of its records | 4.92% | [3.44, 6.26] |
| Oakland's simple rates | 4.38% | [2.59, 6.21] |
| Self-teacher | 2.32% | [1.00, 3.58] |
| San Francisco's direct low-fidelity model, no Oakland record | 1.86% | [-0.14, 3.79] |
| Bridge alone, no Oakland record | 1.12% | [0.04, 2.22] |
| Low-fidelity teacher | 0.66% | [0.18, 1.15] |

Beside the verdict:
- The student beats the direct model in all ten draws. Between 3.5% and 3.9% of resamples lie at or below zero; the limit is 2.5%. Under three other ways of scaling to crash totals all six intervals lie above zero. The recount found this after the result, so it cannot replace the reading.
- The low-fidelity teacher gives about 87% of the student's gain over the plain model; the high fidelity adds about 13%.
- Error above Oakland's model on all of its records: student 5.1%, low-fidelity teacher 5.8%, bridge 6.3%, direct 7.1%, self 7.6%, simple rates 9.9%, plain 10.6%.
- With the variation between draws added, the interval against the bridge alone also includes zero ([-0.06, 2.39]).
- San Francisco's side learned from crashes of 2024 and 2025 and Oakland's labels are 2023 and 2024. This treats the student, the low-fidelity teacher, the bridge and the direct model alike. A direct model on 2023 and 2024 is a stronger rival: 1.41 [-0.48, 3.22].
- The repeat without place attributes runs as jobs 732 to 741. It does not decide.

One student city cannot test "similar", and the models read attributes computed from the graph, not the whole graph. The result neither supports nor disproves hypothesis 2.
