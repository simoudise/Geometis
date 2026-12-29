# Verification of Items B1, B2 and B3 (December 28, 2026)

INTERNAL. Verification chat. Written December 29, 2026, 01:00 UTC, which is the evening of December 28 Pacific. This report covers items B1 to B3 of Part B of docs/prompt-verification-chat-2026-12-27.md, as Evangelos asked on December 28.

## Sources and Scope

- **Register.** Version 72 (branch ontology-audit, commit 7e44d96). Versions 63 to 72 hold the rulings since my last report.
- **Documents on branch gkg-full (commit 4ce4947).**
  - docs/decision-class-criteria-2026-12-27.md;
  - docs/sf-common-levels-definition-2026-12-26.md;
  - docs/rule-inputs-low-2026-12-27.md;
  - docs/crash-following-inputs-and-kerbs-2026-12-27.md;
  - docs/test-plan-2026-11.md.
- **Code.** thin_low.py, fields.py, gkgload.py, crash_marks.py and test_gkgload.py. The copies in work/spectra/r638 on the Mac mini carry the hashes Evangelos listed:

| File | SHA-256 begins |
|---|---|
| gkgload.py | 66470871643c |
| fields.py | af87d7da2971 |
| crash_marks.py | 21ff402c70ab |

- **The six manifests of job 638.** I read them only to compare with my own counts.

| Manifest | SHA-256 begins |
|---|---|
| features-full-deciding.json | 9791d4b61ece |
| features-full-every.json | 67967175d655 |
| features-low1-deciding.json | 7a78645b48a9 |
| features-low1-every.json | f372d5549c54 |
| features-low2-deciding.json | 330b5c91191a |
| features-low2-every.json | b8d025340444 |

## Method

- **Jobs.** I ran 30 read-only status jobs, s760 to s789, from the numbers Evangelos gave me. I used each number once. Jobs s780 and s782 hit the 120-second limit, and I repeated their work in smaller jobs (s781 to s786).
- **Database reads.** Three jobs opened a database: s764 and s777 read provenance tables, and s777 read nothing else. Each connected with default_transaction_read_only=on.
- **My own code.** Every other job read the exports and the Low draws with code I wrote: vlib.py, walkcheck.py, roadcheck.py, ltscheck.py, subset.py, coverage.py, marks.py, expect.py, dates.py, props.py, traces.py, split.py and band.py. They are in ~/Geometis-mini/work/verify-b on the Mac mini.
- **Rules, not functions.** I took the rules from the register and the documents, not from the build chat's functions. I read thin_low.py and gkgload.py only to learn what each rule acts on.
- **Limits kept.** No job read a crash outcome, trained anything or wrote outside the folder verify-b. Each job printed counts and shares only. The check of crash-derived values read only a flag column and provenance codes.

## B1. Decision-Class Criteria

**CONFIRMED.**

- **Hash.** docs/decision-class-criteria-2026-12-27.md has SHA-256 eb915bc4d4875dad33b49e9367c06d9bb98e639779a77ecedbdb1f1392849ca1.
- **Change log.** The test plan's change log records this hash in its December 27 row ("Correction, same day, before any run"). Commit 7b03737 (December 27, 17:38 UTC) added both the document and the row.
- **No run before the record.** The main-queue log on the Mac mini lists no training job before or after that time. Jobs 617 to 638 build Low, profile the loader, run rules on Low and load graphs.
- **All three criteria for every class.** The table covers the same 13 classes as design section 5, and gives each one all three criteria with a source or reason in every cell. Program assembly carries "Not applicable" in all three. That entry fits because the class needs no prediction.
- **A result can refute the prediction.**
  - The document predicts that E2 passes C1 on T1.
  - It also predicts that E2 does not beat E1 on event days if step 2 runs.
  - A failure of C1 on T1, or a pass on event days, counts against the criteria, so each half can be refuted.
- **One limit, stated in the document itself.** The criteria predict outcomes for two classes only, and no rule maps a pattern of criteria to a predicted result for the other eleven. The table can therefore count against the criteria but cannot confirm them.

## B2. Low Graph Draws

### Hashes

**CONFIRMED.** I hashed every .parquet file and wrote one "relative path:SHA-256" line per file in path order, each ending with a newline. I left manifest.json out (jobs s760 and s761). Each draw holds 97 parquet files plus manifest.json.

| Draw | My draw_sha256 | Matches |
|---|---|---|
| low-draw1-2026-12-27-r4 | 16aca7698fa03192538fd18f1b66e790241152b7b1e4a28d2571a2ec2e30066f | yes |
| low-draw2-2026-12-27-r4 | dfceb677b252b1ce0a462eb79ee63b79ea577d190fab5393fc886a3b57d193cb | yes |

### Targets

**CONFIRMED on every target, with a note on two road tags.**

I computed downtown myself as the densest 1 km cell of Overture places: cell center (−2,273,500; 1,957,500) in EPSG:5070, with 12,905 places. I computed the radius from TIGER's land area (120.914 km²) as 6.204 km. I measured each share on core streets of major and local class: 1,920.46 km. A tag counts only where the draw itself still shows it.

| Measure | Low target | Common | Draw 1 | Draw 2 |
|---|---|---|---|---|
| Road km with a posted speed | 22% | 34.5% | 22.5% | 22.5% |
| with a lanes value from the OSM lanes tag | 29% (OSM tag share) | 39.9% | 24.7% | 24.9% |
| with a surface value | 27% | 60.9% | 26.5% | 26.5% |
| with a lighting value | 2% | 39.7% | 2.15% | 2.07% |
| with a one-way value | 26% | 39.3% | 25.9% | 25.9% |
| with a bikeway value | 7% (OSM tag share) | 17.8% | 4.0% | 4.1% |
| Sidewalk km per road km | 0.30 | 0.658 | 0.303 | 0.303 |
| Crossing lines per road km | 1.92 | 6.38 | 1.91 | 1.91 |
| Other walking ways, km per road km | 0.11 | 0.32 | 0.106 | 0.106 |
| Walking km with a surface tag | 21% | 52.5% | 20.7% | 20.6% |
| Walking km with a lighting tag | 1.5% | 23.8% | 1.50% | 1.48% |
| Benches per km² | 1.3 | 33.1 | 1.27 | 1.27 |
| Building entrances per km² | 0.7 | 15.0 | 0.74 | 0.74 |
| Buildings with a height | 69% | 90.8% | 65.0% | 65.0% |
| Signalized places per road km | 0.18 | 0.72 | 0.185 | 0.185 |

Sources: jobs s767 and s768; I read the crossing and sidewalk tags from the OpenStreetMap extract myself.

**Results against the levels document's tolerance** (within 2 points or 10%, whichever is larger):
- Every measure but two falls inside it.
- Building heights (65.0% against 69%) are inside it.
- **Lanes and bikeway values fall below the targets as the graph shows them.** The Common export already shows lanes on 39.9% of road km and bikeways on 17.8%. The OpenStreetMap shares that the program and the survey use are 46.5% and 36.9%. The draws keep 62% of the lanes length and 22% of the bikeway length that Common shows. Those fractions equal the program's ratio of target to starting share (0.62 and 0.20).
- **Conclusion.** The thinning hits the survey's tag measure. The shortfall comes from the Common export storing fewer of these tags than OpenStreetMap holds. The thinning is not at fault.
- **Other facts.** The program does not thin the sidewalk tag, as Evangelos said. Cycleway edges are not thinned (register v64, R3).

### Pattern by Road Class and Distance From Downtown

**CONFIRMED.**
- On every road tag in both draws, major roads keep a higher share than local roads in each distance band.
- On speed, for example, major roads in draw 1 keep 41% to 54% and local roads keep 9% to 13%.
- The innermost band keeps the most detail in each class.
- Sidewalks, crossings and other walking ways keep the same order by band as in Common (job s789). For draw 1, sidewalk km per road km runs 0.59, 0.39, 0.31 and 0.24 from the center outward, against 1.29, 0.86, 0.74 and 0.49 in Common.

### Recomputed Values (Register v56) and Blank Walks (v65)

**CONFIRMED.**

- **Speeds.** I recomputed every speed from the rule of register v9 and v10:
  - a posted value first;
  - then 15 mph in alleys and 25 mph on residential and living streets;
  - then the class median of the posted values that remain, for classes with at least 30;
  - otherwise none.

  All 61,175 speeds and speed sources match in both draws. Thinning changes the final speed on 2,468 segments in draw 1 and 2,421 in draw 2 (job s771, s772).
- **Traffic stress.** Every input combination in Common gives one stress value (716 combinations). In each draw, the stress value of every segment whose inputs occur in Common equals Common's value for those inputs: 45,068 of 45,306 segments in draw 1 and 45,057 in draw 2. The stored speed input equals the segment's speed on all 45,306. No draw shows a lanes tag or a bikeway where Common has none (s773).
  - **Not checked:** 238 and 249 segments have input combinations that Common never holds, so a lookup cannot check them.
- **Walking distances.** I wrote my own network builder from the rules of v56 and v65:
  - streets other than motorways, walkways, and access points of zero length;
  - each fragment that thinning cut off joins the street network once, at its point nearest a street node;
  - each place or landmark that attached to the main network before thinning attaches to the main network after;
  - walks of 2,000 m at most.

  I recomputed every row for 60 random landmarks in each draw: 1,483,562 rows in draw 1 and 1,852,955 in draw 2. Every walk agrees within 1 m: 1,016,707 and 1,222,545 walks, and no row has a walk in one computation and a blank in the other. My network gave 2,201 and 2,306 joins, as the manifests report. The same code run on Common reproduces Common's walks (s769, s770).
- **Blanks.** In the sampled rows, no walk that the v65 rule must keep blank holds a value. Among the 2,897 and 2,190 rows that are blank in Common and hold a walk in the draw, none has an end that was off the main network before thinning.
- **Walksheds.** For 200 random stops in each draw, my count of nodes within 800 m and my snap distance equal the draw's values in 200 of 200 cases.
- **Relations.** My own recomputation matches the draw exactly:
  - uko:accessibleBySidewalk (nearest remaining sidewalk within 50 m of a building): 61,357 and 60,908 pairs;
  - uko:hasTransitAccess (building point inside a stop's walkshed): 5,208,470 and 5,207,806 pairs.
- **Not checked:** I did not recompute uko:providesRecreationFor. The draws hold 2 and 6 of its pairs that Common lacks.

### Sources, Columns and Relations (Levels Document, Section 3)

**CONFIRMED.**

- **Columns.** Every file of each draw has exactly the columns of the same file in the Common export (s762). The draws add two files: attributes/signal_place.parquet and edges/rel_119_uko_hasControlType.parquet.
- **Provenance.** Every provenance code in both draws is also in Common, except 9001, the OpenStreetMap signals of register v64 (s764). The codes of the city's data are all absent: DataSF neighborhoods and districts (18, 19, 21, 22, 24 to 26, 28, 102), MTC (Metropolitan Transportation Commission) PDAs (98), the High Injury Network (66, 67), the crash profile (68), Bay Wheels GBFS (100), and the source links to DataSF, TIMS (Transportation Injury Mapping System) and MTC releases (75, 77, 78).
- **Value sources** (s765). All are open:
  - comfort values: USGS lidar, the BTS (Bureau of Transportation Statistics) noise map, Overture and OpenStreetMap;
  - place statistics: Census ACS (American Community Survey) and TIGER;
  - weather: NOAA.

  None is crash-derived. The 15 data-source entities name only open sources and GTFS (the General Transit Feed Specification).
- **Subset of Common.** Each draw holds no entity, edge or row that Common lacks, apart from:
  - the signal marks and their control-type entity;
  - the recomputed relations;
  - the changed columns: speeds, traffic stress, surface, one-way rules, node degrees, building heights and walksheds (s774, s775).
- **AlphaEarth.** No draw holds an embedding file, an edge of relations 102 to 104 or a column whose name refers to an embedding.

**Two notes.**
1. **The Low signal marks.** Low draw 1 marks 377 nodes and draw 2 marks 378. The signal marks file assigns 47 and 51 of them a mark other than "before 2024", and the loader reads 330 and 327 (s787). The core counts match docs/rule-inputs-low section 1.1: 3 intersections from 2024 on, and 17 and 20 without a year. The rest stand in the buffer outside the city's signal file, so they have no year and leave every run under v65.
2. **Links that Common lacks.** Low holds 169,609 (draw 1) and 155,484 (draw 2) building-to-stop links that Common lacks, because walksheds drawn around fewer nodes take different shapes. This is the limit that section 1.2 of the crash-following note states, and Evangelos has not ruled on it (question 2).

## B3. The Loader

### Every Table and Column Read, or Left Out With a Rule

**CONFIRMED for coverage. Two categories of left-out fields rest on no ruling of Evangelos (question 1).**

- **Coverage** (s776). I listed the full graph's and both Low draws' tables, columns, value columns, edge files and the property keys of every auxiliary entity kind, with my own code:
  - every column and every key has an entry in fields.py;
  - every edge file appears in the manifest, and distances.parquet appears as rel_074;
  - each manifest's "unlisted" record is empty.
- **Edges the every run does not read in full.** Each shortfall follows from a ruled removal:
  - the countermeasures and work zones of register v44 (countermeasureType 5,637 to 3,907; countermeasureOn 7,755 to 5,548; workZoneOn 427,250 to 369,656; valueSource 23,798 fewer, which equals 1,730 + 22,068);
  - the signals without a year (hasControlType 1,226 to 1,210 in the full graph, 377 to 330 and 378 to 327 in Low).
- **Fields left out, by category.**

| Category | Rule | Number in the full graph |
|---|---|---|
| text | Names and free text, register v57 D2 | 53 |
| place | Coordinates and location codes, v20 M3 and register v19 | 47 |
| label | Held-back task variables, task rule of December 12 | none in these exports |
| key | Identifiers used for joins | 133, no ruling |
| meta | Bookkeeping | 54, no ruling |

- **The meta fields.** Most are build numbers, download records and grid settings. Among the meta fields, these carry some information:
  - OpenStreetMap check_date, survey:date, source and source:position on entrances and benches;
  - osm_crosswalk.layer and osm_version;
  - census_tract.acs5_end_year;
  - each value's source_table;
  - the crash_derived flag. Job s777 found it false on every value of the full export, and no edge carries a crash-derived provenance code.
- **The key fields.** Among the key fields, transit_stop.route_urns and parking_meter.zone describe the city. The loader reads route membership through the uko:servesStop edges.
- **One borderline text field.** place.taxonomy_hierarchy is a path of categories, not free text, and D2 covers "names and free text". The loader reads the same information through basic_category and taxonomy_primary, so leaving the path out loses little.

### Crash-Following Marks, Recomputed

**CONFIRMED.** I rebuilt the marks from the full export with my own code (s778) and compared them, street by street, with crash-marks-2026-12-28.parquet (SHA-256 begins a6c96f44b6d5). I identified Slow Streets by the countermeasure value "slow street" (238 countermeasures) and the uko:countermeasureOn edges.

| Mark | Rule | Mine | File | Disagreements |
|---|---|---|---|---|
| speed20 | city limit of 20 mph | 2,495 segments, 84.31 km | 2,495 | 0 |
| lane_out | protected lane (class IV) from 2019 on or without a year | 223, 9.81 km | 223 | 0 |
| iv_out | no protected lane may show, except those the city dates before 2019 | 60,120 | 60,120 | 0 |
| slow | Slow Street segments | 578, 26.69 km | 578 | 0 |
| cycleway | separate cycleways with at least 80% of their length within 15 m of a lane_out segment | 62 of 1,502, 2.45 km | 62 | 0 |

The file holds no other row, and it misses no segment.

### The Deciding Run Leaves Out Exactly What Versions 65, 68, 70 and 71 Name

**CONFIRMED on the counts and on the manifests. Not checked value by value (reason below).**

My own code (s779) computed what the deciding run must remove from each export, using the marks above and the rule texts:
- an access rule leaves a Slow Street if it limits use, bars travel in both directions with no vehicle condition, designates the street for bicycles or walking, or allows walking;
- one-way rules and weight limits stay.

| Removal | Full graph | Low draw 1 | Low draw 2 | Manifests agree |
|---|---|---|---|---|
| OpenStreetMap 20 mph tags | 2,591 segments, 89.21 km | 1,678, 57.71 km | 1,786, 61.26 km | yes |
| 15 mph tags on Slow Streets | 91, 4.70 km | 91, 4.70 km | 47, 2.63 km | yes |
| Protected-lane tags | 307, 14.50 km | 122, 5.97 km | 129, 6.47 km | yes |
| Slow Streets losing an access rule | 494, 22.23 km | 494, 22.23 km | 494, 22.23 km | yes |
| City 20 mph limits; city protected lanes | 2,495; 223 | — | — | yes |
| Red-light cameras | 12 | — | — | yes |
| Countermeasures (N7) | 3,907 | — | — | yes |
| Cycleways beside removed lanes | 62 | 62 | 62 | yes |
| Walkway nodes left with no way | 32 | 50 | 49 | yes |
| Their access points | 30 | 30 | 30 | yes |
| Observations of those features | 1,389 | 1,389 | 1,389 | yes |

**Access rules that stay on Slow Streets.** These are the 48 weight limits for all vehicles, the 8 weight limits for trucks, the one-way rules (21, 15 and 5 in the three graphs), and 8 general "allowed" rules. These match versions 70 (D) and 71.

**Every other change follows from a removal.** I compared the every and deciding manifests of each graph field by field and edge file by edge file. The other differences all follow from the removals:
- traffic stress and its bikeway input;
- speeds and speed sources that fall back to the builder's rule once a 20 mph tag leaves;
- the node counts of walkways;
- the edges and observations of the removed cycleways, nodes and access points (hasAccessPoint, accessibleByBikeLane, seatingNear, pathThroughCommonSpace, hasDataSource and the comfort value relations);
- in the full graph, the countermeasure type.

**Not checked value by value.** The loads of job 638 live only in memory, and only the build chat's loader can produce them. Running that loader would not be an independent check. The comparison above therefore rests on per-field missing shares, entity and edge counts, and my own removal counts. It does not compare each value.

### Exclusions of Every Run (Versions 44, 57 D2, 64 and 65)

**CONFIRMED.**

- **Countermeasures and work zones (v44).**
  - Countermeasures: 3,930 of 5,637 carry an install date before 2024. Of these, 17 have the status "obsolete" and 6 "pending construction", so 3,907 are known to be installed. That matches version 65's count of 3,907 kept and 1,730 left. The seven placeholder dates of 1899-12-29 are among those that leave (s786).
  - Work zones: 134,568 of 156,636 ended before 2024, and the other 22,068 leave in both runs (s786).
- **Dates inside 2024-2025.** My count of these dates matches the manifest's removed count in every date field of the full graph and Low draw 1:
  - city attributes: speed-limit dates 1,357, pavement dates 29,532, bikeway dates 109;
  - GTFS service days: calendars 105, routes 169, stop times 385,096;
  - the Digital Curb's policy start dates: 19,834;
  - ACS periods: 262 starts, and 1,048 ends in the full graph and 786 in Low;
  - weather observation times: 72.

  The loader turns each of these into a missing value. No field that the loader reads as a category or a number holds a value that looks like a 2024 or 2025 date (s781, s783 to s786).
- **Signals without a year (v65).** The signal marks hold 16 such signals in the full graph. The manifest leaves out 16 signal rows, and hasControlType falls from 1,226 to 1,210. The Low numbers are in section B2.
- **Pending and future marks (v65).** The city's file holds pending or future marks on:
  - 44 pedestrian signals ("PENDING" 35, "FUTURE" 9);
  - 109 accessible-signal entries;
  - 9 red-light cameras ("FUTURE" 8, "PENDING" 1).

  Under v65 these count as missing. The loader leaves the pedestrian signals as "none", which follows the build chat's note. The 12 red-light cameras that leave the deciding run are exactly the remaining "YES" values.
- **Names and free text (v57 D2).** All 53 text fields are left out.

### Traces of Removed Inputs

I looked for traces that the crash-following note does not list. I found three. Each is small, each is the same in the full graph and in Low, and none can favor the full graph over Low.

1. **OpenStreetMap way splits** (s788). The loader reads the number of OpenStreetMap ways behind each street segment. Protected-lane streets are split into more ways:
   - on tertiary streets, 23% of the marked segments have more than one way, against 10% of others;
   - on 20 mph streets the difference is smaller (12% against 10%).

   The crosswalk is identical in the full graph and Low, so this trace gives neither graph an advantage. The marked segments are 223 and 2,495 of 61,175.
2. **Walks and walksheds through removed cycleways.** The deciding run removes 62 cycleways (2.45 km) from the graph but keeps the walking distances and walksheds that were computed with them. A shorter walk can therefore point weakly to a removed cycleway. The same 62 cycleways leave both graphs.
3. **Class medians.** The fallback speed for a removed 20 mph tag comes from the export's class median, which counted the removed tags. The medians are 25 and 30 mph, so the effect is negligible.

**What I looked for and did not find.**
- The exports hold no traffic-calming, raised-crossing or speed-camera field, so OpenStreetMap countermeasures do not enter.
- School-zone limits (15 mph on 2,095 segments) and the pedestrian-signal fields stay in every run; no ruling marks them as crash-following.

**Verdict.** None of these three traces could change a verdict, because each touches fewer than 1 in 20 segments and affects both graphs alike. The limits Evangelos accepted in versions 71 and 72 remain the only known leaks that can favor the full graph (the bikeway fields above all).

## Summary

| Item | Result |
|---|---|
| B1 | CONFIRMED |
| B2 hashes, targets, pattern, recomputation, sources | CONFIRMED. Lanes and bikeway values meet the survey's tag measure but show at 24.7% and 4.0% in the graph, because Common stores fewer such tags than OpenStreetMap. Recreation links and 238 to 249 stress values NOT CHECKED. |
| B3 coverage | CONFIRMED; 133 key and 54 meta fields rest on no ruling (question 1) |
| B3 marks | CONFIRMED, 0 disagreements |
| B3 deciding run | CONFIRMED on every count and on the manifests; not checked value by value |
| B3 exclusions of every run | CONFIRMED |
| B3 new traces | Three small ones, the same in both graphs; none can favor the full graph |

## Questions for Evangelos

1. **Identifiers and bookkeeping fields.** The loader leaves out 133 identifier fields and 54 bookkeeping fields with no ruling of his behind them (register v57 D3 asks the build chat to report exclusions). Recommendation: approve one rule that identifiers and bookkeeping stay out of every model. Those fields include OpenStreetMap's check and survey dates, the edit count of each way, the ACS end year, each value's source table and the crash-derived flag. place.taxonomy_hierarchy can stay out under D2, because the loader reads the same information through its two category fields.
2. **Links that Low has and Common lacks** (crash-following note, section 1.2, not yet ruled). Low draw 1 holds 3.3% of its building-to-stop links, and part of its building-to-sidewalk links, that Common lacks, because walksheds and nearest sidewalks are recomputed on the thinned map (v56). Recommendation: accept this as a stated limit. It follows his December 26 ruling, it can only favor Low, and removing it would mean not recomputing.

No other item needs his decision. B4, B5 and B6 are not ready. Nothing may train until all six pass.
