# Verification of Item B4: The Rule Set and the Ontology Release (December 31, 2026)

**Correction of December 31, 2026 (item B5).** Discrepancy 1 below is withdrawn. The graph did not class schools by their names: gkg/stage3_places.py, classify(), matches Overture's category or a taxonomy level with the names of UKO's classes, and "classified_by = name" records that match. Section 5 of docs/verification-b5-2026-12-31.md gives the evidence. Item (i) has no discrepancy, and question 1 falls away.

INTERNAL. Verification chat. Evangelos asked for check B4 of Part B on December 31 (docs/prompt-verification-chat-2026-12-31.md). I read register version 88 and the documents his prompt lists, on branch gkg-full at commit 6501245. I wrote my own code for every count in this report. I used none of the build chat's counts or scripts as evidence; I ran the build chat's frozen SQL and SPARQL texts only where item (k) asks me to test them.

## 1. Summary

**Passed.** The freeze hashes, the ontology release, the rule values against their primary sources, the research protocol, the six expert rules, and the counts of all 26 rules on both Low draws. My own code, the frozen SQL views and the frozen SPARQL texts give the same facts. No rule reads a crash record, a free-text field, city-portal data or AlphaEarth, and the full graph holds no crash modification factor.

**Found.** Four discrepancies, none of which changes a count in the notes:

1. ~~Every school in Low got its class from its name.~~ Withdrawn on December 31 (see the correction above).
2. RE-04 can fire because a route link is missing, but its mark says it cannot (item j).
3. RC-04 and RC-05 read 20 mph limits that the deciding run removes. A comment in codified.sql says the reverse (item g).
4. I broke the reading limit once: a status job printed a file of crash counts (section 3).

**Separate test (m).** The crash table holds only San Francisco and Contra Costa counties. Its coverage therefore ends at the county line, so T1's units in San Mateo, Marin and Alameda counties could only carry zero crashes. Evangelos's decision FF (register v88) removes exactly that fault.

**Status numbers.** I used s790 to s799. None of the range s760 to s799 is left.

## 2. Results by Item

### (a) Freeze: CONFIRMED

- I recomputed the SHA-256 of all 33 frozen files (26 SPARQL texts, 3 rules.json files, proposed_terms.ttl, 3 SQL files). Every hash matches docs/rule-set-freeze-2026-12-31.md.
- The recomputed rule_set_sha256 is c4689372f6f887ac2d3d315e030660409cacece11171d301c06a9694818e37bd, as the freeze document states.
- The five ontology files match their listed hashes. The six Step 0 and evaluation scripts, frozen later in commit 04bbe9b, match too.
- No rule file and no ontology file changed between the freeze commit (bde5dda, December 31, 17:24 UTC) and the head of gkg-full.
- The test plan's change log has the row "Rule set frozen before any run…" with the same hash.
- The rule folder holds three files outside the freeze: make_terms.py, expert/make_expert_rules.py and research/make_research_rules.py. These scripts write the rule texts; no run reads them.

### (b) Sources: CONFIRMED, with five notes

I read each primary source and compared every value, base case, direction and kind of place.

| Rules | Source I read | Result |
|---|---|---|
| RC-01 to RC-03 | Highway Safety Manual, text current as of April 6, 2009: Exhibits 12-45 to 12-47, section 12.7.2 | Bus stops 2.78 (1 or 2) and 4.15 (3 or more) within 1,000 ft; school 1.35; alcohol sales 1.12 (1 to 8) and 1.56 (9 or more). The values apply to vehicle-pedestrian crashes at four-leg signalized intersections. All match. |
| RC-04, RC-05 | HSM April 2009, Exhibits 12-17 and 12-18 | The pedestrian and bicycle factors for 2U, 3T, 4U and 5T match at both speed classes. |
| RR-01 to RR-05 | Austin study, Sustainability 2022, 14(12), 7164, Table 5 | Lanes 0.411 at midblock (1.51 per lane) and 0.375 at intersections (1.45); stop within 0.25 mile 0.647 (1.91); density 5.30e-5 per resident per square mile (1.70 for 10,000); one-way −1.437 (0.24). All match. |
| RR-06, RR-09 to RR-11 | NCHRP Research Report 1064, Tables 88, 91, 99 and 103; Equations 3-17, 3-18 and 3-20 | Schools 0.160 (1.17, and 1.38 for two); one-way two-lane −0.913 (0.40); stops 0.028 (1.03 to 1.36 at 11); alcohol sellers 0.023 (1.02 to 1.26 at 10). The report counts from the segment's middle, as the rules do. All match. |
| RR-07, RR-08 | NCHRP Research Report 893, contractor's technical report (2018), Table 17, model PedDark | 30 mph 1.2872 (SE 0.1785) and 35 mph 1.6719 (SE 0.2691) against a base of 25 mph, giving 3.62 and 5.32. One-way −0.5942 (SE 0.1913), giving 0.55. All match. |
| RR-13 | Morency et al. 2012, American Journal of Public Health (PMC3483951), Table 2, model 4 | Injured cyclists at an intersection with at least one major road, against only minor roads: 1.324 (1.169 to 1.499). The study left out intersections at expressway accesses, as reading 11 does. Matches. |

I recomputed every exponential and every capped step. All are correct.

Notes for a reader who checks the sources:

1. RC-01 to RC-05 in rules.json cite "Table 12-28/12-29/12-30" and "Table 12-8/12-9". Those numbers belong to the 2010 edition. The April 2009 text, whose values the rules use, numbers the same tables Exhibits 12-45 to 12-47 and 12-17 to 12-18. The values are the same.
2. RC-02 measures to the school's map point, while the HSM counts school grounds within 1,000 ft. RC-03 counts fewer kinds of seller than the HSM, which also counts restaurants, convenience stores and groceries that sell alcohol.
3. Report 1064's Table 88 pools four-lane undivided and divided roads. RR-06 fires only on two-way pieces with four lanes. The map draws most divided roads as two one-way carriageways, so the rule covers fewer streets than the study did.
4. The Austin paper reports about 41,000 intersections and 20,000 segments in its text. Its table columns give 19,194 and 41,107. The findings document already notes this.
5. Morency's "major road" means minor and major arterials. Reading 9 maps it to trunk, primary, secondary and tertiary roads. Evangelos approved that reading in version 73.

### (c) Protocol: CONFIRMED

- The protocol file (research-rule-search-2026-12-28.md) has not changed since its freeze commit 6b1628a, December 28, 20:52 UTC.
- The findings document last changed on December 29, 17:43 UTC. That edit added a sentence on preschools and named no new study.
- All six studies behind the rules were published years before the search closed on December 30, 23:59 UTC. No study found after the close entered.
- The final rules are exactly the findings document's row "Can become rules after the search ends", with three changes:
  - RR-05 joined after decision K (v74).
  - RR-12 left after decision X (v86).
  - The twins RR-01m, RR-06m and RR-10m apply the same values to streets without a one-way tag (v87).
- The eight readings of v73 hold in the rule texts. The search's darkness model became its own crash type (RR-07 and RR-08 claim crashes in the dark). The intersection density value gave no rule (K). The New York stop value did not step in (L). Commercial places did not stand in for parcels.
- The v86 rulings hold in the texts and in the facts:
  - RR-03 gives one step of 1.70 (U).
  - RR-07 counts posted limits only (V).
  - RC-02 and RC-03 skip closed places (W).
  - RR-12 is gone (X).
  - RC-04 and RC-05 stay out of r5_units.py's groups (Z).
- I did not check how C2's groups count rules (Y). That rule lives in the Step 0 scoring, not in the rule set.

### (d) Expert rules: CONFIRMED, with one note

The SQL and SPARQL texts say what Evangelos accepted in versions 75 to 85 and in section 12 of docs/rule-set-expert-2026-12-29.md:

- RE-01: 10 bars and venues within 200 m, two of them stage venues, and streets within 50 m. The Tenderloin stays in (S).
- RE-02: the line to the nearest stop within 400 m, with station entrances left out. The venue list includes opera and ballet (Q).
- RE-03: the line from a school to the nearest park or playground within 400 m, with preschools left out.
- RE-04: the line between two stops within 100 m that share no route.
- RE-05: arterials within 150 m of a building that the map marks as a hospital, an assisted living home, a senior service or a retirement home. Business listings tagged as hospitals no longer count (R, T).
- RE-07: arterials among RE-01's streets.
- Every rule marks its streets and the intersections that they reach: the intersection at a street's end, or the first one up to 20 m on (M, P).

My counts equal section 12's table on both draws.

**Note.** Section 2 of the expert document describes RE-04 as any two stops within 100 m that share no route. The rule text reads only pairs that the graph links with uko:hasTransferTo, and its caveat says so. On draw 1, 2,498 served stop pairs lie within 100 m and share no route. The graph does not link 295 of them, so RE-04 never reads those 295. Evangelos accepted RE-04 on the map that the rule text drew (v83), so the text stands. Only section 2's wording is wider than the rule.

### (e) Rules on Low: CONFIRMED

I wrote the 26 rules again in pandas, numpy, shapely and scipy (b4rules.py) and ran them on both draws, low-draw1 and low-draw2 of 2026-12-27-r4.

- Core units: 35,478 street segments and 16,640 intersections on each draw.
- My code leaves out signals not known to stand before 2024 (v64, v65). That leaves 330 signals on draw 1 and 327 on draw 2.
- Every count equals the notes:

| Rule | Draw 1 | Draw 2 | Rule | Draw 1 | Draw 2 |
|---|---|---|---|---|---|
| RC-01 | 242 (234 at 4.15) | 230 (222) | RR-05 | 4,047 | 4,016 |
| RC-02 | 203 | 197 | RR-06 | 61 | 57 |
| RC-03 | 209 (91 at 1.56) | 194 (83) | RR-07 | 1,666 | 1,731 |
| RC-04, RC-05 | 3,280 | 3,304 | RR-08 | 7,414 | 7,306 |
| RR-01 | 777 | 927 | RR-09 | 2,229 | 2,203 |
| RR-02 | 34,818 | 34,818 | RR-10 | 516 | 644 |
| RR-03 | 27,543 | 27,543 | RR-11 | 3,501 | 3,426 |
| RR-04 | 7,414 | 7,306 | RR-13 | 4,744 | 4,744 |
| RR-01m | 4,705 | 4,572 | RR-06m | 392 | 439 |
| RR-10m | 3,187 | 3,021 | | | |

| Rule | Streets | Intersections | Rule | Streets | Intersections |
|---|---|---|---|---|---|
| RE-01 | 2,077 | 1,065 | RE-04 | 1,325 | 1,220 |
| RE-02 | 317 | 455 | RE-05 | 2,271 | 1,244 |
| RE-03 | 592 | 835 | RE-07 | 1,358 | 770 |

The expert counts are the same on both draws.

RC-04 and RC-05 also write one fact on a core arterial ramp piece that is not a T1 unit (3,280 facts on 3,279 units). RC-04 and RC-05 stay out of R5, so the extra fact has no effect.

### (f) "Fires on Low" marks: CONFIRMED

All 26 rules carry "Fires on Low: yes", and every one fires on both draws. Low holds every input that the rules read: lane tags, one-way tags, posted limits and their source, road class, legs, signals, schools, stops, tract populations, place categories and status, hospital buildings, transfer links and route links. The marks "where lanes are tagged" are accurate: 11,035 road pieces carry an OpenStreetMap lane tag.

RE-05 also reads uko:AssistedLivingFacility, but Low holds no place of that class. RE-05 still fires through hospital buildings (44), senior services and retirement homes (131 places).

### (g) Crash-following inputs: CONFIRMED for the label, one discrepancy in RC-04 and RC-05

I compared each rule's inputs with the marks file crash-marks-2026-12-28.parquet. Its columns are speed20, lane_out, slow, cycleway and iv_out.

- No rule reads a countermeasure, a protected-lane tag, a Slow Street access rule, a red-light camera or a cycleway.
- RC-01 to RC-03 leave out the late signals. No other rule reads signals.
- RR-07 reads posted limits of 30 and 35 mph only. The deciding run removes only 20 mph values, so RR-07 gives the same facts with or without the removal. It fires on 10 streets of the 20 mph list whose OpenStreetMap tag still says 30 or 35 mph, and the deciding run keeps those tags too.
- Lanes and one-way tags stay in the deciding run (the snapshot rule, Q7). The rules on lanes therefore bring nothing back.
- **Discrepancy.** RC-04 and RC-05 read the speed limit. On draw 1, 486 of their 3,280 segments carry a 20 mph value in the draw (499 on draw 2). The deciding run removes those values. The build chat's runners (run_rules_on_low.py and step0/r5_units.py) read the draw directly, before the loader's removals. The header of rules/sql/codified.sql says the input tables come "after the loader's removals", which the code does not do. Register v86 (Z) keeps RC-04 and RC-05 out of R5 and out of every Step 1 experiment, so no model sees these facts now. The fault would matter only if these facts ever entered an input.
- I did not interpret the column iv_out, because no document I read defines it.

### (h) Crash modification factors: CONFIRMED, zero

UKO defines the class uko:CrashModificationFactor, but nothing in the full graph is of that class:

- The geometis database holds 0 entities of that class, and no class name containing "modification".
- The full export (spectra-export 2026-12-17-r2/teacher, nodes.parquet) holds 0 such nodes. It holds 5,637 uko:InstalledCountermeasure nodes, and no rule reads them.
- geometis_common holds none.

### (i) Forbidden inputs: one discrepancy

- The 26 rule texts use 80 distinct ontology terms. None names a crash class, a crash table, a name, a label or a comment property, a free-text field or an embedding.
- The Low draws hold no AlphaEarth, embedding or satellite file (98 files each).
- No input comes from a city data portal:
  - Stops come from 16 GTFS feeds in the Mobility Database.
  - Speeds come from OpenStreetMap tags, statutory defaults or class medians.
  - Tract populations come from the 2024 American Community Survey.
  - Places and buildings come from Overture.
- ~~Discrepancy.~~ **Withdrawn.** The B4 text read classified_by = "name" as the place's own name. It records a match between the place's Overture category (or a taxonomy level) and a UKO class name; the code never reads the place's name (verification-b5-2026-12-31.md, section 5).

### (j) Rules that can fire because a feature is missing

| Rule | Mark | What I found |
|---|---|---|
| RC-04, RC-05 | yes | Correct. A missing one-way tag counts as two-way (2,890 of 3,280 segments on draw 1), and 1,782 segments use a class-median speed. |
| RR-01m, RR-06m, RR-10m | yes | Correct. They fire only where the one-way tag is missing. |
| RE-04 | no | **Discrepancy.** The rule fires when no shared route is recorded, so a missing route link makes it fire. Its own caveat says this, but the mark and the ontology individual (mlo:firesOnMissingData false) do not. |
| RE-02, RE-03 | no | A missing nearer stop or park moves the line to a farther one, so a street can be marked because a feature is missing. This effect is small, and the mark can stand if the report states it. |
| RC-01 to RC-03, RR-05, RR-13 | no | A missing fifth leg or a missing motorway leg can let a node pass a leg test. All counting rules share this limit of the map, so the marks can stand. |

All other rules fire only when the feature that they read is present.

### (k) SQL against SPARQL: CONFIRMED

- **Whole core.** On both draws I built the SQL input tables with my own code and ran the three frozen SQL files in DuckDB. Every view gives exactly my facts: the same units and the same values for all 26 rules.
- **Windows.** In three 500 m windows of draw 1, I built an RDF graph from the same input and ran the 26 frozen SPARQL texts in rdflib. I wrote the GeoSPARQL functions myself with shapely. The windows sat around a signalized arterial site, a transfer pair and a school near a four-lane street. SPARQL and SQL gave the same facts for every rule in every window: 1,696 facts in all.
- The graph held only the places whose categories or classes some rule text names (3,898 of 78,789). No rule reads any other place, so this step changes neither result, and it kept rdflib within the 120-second limit.
- uko:reachesIntersection came from the SQL view re_reach. My own reach code matched that view's results on the whole core.

### (l) Ontology release: CONFIRMED

I compared each new file with its predecessor in rdflib, expanding blank nodes:

| File | New terms | Changed or removed released terms |
|---|---|---|
| UKO 15.16.1 → 15.17.0 | 6 | none |
| REO 1.8.17 → 1.9.0 | 27 | none |
| MLO 1.12.0 → 1.13.0 | 38 | none |
| TKO 8.7.3 → 8.7.4 | 0 (header and import only) | none |
| FKO 1.2.16 → 1.2.17 | 0 (header and import only) | none |

- The 71 new terms are exactly the 71 subjects of proposed_terms.ttl and the terms of the proposal's section 2.
- REO also gives reo:claimedCrashType to 23 of MLO's rule individuals, and reo:claimedLighting to RR-07 and RR-08. These statements add no term.
- The imports are consistent: TKO imports UKO 15.17.0; FKO imports TKO 8.7.4; MLO imports FKO 1.2.17, TKO 8.7.4 and UKO 15.17.0; REO imports MLO 1.13.0, TKO 8.7.4 and UKO 15.17.0.
- MLO does not import REO, and none of its triples names a REO term.
- Each of the 80 terms that the rule texts use is declared in the released files.
- Each of the 26 rules has an individual whose source class, direction, base case and missing-data mark equal rules.json.

### (m) Separate test: crash-table coverage at the city line

I did not count crashes. I read the catalog, the table's column names, the distinct county and file names, and yes-or-no answers.

- The table gkg.tims_crash names two counties only: SAN FRANCISCO and CONTRA COSTA.
- Its rows come from one download date (2026-11-10), in per-county folders: "San Francisco/Crashes….csv" and "Contra Costa/Crashes….csv".
- gkg.download_manifest has no record of these downloads.
- Crash points exist on both sides of San Francisco's core line. Some lie up to 5 km outside it, where only San Francisco County can apply (Contra Costa lies farther away). They are probably bridge and shoreline crashes inside the county.

**Conclusion.** Coverage ends at the line of San Francisco County, which on land is the city line. The table holds no crash in San Mateo, Marin or Alameda counties.

Job 669 places most of T1's 10,859 units outside the core in those counties, or in no tract of the export. Those units could only carry zero crashes, whatever their streets look like, so they would have biased T1's labels and margins downward. Evangelos's decision FF (v88) trains T1 on the 52,118 city units and recomputes the margins, which removes the fault. One thing remains to settle: what happens to San Francisco crashes whose map point lies just outside the core line. The build chat should report, without showing me counts, whether they now attach to city units or drop out.

## 3. Deviations from the Limits

1. **I saw crash counts.** In status job s797 I searched the data folder for files about crash coverage, and the job printed stage0/labels/t1-crash-manifest.json. That file holds T1's crash totals by period and by fold. I meant to read only download descriptions. I used none of these numbers in this report or in any check. The rule set was frozen before I saw them, and I propose no rule.
2. **I read fields of crash rows without counting them.** For item (m), job s798 read the distinct county and file names of gkg.tims_crash, and yes-or-no answers on whether crash points exist in bands around the city line. No other method could test the coverage, and the prompt asked for the test "without reading crash counts". This still goes past the general limit "read no crash record", so I state it here.

## 4. Questions for Evangelos

1. **Schools classified by name.** All 739 school places in Low got their class from their names, and RC-02, RR-06, RR-06m and RE-03 read that class.
   - *Recommendation:* accept it as a stated limit for Step 1 and say so in any paper. The class comes from a fixed mapping of an open-map field, and no model reads the name. Changing the rules now would reopen the freeze.
2. **RE-04's missing-data mark.** The mark and mlo:firesOnMissingData say "no", but a missing route link can make the rule fire.
   - *Recommendation:* state it as a limit now and correct the mark in the next ontology release. The facts do not change, so no new freeze is needed.
3. **RC-04 and RC-05 read removed 20 mph limits.**
   - *Recommendation:* record that RC-04 and RC-05 facts stay out of every input (as v86, Z, already says for Step 1).
   - Have the build chat correct the header comment of codified.sql at the next rule-set version.
   - If these rules ever enter an input, compute them after the loader's removals.
4. **Citation and wording fixes.** The 2010 table numbers in rules.json and the wide wording of RE-04 in section 2 of the expert document need fixing. Changing rules.json would change the frozen hash.
   - *Recommendation:* fix the expert document now, and defer the rules.json citations to the next rule-set version.
5. **The crash counts I saw (section 3).**
   - *Recommendation:* have the register record the slip, since I build no rule and the freeze came first.
6. **New status numbers.** s760 to s799 are used up, and s800 to s899 belong to the Sophos check.
   - *Recommendation:* give the verification chat s900 to s939 for B5 and B6, if no other job uses them.

## 5. What I Ran

Status jobs s790 to s799 on the Mac mini, all read-only. Scripts are in ~/Geometis-mini/work/verify-b4 (b4rules.py, sqlcheck.py, sparqlwin.py); the facts files that they wrote stay in its out folder on the Mac mini. In the cloud workspace I compared the ontology files and the rule texts with rdflib. I read the primary sources on the web: NAP's text of Report 1064, the TRB copy of the NCHRP 893 contractor's report, PMC for Morency 2012, MDPI for the Austin paper, and the April 2009 HSM text. I trained nothing and changed nothing that I did not create.

---
*Synapse Partners, LLC — Confidential and Proprietary*
