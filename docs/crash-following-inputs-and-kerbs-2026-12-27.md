# Crash-Following Inputs and the Origin of the Kerb Tags (Draft 2, December 28, 2026)

INTERNAL. Build chat. This note covers tasks 5 and 10 of the build prompt. The counts come from status jobs s680 to s693 and use public data only. No outcome was read. An independent agent checked the exclusions in section 1. Nobody has checked section 2 yet.

## 1. Crash-Following Inputs

N7 (register v61) says the run without crash-following inputs decides. The build chat looked for an installation date and a reason for each input that N7 or the design names.

| Input | Date in the graph | Reason in the graph | What the full graph holds |
|---|---|---|---|
| Countermeasures | Yes, for the 3,907 kept; seven more carry a placeholder date and leave | No | 3,907 installed before 2024 |
| City limits of 20 mph | Yes, the year of the city's change, on all but 1.5 km | No | 84.3 km, of which 82.8 km carry a year: 0.3 km dated 2019, 33.2 km dated 2021, 42.0 km dated 2022 and 7.3 km dated 2023 |
| Quick-build bike lanes | Yes, the install year | No | 5.1 km of streets with a protected lane (class IV) dated 2019 to 2023, and 0.9 km dated 2026 |
| Signals warranted by crashes | Yes | No | None can be identified (docs/rule-inputs-low-2026-12-27.md, section 1.1) |

**No source in the graph gives a reason**, so the build chat cannot tell a street that was slowed because of crashes from one that was slowed for another cause. It can only mark candidates by type and date.

**Approved (register v65).** These inputs leave the deciding run, and the other run keeps them: every countermeasure; every city speed limit of 20 mph and OpenStreetMap's 20 mph tags on the same streets; the protected lanes installed from 2019 on and OpenStreetMap's matching tags; red-light cameras. Job 626 applied this. The marked streets are 2,495 segments (84.3 km) with a 20 mph limit and 120 segments (6.0 km) with a protected lane.

### 1.1 What Still Shows

An independent agent compared the two runs (status jobs s684 to s693). The loader removes exactly what version 65 names and nothing else. Some of the removed information can still be read from other inputs, so **item B3 is not ready** until the loader changes and an agent checks it again. Evangelos approved both decisions below on December 28 (register v68). Both concern the deciding run only and treat both graphs alike. Lengths are for the full graph, with Low draw 1 in parentheses.

**Decision A. Remaining 20 mph tags.** OpenStreetMap shows 20 mph on another 15.7 km (10.3) of streets. The city changed the limit on 4.5 km (3.0) of them in 2024-2025, and the map is newer than those changes. Approved: these tags leave the deciding run too. Other speed tags stay, because the map counts as a snapshot (register, Q7). The city changed limits on 64.0 km in 2024-2025, so some of the tags that stay may show a new limit.

**Decision B. Other traces of removed inputs.** Approved: all four leave the deciding run. The loader removes a cycleway when at least 80% of its length lies within 15 m of a removed lane, and it removes only access rules that limit use or bar travel in both directions, so one-way rules stay.

| Trace | Size |
|---|---|
| Slow Streets: the countermeasure leaves, but 81% of the segments keep a rule that limits access, and 16% keep a 15 mph tag | 26.7 km (not counted for Low) |
| Protected lanes without a year | 3.8 km (0.7) |
| Protected lanes that only OpenStreetMap shows | affects Low only: 2.2 km in draw 1, 4.7 km in draw 2 |
| Separately mapped cycleways beside the removed lanes; only the cycleway class is blanked, and paths and walks stay | 1.9 km (1.9) |

**Pedestrian signals.** Version 65 says that "pending" and "future" marks are ignored. The loader turned them into missing values, and no other signal lacks a value, so the gap marks the 44 of 1,210 signals concerned. The loader now reads them as "none", because the city listed them as not installed.

### 1.2 Stated Limits

- **The gaps give part of the removal away.** Among streets without a posted tag and with a class-median speed, 27% of primary and 31% of secondary segments are marked streets in the full graph (13% and 21% in Low), against 4% of all segments. In one narrower pattern the share of primary streets reaches 61%. The leak helps the full graph more than Low. Removing the marks of missing values from every street would cost more information than it protects.
- **Values dated 2026 stay (Q5).** The other run therefore holds 0.9 km of protected lanes from 2026, and both runs hold pavement scores from 2026 on 53.7 km.
- **Cycleways beside lanes that the city dates 2024-2025** stay in every graph (4.5 km).
- **Low holds links that the Common graph lacks**: 3.3% of its links from buildings to transit stops and 40% of its links from buildings to sidewalks in draw 1. A building links to the nearest sidewalk that remains. This follows from the December 26 ruling to recompute on the thinned map.

**Still to confirm from a primary source:** the date from which AB 43 let cities lower limits, and the list of the city's quick-build projects.

### 1.3 Check of Job 630, the Fix, and Three Decisions (December 28)

An independent agent rebuilt the marks and the loads of job 630 with its own code. The ruled removals are correct on all three graphs. It found three faults, and job 636 runs the corrected loader (gkgload.py daa90f1c784c):

1. The 62 removed cycleways overwrote the type of the last entity, the traffic-signal control type, in both Low deciding runs. The entity now keeps its type, and a test covers the case.
2. 1,389 comfort observations of the removed cycleways stayed. They now leave.
3. The 77 walkway nodes beside them still counted them. The count is now corrected.

The every-run manifests did not change, and no agent has checked job 636 yet. **Item B3 is not ready.** Evangelos decided three questions on December 28 (register v70), all on the deciding run and the same on both graphs:

| No. | Question | Decision |
|---|---|---|
| C | Version 68 removes the access rules on Slow Streets that limit use or bar travel. The bicycle and foot designations stay. "Designated for bicycles" marks 57% of Slow Streets and 0.9% of other streets. Should the designations on Slow Streets leave too? | Yes |
| D | The loader also removes 3-ton weight limits on Slow Streets (48 segments for all vehicles, 8 for trucks). They probably have nothing to do with the program. Remove or keep? | Keep them in the graph |
| E | After the cycleways leave, 32 walkway nodes in the full graph (50 and 49 in Low) connect to no walkway. Each marks where a cycleway was. Should they leave too? | Yes |

Job 637 applies them (gkgload.py b51a83c75934; manifests in work/spectra/r637). Of the walkway nodes, 32, 50 and 49 left. An independent agent loaded all three graphs again. It confirmed that version 70 is applied and that the three faults are gone. Decision E left a new trace. Evangelos approved both recommendations below (register v71), and job 638 applies them (gkgload.py 66470871643c; manifests in work/spectra/r638). An independent agent loaded job 638's graphs with its own code and found no active defect. **Item B3 is ready for the verification chat**, with the limits below.

| No. | Question (December 28) | Decision |
|---|---|---|
| F | An access point links one intersection to one walkway node. In each graph, 30 access points lost their walkway node, and no other access point lacks one, so they mark where the cycleways were. Should they leave the deciding run? | Yes; it completes decision E |
| G | The rule "walking allowed" is on 156 of 578 Slow Street segments. Where it is the only access rule, 150 of 457 segments (33%) are Slow Streets, against 0.9% of all segments. Should it leave Slow Streets? | Yes |

Three traces stay. Evangelos accepted them as stated limits (register v71 and v72):

- **The 3-ton limits (decision D).** Where the limit for all vehicles is the only access rule, 48 of 200 segments (24%) are Slow Streets.
- **City 20 mph streets.** "Buses allowed" is on 167 segments, and 120 of them are 20 mph streets. A 5.5-ton limit is on 153, and 79 of them are 20 mph streets.
- **Bikeway fields.** Together with road class, speed source and access rules, they still point to Slow Streets, mainly in the full graph. The best groups that hold a quarter of the Slow Streets are 57% Slow Streets in the full graph, 11% and 10% in Low. The agent chose the groups after seeing the answer, so the shares are upper estimates. The leak can favor the full graph over Low. Slow Streets are 0.9% of the segments. Removing real bikeways would take true street data away, so the report states the limit instead.

Version 70 weakened the main leak. The groups of access rules that hold a quarter of the Slow Streets were 98% Slow Streets before version 70, 33% after it and 1.5% after version 71, against 0.9% of all segments. Two unused paths in the loader could have misread an entity that left; both are closed in job 638, but no unit test covers them.

### 1.4 Verification Chat's Report on B1 to B3, and Three Decisions (December 29)

The verification chat confirmed B1, B2 and B3 with its own code (docs/verification-b1-b3-2026-12-28.md). It did not compare the deciding run value by value. The build chat's independent agent had done that on all three graphs (status jobs s700 to s734).

| No. | Question | Decision (register v73) |
|---|---|---|
| H | The loader leaves out 133 identifier fields and 54 bookkeeping fields without a ruling. May one rule keep them out of every model? | Yes. The rule also covers map-editing traces (check dates, survey dates, the edit count of a way) and the parking meter's zone, a location code. Routes at a stop still enter through the graph's links. |
| I | May the limits in section 1.2 and the report's three small traces (way splits, walks computed over removed cycleways, class medians) stand as stated limits? | Yes |
| J | Should the gate and step 1 also report each gain without the streets whose 20 mph limit, protected lane or Slow Street status was removed? The added table decides nothing and needs no training. | Yes |

**Two corrections to the report's reasoning.**

- The report says that only the limits accepted in versions 71 and 72 can favor the full graph. The first limit in section 1.2 can too: missing speed values point to removed 20 mph streets more strongly in the full graph (27% and 31%) than in Low (13% and 21%). Decision J makes both leaks visible.
- The report says that Low's extra links can only favor Low. Some of them are wrong links, because a building links to the nearest sidewalk that remains, so they can also hurt Low. They match what a data-poor city would produce, which is why the build chat recommends accepting them.

**Lanes and bikeways in Low.** They show on 24.7% and 4.0% of road km, below the survey's 29% and 7%. The survey counts tags in OpenStreetMap, and the Common export stores fewer of them (39.9% against 46.5% for lanes; 17.8% against 36.9% for bikeways). A data-poor city that passed through the same export would lose tags in the same way, so the draws need no rebuild.

## 2. The Origin of the Kerb Tags (A1)

**Finding.** San Francisco's kerb tags look like the work of many mappers over several years, from surveys and images. The build chat found no sign of one bulk import.

- The extract holds 11,706 features with a kerb tag. Of these, 9,432 are lowered, 1,622 flush and 312 raised. Only two carry a source tag.
- The build chat drew 400 kerb points at random (fixed seed) and read the edit record behind the current version of each one. They come from 318 separate edits, dated 2019 to 2026. One point comes from an edit of more than 2,000 changes.
- The mappers name surveys, aerial images, street-level images and local knowledge as sources. Some edits belong to organized mapping by Mapbox and Uber.

**Two limits.**
- The record shows only the last edit of each point, not who first drew it.
- Several edits list a loaded data file beside the images. The build chat does not know what was in those files, and city data is possible.

### 2.1 The "a Crossing Implies a Ramp" Baseline

The build chat scored the baseline against the city's curb-ramp inventory (DataSF ch9w-7kih, updated April 3, 2026; status job s698). The inventory lists 50,094 places with a position, and 71% of them have a ramp. The baseline predicts a ramp where a mapped crossing ends within 15 m. An independent recomputation (s699) gives the same figures in every row.

| Prediction | Right when it predicts a ramp | Ramps found | Places without a ramp found | Overall accuracy |
|---|---|---|---|---|
| Always a ramp | 71% | 100% | 0% | 71% |
| A mapped crossing within 15 m | 77% | 61% | 55% | 59% |
| A lowered or flush kerb tag within 15 m | 84% | 38% | 82% | 50% |

- **The baseline is weak.** A mapped crossing says little about a ramp: 45% of the places without a ramp also have one within 15 m.
- **The distance matters.** The city's points lie about 12 m from the nearest crossing end (median, places with a ramp), so crossings find 1% of the ramps at 5 m, 27% at 10 m and 61% at 15 m. At 20 m the gain is small: 66%, with an overall accuracy of 62%.
- **Any A1 model must beat this table on balanced accuracy** (the mean of the two middle shares): 0.50 for always a ramp, 0.58 for crossings and 0.60 for kerb tags.

**Consequence for A1.** The check found no bulk import, but it cannot rule out city data: at least 53 of the 400 points come from edits that list a data file, and the first edit is known for only 141 points. A1 itself stays deferred (N4).

---
*Synapse Partners, LLC — Confidential and Proprietary*
