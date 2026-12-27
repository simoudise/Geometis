# Codified Rules and the Inputs Low Holds (December 27, 2026)

INTERNAL. Build chat. This note records what the build chat found when it compared the published sources with the Low graph, before writing the rule set. No rule has been written, and no model has run.

## Finding 1: Low Holds No Traffic Control

**The gap.** Neither Low nor the Common graph it comes from holds a traffic signal, a stop sign or any control type (status job s620). The full graph takes its signals from the city's inventory. The Common build of December 16 never loaded OpenStreetMap's signals, although OpenStreetMap has them.

**The effect on the rules.** Most published pedestrian rules start with the type of control:

| Source | Rule | Control it needs |
|---|---|---|
| Highway Safety Manual, section 12.7 (2009 draft of chapter 12) | More pedestrian crashes within 1,000 feet of bus stops (factor 2.78 for one or two stops, 4.15 for three or more), a school (1.35) and alcohol outlets (1.12 for one to eight, 1.56 for nine or more) | Signalized four-leg intersections |
| Zegeer et al. 2005 | A marked crosswalk alone on a road of four or more lanes without a raised median, at 12,000 or more vehicles a day | No signal or stop sign on the approach |
| FHWA STEP guide, Table 1 | Countermeasures by lanes, speed and volume | Uncontrolled crossings |

The Highway Safety Manual rules matter most for this design, because they are the published rules that tie *places and transit* to crashes. Without control type they cannot fire on Low, and a rule whose inputs Low lacks must be left out, not approximated (design section 3.2). Experiment E2s, which measures what places add, would then have almost nothing codified to test.

**The design's error.** Design section 3.1 marks the rule on unsignalized crossings of four or more lanes as firing on Low. It does not.

**What OpenStreetMap offers.**
- The survey counted signals in all 46 cities. The 25th-percentile city has 0.30 signal points per road km, the median city 0.48 and San Francisco 1.16.
- In the extract behind the Common graph, an OpenStreetMap signal or signalized crossing lies within 30 m of 1,197 of the 1,224 core intersections that the city's inventory marks as signalized (status job s621). The same test also marks other nodes nearby (3,203 in all), so a loading rule must assign each signal to one intersection.

**Decision for Evangelos (R1).** Add OpenStreetMap signals to Low, thinned to the 25th-percentile city like every other attribute. Recommended. A real Low city has this data, so leaving it out makes Low poorer than the city it stands for and overstates the Teacher's gain. It changes an inherited limit of the Common graph, which only he may change. The databases stay untouched; the signals enter the Low draws from the same OpenStreetMap extract.

## Finding 2: A Missing Crossing on Low Does Not Mean No Crossing

Low keeps about 30% of San Francisco's mapped crossing lines (1.92 of 6.43 per road km). A rule that fires when a street has *no* marked crossing, such as the school-frontage rule of design section 3.1, would therefore fire on many streets that have one. The build chat will write such rules for the full graph only, and will use on Low only rules that fire on something the map shows. Step 0 will measure the error on the training blocks before the set is frozen.

## Finding 3: No Target Covers Other Footways

The approved targets cover sidewalks and crossings. They do not cover plain footways, paths and steps, or the surface and lighting tags on footpaths, so Low keeps San Francisco's own level of these. The survey did measure walking ways other than sidewalks (crossing lines included): 0.18 km per road km in the 25th-percentile city against 0.49 in San Francisco.

**Decision for Evangelos (R2).** Thin the other walking ways to the survey's 25th percentile as well. Recommended, for the same reason as every other target: they would otherwise carry San Francisco's richer walking map into Low.

## Finding 4: No Crash Modification Factors in the GKG

Neither database holds an instance of uko:CrashModificationFactor (status job s605). The rules must carry their factors, with sources, from the published texts.

## Sources

- AASHTO, Highway Safety Manual, chapter 12, draft of April 6, 2009 (a copy on the New Hampshire GRANIT server). The build chat still has to check every value against the published 2010 edition.
- Zegeer, C. V., et al. (2005). Safety Effects of Marked versus Unmarked Crosswalks at Uncontrolled Locations. FHWA-HRT-04-100, chapter 4.
- FHWA (2018). Guide for Improving Pedestrian Safety at Uncontrolled Crossing Locations. FHWA-SA-17-072.
- California Vehicle Code section 22352.
- Status jobs s605, s606, s607, s608, s620 and s621; main jobs 617 and 618.

---
*Synapse Partners, LLC — Confidential and Proprietary*
