# Codified Rules and the Inputs Low Holds (Revision 5, December 28, 2026)

INTERNAL. Build chat. This note records what the build chat found when it compared the published sources with the Low graph, before writing the rule set. No rule has been written, and no model has run. A devil's-advocate agent reviewed revision 1, and revision 2 applies its findings. Evangelos settled R2 (register v63) and approved R1 and R3 as recommended (register v64) on December 27. Section 1.1 reports the signal dates.

## 1. Missing Traffic Control in Low

**The gap, before R1.** Neither the first Low draws nor the Common graph they come from held a traffic signal, a stop sign or any control type (status job s620). The full graph takes its signals from the city's inventory. The Common build of December 16 never loaded OpenStreetMap's signals.

**The rules that need it.**

| Source | Rule | Control it needs |
|---|---|---|
| Highway Safety Manual, chapter 12 (urban and suburban arterials) | Pedestrian crashes rise with places within 1,000 feet: bus stops (factor 2.78 for one or two, 4.15 for three or more), a school (1.35), alcohol outlets (1.12 for one to eight, 1.56 for nine or more) | Four-leg signalized intersections |
| Zegeer et al. 2005 | A marked crosswalk alone is not enough on four or more lanes at 12,000 vehicles a day without a raised median, at 15,000 with one, or above 40 mph. The study excludes school crossings. | No signal or stop sign on the approach |
| FHWA STEP guide, Table 1 | Countermeasures by lanes, speed and volume | No signal or stop sign |

**Consequences.** The build chat found no codified rule that ties *places* to crashes and could fire on Low without signals. The codified rules that can fire on Low without signals are these:
- the Highway Safety Manual's pedestrian and bicycle factors for arterial segments, by speed and road type;
- the Vehicle Code's speed limits for alleys, residence and business districts, schools and senior centers (inferred values);
- the Highway Safety Manual's lighting factor, on the 2% of roads with a lighting tag.

Design section 3.1 marks the rule on unsignalized crossings of four or more lanes as firing on Low. It does not fire there.

**The place factors in San Francisco.** The build chat counted how many of the 1,224 signalized core intersections fall in each factor level, without reading any outcome (status job s622):
- 97% have three or more stops within 1,000 feet, so the transit factor is the same almost everywhere and cannot separate intersections.
- 77% have a school (the count left out preschools).
- With bars, wineries and breweries only, 19% have no outlet, 49% have one to eight and 33% have nine or more. Only the alcohol factor varies enough to be useful.

**Decision R1, approved (register v64).** Load OpenStreetMap signals into Low and thin them to the 25th-percentile city. The build chat recommended it for one reason: a real 25th-percentile city has this data, and leaving it out gives Low less data than the city it stands for. E1 reads the signals too, so the change does not favor the reasoning.
- *Target.* 0.18 signalized places per road km against San Francisco's 0.73 (job 619, 46 cities). A place is every signal point within 30 m of another, and whole places are removed, never single points.
- *Limits.* A missing signal on Low is unknown, not absent, so R1 enables only rules that need a signal to be present. Rules for uncontrolled crossings stay off Low.
- *Crash-warranted signals.* Some signals are installed because of past crashes (MUTCD Warrant 7), and the graph itself holds no installation date or reason. If the build chat finds dates in the city's records, it uses them only to mark signals: signals installed from 2024 on leave every run, and signals known to be crash-warranted leave the deciding run (N7). If it finds none, signals stay out of the deciding run for both graphs.

### 1.1 Signal Installation Dates

**The dates exist.** The city's signal file (DataSF Traffic Signals, ybh5-27n2) has a field, startyear, that the city defines as "Year equipment (traffic signal) began operation if known". The full graph's loader never read it. The build chat downloaded the file again with every field and matched the years. It added the start dates that the city's own web pages give for signals the file still lists as pending (status jobs s624 to s626 and s646 to s649):

| Core of San Francisco | Began before 2024 | Began in 2024 or later | No year |
|---|---|---|---|
| Full graph: 1,224 signalized intersections | 1,208 | 0 | 16 |
| OpenStreetMap, before thinning: 1,383 signalized places | 1,300 | 5 | 78 |
| Low draw 1: 350 marked intersections | 330 | 3 | 17 |
| Low draw 2: 350 marked intersections | 327 | 3 | 20 |

The five OpenStreetMap places stand at four intersections: Alemany and Theresa (February 23, 2024), 41st Avenue and Lincoln (February 19, 2025), Skyline and Sloat (February 28, 2025; two places) and Skyline and Great Highway Extension (January 2025). Sources: SFMTA, Contract 65 project page and post of February 21, 2025; Caltrans project page for Skyline and Great Highway.

**Effect under the approved rule.** The city's records hold dates, so signals enter the deciding run for both graphs. The signals that began in 2024 or later leave every run: none in the full graph, and three intersections in each Low draw.

**Three limits.**
- *The file is old.* Its data date is May 28, 2024, so it cannot date a signal that started after that. It also lagged: it lists as pending two signals that were on by November 2023 and February 2024.
- *The rule does not cover signals without a year.* Ten of the 78 OpenStreetMap places stand near a signal the city listed as pending or future. Five of these are on Taraval Street, where a project ended in 2024. Evangelos ruled that signals without a year leave every run in both graphs (register v65), because nobody can show that they began before 2024. This costs 16 intersections in the full graph and 17 or 20 in Low.
- *No reason is recorded.* The file has no field for crash history or a warrant, and the project pages checked (Contracts 65 and 66) give none. The build chat therefore cannot identify a crash-warranted signal, and the deciding run keeps any that exist.

**Where the marks are.** The marks are in ~/geometis-data/low/signal-marks-2026-12-27-r3.parquet (SHA-256 add755af67da703a0ad7b122b69d0d4b60e3688dd4f015606f9c9baf73e54a61), outside the Low graph, because the years come from the city. An independent agent reproduced the marks and found one date on the wrong signal, now corrected.

## 2. Unmapped Crossings in Low

Low keeps about 30% of San Francisco's mapped crossing lines (1.92 of 6.43 per road km). A rule that fires when a street has *no* marked crossing, such as the school-frontage rule of design section 3.1, would therefore fire on many streets that have one. The verification chat found the same problem.

**Decision R2, settled (register v63).** Rules that fire on a missing map feature are marked, and their results are reported separately from rules that fire on present data. The build chat had recommended keeping them off Low. Step 0 still reports how often they fire wrongly.

## 3. Missing Targets for Other Walking Ways

The approved targets cover sidewalks and crossings only. Before R3, Low therefore kept San Francisco's own level of plain footways, paths and steps, and of the surface and lighting tags on all walking ways. Job 619 measured them in the 46 cities:

| Measure | Low target (25th percentile) | San Francisco |
|---|---|---|
| Other walking ways, km per road km | 0.11 | 0.32 |
| Walking km with a surface tag | 21% | 66% |
| Walking km with a lighting tag | 1.5% | 19% |

"Other walking ways" are footways not tagged as sidewalk or crossing, plus paths, pedestrian streets and steps. Cycleways are left out.

**Decision R3, approved (register v64).** Thin these three as well. Without targets, Low keeps two to twelve times the detail of the 25th-percentile city on them.

## 4. State of the Two Low Draws

**Current draws: r4.** Evangelos chose option (a) below (register v65). Job 626 built ~/geometis-data/low/low-draw1-2026-12-27-r4 (draw_sha256 16aca7698fa03192538fd18f1b66e790241152b7b1e4a28d2571a2ec2e30066f) and low-draw2-2026-12-27-r4 (dfceb677b252b1ce0a462eb79ee63b79ea577d190fab5393fc886a3b57d193cb). Only the walking distances differ from r3. An independent agent recomputed them (s684, s685): 1,188,876 and 756,502 walks are now blank, as the ruling requires, and no other value changed. 35,415 and 29,487 walks remain that the Common graph lacks. In every pair the agent sampled, the Common graph's path runs just over the 2,000 m limit and Low's just under it. **Item B2 is ready for the verification chat.**

**The earlier draws, r3.** Job 621 built both draws again with R1 and R3: ~/geometis-data/low/low-draw1-2026-12-27-r3 and low-draw2-2026-12-27-r3. An independent agent recomputed them with its own code (status jobs s630 to s641). It confirmed the file hashes, every new target, the signals, the absence of leftovers and city data, and that everything approved earlier is unchanged. It matched 1,000 of 1,000 sampled place pairs in each draw. The check raised one question, which Evangelos has since answered.

**Question answered: walks that thinning created.** Low should never hold data that the Common graph lacks, and here it does. In the Common graph, 72 of the 883 landmarks attach to a short isolated path, so walks to them are missing. The full graph carries the same kind of gap. When R3 removes such a path, the landmark attaches to the main network and gains walks to places nearby:

| | Draw 1 | Draw 2 |
|---|---|---|
| Pairs that gained a walk | 1,224,291 | 785,989 |
| Share of all pairs with a walk | 7.2% | 4.8% |
| Gained pairs with an end that moved onto the main network | 97% | 96% |

- *Option (a), recommended:* a walk stays blank in Low if its place or landmark was off the main network before thinning. Low then stays within the Common graph on these pairs, and no frozen export changes. The cost is that Low keeps a gap that comes from the map, not from the city.
- *Option (b):* repair the gap in every graph. This gives better distances everywhere, but it changes the frozen exports, so both need a new export and a new check.

The other 3% to 4% of gained pairs mostly had both ends on the main network already. The likely cause is that a changed attachment or a join brought them under the 2,000 m limit.

**A limit for the loader and the rules.** Low and the full graph often mark different nodes of the same wide junction: only 64% and 61% of Low's marked nodes are also marked in the full graph. Comparisons of signals between the graphs must match by distance, not by node.

Low now holds 350 core intersections marked with a signal in each draw, against 1,351 before thinning. Cycleways keep their edges and tags, because R3 leaves them out. The paragraphs below describe the earlier trial draws.

Jobs 617 and 618 built two trial draws. An independent agent recomputed them with its own code (status jobs s610 to s616). It confirmed every target, the pattern by road class and distance, the absence of leftovers and city data, 200 of 200 sampled walking distances in each draw, and all 95 file hashes in each draw. Nobody should use these two for a result.

**A flaw, now fixed.** After thinning, some places and landmarks attach to isolated footpaths and lose their walking distances (about 162,000 of 24 million pairs in draw 1). The fallback also joins cut-off paths to the street at every point, up to 353 m away, which shortens about 1% of walks by more than 50 m. Job 620 keeps each place on the main network if it was there before thinning, and joins each cut-off path once, at its nearest point. Pairs that lost a walk of under 1,500 m fell from 89,816 to 3,544 in draw 1 and from 111,792 to 745 in draw 2. Only the walkshed, distance, transit-access and recreation files changed.

**An effect of the approved single rank.** Each street has one random rank for all its tags, so its tags disappear together. In draw 1 the share of major-road length with no speed, lanes or surface tag rises from 4% to 38%.

**The effect on speed.** Thinning changes the final speed on only 2,262 of 49,387 core segments, because statutory and class-median values fill the gaps. Low's final speed values therefore stay close to those of the Common graph, and most of the loss shows in the record of where each speed came from.

## 5. Neighborhood Rules

Low holds no neighborhoods, because the city publishes them (verification report, section 1.1). Two rules of design section 3.1 read them. The build chat follows the verification chat's recommendation: an entertainment district becomes a cluster of venues within a fixed distance, which needs no neighborhood, and the rule on the only crossing between two neighborhoods stays off Low. Both rules are expert-defined, so neither enters step 1 until an expert accepts it.

## 6. Missing Crash Modification Factors in the GKG

Neither database holds an instance of uko:CrashModificationFactor (status job s605). The rules must carry their factors, with sources, from the published texts.

## Sources

- AASHTO, Highway Safety Manual, chapter 12, draft of April 6, 2009 (copy on the New Hampshire GRANIT server). The build chat still has to check every value against the published 2010 edition.
- Zegeer, C. V., et al. (2005). Safety Effects of Marked versus Unmarked Crosswalks at Uncontrolled Locations. FHWA-HRT-04-100, chapter 4.
- FHWA (2018). Guide for Improving Pedestrian Safety at Uncontrolled Crossing Locations. FHWA-SA-17-072.
- California Vehicle Code section 22352. MUTCD (2009), section 4C.
- Status jobs s605 to s608, s620 to s622 and s624 to s649; main jobs 617 to 621.
- SFMTA: DataSF Traffic Signals (ybh5-27n2, data of May 28, 2024); https://www.sfmta.com/projects/contract-65-new-traffic-signals; https://www.sfmta.com/projects/contract-66-new-traffic-signals; https://www.sfmta.com/blog/preparing-great-highway-changes-new-traffic-signals-and-safety-improvements-place. Caltrans: https://dot.ca.gov/caltrans-near-me/district-4/d4-projects/d4-san-francisco-skyline-great-highway-intersection.

---
*Synapse Partners, LLC — Confidential and Proprietary*
