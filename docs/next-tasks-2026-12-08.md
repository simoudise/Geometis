# GeoMetis next tasks: San Francisco GKG, city fingerprint and SPECTRA (December 8, 2026)

Draft for Evangelos, revised after an independent review. INTERNAL. This list merges the recommendations of three chats and assumes no INRIX trips:
- "Building the complete San Francisco GKG": the revised order of December 8 (after two reviewers) and the open items in docs/HANDOFF.md.
- "San Francisco GKG derived attributes": docs/derived-attributes-results-2026-12-08.md (repair, factor 18 per tract, overlap analysis, the dropped volume model and connectivity measure).
- "TomTom vs GeoMetis analysis": claude/baseline-sf-results-2026-12-07.md, claude/spectra-trajectory-minimum-spec-2026-12-07.md, and its reviewed three-test progression (turn of December 8 morning: clean the graph, add a traffic measure, pre-register, run test 1, New York replication if allowed, SPECTRA when trajectories exist).

Evangelos's priorities (December 8): (1) learn the value of a detailed city GKG, San Francisco first, and whether the GeoMetis architecture makes sense; (2) combine GeoMetis with the fingerprint work and extend the fingerprint where the data show a need. The Waymo project may not proceed.

## A. Decisions only Evangelos can make (they block section C)

1. **Lift the November 19 stop for standard graph embeddings only.** On November 19 you stopped SPECTRA training with "no rescue designs", and the handoff adds "no architecture revisions until the Test 3 pilot". Gate 1 (below) learns embeddings from the GKG with standard methods, not SPECTRA; it is Gate 1 of the Test 3 specification. The TomTom chat asked this on December 8 and has no answer. (The name "Gate 1" avoids confusion with Test 1 of the test plan, the ontology test.)
2. **Second place for transfer tests.** Options: (a) New York replication from public data (NYPD collisions, city centerline, DOT counts), recommended by the TomTom chat's reviewer; (b) Contra Costa, whose November 20 build is still in the database but lacks every San Francisco addition since November 23; (c) neither yet. Options (a) and (b) both break the November 23 rule (other cities only if Waymo funds), so items 11 and 15 are likely blocked. This decision decides how we test "understanding another city without building its GKG".
3. **Share your three-test plan for embeddings,** so section C follows it rather than the chats' version.
4. **Exposure term.** The modeled volume failed its rule (job 461), so the network measures (betweenness, lanes, ramp distance) add little beyond road class. Choose: (a) road class plus HPMS where present, with a missing-volume flag (no new work); (b) use the SFMTA counts already downloaded (7,321 counts, 1993-2015; old) as a second label source, which means a new volume model with its own drop rule; (c) wait for vendor counts.

5a. **Fix the held-back target list** (design section 4 calls it a proposal that must be fixed before any embedding is trained), and give every arm the same inputs: M2 uses tract jobs, income and car ownership, which the proposal holds back from embeddings, so either M2 drops them or the embedding arms receive them too.
5b. **How factor 18 enters tract fingerprint distances** (sf-tract-v2 has no distances yet).

## B. Housekeeping (small; no decision needed)

5. **Fix the step statedges reset trap.** It still deletes uko:valueSource and four other relations from every loader. Then add the missing uko:valueSource and sosa:usedProcedure edges for the 4 city factor 18 values.
6. **Megapatch for v20 and the Fingerprint Factor Specification.** Name factor 18 (walking comfort) without its method. Record the weather source change (ISD to GHCNh), the tract fingerprint version sf-tract-v2, and the dropped attributes (modeled volume, low-stress connectivity) with their reasons.

## C. The embedding tests (Evangelos's priority 1), in order

In the TomTom chat this was "test 1"; it is renamed Gate 1 here.

7. **Time-cut graph.** Build a copy of the graph for embedding with crash records, crash-derived relations and crash-driven attributes removed (camera counts, safety treatments and speed-limit cuts placed after crashes). For data dated 2022 or later, the pre-registration lists each source with keep or drop; HPMS 2024 volumes are kept by name (November 23 decision), and the same rule decides LODES 2024 and the 2024 timetables. Nothing is merely flagged. Embeddings are learned separately within each spatial fold (trajectory specification section 6). Report what the cut removes.
8. **Pre-registration for Gate 1,** written before any result:
   - arms: hand-chosen attributes (M2); two graph-embedding methods fixed in advance; random embeddings; each street's attributes averaged over its neighbors; a past-crash model (2018-2021 crashes on the same street); the exposure term from decision 4 in every arm;
   - held-back target attributes the embeddings never see (design docs/derived-attributes-design-2026-12-08.md section 4);
   - paired comparison within each spatial fold, confidence intervals, a minimum gain that matters, top-10% crash capture as co-primary metric, the east-west transfer split, pedestrian and cyclist crashes reported apart from vehicle-only crashes;
   - an architecture arm: typed against untyped graph embeddings, the v19 choice that Test 2 never settled, so the run also says something about the architecture;
   - a probe of how well each embedding recovers the held-back target attributes;
   - optionally, a tuned version of the December 7 models, to check that the gaps hold.
9. **M2 restricted to features every US city has** (OpenStreetMap, Overture, HPMS, LODES jobs, census tables, GTFS timetables), run on the time-cut graph so it compares with Gate 1. It shows how much of M2's 0.417 deviance explained depends on San Francisco-only data. It does not test another city; OpenStreetMap coverage also varies between places.
10. **Run Gate 1** (needs decisions 1 and 5a). A failure means feeding the graph's attributes directly works as well as embeddings; it does not show that trips are needed. Under the trajectory specification, a failure also pauses section E, because a SPECTRA comparison against failed embeddings would say nothing.
11. **Second-place transfer test** (needs decision 2): train in San Francisco, test in New York or Contra Costa, with the every-city features of item 9 and, if Gate 1 passes, the embeddings.

## D. Fingerprint work (Evangelos's priority 2)

Factors 2 and 11 of the Fingerprint Factor Specification draft v0.1 are the two computable factors the San Francisco fingerprint report lists as needing OpenStreetMap tags.

12. **Factors 2 and 11 from OpenStreetMap tags,** for the city and the tracts.
13. **Rerun the overlap analysis** with factors 2 and 11 added (the December 8 analysis found no pair above 0.8; climb and rest carry independent information).
14. **Compute sf-tract-v2 distances** once decision 5b is made.
15. **Whether a fingerprint factor separates cities** needs a second city (decision 2); one city shows only variation within the city.

## E. Waiting for trips or vendor data (not possible today)

- Gate 2 (Tier A aggregates: segment counts, speeds, turning counts) and Test 3 (SPECTRA with trajectories, the Markov-chain null), per claude/spectra-trajectory-minimum-spec-2026-12-07.md.
- Vendor sample quality checks before any purchase; license terms for training.
- Two items that vendor speeds or counts would unblock: low-stress connectivity (needs speeds on 8,188 service roads and unclassified segments) and the exposure term on local streets.
- Excess crash risk (Highway Safety Manual): its design starts only after an exposure term passes a check.
- Route choice: a separate test; needs your choice between linkable and unlinked trips.

## F. Parked or dropped, with the reason

- Curb pressure against AV pickup collisions: CPUC redacts Waymo activity by tract.
- Before-and-after studies of safety treatments: no traffic volumes by year; camera data are counts without installation dates.
- Weather against crashes: weather starts in 2024; rain also reduces traffic.
- Muni delay: low value for these priorities.
- Waymo-specific items (S2 cells, postal-code weighting, AlphaEarth year, Scanlon check follow-up): parked until Waymo decides.

## Order in one line

A (decisions) and B (housekeeping) now; then 7, 8, 9; then 10, 12, 13 and 14; then 11 and 15 once a second place is chosen; section E waits for trips and for Gate 1.

---
*Synapse Partners, LLC — Confidential and Proprietary*
