# Common-source inventory for the eight graded cities (build step 2), December 12-13, 2026

INTERNAL. Draft for Evangelos's approval. Nothing has been built. Revised December 15, 2026: city datasets now leave by the one-adapter condition of your common-source rule rather than by catalog absence; the Riverside entries are corrected; the transit reference day and the elevation, canopy and lidar questions are settled by your existing rules (section 6). The inventory records, for every source the San Francisco GKG uses, whether it exists in each graded city (Kansas City, Pittsburgh, Seattle, Portland, Sacramento, Oakland, Fresno, Riverside) and how complete it is. Existence alone does not qualify a source.

**Method.**
- **City limits:** TIGER 2024 place polygons for the eight cities and San Francisco.
- **Mac mini jobs:**
  - 501 downloaded Geofabrik OpenStreetMap extracts and cut each city out.
  - 503 measured OpenStreetMap tag coverage.
  - 504 checked lidar, 1 m elevation models and weather stations.
  - 505 measured Overture coverage, from the release the GKG uses (2026-10-21.0).
  - 502 and 506 searched city data catalogs.
  - s489 read the date range of Fresno's transit feed.
- **Catalog searches:** the Socrata catalogs of Kansas City and Oakland refused the Mac mini (HTTP 403), and the WPRDC portal refuses automated reads. For these, the DCAT catalogs of Pittsburgh, Portland, Sacramento and Seattle, the Socrata catalog read through a web fetch, and web searches filled the gaps.
- **Counting rule:** every count below comes from public data. The definitions in each script's docstring were fixed before any city result was read. The scripts are in 07-gkg-builder/spectra/common/.

**Rule used for "common".** A source is common when all eight cities have it, with coverage that can be measured in each. A city-specific source fails as soon as one city lacks it. Each failing source names the city that lacks it and the evidence. Where the evidence is "not found in the catalogs searched", the table says so, because a missed dataset can exist.

## 1. National and global sources

| Source (San Francisco GKG use) | All eight? | Completeness in the eight cities |
|---|---|---|
| Overture Maps 2026-10-21.0: roads, connectors, places, buildings | Yes | Global product; coverage of its attributes varies (section 3) |
| OpenStreetMap (Geofabrik extracts) | Yes | Network everywhere; tag coverage varies widely (section 2) |
| TIGER/Line 2024 tracts, places, blocks; Census 2020 block populations | Yes | National, complete |
| ACS 5-year 2020-2024 tract tables | Yes | National, complete (income, car ownership and mode share are tasks and enter no model) |
| LEHD LODES 2024 jobs | Yes | National, complete (jobs are a task) |
| GTFS transit timetables | Yes | Ten current static feeds in the Mobility Database serve the eight cities: Kansas City (KCATA), Pittsburgh (Port Authority), Seattle (King County Metro, Sound Transit), Portland (TriMet), Sacramento (SacRT), Oakland (AC Transit, BART), Fresno (FAX), Riverside (Riverside Transit Agency). Job 507 read each feed's service dates on December 15, 2026: all ten run service on every Wednesday from December 2 to December 30, 2026. Job 508 kept copies of the ten files with SHA-256 checksums (~/geometis-data/gkg/public/2026-12-15-gtfs-graded) |
| NOAA GHCNh hourly weather | Yes | A station within 6 km of each city center (Fresno 5.5 km, Kansas City about 3 km, Oakland 4.5 km, Pittsburgh 2.3 km, Portland 1.4 km, Riverside 4.1 km, Sacramento 3.1 km, Seattle 1.9 km). Whether each station still reports is checked at build time; San Francisco's downtown station stopped in August 2024 |
| USGS 3DEP lidar point clouds (shade, slope) | Yes | Share of the city's bounding box covered: Fresno 100%, Kansas City 100%, Oakland 86%, Pittsburgh 100%, Portland 86%, Riverside 100%, Sacramento 99%, Seattle 100%. Vintages run from 2012 to 2023 and differ by city; the bounding box includes water, which lowers the share |
| USGS 3DEP 1 m elevation model (grade) | Not established | The National Map query returned tiles for Fresno, Kansas City and Portland only, and none for San Francisco, although the San Francisco GKG uses the 1 m model CA_SanFrancisco_B23. The query is unreliable; the lidar point clouds above can produce the same elevation surface |
| Meta and WRI canopy height (shade) | Yes | The San Francisco GKG uses the California v5 product; the global v6 product covers all eight cities |
| BTS National Transportation Noise Map, road noise 2022 | Yes | Covers the contiguous United States |
| HPMS 2024 traffic volume | Yes | A task; enters no model |
| TIMS crash records | California cities only | Labels, not inputs. Kansas City, Pittsburgh, Seattle and Portland need their state crash files when the transfer evaluation starts |

## 2. OpenStreetMap coverage

Each share is road length carrying the tag, divided by road length. Job 503 measured them on December 12, 2026.

| Measure | Kansas City | Pittsburgh | Seattle | Portland | Sacramento | Oakland | Fresno | Riverside | Lowest of the eight | San Francisco |
|---|---|---|---|---|---|---|---|---|---|---|
| Road km (motorway to living street, no service roads) | 5,656 | 1,882 | 3,096 | 3,865 | 3,059 | 1,810 | 3,979 | 1,813 | 1,810 | 1,910 |
| Road length with a speed-limit tag (maxspeed) | 31% | 30% | 98% | 94% | 23% | 21% | 11% | 37% | 11% | 34% |
| Road length with a lanes tag | 29% | 43% | 76% | 49% | 25% | 41% | 20% | 33% | 20% | 48% |
| Road length with a surface tag | 23% | 46% | 60% | 49% | 33% | 43% | 20% | 47% | 20% | 60% |
| Road length with a oneway tag | 30% | 29% | 19% | 17% | 29% | 32% | 28% | 25% | 17% | 39% |
| Road length with a sidewalk tag on the road | 9% | 47% | 75% | 94% | 12% | 50% | 5% | 20% | 5% | 62% |
| Road length with a cycleway tag | 3% | 9% | 25% | 20% | 20% | 22% | 11% | 23% | 3% | 38% |
| Road length with a lit tag | 6% | 5% | 21% | 7% | 2% | 6% | 0% | 1% | 0% | 39% |
| Mapped sidewalk ways, km per road km (both sides mapped is about 2) | 0.55 | 0.59 | 1.18 | 0.14 | 0.37 | 0.18 | 0.15 | 0.30 | 0.14 | 0.94 |
| Crossings per road km | 6.41 | 11.58 | 25.64 | 7.65 | 5.54 | 7.26 | 2.34 | 3.59 | 2.34 | 19.59 |
| Kerb points per road km | 0.60 | 2.78 | 18.68 | 1.29 | 1.22 | 2.78 | 0.13 | 0.70 | 0.13 | 10.76 |
| Benches and picnic tables per land km² | 2.52 | 5.63 | 19.52 | 5.95 | 1.87 | 4.28 | 0.34 | 2.07 | 0.34 | 33.38 |
| Building entrances per land km² | 1.30 | 3.82 | 14.85 | 3.35 | 1.76 | 1.06 | 0.20 | 0.65 | 0.20 | 15.29 |
| Traffic-signal nodes | 1,257 | 958 | 1,443 | 1,938 | 1,538 | 1,203 | 1,331 | 998 | 958 | 2,223 |

San Francisco ranks near the top on most tags. Seattle and Portland tag speed limits and sidewalks almost everywhere. Fresno and Kansas City carry the sparsest tags: Fresno tags speed limits on 11 percent of road length and sidewalks on 5 percent, and maps 0.13 kerb points per road km against San Francisco's 10.76.

## 3. Overture coverage

| Measure | Kansas City | Pittsburgh | Seattle | Portland | Sacramento | Oakland | Fresno | Riverside | Lowest of the eight | San Francisco |
|---|---|---|---|---|---|---|---|---|---|---|
| Road km (all Overture road classes) | 13,004 | 4,468 | 9,806 | 7,739 | 6,730 | 3,510 | 6,657 | 4,269 | 3,510 | 4,562 |
| Road length with a speed limit | 14% | 13% | 35% | 48% | 11% | 12% | 6% | 17% | 6% | 15% |
| Road length with a surface | 21% | 37% | 70% | 42% | 25% | 36% | 15% | 42% | 15% | 54% |
| Buildings | 192,496 | 115,906 | 300,256 | 255,129 | 169,255 | 141,402 | 165,970 | 105,065 | 105,065 | 162,863 |
| Buildings with a height | 76% | 44% | 67% | 89% | 86% | 65% | 84% | 94% | 44% | 96% |
| Buildings with a floor count | 2% | 2% | 2% | 81% | 0% | 1% | 1% | 51% | 0% | 2% |
| Places | 31,097 | 24,021 | 57,529 | 50,564 | 29,383 | 22,537 | 26,694 | 17,402 | 17,402 | 75,134 |
| Places with confidence ≥ 0.5 | 90% | 91% | 91% | 91% | 90% | 90% | 91% | 91% | 90% | 90% |
| Places with a brand | 52% | 45% | 39% | 49% | 49% | 48% | 53% | 49% | 39% | 38% |

Overture attributes follow the same pattern. Floor counts are present only in Portland (81%) and Riverside (51%); San Francisco carries them on 2% of buildings.

## 4. City-specific sources (the DataSF group and other city feeds)

**These sources leave by your common-source rule, not by absence.** R-CS counts a source as shared only when one builder adapter maps it, with no manual step, in all eight cities. Each city publishes its speed limits, signals, 311 requests, police incidents, curb rules and similar records in its own dataset, with its own fields and codes. No single adapter can read eight different city schemas without a manual mapping step for each city. So every city-specific source leaves the common set, whether or not all eight cities publish one.

The table below records what the searches found, for reference only. Entries marked "found" were seen in a city catalog. Blank cells are unverified: the catalogs of Kansas City and Oakland refused full reads, and the WPRDC portal (Pittsburgh) refuses automated reads, so a dataset may exist where the table shows none. One earlier entry was wrong. Riverside has speed limits in the county's TLMA street layer, and the City of Riverside publishes a speed-bump layer.

| San Francisco source | Found in (partial search) |
|---|---|
| Posted speed limits per segment (DataSF) | Portland, Seattle, Riverside (county TLMA street layer) |
| Traffic signals (DataSF) | Pittsburgh (2022), Portland, Seattle, Sacramento |
| Bike network (SFMTA) | Pittsburgh (BikePGH files), Portland, Seattle, Sacramento; Fresno publishes its bikeways in a plan document |
| 311 requests with locations | Kansas City, Pittsburgh, Sacramento; Riverside publishes counts of the top request types without locations |
| Police incident reports | Kansas City, Pittsburgh, Sacramento, Portland, Oakland (last 90 days); Fresno publishes monthly crime statistics |
| Traffic calming | Portland, Seattle, Pittsburgh (speed humps, not updated since 2021), Riverside (speed bumps) |
| Curb ramps, sidewalks | Portland, Seattle |
| Parking meters, curb rules | Portland, Seattle, Pittsburgh (meter areas) |
| Taxi trips, SFMTA Digital Curb, 511 feed, MTC Priority Development Areas | San Francisco only, or the Bay Area only |

The OpenStreetMap equivalents of several of these sources exist in every city through one adapter, at the coverage shown in section 2: signal nodes, cycleway tags, speed-limit tags, kerbs, crossings and benches.

## 5. Proposed common-source set

1. **Overture 2026-10-21.0:** roads and connectors, places and buildings, with their attributes.
2. **OpenStreetMap:** pedestrian ways, crossings, signals, kerbs, benches, entrances and the road tags of section 2.
3. **TIGER 2024 and Census 2020:** tracts, places, blocks and block populations.
4. **ACS 2020-2024:** population and households only; the task variables stay out.
5. **GTFS timetables:** San Francisco's feeds and the eight cities' feeds, all read on one reference day, Wednesday, December 9, 2026 (section 6).
6. **NOAA GHCNh hourly weather.**
7. **USGS 3DEP lidar point clouds,** which also supply elevation and grade (section 6).
8. **Meta and WRI canopy height:** the global v6 product (section 6).
9. **BTS road noise 2022.**
10. **Values computed from these sources:** walking and driving distances (OSRM and r5py on OpenStreetMap and GTFS), walksheds, slope, shade and noise exposure, and level of traffic stress computed from OpenStreetMap speed, lanes and cycleway tags only.

The Common Data Model graph leaves out:
- every DataSF dataset, the Digital Curb, the taxi flows, the 511 feed and the MTC areas;
- the comfort values that use DataSF curb ramps or sidewalk widths;
- the San Francisco neighborhoods and supervisor districts.

It also leaves out everything the Teacher Model already excludes: crash data, task data, fingerprints and AlphaEarth.

## 6. Alignment with the approved common-source rule (R-CS)

You approved R-CS on December 12, in docs/three-model-evaluation-rules-2026-12-12.md. This section applies it to the inventory.

- **One adapter, no manual step.** Each source in section 5 has one national or global format: Overture, OpenStreetMap, TIGER and ACS, GTFS, GHCNh, 3DEP EPT, the canopy tiles and the BTS raster. So one builder adapter per source serves all nine cities.
- **Categories present in all eight.** The builder will keep only the categories that appear in every graded city. Examples are Overture place categories, OpenStreetMap highway and crossing values, and GHCNh variables. It will cut San Francisco's copy to that subset and report what the cut removes. The check runs when the San Francisco common-source graph is built (step 3).
- **Overlapping years.**
  - Overture and OpenStreetMap are current snapshots in all nine cities.
  - ACS 2020-2024 and TIGER 2024 are national.
  - Lidar vintages run from 2012 to 2023. On December 12 you agreed (Q7) that the 2023 lidar is a snapshot kept whole under your November 23 rule, so the same rule applies to every city's survey.
  - GTFS: all ten graded-city feeds run service on every Wednesday in December 2026 (job 507). The common-source graph reads every feed on Wednesday, December 9, 2026, one week after the week of Thanksgiving (November 26) and two weeks before the year-end holidays, when agencies run reduced schedules. The step-3 build checks that San Francisco's own current feeds also run service that day.
- **Derived items (Tier D) need approval one by one (C6).**
  1. Network distances and nearest-stop distances, from OSRM and r5py on OpenStreetMap and GTFS.
  2. Stop walksheds.
  3. Slope and grade, from lidar.
  4. Shade, from lidar and canopy.
  5. Road-noise exposure, from the BTS raster.
  6. Level of traffic stress, from OpenStreetMap speed, lanes and cycleway tags only.
  
  The builder's geometric relations (near, within, touches and so on) are builder rules, not Tier D values, and follow the full GKG's rules unchanged.
- **One product for all eight.** R-CS needs one adapter for every city, so the common-source graph uses the global canopy product (v6) instead of the California-only v5. It computes elevation and grade from the lidar point clouds, because the 1 m elevation-model query could not show coverage in every city.
- **Tier S stays out.**
- **Crash records in at least three of the eight cities, for the fingerprint-distance test.**
  - Sacramento, Oakland, Fresno and Riverside are covered by TIMS (SWITRS), the source the San Francisco labels come from, with the same fields. So four cities qualify on the same source.
  - Seattle publishes SDOT Collisions (All Years), found in its catalog.
  - Kansas City, Pittsburgh and Portland were not checked; their state crash files are the likely source.

## 7. Decisions for Evangelos

Decided by Evangelos, December 16, 2026: C1 approved; C2 option (a), keep every attribute and mask San Francisco's attributes in training at the rate the weakest graded city lacks them (v20 M11); C6 all six derived items approved.

- **C1.** Approve the common-source set in section 5. The set rests on one reading of your common-source rule: a city's own dataset needs its own adapter, so city datasets leave (section 4). If you read the rule differently, the set changes.
- **C2. Sparse attributes.** OpenStreetMap and Overture attributes exist in every city, but their coverage in the weakest city ranges from 0% (lit) to 20% (lanes, surface), against 34-62% in San Francisco. A Common Data Model trained on San Francisco's tags would then meet mostly empty tags in Fresno. Three options:
  - (a) Keep every attribute, and train with missing-source augmentation (v20 M11): during training, mask each attribute in San Francisco at the rate the weakest graded city lacks it. Nothing is dropped. This is the recommended option.
  - (b) Keep only attributes whose coverage in the weakest city reaches a threshold you set (for example 20%).
  - (c) Keep every attribute as San Francisco has it, with no masking.
- **C6. Derived items.** Your common-source rule requires each derived (Tier D) item to be listed and approved. Approve or reject each of the six items in section 6.

C3, C4 and C5 of the December 12 draft are no longer questions: section 6 shows how your existing rules settle them.

## Sources

- Mobility Database feed catalog (feeds_v2.csv, downloaded December 12, 2026) and FAX latest.zip (mdb-90).
- City of Pittsburgh: Signalized Intersections and 311 Data, via data.gov's WPRDC harvest; WPRDC transportation group pages.
- Kansas City Socrata catalog (data.kcmo.org): 311 Call Center Reported Issues, KCPD Crime Data 2024 and 2025.
- Engage Riverside dataset list (riversideca.gov/data); Fresno Police Department's Monthly Crime Statistics page (fresno.gov).
- Portland Police Bureau, reported crime open data (portland.gov/police/open-data); Oakland open data portal (data.oaklandca.gov, CrimeWatch past 90 days).
- DCAT catalogs of Pittsburgh, Portland, Sacramento and Seattle (job 502).
- Riverside highways layer built from the county's TLMA streets, with a speed-limit field: services1.arcgis.com/pWmBUdSlVpXStHU6/ArcGIS/rest/services/Riverside_Ward_2_WFL1/FeatureServer; City of Riverside Speed Bumps layer: services.arcgis.com/Fu2oOWg1Aw7azh41/ArcGIS/rest/services/Speed_Bumps/FeatureServer/0.
- Mobility Database latest feeds read by job 507 (gtfs_dates.py) and kept by job 508 (MANIFEST.tsv with SHA-256).
- USGS 3DEP lidar index (usgs-lidar-public resources.geojson); The National Map 1 m DEM query; NOAA GHCNh station list; Meta and WRI canopy height listing (dataforgood-fb-data forests/v1).

---
*Synapse Partners, LLC — Confidential and Proprietary*
