# Ontology sufficiency audit: state (update at every break)

This file records the state of the ontology sufficiency audit. The GKG chat owns `docs/HANDOFF.md`, the ontology files and the builder; this audit does not edit them.

## Scope and rules (Evangelos, November 22, 2026)

- The audit checks whether the five ontologies and the GKG data can answer the competency questions drawn from the fingerprint documents, the city evidence packs and the Test 3 draft plan. Part 1 is in Drive SPECTRA: "GeoMetis ontology sufficiency audit part 1 (draft) 2026-11-22 10.15.md" with its CSV catalog.
- All work covers San Francisco only until Waymo approves a project. Step 4 (New York, Los Angeles, Chicago, Boston) is dropped until then.
- Mac mini job numbers for this audit: main queue 300-349, status lane s300-s349. Queries are read-only.
- The GKG chat is the only chat that edits ontology files. This audit sends it design notes after Evangelos approves them.
- Decisions recorded on November 22: O1 to O5 go into UKO and REO; pack evidence (O7) stays in the scoring spreadsheets until Test 3 part 3a shows that the graded factors carry signal. Police-reported incidents other than collisions enter as secondary layers: curb and right-of-way violations, dangerous-driving enforcement (a secondary outcome only, never a crash-prediction input), and incidents involving automated vehicles. Crash-linked records (hit-and-run reports, arrests after a collision) are crash-derived.

## State on November 22, 2026, 10:05 Pacific

- The GKG chat released UKO 15.7 and REO 1.7.0 (commit 0e5ebe3) with audit items O1, O2, O3 and O12.
- Recheck against the new release and the San Francisco data (status jobs s300, failed on a psql option; s301, done): 42 questions; 5 fully covered (T3-1, T3-2, T3-3, F6, F12), 14 partly covered, 23 not covered. Catalog: `docs/ontology-audit-catalog.md`.
- San Francisco facts from s301: 61,175 road segments, grade on 100 percent, posted speed limit on 21.8 percent; 261 tracts with population (100 percent) and median income (94.3 percent), ACS 2020-2024; 39,669 crash records, 39,614 linked to a segment, KABCO K 387, A 2,973, B 11,204, C 25,105; no control types and no volume observations loaded.
- Next: design note for O4 (place statistics, which the San Francisco tracts already hold without UKO properties), O5 (the fingerprint) and the REO class for non-collision police incidents. Then step 3: a query for each covered or partly covered question against the San Francisco graph.

## State on November 22, 2026, 11:45 Pacific

- Design note for O4, O5 and the non-collision incident class: `docs/ontology-design-note-o4-o5-incidents.md` (also in Drive SPECTRA). It awaits Evangelos's three decisions: SOSA alignment, tract-level fingerprints for San Francisco now, and counts-only storage of incidents.
- After approval the GKG chat implements the note; this chat then runs the acceptance-test queries (jobs 300-349).

## State on November 22, 2026, 11:50 Pacific

- Evangelos approved the design note (11:34): SOSA alignment; tract-level fingerprints for San Francisco now; incidents as monthly counts (with the time-of-day and weekday split and per-source place unit that Claude added). The note now records the San Francisco sources checked from catalog pages.
- Next: the GKG chat implements UKO 15.8, REO 1.8.0 and MLO 1.8.0 and loads San Francisco data; this chat then runs the acceptance-test queries.

## Update from the GKG build chat, November 29, 2026 (relayed by Evangelos, 10:27 Pacific)

1. New coordinated ontology release, 2026-11-29 (gkg-full branch, commit 9b9f52b): MLO 1.9.0 and REO 1.8.4. REO changed only its import of MLO. UKO 15.8.1, TKO 8.5.3 and FKO 1.2.5 are unchanged. The stack check reports no problems, and the HermiT reasoner finds the set consistent.
2. MLO 1.9.0 adds embeddings, approved by Evangelos on November 29:
   - three classes: mlo:Embedding, mlo:EmbeddingModel (a subclass of mlo:AnalyticsModel) and mlo:PoolingRule;
   - three relations, catalogue numbers 102 to 104: mlo:embeddingOf (embedding to its feature), mlo:embeddingProducedBy (embedding to its model) and mlo:poolingRule;
   - datatype properties for the reference year, the pixel counts, the coverage share and the vector-store key;
   - model entries for AlphaEarth Foundations, the Population Dynamics Foundation Model and SPECTRA.
   The ontology describes each embedding. The vector values sit in the PostgreSQL table gkg.embedding (pgvector), keyed by each embedding's URN, not in the edge table.
3. Data loaded: AlphaEarth annual embeddings for 2017 to 2025 cover all 61,175 San Francisco road segments (pixels within 15 m of each segment) and 254 of the 261 census tracts (land pixels only): 552,861 embedding entities and about 2.2 million new edges, with no domain or range rejections. gkg.edge holds 62,131,495 rows.
4. Requested of this chat: check the competency questions and the gap register against MLO 1.9.0, and mark a question as possibly covered by the new embeddings where it needs a feature's satellite description or its similarity to another place.
5. Job numbers for this chat stay 300-349 and s300-s349. The build chat has used main-queue jobs up to 268 and status jobs up to s272.

Note: the scheduled check-in of November 22 (12:29 Pacific) reached this session only on November 29 and was superseded by Evangelos's answers of November 22; it triggered no work.

## State on November 29, 2026, 10:45 Pacific

- Rechecked all 42 questions against the November 29 release and the San Francisco graph (status jobs s302 and s303, read-only). UKO 15.8.1, REO 1.8.4 and MLO 1.9.0 carry the approved design note: the SOSA-aligned measured-value pattern, place statistics, grid cells, the fingerprint and its distances, the transfer evaluation, and the non-collision incident classes. The "changed" domains in the term diff are renamed internal identifiers of union domains, not real changes.
- Result: 12 questions fully covered (T3-1, T3-2, T3-3, F1, F4, F6, F7, F8, F12, F13, F17, H9), 21 partly covered, 9 not covered (T3-8, F10, F15, P1, P5, P6, P7, H2, H6). Catalog: docs/ontology-audit-catalog.md.
- Embeddings (MLO 1.9.0): no question asks for a feature's satellite description. Four questions need similarity between places and are marked as possibly covered by the AlphaEarth embeddings: H9 now (a second measure of tract similarity) and H0, H6 and H7 once a second place is loaded.
- San Francisco data now present: 5,770 place statistics; fingerprint sf-city-v1 for the city and 244 tracts (2,197 factor values; factors 1, 3, 4, 5, 6, 7, 8, 9, 13, 17 for the city and 1, 3, 5, 8 for tracts); 27,261 tract fingerprint distances; 173 H3 cells; 14,612 HPMS AADT observations; crash-type groups on 39,306 crashes; 552,861 AlphaEarth embeddings.
- Still empty: incident counts (waiting for this chat's check of the three San Francisco sources), intersection control types, transfer evaluations (need a second place).
- Remaining ontology gaps without a design: O8 curb zones and parking prices, O9 automated-vehicle service areas, O11 the place where an effect was measured, and the governance facts (O6, O7), which are deferred by decision.
- Candidate question not yet in the catalog: Test 3 part T3 needs the distance between two cities' embedding distributions (maximum mean discrepancy). Proposed for Evangelos's approval before it is added.
- Open task for this chat: confirm the fields and licences of the three San Francisco incident sources.
