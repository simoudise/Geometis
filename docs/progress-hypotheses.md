# Progress on the two hypotheses

Evangelos, December 31, 2026: "Keep updating and displaying to me the table of tasks you generated for me before you started building the Oakland low-fidelity GKG. I want to ensure that a) we will be aligned on what you are working on and b) I can closely monitor the progress to prove or disprove my hypotheses, and nothing else."

**Rule for the build chat:** show this table, updated, in every reply to him. Work on nothing that is not a row of it. A new row needs his yes. Rows 1 to 7 are the table he was shown before the build; only the status changes.

Status at 6:00 pm Pacific, December 31, 2026:

| # | Piece | H1 (fingerprint) | H2 (distillation) | Status |
|---|---|---|---|---|
| 1 | Oakland's low-fidelity graph | yes | yes | Built; independent check to do; weather load queued (job 693); tree cover and road noise left out for now (Evangelos, December 31) |
| 2 | Oakland's crash records, tied to its streets | yes | yes | Built; independent check to do |
| 3 | Crash model trained on low-fidelity San Francisco, applied to Oakland | yes | yes | Running (job 691) |
| 4 | Crash model trained on Oakland's own data | yes | yes | Running (job 691) |
| 5 | Oakland's and San Francisco's fingerprints, computed the same way | yes | yes | Rerun waits behind job 691 (job 692, transit value corrected) |
| 6 | Teacher from high-fidelity San Francisco, and a distilled model for Oakland | no | yes | Not started |
| 7 | The same pieces for more cities (Sacramento, Fresno, Riverside) | yes | no | Crash files received; nothing built |

Results so far: none for either hypothesis.

Approved (Evangelos, December 31: "yes to your question on rows 3 and 4"): the models of rows 3 and 4 read attributes computed from the graph, not the whole graph, as a first look only. A failure does not disprove hypothesis 1; the build chat then proposes a model that reads the whole graph.

Decision, December 31, 2026 (Evangelos): "We had previously determined that tree cover and road noise may not be necessary at this point, but weather does. Are we on the same page?" The build chat loads weather for Oakland and leaves tree cover and road noise out. It found no earlier written record of this decision, so this entry is the record. Weather is hourly and citywide (one airport station), so the models of rows 3 and 4, which predict crash counts per street over two years, cannot use it; it can matter between cities and by time.
