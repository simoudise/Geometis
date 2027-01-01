# Progress on the two hypotheses

Evangelos, December 31, 2026: "Keep updating and displaying to me the table of tasks you generated for me before you started building the Oakland low-fidelity GKG. I want to ensure that a) we will be aligned on what you are working on and b) I can closely monitor the progress to prove or disprove my hypotheses, and nothing else."

**Rule for the build chat:** show this table, updated, in every reply to him. Work on nothing that is not a row of it. A new row needs his yes. Rows 1 to 7 are the table he was shown before the build; only the status changes.

Status at 5:55 pm Pacific, December 31, 2026:

| # | Piece | H1 (fingerprint) | H2 (distillation) | Status |
|---|---|---|---|---|
| 1 | Oakland's low-fidelity graph | yes | yes | Built; independent check to do; weather, tree cover and road noise not loaded |
| 2 | Oakland's crash records, tied to its streets | yes | yes | Built; independent check to do |
| 3 | Crash model trained on low-fidelity San Francisco, applied to Oakland | yes | yes | Running (job 691) |
| 4 | Crash model trained on Oakland's own data | yes | yes | Running (job 691) |
| 5 | Oakland's and San Francisco's fingerprints, computed the same way | yes | yes | Rerun waits behind job 691 (job 692, transit value corrected) |
| 6 | Teacher from high-fidelity San Francisco, and a distilled model for Oakland | no | yes | Not started |
| 7 | The same pieces for more cities (Sacramento, Fresno, Riverside) | yes | no | Crash files received; nothing built |

Results so far: none for either hypothesis.

Open point told to him: the models of rows 3 and 4 read attributes computed from the graph for each street and intersection, not every entity and relation (register v45 says that such a narrowing goes to him first).
