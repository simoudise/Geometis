# Crash-Following Inputs and the Origin of the Kerb Tags (Draft 1, December 27, 2026)

INTERNAL. Build chat. This note covers tasks 5 and 10 of the build prompt. The counts come from status jobs s680 and s681 and use public data only. No outcome was read. No independent agent has checked this note yet.

## 1. Crash-Following Inputs

N7 (register v61) says the run without crash-following inputs decides. The build chat looked for an installation date and a reason for each input that N7 or the design names.

| Input | Date in the graph | Reason in the graph | What the full graph holds |
|---|---|---|---|
| Countermeasures | Yes, for the 3,914 kept (seven carry a placeholder date) | No | 3,914 installed before 2024 |
| Speed limits lowered under AB 43 | Yes, the year of the city's change | No | 82.8 km at 20 mph: 0.3 km dated 2019, 33.2 km dated 2021, 42.0 km dated 2022 and 7.3 km dated 2023 |
| Quick-build bike lanes | Yes, the install year | No | 5.1 km of streets with a protected lane (class IV) dated 2019 to 2023 |
| Signals warranted by crashes | Yes | No | None can be identified (docs/rule-inputs-low-2026-12-27.md, section 1.1) |

**No source in the graph gives a reason**, so the build chat cannot tell a street that was slowed because of crashes from one that was slowed for another cause. It can only mark candidates by type and date.

**Proposal for the deciding run (for Evangelos).** These inputs leave the deciding run in the full graph, and the other run keeps them:
1. every countermeasure (the loader already does this);
2. every city speed limit of 20 mph, whatever its year, because the city lowers limits for safety and the graph cannot separate the cases;
3. the protected lanes installed from 2019 on.

**Low is affected too.** Low holds no city data, but OpenStreetMap carries speed and cycleway tags for some of the same streets, without a date or a reason. The build chat has not counted them. If Evangelos accepts the proposal, the same segments should lose those tags in both graphs, so that the two graphs are treated alike.

**Still to confirm from a primary source:** the date from which AB 43 let cities lower limits, and the list of the city's quick-build projects. The web tools were not available when this note was written.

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
