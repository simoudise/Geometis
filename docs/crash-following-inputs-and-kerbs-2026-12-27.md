# Crash-Following Inputs and the Origin of the Kerb Tags (Draft 2, December 28, 2026)

INTERNAL. Build chat. This note covers tasks 5 and 10 of the build prompt. The counts come from status jobs s680 and s681 and use public data only. No outcome was read. An independent agent checked the exclusions in section 1. Nobody has checked section 2 yet.

## 1. Crash-Following Inputs

N7 (register v61) says the run without crash-following inputs decides. The build chat looked for an installation date and a reason for each input that N7 or the design names.

| Input | Date in the graph | Reason in the graph | What the full graph holds |
|---|---|---|---|
| Countermeasures | Yes, for the 3,914 kept (seven carry a placeholder date) | No | 3,914 installed before 2024 |
| Speed limits lowered under AB 43 | Yes, the year of the city's change | No | 82.8 km at 20 mph: 0.3 km dated 2019, 33.2 km dated 2021, 42.0 km dated 2022 and 7.3 km dated 2023 |
| Quick-build bike lanes | Yes, the install year | No | 5.1 km of streets with a protected lane (class IV) dated 2019 to 2023 |
| Signals warranted by crashes | Yes | No | None can be identified (docs/rule-inputs-low-2026-12-27.md, section 1.1) |

**No source in the graph gives a reason**, so the build chat cannot tell a street that was slowed because of crashes from one that was slowed for another cause. It can only mark candidates by type and date.

**Approved (register v65).** These inputs leave the deciding run, and the other run keeps them: every countermeasure; every city speed limit of 20 mph and OpenStreetMap's 20 mph tags on the same streets; the protected lanes installed from 2019 on and OpenStreetMap's matching tags; red-light cameras. Job 626 applied this. The marked streets are 2,495 segments (84.3 km) with a 20 mph limit and 120 segments (6.0 km) with a protected lane.

### 1.1 What Still Shows

An independent agent compared the two runs (status jobs s684 to s693). The loader removes exactly what version 65 names and nothing else. Some of the removed information can still be read from other inputs, so **item B3 is not ready**. Seven decisions follow. Lengths are for the full graph; Low draw 1 is in parentheses.

| No. | What still shows | Size | Recommendation |
|---|---|---|---|
| L1 | OpenStreetMap's 20 mph tags on other streets | 15.7 km (10.3) | All 20 mph tags leave the deciding run. |
| L2 | OpenStreetMap tags on streets whose limit the city changed in 2024-2025. The map is newer than the change, so the tag may show the new limit. | 64.0 km changed; 4.5 km (3.0) carry a 20 mph tag | The speed tag leaves every run on all of these streets, in both graphs. The same holds for bike-lane tags where the city's date is 2024-2025. |
| L3 | Slow Streets. The countermeasure leaves, but 81% of the segments keep a rule that limits access, and 16% keep a 15 mph tag. | 26.7 km | Both leave the deciding run on these streets, in both graphs. |
| L4 | Protected lanes without a year; protected lanes that only OpenStreetMap shows; separately mapped cycleways beside removed lanes | 3.8 km (0.7); none (2.2); 1.9 km (1.9) | All three leave the deciding run. |
| L5 | Pedestrian signals that the city lists as pending or future now read as "missing", and nothing else does. | 44 of 1,210 signals | They read as "none", because the signal was not there yet. |
| L6 | The gaps themselves. A primary street with no posted tag and a class-median speed is a marked street in 27% of cases (13%), against 4% of all segments. | — | Accept it, and state it as a limit. Removing the marks of missing values from every street would cost far more information. |
| L7 | Values dated 2026 stay under the December 12 time rule (Q5). A 2026 lane or repaving may answer crashes of 2024-2025. | 0.9 km of lanes; 53.7 km of pavement scores | They leave every run. This changes Q5 for these two inputs. |

### 1.2 Low and the Common Graph

Low also holds links that the Common graph lacks: 3.3% of its links from buildings to transit stops, and 40% of its links from buildings to sidewalks (24,564 of 61,357 in draw 1). A building links to the nearest sidewalk that remains, so thinning changes the link. The build chat recommends keeping them, because a city with fewer mapped sidewalks would hold the same kind of link. **This is decision L8.**

**Still to confirm from a primary source:** the date from which AB 43 let cities lower limits, and the list of the city's quick-build projects.

## 2. The Origin of the Kerb Tags (A1)

**Finding.** San Francisco's kerb tags look like the work of many mappers over several years, from surveys and images. The build chat found no sign of one bulk import.

- The extract holds 11,706 features with a kerb tag. Of these, 9,432 are lowered, 1,622 flush and 312 raised. Only two carry a source tag.
- The build chat drew 400 kerb points at random (fixed seed) and read the edit record behind the current version of each one. They come from 318 separate edits, dated 2019 to 2026. One point comes from an edit of more than 2,000 changes.
- The mappers name surveys, aerial images, street-level images and local knowledge as sources. Some edits belong to organized mapping by Mapbox and Uber.

**Two limits.**
- The record shows only the last edit of each point, not who first drew it.
- Several edits list a loaded data file beside the images. The build chat does not know what was in those files, and city data is possible.

**Consequence for A1.** The kerb tags are mostly independent of the city's curb-ramp inventory, as far as this check can show. The "a crossing implies a ramp" baseline is not scored yet. A1 itself stays deferred (N4).

---
*Synapse Partners, LLC — Confidential and Proprietary*
