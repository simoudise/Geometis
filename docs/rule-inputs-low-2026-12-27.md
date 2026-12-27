# Codified Rules and the Inputs Low Holds (Revision 3, December 27, 2026)

INTERNAL. Build chat. This note records what the build chat found when it compared the published sources with the Low graph, before writing the rule set. No rule has been written, and no model has run. A devil's-advocate agent reviewed revision 1, and revision 2 applies its findings. Evangelos settled R2 on December 27 (register v63). R1 and R3 wait on him.

## 1. Missing Traffic Control in Low

**The gap.** Neither Low nor the Common graph it comes from holds a traffic signal, a stop sign or any control type (status job s620). The full graph takes its signals from the city's inventory. The Common build of December 16 never loaded OpenStreetMap's signals.

**The rules that need it.**

| Source | Rule | Control it needs |
|---|---|---|
| Highway Safety Manual, chapter 12 (urban and suburban arterials) | Pedestrian crashes rise with places within 1,000 feet: bus stops (factor 2.78 for one or two, 4.15 for three or more), a school (1.35), alcohol outlets (1.12 for one to eight, 1.56 for nine or more) | Four-leg signalized intersections |
| Zegeer et al. 2005 | A marked crosswalk alone is not enough on four or more lanes at 12,000 vehicles a day without a raised median, at 15,000 with one, or above 40 mph. The study excludes school crossings. | No signal or stop sign on the approach |
| FHWA STEP guide, Table 1 | Countermeasures by lanes, speed and volume | No signal or stop sign |

**Consequences.** The build chat found no codified rule that ties *places* to crashes and can fire on Low as it stands. The codified rules that can fire on Low without signals are these:
- the Highway Safety Manual's pedestrian and bicycle factors for arterial segments, by speed and road type;
- the Vehicle Code's speed limits for alleys, residence and business districts, schools and senior centers (inferred values);
- the Highway Safety Manual's lighting factor, on the 2% of roads with a lighting tag.

Design section 3.1 marks the rule on unsignalized crossings of four or more lanes as firing on Low. It does not fire there.

**The place factors in San Francisco.** The build chat counted how many of the 1,224 signalized core intersections fall in each factor level, without reading any outcome (status job s622):
- 97% have three or more stops within 1,000 feet, so the transit factor is the same almost everywhere and cannot separate intersections.
- 77% have a school.
- With bars, wineries and breweries only, 19% have no outlet, 49% have one to eight and 33% have nine or more. Only the alcohol factor varies enough to be useful.

**Decision R1.** Load OpenStreetMap signals into Low and thin them to the 25th-percentile city. Recommended, for one reason: a real 25th-percentile city has this data, and leaving it out gives Low less data than the city it stands for. E1 reads the signals too, so the change does not favor the reasoning.
- *Target.* 0.18 signalized places per road km against San Francisco's 0.73 (job 619, 46 cities). A place is every signal point within 30 m of another, and whole places are removed, never single points.
- *Limits.* A missing signal on Low is unknown, not absent, so R1 enables only rules that need a signal to be present. Rules for uncontrolled crossings stay off Low.
- *Crash-warranted signals.* Some signals are installed because of past crashes (MUTCD Warrant 7), and neither source in the graph gives an installation date or reason. If the build chat finds dates in the city's records, it uses them only to mark signals: signals installed from 2024 on leave every run, and signals known to be crash-warranted leave the deciding run (N7). If it finds none, signals stay out of the deciding run for both graphs.

## 2. Unmapped Crossings in Low

Low keeps about 30% of San Francisco's mapped crossing lines (1.92 of 6.43 per road km). A rule that fires when a street has *no* marked crossing, such as the school-frontage rule of design section 3.1, would therefore fire on many streets that have one. The verification chat found the same problem.

**Decision R2, settled (register v63).** Rules that fire on a missing map feature are marked, and their results are reported separately from rules that fire on present data. The build chat had recommended keeping them off Low. Step 0 still reports how often they fire wrongly.

## 3. Missing Targets for Other Walking Ways

The approved targets cover sidewalks and crossings only. Low therefore keeps San Francisco's own level of plain footways, paths and steps, and of the surface and lighting tags on all walking ways. Job 619 measured them in the 46 cities:

| Measure | Low target (25th percentile) | San Francisco |
|---|---|---|
| Other walking ways, km per road km | 0.11 | 0.32 |
| Walking km with a surface tag | 21% | 66% |
| Walking km with a lighting tag | 1.5% | 19% |

"Other walking ways" are footways not tagged as sidewalk or crossing, plus paths, pedestrian streets and steps. Cycleways are left out.

**Decision R3.** Thin these three as well. Recommended: without targets, Low keeps two to twelve times the detail of the 25th-percentile city on them.

## 4. State of the Two Low Draws

**Current draws.** Job 620 built both draws again with the approved procedure (register v63) and the walking fallback corrected: ~/geometis-data/low/low-draw1-2026-12-27-r2 and low-draw2-2026-12-27-r2. The paragraphs below describe the earlier trial draws.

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
- Status jobs s605 to s608 and s620 to s622; main jobs 617 to 619.

---
*Synapse Partners, LLC — Confidential and Proprietary*
