# San Francisco common-source graph: build plan (plan step 1), December 16, 2026

INTERNAL. Build chat. This plan applies decisions already made (decision register version 5, sections 4 and 5). It changes no rule, exclusion or threshold. Where it reads a decision rather than quoting one, it says "inference".

## 1. Where the graph is built

- **Separate database.** The Common Data Model's graph is built in a separate PostgreSQL database, `geometis_common`, on the Mac mini. The builder reads its connection from the environment variable GEOMETIS_PG_DSN, so the same code runs against the new database, and the full GKG in database `geometis` cannot be touched.
- **Same pinned inputs as the full GKG:**
  - Overture release 2026-10-21.0;
  - the OpenStreetMap norcal extract of 2026-10-21;
  - TIGER 2024 and ACS 2020-2024;
  - ontology release 2026-12-09 (UKO 15.16.1, TKO 8.7.3, MLO 1.12.0, REO 1.8.17, FKO 1.2.16), the release pinned in gkg/config.py;
  - the URN registry and the San Francisco geofence record, copied read-only from `geometis`.

  Because these inputs match, road segments and intersections come from the same Overture pieces in both graphs. Distillation matches road segments by the Overture piece key (GERS id plus split fractions) and intersections by their Overture connector id. Both keys are identical in the two builds whether or not the URNs agree. The step 1 report gives the share of matched entities.
- **Geofence:** us-ca-san-francisco only. Contra Costa is not built.

## 2. What runs, step by step

| Builder step | Common-source graph | Reason |
|---|---|---|
| Stage 1 roads, pedestrian network, rail (Overture) | runs unchanged | C1 (Overture) |
| Stage 1 elevation (3DEP 1/3 arc-second, about 10 m, national seamless DEM) | runs unchanged | National product; covers all eight cities |
| Stage 2 tracts and ACS | runs unchanged; task variables leave at export | C1 (TIGER/Census, ACS non-task) |
| Stage 3 buildings, places (Overture) | runs unchanged | C1 |
| Stage 3 transit (GTFS, Mobility Database) | runs with reference day 2026-12-09, passed through the environment | C5 (inference from existing rules, register section 5) |
| Stage 4 crashes (TIMS) | does not run in `geometis_common`; crash labels come from `geometis` by URN | Labels are task data and enter no model; one label set serves all three models |
| Stage 5 speed limits | posted speed only (Overture/OpenStreetMap maxspeed); the California statutory and class-median fallbacks do not run | Statutory limits are state law, so no single adapter serves all eight cities (R-CS). The class-median fallback is a derived (Tier D) value that is not among the six approved in C6 (see section 4) |
| Stage 6 street pattern | not needed | Writes only to the build record, not to the graph |
| relations/build.py | runs with a common-source switch: the aux step skips SF neighborhoods, supervisor districts, MTC Priority Development Areas, the High Injury Network, the Bay Wheels stations and system, and the DataSF, MTC and GBFS data-source rows. Steps tims, crashtype and hpms do not run | C1 leaves out every DataSF dataset and the MTC areas; Bay Wheels is a task (Q8); crash and HPMS data are labels |
| Weather (GHCNh) | runs unchanged | C1 |
| Comfort | lidar shade with global canopy v6 (instead of California v5); slope from the lidar point clouds (instead of the 1 m DEM); BTS road noise; OpenStreetMap seating and entrances. DataSF curb ramps and sidewalk widths do not run | C1, C3 (inference from existing rules), C6 items 3-5 |
| Level of traffic stress | from OpenStreetMap speed, lanes and cycleway tags only | C6 item 6 |
| Place statistics | population, households and land area; job, income, car-ownership, mode-share and jobs-reachable variables do not run | Task rule; C1 (ACS non-task) |
| Everything else (city data, curbs, Digital Curb, incident counts, AV reports, CPUC, taxi, Bay Wheels flows, 511, fingerprints, AlphaEarth) | does not run | C1; Q8; Q9; fingerprint rule; Q2 |

C2 (masking at the weakest city's missing rate) acts at training time, not in the build. The build records each attribute's missing rate in San Francisco, and the export manifest carries the weakest-city rates from job 503.

## 3. Code changes

- **One switch:** an environment variable GEOMETIS_SOURCE_SET=common. Its default value, full, leaves the full GKG's behavior unchanged.
- **Where the switch acts:** stage 5 (fallbacks), the aux step in relations/build.py, comfort.py (canopy product, slope source, DataSF inputs) and stats_build.py (variables).
- **Check:** each change is checked by running the full mode on the existing database's code path, read-only (a dry run that prints the SQL it would run), before the common build runs.

## 4. Open for Evangelos (asked in the step 1 report)

- **The class-median speed fallback is a derived (Tier D) value missing from the six approved in C6.** The December 13 inventory did not list it, so R-CS requires his approval or rejection. Until he answers, the common-source graph stores posted speed only. The fallback can be added later without a rebuild, because it is computed from the stored posted values.

## 5. What the step 1 report records, per source

Entity and edge counts per source and per relation, compared with the full GKG. Also attribute missing rates, and anything an adapter could not do as the rules say.
