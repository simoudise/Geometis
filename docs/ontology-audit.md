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

## Source check of the three San Francisco incident sources, November 30, 2026

Claude read each dataset's own metadata on DataSF (the portal moved from data.sfgov.org to data.sf.gov; the old links redirect). All three carry the Open Data Commons Public Domain Dedication and License (PDDL 1.0), so the graph may store counts derived from them with attribution and no further permission.

**1. Police Department Incident Reports: 2018 to Present (wg3w-h783).**
- Coverage: January 1, 2018 onward; DataSF updates it daily.
- Location: the department maps each report to a nearby intersection, not to the address. Fields: intersection, cnn (the city's street-network identifier of that intersection), latitude, longitude. The department changed its intersection set on April 24, 2024, so the loader must snap every point to the GKG's own intersection nodes and must not rely on the cnn value staying stable across that date.
- Fields the loader needs: incident_datetime, incident_category, incident_subcategory, incident_description, cnn, latitude, longitude, filed_online. Fields the loader must not keep: incident numbers, report and CAD (computer-aided dispatch) numbers, and every free-text field.
- Place unit: intersection node (reo:locationPrecision "nearest intersection").

**2. Law Enforcement Dispatched Calls for Service: Closed (2zdj-bwza).**
- Coverage: received_datetime from December 31, 2014 onward.
- Location: DataSF moves every call to the nearest intersection (intersection_id, intersection_point) and, since its February 10, 2025 revision, applies the same location masking to the whole history. Calls of a sensitive type carry no location at all, so the counts will undercount those types; the loader drops them rather than guessing a place.
- Fields the loader needs: received_datetime, call_type_original, call_type_final (with their descriptions), agency (Police, Sheriff or MTA), disposition, onview_flag (true when an officer saw the event rather than receiving a call), intersection_id, intersection_point.
- Place unit: intersection node (reo:locationPrecision "nearest intersection").

**3. SFMTA Parking Citations and Fines (ab4h-6ztd).**
- Coverage: an export of the SFMTA (San Francisco Municipal Transportation Agency) citation system, covering citations issued by the SFMTA, the Police Department and the Sheriff. The dataset holds about 24.2 million rows. Its metadata page says DataSF updates it daily with a 72-hour lag; the data.gov copy of the same page says 24 hours.
- Location: a street address (citation_location) and a point (the_geom, latitude, longitude). The metadata mentions no rounding or masking, and it warns that street names vary because officers record them at issuance. It recommends the coordinates for spatial work.
- Fields the loader needs: citation_issued_datetime, violation, violation_desc, fine_amount, latitude, longitude.
- **Privacy flag.** The dataset publishes vehicle_plate (the licence plate number) and vehicle_plate_state with every citation. A plate number identifies a vehicle, which this repository's rules forbid storing. The loader must request only the six fields above through the portal's query interface (a $select list), so that plate numbers never reach the Mac mini. It must also leave out citation_number.
- **Quality flag.** Issue dates run from 1951 to 2044, so some rows carry impossible dates. The loader keeps only citations issued between January 1, 2018 and the last complete month, matching the police incident window, and reports how many rows it dropped.
- Place unit: road segment (reo:locationPrecision "point at issuance, snapped to the nearest segment").

**Common rules for the loader (the GKG build chat's job, run on the Mac mini through the job runner):**
- Window: January 2018 through the last complete month, the same for all three sources, so monthly counts line up.
- Categories: only the approved secondary layers (curb and right-of-way violations; dangerous-driving enforcement, a secondary outcome only; incidents involving automated vehicles). Hit-and-run reports and arrests after a collision are crash-derived and carry uko:valueCrashDerived true. The category mapping from each source's codes to these layers still needs to be written and shown to Evangelos before loading.
- Output: reo:IncidentCount values only, monthly, split by time-of-day band and weekday or weekend. Individual rows stay in working tables on the Mac mini and are deleted after the counts are checked.

**Gaps this check found:**
- Automated-vehicle incidents: none of the three datasets has a field that marks an automated vehicle. Police incident descriptions may mention one in free text, but the loader is not allowed to keep free text. The automated-vehicle layer therefore needs a different source (for example the California DMV autonomous-vehicle collision reports, which are crash records and so crash-derived). This is a data gap, recorded against questions that use that layer.
- Category mapping: the code lists of the three sources are not yet mapped to the three approved layers. This needs Evangelos's approval of the mapping.

## State on November 30, 2026, 08:05 Pacific

- Evangelos approved candidate question 43. It is now catalog row T3-10: the distance between two cities' distributions of satellite embeddings (maximum mean discrepancy). Status: ontology gap and data gap, possibly covered by the new embeddings. uko:FingerprintDistance cannot hold it because its two ends must be fingerprints. The catalog now has 43 questions: 12 fully covered, 21 partly covered, 10 not covered.
- New ontology item O12: a class for a distance between two sets of embeddings (two places, embedding model, year, place unit, method, kernel and bandwidth, sample sizes, significance). Not designed yet; the design belongs in the next design note and the edit belongs to the GKG build chat.
- Open: Evangelos's approval of the mapping from each source's category codes to the three approved incident layers. Claude drafts the mapping next.
- 08:10 Pacific: the draft mapping is in docs/incident-category-mapping-sf.md (Drive copy 1gDt67l34zZkbmwcbeXAwvufyP2-BTLxV). It waits for Evangelos's three decisions in its section 5. Jobs used today: s304, 300 (failed: DataSF dropped the 24-million-row query), 301.
- 08:25 Pacific: Evangelos approved the mapping and excluded police Traffic Violation Arrest records without detail and TRAFFIC STOP calls. Open: the parking-prohibited codes and the crash-derived counts.
- 08:35 Pacific: Evangelos put the parking-prohibited codes in layer C and left the crash-derived counts out. The mapping file now lists the REO category for every code; ten categories are new and need the GKG build chat. Claude flagged its own mapping error: BLOCKED SIDEWALK calls are mostly handled by the homeless outreach team and probably do not concern vehicles.
- 08:30 Pacific: Evangelos left the BLOCKED SIDEWALK calls out. The mapping is final. The relay prompt for the GKG build chat (REO enhancement and incident loading) is in docs/relay-reo-incident-categories.md.

## Acceptance checks of the San Francisco incident counts, November 30, 2026, 12:45 Pacific

The GKG build chat released REO 1.8.5 (commit d759ace) with the ten new categories, HermiT consistent. Its jobs 269 to 272 finished by 09:37 Pacific; its HANDOFF.md still says "in progress" because it was written before job 271 ended. Claude ran read-only status jobs s305, s306 and s307.

**Passed**
- Counts loaded: 1,579,696 reo:IncidentCount values in 22 category and origin pairs, exactly the approved mapping (14 citation categories, 6 police incident-report categories, 2 call categories). Window January 2018 to October 2026.
- Totals reconcile with the source downloads: police reports 6,915 records (all mapped rows with a location); dispatched calls 5,388 (DUI 5,359, pursuit 29); citations 2,007,057 (2,007,227 mapped rows with a location, less 170 outside the city).
- 2025 loading-zone citations: 85,367 loaded against 85,616 in the DataSF code list; the difference is rows without coordinates.
- No count lacks a place, month, hour of day, day of week or location precision; every value is positive; hours lie in 0 to 23 and days in 1 to 7.
- Places match the approved units: police and call counts sit on intersection nodes (6,273 and 5,383 counts), citation counts on road segments (1,568,040).
- Every count carries uko:valueCrashDerived false. The crash-prediction edge view (gkg.edge_for_crash_prediction) holds no edge to an incident count.
- No column anywhere in the database holds a plate number, plate state, citation number, incident number or CAD (computer-aided dispatch) number. The working id is a local serial (bigint 1 to 2,019,530).
- Drop rules are recorded per source and year in gkg_incwork.tally: no location, impossible or missing date (18 and 210 citations), outside the city (170 citations), code not in the mapping.

**Open**
- **Record-level rows still exist.** gkg_incwork.raw and gkg_incwork.snapped hold about 2.02 million individual records with exact citation coordinates and timestamps (no plates). The build chat's loader deletes them in its cleanup step only after review. These checks complete that review, so the cleanup step can now run. The build chat owns that step.
- Rows without a location were dropped before mapping, so the per-year "no location" figures cover all codes, not only mapped ones. This does not change any loaded count.
- Automated-vehicle categories: empty (data gap, as recorded on November 30).

Catalog: T3-9 moves from "Covered + Data gap" to "Covered". The catalog now has 13 questions fully covered, 20 partly covered and 10 not covered.

## O8 (curb zones and parking prices): source check started, November 30, 2026, 12:55 Pacific

Evangelos set the order of the remaining ontology items: O8, then O9, then O11 and O12 (designed together, because both need a second place). Claude started the O8 source check. Candidate San Francisco sources found so far, from the data.gov catalog and the SFMTA site:

- **SFMTA Digital Curb** (sfmta.com/digital-curb). The SFMTA describes it as an inventory of curb regulations for every street: general parking regulations, meters and rates, yellow, white, blue and red zones, time-specific restrictions including tow-away hours, residential permit areas, taxi stands, transit zones, bike corrals and curb cuts, with hours and days. The API follows the Curb Data Specification (CDS). Stated accuracy is about five feet, with a two-to-four-week lag. The landing page states no licence; terms of use still to read. API documentation: SFMTA.com/DigitalCurb/API (not yet read). This looks like the best single source.
- **Parking regulations (except non-metered color curb)** (DataSF hi6h-neyh, PDDL). Blockface regulations: residential permits, time limits, government permits, no overnight, oversized vehicles, and since January 1, 2018 no-parking and tow-away rules. Its catalog notes say the dataset has not been comprehensively vetted and excludes color curbs.
- **Parking Meters** (DataSF 8vzz-qzz9, PDDL). Meter locations and cap colors, joined by Parking Space ID; no rates or schedules.
- **Blue Curb Spaces** (DataSF g69s-9jxr). Accessible parking spaces, from SFpark surveys of 2008 to 2011.
- **Meter Rate Schedules** (fwjv-32uk) and **Meter Operating Schedules** (6cqg-dxku) are frozen as of March 2014 and are out of date. A newer **Meter Policies** dataset (daily schedules with hourly rates, updated daily) exists; its DataSF identifier is still to find.

Stopped at: reading the Digital Curb API documentation and the DataSF column lists. Both need web-fetch approval from Evangelos.
- 13:05 Pacific, after Evangelos's approval of the page reads:
  - Parking regulations (hi6h-neyh): PDDL; blockface multilines; fields regulation, days, hours, hrlimit, rpparea1 to 3, enacted (month and year of the MTA Board resolution), exceptions, from_time, to_time. Excludes non-metered color curbs and curb cuts; "not comprehensively updated or vetted for accuracy".
  - Parking Meters (8vzz-qzz9): PDDL; points; parking_space_id, post_id, blockface_id, street_seg_ctrln_id (street centerline segment), active_meter_flag (filter M or T), cap_color, on_offstreet_type, jurisdiction (SFMTA or Port). Updated weekly.
  - Meter Policies (qq7v-hds4): PDDL; updated daily; 884,797 schedule rows keyed by post_id and parking_space_id, with startdate and enddate (2200-12-31 means open-ended), dayofweek, starttime, endtime, scheduletype (OP, FREE, PRE, ALT, TOW; codes not defined by DataSF), hourlyrate (USD; null on about 503,000 rows), timelimitminutes. This source answers question F10 (what parking costs) and gives a rate history.
  - SFMTA Digital Curb: the only source found for non-metered white, yellow, green and red curbs, which T3-8 (pickup and drop-off curbs) needs. Its API was down (the page says service returns at 6 pm Pacific). Neither its documentation page nor the SFMTA terms of use grant a reuse licence; the site footer reserves all rights. Reuse needs SFMTA's written permission or a published licence before the GKG loads it.
- 13:20 Pacific: Evangelos is sending the SFMTA a reuse request for the Digital Curb (he expects no reply). Draft design note for O8: docs/ontology-design-note-o8-curbs.md (CDS-aligned curb zones, policies, rules; public DataSF sources now; Digital Curb only with permission).
- 13:10 Pacific: Evangelos approved the O8 design note (all four decisions). Relay prompt for the GKG build chat: docs/relay-uko-curbs-o8.md. Acceptance tests will run as s308 onward after the load.

## O8 load reported, November 30, 2026, 17:46 Pacific

The build chat released UKO 15.9.0 (a26f732) and loaded the curb data (jobs 274 to 278, b5f1e31): 38,209 curb zones (30,480 meter zones, 7,729 blockface zones), 3,743 policies, 2,894 rules, 30,480 meters. Gaps it reports: 7,534 meter zones without a schedule; 164 of 277 regulation policies without a start date; the meter policies extract holds almost only schedules starting in 2026, so rate history is short; PRE (149,818 rows) and ALT (17,712 rows) schedule types unmapped; 145 meters and 16 blockfaces not snapped. Evangelos decided the four open items (design note section 8). The audit chat accepts the build chat's four deviations. The acceptance tests (s308 onward) wait until the build chat records Evangelos's four decisions in HANDOFF.md.

## O8 acceptance tests, November 30, 2026, 18:40 Pacific

The build chat applied Evangelos's four decisions in job 279 (commit 7646175): no paint color on any curb zone; yellow-cap and red-cap meters carry a goods-loading rule for commercial vehicles; Blue Curb Spaces not loaded; the main business district is the ten 2020 tracts DataSF assigns to "Financial District/South Beach". Claude ran read-only status jobs s308 (schema), s310 (tests; s309 failed because temporary tables are not allowed in a read-only session) and main-queue job 302 (independent recompute of test 2). s311 and s312 failed (meter points carry no geometry; the status lane's 120-second limit).

**Digital Curb.** At 18:30 Pacific the SFMTA's documentation page still said the interface was down and still stated no reuse terms, only a general "All rights reserved" notice. No change.

| test | result |
|---|---|
| 1. Segments with loading-zone citations that have a loading rule | 1,198 of 8,110 segments (14.8 percent). 1,266 segments carry a loading rule at all, all from yellow-cap and red-cap meters. The low share reflects the missing non-metered white and yellow curbs (the Digital Curb gap), not a loader error. |
| 2. Business district median weekday noon meter rate | Stored value $4.25 per hour, as the build chat reported (8,156 meter-weekday rates at 1,640 meters). Tract values: 173 values, $1.00 to $8.75, median $2.75. Independent recompute: see below. |
| 3. Share of curb length metered | Not computed. The build chat waits for Evangelos to choose the denominator. |
| 4. Rule and policy completeness | Pass. All 3,209 rules have an activity, at least one day, a start and an end time (1,806 priced parking rules, 1,060 goods-loading rules). Every policy has rules. 164 of the 277 regulation policies lack a start date (known). |
| 5. Rate history for one meter | Fails as a history test. Every one of the 22,946 meter zones with a schedule has exactly one policy; meter policies start between November 13, 2024 and November 23, 2026. The city's extract holds current schedules only, so the graph holds no rate history. |
| 6. Zones without a segment or source | Pass: 0 of 38,209. 7,661 zones have no policy (7,534 meters missing from the schedule extract, plus blockfaces whose rows did not map). No zone has a paint color, as decided. |

Catalog: F10 moves from "Ontology gap + Data gap" to "Covered + Data gap" (rates covered; metered share waits for the denominator decision). T3-8 moves to "Covered + Data gap" (the terms exist; non-metered white and yellow curbs are missing without the Digital Curb).
- Catalog after O8: 13 questions fully covered, 22 partly covered, 8 not covered. Job 302 (independent recompute of test 2, finished 18:54 Pacific) gives the same median, $4.25 per hour, from 7,786 meter-weekday rates at 1,559 meters, against the build chat's 8,156 at 1,640. The recompute assigns a meter to the business district when its curb zone line intersects one of the ten tracts; the build chat's assignment rule is not stated in HANDOFF.md, so the 5 percent difference in counts is unexplained but does not move the median.

## Digital Curb loaded, December 4, 2026 (status relayed by Evangelos, 09:04 Pacific)

The SFMTA confirmed that the Digital Curb carries no restrictions on use. The build chat loaded it on December 4 (branch gkg-full, commit f36bcac; HANDOFF.md section "DEC 4"): 351,981 curb zones, 19,834 policies, 9,770 rules. No paint colors are set, because the source records regulation types rather than paint. The metered curb share is now stored (business district 33.2 percent).

New ontology gaps (O8 follow-ups, not yet designed). UKO 15.9.0 cannot express these, so the build chat left them out:
- O8a: rules that recur on some weeks of the month only (132 street-cleaning policies).
- O8b: loading open to any vehicle (121 loading zones); UKO has passenger loading and goods loading only.
The build chat kept the following in rule properties, outside the ontology: user classes such as passenger vehicle and car share, holiday exceptions, excepted vehicle classes, and rule purposes (O8c).

Acceptance test 1 (loading rules on segments with loading-zone citations) and test 3 (metered curb share) wait for Evangelos's go-ahead. Catalog rows T3-8 and F10 stay unchanged until those tests run.

## Build chat status, December 4, 2026, 16:55 Pacific (relayed by Evangelos; no tests requested)

Recorded from HANDOFF.md on gkg-full (commit 2b42404):
- **Crash-prediction view leak, now fixed.** From job 292 to job 408, about 6.4 million edges from 311 counts, camera counts and the NHTSA and DMV crash records reached gkg.edge_for_crash_prediction, because the view excluded incident entities by a fixed list of source labels. The view now excludes by class (reo:IncidentCount, reo:ReportedTrafficIncident and their subclasses): 72,444,032 rows down to 66,044,825. Exports taken from the view between those jobs must be redone. The audit chat took no exports from the view. The audit's leak check of November 30 (s305 to s307) passed under the old view and predates job 292.
- **Releases:** UKO 15.10.0 and 15.11.0, REO 1.8.7 to 1.8.10, TKO 8.6.0, MLO 1.9.4; HermiT consistent with witnesses for each; catalogue 132 relations.
- **New San Francisco data:** countermeasures, speed limits, signals, bikeways, pavement, work zones, camera and 311 counts; NHTSA automated-vehicle crash records (1,169, city level); DMV OL 316 reports (679; 455 at or near an intersection); Muni running times (October 2026); Bay Wheels and taxi trip flows (aggregates); CPUC automated-vehicle collision counts per tract and period (10,070).

**Gaps reported by the build chat, with the audit chat's assessment:**
- (a) uko:valueSource's domain excludes reo:HistoricalIncidentRecord, so 1,169 NHTSA source links were dropped. Ontology fix: widen the domain to reo:ReportedTrafficIncident. Recorded as O13.
- (b) uko:CalendarDate is a lexical pattern only, so "2026-13-01" passes. A pattern can restrict months to 01 to 12 and days to 01 to 31, but it cannot reject dates such as February 30. Recommended: tighten the pattern and add a calendar check to check_stack. Recorded as O14.
- (c) No relation links an incident count to the automated-vehicle operator; the CPUC loader keeps the carrier as a property. This belongs in the O9 design (automated-vehicle service areas), which needs an operator class anyway.
- (d) Waymo's CPUC file for September to November 2024 reports 17 pickup or drop-off collisions but 0 collisions in total. This is a source error, not a loader error. Recommended: keep the values as reported, attach a quality note to that record, and exclude that period from any rate calculation until the CPUC or Waymo explains it.

**Audit checks to run when Evangelos allows** (not run): the class-based leak check against the new view; that every NHTSA, DMV and CPUC collision value carries the crash-derived flag; that 311 and camera counts carry the right record origins.

The automated-vehicle incident layer recorded as a data gap on November 30 now has sources, but all of them report collisions, so they are crash-derived. Non-collision automated-vehicle incidents still have no source.

## Three read-only checks after release 2026-12-04e, December 4, 2026, 17:25 Pacific

Requested by Evangelos at 17:16. Status job s313 (discovery) and main-queue job 303 (checks), both read-only.

**1. Leak check against the corrected crash-prediction view: pass.**
- Every incident source sits under an excluded class in gkg.class_closure: NHTSA, DMV and TIMS crash records under reo:ReportedTrafficIncident; police, call, citation, 311, camera and CPUC counts under reo:IncidentCount.
- No row of gkg.edge_for_crash_prediction touches an entity from any of those sources (0 rows across all eight source labels).
- The view holds 66,044,825 rows, as the build chat reported.

**2. Crash-derived marking: pass for the CPUC counts; by class and relation, not by flag, for the NHTSA and DMV records.**
- All 10,070 CPUC collision counts carry crash_derived true.
- The 1,169 NHTSA records and 679 DMV records hold no measured values, so no value-level flag exists for them. Their crash status comes from their class (reo:HistoricalIncidentRecord, a subclass of reo:ReportedTrafficIncident), which the view excludes. Their place and operator relations (reo:reportedInPlace, reo:atIntersectionNode, reo:avOperator) are flagged crash-derived in gkg.relation_type; reo:recordOrigin and uko:valueSource are not, which is correct for provenance links. This is the same pattern the TIMS crash records already follow.
- Consequence: any export that reads gkg.edge or gkg.entity directly, rather than through the view, must apply the same class rule. The audit chat recommends no change, but the export code should state this.

**3. Record origins: pass.**
- 311 counts: all 1,061,584 carry reo:ORIGIN_SERVICE_REQUEST, in the origin column and in a reo:recordOrigin edge.
- Camera counts: all 4,285 speed and 429 red-light counts carry reo:ORIGIN_AUTOMATED_ENFORCEMENT, both ways.
- CPUC counts: all 10,070 carry reo:ORIGIN_CPUC_AV_REPORT, both ways.
- No count of these kinds lacks an origin edge. Every NHTSA and DMV record has one origin edge.

Note carried from HANDOFF: the speed-camera counts mix citations and warnings (865,349 together; 357,753 citations), so any output must say which it uses.

## Handover, December 16, 2026

Evangelos approved the December 16 plan. This chat (ontology audit) stops; a new verification chat takes over its read-only status lane (s300-s349; last used s322) and the stewardship of docs/decision-register.md. Prompts: docs/prompt-build-chat-plan-2026-12-16.md and docs/prompt-verification-chat-2026-12-16.md. Main queue 300-349 is closed (last used 306).
