# Teacher Model export specification (decision D0), December 12, 2026

INTERNAL. Approved by Evangelos on December 12, 2026 (section 0). Revised December 17, 2026 for Evangelos's decisions on the verification chat's export check (register version 12: Digital Curb policies exempt from the time rule, section 5; wording of relations 87, 111 and 120 and of Q1, Q2 and Q7). First exported December 17, 2026 by job 527 (07-gkg-builder/spectra/export_graph.py; manifests work/spectra/export-manifest-{teacher,common}-2026-12-17.json on the Mac mini). Two December 12 statements are corrected on December 17 (distance count; curb policy start years). Job 500 (read-only inventory, 18:44-18:45 UTC) supplied every count below; its output is work/spectra/inventory-2026-12-12.json on the Mac mini, and the code is 07-gkg-builder/spectra/export_inventory.py.

## 0. Decisions (Evangelos, December 12, 2026, 11:25 Pacific): APPROVED with these answers

- Q1 yes: the fingerprint rule removes the fingerprints, factor values, reference set and fingerprint distances; the City and the 261 tracts stay.
- Q2 OK: AlphaEarth (552,861 embeddings; relations 102-104) is excluded from the Teacher Model, because it is a comparison set.
- Q3 task: the 205,950 Bay Wheels flows are a task and leave every model.
- Q4 follow the rule: HPMS volume is a task and leaves every model; the v21 megapatch records the departure from v20 M7a.
- Q5 "we predict the last 2 years we have": TIMS holds complete years through 2025 (2026 ends June 30), so the outcome window is 2024-01-01 to 2025-12-31, the last two complete years (the test plan does not use partial years). Values dated inside the window leave. Values dated after the window stay under the decided rule; Evangelos did not add a rule for them.
- Q6 agreed: one Teacher Model leaves out the data of every task at once.
- Recorded by the architecture chat (docs/HANDOFF.md, December 12, 17:15 Pacific; docs/three-model-evaluation-rules-2026-12-12.md), as decided by Evangelos after D0-D6: police, call and citation counts (the 1,579,696 reo:incident_count values) enter no model, following his rule of November 22, 2026 that dangerous-driving enforcement is never an input to crash prediction. This removes them from the Teacher Model. Whether the 1,061,584 311 request counts and the 4,714 red-light and speed camera counts also leave is OPEN.
- Decided by Evangelos, December 16, 2026: Q8, Bay Wheels flows are a task (confirming his December 12 answer); Q9, the 311 counts and the 2026 camera counts enter no model, so every 311 and camera count stays out. The next bullet records the conflict as it stood before this decision.
- RESOLVED (formerly OPEN): the architecture chat records Bay Wheels flows as a function-view input; Evangelos answered Q3 in this chat with "task". Section 7 asks him which answer stands. Until he answers, the Bay Wheels flows are marked "excluded (task), pending".
- Q7 agree: the November 23 rule ("kept by name") also covers the Overture and OpenStreetMap base map, the 2023 lidar, the 2022 noise, the ACS 2020-2024 tables and the undated city inventories.

Consequences of the window for the dated sources (corrected December 15): police, call and citation counts leave entirely (decision recorded below); 311 counts of 2024-2025 leave (2018-2023 and 2026 stay, Q9); weather values of 2024-2025 leave (2023-12-31 and 2026 stay); taxi flows (June 2023 to May 2024) overlap the window and leave whole; camera counts are monthly, so their 2024-2025 months leave and their 2026 months stay (job s490; Q9); work zones, countermeasures, city speed-limit changes, pavement surveys, bikeway installs and curb policies leave when their date falls in 2024-2025. The export reports the exact counts the time rule removes.

## 1. What the Teacher Model reads

The Teacher Model reads the San Francisco geofence (us-ca-san-francisco) of the GKG: 8,241,147 entities in 203 classes, 86,381,732 edges in 134 relations with data, and 26,989,639 distance measurements (relation 74, kept in their own table). The Contra Costa rows in the same database are not part of the San Francisco GKG, and this specification does not list them.

Four rules and two later decisions remove content. Evangelos made each of them:

1. **Fingerprint rule** (Evangelos, December 12): the city fingerprint, the tract fingerprints, their factor values, the reference set and the fingerprint distances stay out. The City and the census tracts themselves stay in (Q1, decided December 12).
2. **Crash rule** (crash task): crash records (TIMS, NHTSA, DMV), every relation the catalogue marks crash-derived, the intersection risk profiles, the High Injury Network, the CPUC collision counts, and every edge that touches one of these entities. This is the rule of the existing view gkg.edge_for_crash_prediction.
3. **Task rule** (D2, approved December 12): a task's data never enters any model. The approved task suite holds injury crashes, HPMS volume, held-back tract attributes (jobs, income, car ownership, mode share) observed transit running times and Bay Wheels flows (Q8, decided December 16). Values computed from task data leave with it (for example, jobs reachable, which the builder computed from LODES jobs).
4. **Time rule** (next-tasks item 7): values dated inside the outcome window leave. The window is January 1, 2024 to December 31, 2025 (Q5, decided December 12). Section 5 lists every dated source.
5. **AlphaEarth decision** (Q2, December 12): AlphaEarth embeddings stay out, because AlphaEarth is a comparison set.
6. **Incident-count decisions** (December 12 and 16): police, call, citation, 311 and camera counts enter no model.

Nothing else is dropped, merged or summarized. Every remaining value entity (each comfort observation, curb zone and rule, and weather value) stays a node of its own with its edges.

Two kinds of content are present but not read by the Teacher Model, because of design choices Evangelos approved on December 12, not because of an exclusion:
- **Names and free text** (street names, place names, addresses, descriptions): only the text head reads text, and the approved design keeps the text head off.
- **Identifiers** (URN, GERS id, CNN, build id): the export uses them as keys to join rows and to match entities across the three models, never as features. Test 2 followed the same rule.

## 2. Totals after the decided rules

| | Entities | Edges (incl. distances) |
|---|---|---|
| San Francisco GKG | 8,241,147 | 113,371,371 |
| Removed by the crash and fingerprint rules | 90,706 | about 626,000 (576,376 plus about 50,000 edges of the CPUC counts) |
| Removed by the task rule (HPMS, running times, task tract variables) | 100,713 | about 497,000 |
| AlphaEarth (excluded, Q2) | 552,865 | 2,211,444 |
| Subtotal after the rules above | about 7.50 million | about 110.1 million |
| Police, call, citation, 311 and camera counts (decisions of December 12 and 16, 2026) | 2,645,994 | about 15.87 million |
| Taxi flows (time rule: the June 2023-May 2024 period overlaps the window) and Bay Wheels flows (task, Q8) | 424,303 | 1,697,212 |
| **Teacher Model, before the remaining time-rule removals** | **about 4.43 million** | **about 92.5 million** |

The remaining time-rule removals (work zones, countermeasures, city attribute changes and curb policies dated in 2024-2025, and the 2024-2025 weather values) are counted by the export itself.

The time rule removes more once Q5 fixes the window; section 5 shows which sources it touches.

## 3. Entity types

Appendix A lists all 203 classes with their counts, sources and marks. In summary:

- **Enter:** the road network (61,175 road segments, 49,521 intersection nodes, 1,658 rail segments), the pedestrian network (60,202 nodes, 37,522 edges, 15,399 sidewalk segments, 16,081 crosswalks, 21,556 access points), 190,640 buildings, 6,528 city blocks, 78,789 places in 102 place classes, transit (3,849 stops, 170 routes, 12,733 trips, 385,120 stop times, 3,820 walksheds, fare products and calendars), parks and natural areas, administrative areas (261 tracts, 158 neighborhoods, 11 supervisor districts, 14 cities, 5 counties, 173 grid cells), curbs (390,190 curb zones, 23,603 policies, 12,979 rules, 30,480 meters), 2,520,705 comfort observations, 35,680 curb ramps, 4,007 seats, 1,817 entrances, 201,754 work zones, 5,839 countermeasures, truck restrictions, 230,962 weather values with 2 stations, 6,185 place statistics minus the task variables, and the ontology individuals that values point to (data sources, procedures, variables, categories, days of the week).
- **Excluded by the crash rule:** 41,517 crash records, 4,158 risk profiles, 1,918 High Injury Network features, 10,070 CPUC collision counts.
- **Excluded by the fingerprint rule:** 489 fingerprints, 5,268 factor values, 27,261 fingerprint distances, 1 reference set, 24 factor individuals.
- **Excluded by the task rule:** 14,612 HPMS volume observations, 77,814 running-time values and the 3,565 transit stop segments, which exist only where 511 observed runs. Among the place statistics: jobs (435), jobs reachable (723), median income and the two income bands (770), zero-vehicle share (254) and commute mode share (2,540).
- **Excluded by later decisions:** 552,861 AlphaEarth embeddings (Q2); 205,950 Bay Wheels flows (task, Q8); 2,645,994 police, call, citation, 311 and camera counts (December 12 and 16).
- **Excluded by the time rule as a whole:** 218,353 taxi flows (their single period, June 2023 to May 2024, overlaps the window).

## 4. Relations

Appendix B lists all 138 relations with their San Francisco edge counts and marks. In summary:

- **76 relations enter whole.** The largest are uko:near (33,274,567 edges), uko:hasTransitAccess (5,669,979), uko:nearTransitStop (3,071,070), uko:sharesBuildingWith (1,396,967) and uko:hasDataSource (1,012,385).
- **Relation 74, distance measurements, enters:** 26,989,639 rows (corrected December 17, 2026: the December 12 text said 27,011,639, an addition error; the breakdown in appendix B sums to 26,989,639, and job 525 counted 26,989,639) from places, stops and intersections to landmarks and districts within 2 km, each with straight and walking meters.
- **16 relations enter in part.** They follow the values they describe (hasDataSource, hasPlaceStatistic, observedProperty, valueSource, usedProcedure, travelMode, valueDerivation), or the time rule removes their 2024-2025 values (curb policies and rules, countermeasures, work zones, weather).
- **14 crash-derived relations leave** (64-66, 75-82, 96, 122, 123).
- **8 fingerprint relations leave** (88-95).
- **9 task relations leave:** HPMS 98-101 and running times 124-128.
- **3 AlphaEarth relations leave** (102-104; Q2).
- **8 relations leave with the incident counts and trip flows** (105-108, 129-132; decisions of December 12 and 16, 2026).
- **3 relations have no San Francisco edges:** 71 hasTruckParkingFacility, 72 derivedFrom and 110 curbColor (no colors, by the decision of November 30).

The categories sum to 138. (Corrected December 16, 2026: the December 12 draft said 83 relations enter whole and 21 in part, which summed to 142.)

## 5. Attributes on entities and the time rule

Appendix C lists the attribute columns and property keys and marks each one. In summary:
- **Enter:** geometry (location block and shape descriptors as v20 specifies), road class and subclass, speed limit and its source, surface, length, elevation and grade, bridge and tunnel flags, level of traffic stress with its bounds, the city speed limits, school-zone limits, pavement condition and bikeway classes, signal type, pedestrian signal, accessible pedestrian signal and red-light camera presence, building height, floors and area, place category, confidence and brand, stop departures and wheelchair boarding, tract population, households and land area, curb ramp condition fields, curb rule hours, rates and limits, work-zone purpose and vehicle impact, flow hour bands, day types and trip counts.
- **Leave:** tract median income and the income bands, zero-vehicle share (task rule), and every column of segment_crash_stats, crash_attachment and the crash records (crash rule).

These sources carry dates, so the time rule applies to them:

| Source | Dates in the graph |
|---|---|
| Incident counts (police, calls, citations) | monthly, 2018-01 to 2026-10 |
| 311 request counts | monthly, 2018-01 to 2026-10 |
| Red-light camera counts | 2024-01 to 2026-09 |
| Speed camera counts | 2025-04 to 2026-09 |
| Weather (GHCNh) | hourly, 2023-12-31 to 2026-12-05 |
| Taxi flows | June 2023 to May 2024 |
| Bay Wheels flows | October 2026 |
| Work zones | start and end date per permit |
| Countermeasures | install date (4,206 of 5,839 have one) |
| City speed limits, pavement condition, bikeways | change date, survey date and install date per segment |
| Curb policies | valid-from and valid-to dates. DataSF meter and regulation policies: the time rule applies to each policy's start date. SFMTA Digital Curb policies (19,834): EXEMPT. Every one carries the same START_DATE, 2025-01-01, with no end date, so Evangelos decided on December 17, 2026 (register version 12, decision 2) to treat that date as a dataset snapshot date, as Q7 does for dated snapshots; the policies and their curb rules enter whole. (The December 17 export, job 527, removed them under the rule as first written; the re-export keeps them.) |

Since the decisions of December 12 and 16, the incident, 311 and camera counts and all trip flows leave whole, whatever their dates; the time rule still applies to the other rows.

These sources describe the city at one date and are kept whole by the rule of November 23 ("HPMS 2024 kept by name; the same rule decides LODES 2024 and the 2024 timetables"):
- the 2024 GTFS timetables;
- the Overture 2026-10-21 base map and the OpenStreetMap extract;
- the 2023 lidar surface model;
- the 2022 road noise;
- the ACS 2020-2024 tract tables;
- the city inventories without dates (signals, curb ramps, seating).

Q7 (decided December 12) extends the rule to the sources after the timetables.

Some inputs were placed in response to crashes: red-light camera locations, speed cameras and safety countermeasures. The decided rules remove them only when they are dated inside the window. The ones dated before the window stay. This is stated so that it is not hidden; next-tasks item 7 named them, but they are not a decided exclusion.

## 6. Memory and time on the Mac mini

The Mac mini has 24 GB of memory, 8 cores and 742 GiB of free disk. The database is 28 GB.

**Memory (arithmetic from the counts, not measured):**
- **Graph structure** (revised December 16 for the decisions of that day): 92.5 million edges become 185 million directed edges for message passing. A compressed sparse row layout with 32-bit node indices, a 16-bit relation code and one 32-bit distance takes 1.9 GB. PyTorch Geometric's default 64-bit indices raise that to 2.6 GB.
- **Node features:** 4.43 million nodes at an average of 64 numbers each take 1.1 GB.
- **Training:** full-graph training does not fit. One 256-wide layer over 4.43 million nodes alone needs 4.5 GB, before gradients and before a second layer. Training must therefore sample neighborhoods in mini-batches, as Test 2 did with tiles. With sampling, the peak should stay near 8 to 12 GB. That fits in 24 GB if PostgreSQL does no heavy work at the same time.
- **Export:** the export writes one Parquet file per relation in chunks, so it never holds all 110 million edges in pandas at once. I estimate 3 to 5 GB of disk.

**Time (estimate, not measured):**
- Test 2's S-full took 74 seconds per epoch on the CPU, on a graph of about 216,000 nodes.
- This graph holds about 35 times as many nodes. Its neighborhoods are also far denser: uko:near alone gives each place, stop or intersection about 500 neighbors on average (33.3 million symmetric edges among about 132,000 such nodes).
- I expect one epoch to take one to several hours on the CPU, and one training run of 20 epochs to take one to three days.
- The design needs five seeds, several spatial folds, three models and the removal variants for H1, H3 and H4. That comes to hundreds of runs, which the Mac mini cannot finish in weeks.
- The timing run (step 5) replaces this estimate with a measured one.

**If the timing run confirms the estimate:** move training, not the graph, to Google Cloud. The data are public, which the public-data compute rule allows. The project "geometis" has one L4 GPU (24 GB) approved in us-central1. A high-memory CPU machine with 64 GB or more would also hold the whole graph in memory. The export runs on the Mac mini, because the database lives there, and the Parquet files go to a Cloud Storage bucket. Nothing is shrunk in either case.

## 7. Questions for Evangelos

Asked on December 13, 2026, and decided on December 16 (decisions recorded in section 0):

- **Q8, Bay Wheels: input or task?** DECIDED December 16, 2026: task. Two records disagree. You answered Q3 in the build chat with "task". The architecture chat recorded Bay Wheels flows as a function-view input, and v21 and the evaluation rules follow that record. Under the 2024-2025 window, the choice decides whether H1 can be tested:
  - all taxi flows (June 2023 to May 2024) overlap the window and leave whole;
  - police, call and citation counts enter no model.
  
  H1's function view then holds Bay Wheels flows (October 2026, after the window) and curb rules. If Bay Wheels is a task, the function view holds curb rules only. Curb rules are regulations, not observed activity, so H1 would test regulations, not activity.
- **Q9, 311 and camera counts.** DECIDED December 16, 2026: both enter no model, in every month. Both are monthly counts. Under the time rule, the months inside 2024-2025 leave; the other months enter unless you decide otherwise. 311 request counts: 572,426 values before 2024 and 178,552 from 2026 would enter (310,606 inside the window leave). Camera counts: 2,380 values from January to September 2026 would enter (117 red-light, 2,263 speed); the 2024-2025 months leave. Your rule of November 22 covers dangerous-driving enforcement, and gkg.edge_for_crash_prediction already removes both kinds of count. Should the remaining 311 and camera counts also stay out of every model? (v21, revised December 15, states that the window removes every camera count. That statement holds only if values dated after the window also leave, which no decision says; job s490 read the periods.)

The questions answered on December 12 follow, as asked.


1. **Q1, fingerprint entities.** This specification reads "fingerprint entities (city and tract)" as the city fingerprint and the tract fingerprints, with their factor values, reference set and distances. The City entity and the 261 tracts stay in. Is that right?
2. **Q2, AlphaEarth.** The graph holds 552,861 AlphaEarth embeddings (61,175 segments and 254 tracts, 2017-2025). AlphaEarth is also a comparison set. Proposed: exclude AlphaEarth from the Teacher Model so that the comparison stays clean. This would be a new exclusion, so it needs your approval.
3. **Q3, Bay Wheels.** The design left this open. Should the 205,950 Bay Wheels flows be an input (function view) or a task?
4. **Q4, HPMS volume.** Under D2, HPMS volume is a task, so it leaves every model. v20 (M7a) makes HPMS volume an encoder input. Proposed: follow D2, and record the change in the v21 megapatch.
5. **Q5, outcome window.** Which years do the crash labels cover? Should values dated after the window also leave, given that they come after the outcome? Two examples:
   - Crashes 2021-2025: every taxi flow, most weather values and the incident counts of 2021-2025 leave. The incident counts of 2018-2020 and of 2026 stay, along with the Bay Wheels, curb and camera data of 2026.
   - "Inputs only from before the window" with crashes 2024-2025: weather from 2024 on, the 2024-2026 counts, the cameras, Bay Wheels and the 2026 curb policies leave. Incident counts 2018-2023 and the taxi flows stay.
6. **Q6, one Teacher Model.** Proposed: train one Teacher Model that leaves out the data of every task at once, rather than one Teacher Model per task.
7. **Q7, dated snapshots.** Proposed: extend the November 23 rule ("kept by name") to the Overture and OpenStreetMap base map, the 2023 lidar, the 2022 noise, the ACS 2020-2024 tables and the undated city inventories.

## 8. Gaps found

- **Weather has no path to the streets.** The weather values link only to their two stations, and the stations have no other edge. A Teacher Model can read weather, but no message reaches a segment from it.
- **Comfort dates.** The comfort observations carry the sun-position date (2026-06-21 and 2026-12-21), not an observation date. The time rule treats them as snapshots (Q7).
- **Inventory against the handoff.** The handoff counts about 96.6 million edges for the whole database. San Francisco holds 86.4 million of them; the rest belong to Contra Costa.

## Appendix A. Entity classes (San Francisco)

| Class | Entities | Source tag(s) | Mark |
|---|---|---|---|
| reo:IncidentCount | 2,656,064 | reo:camera_count_redlight, reo:camera_count_speed, reo:cpuc_collision_count, reo:incident_count, reo:service_request_count | excluded: police, call, citation, 311 and camera counts enter no model (Evangelos, December 12 and 16, 2026); the 10,070 CPUC collision counts are crash-derived |
| uko:ComfortObservation | 2,520,705 | comfort | enters |
| mlo:Embedding | 552,861 | embedding | excluded: AlphaEarth (Q2, decided December 12) |
| tko:TripFlow | 424,303 | tko:trip_flow_baywheels, tko:trip_flow_taxi | excluded: taxi 218,353 by the time rule (their period overlaps 2024-2025); Bay Wheels 205,950 are a task (Q8) |
| uko:CurbZone | 390,190 | uko:curb_zone, uko:dc_curb_zone | enters |
| uko:StopTime | 385,120 | aux:stop_time | enters |
| uko:MeasuredValue | 230,962 | weather | enters (weather; time rule) |
| uko:WorkZone | 201,754 | uko:work_zone | enters (time rule) |
| uko:Building | 190,640 | building, place | enters |
| uko:TransitRunningTimeObservation | 77,814 | uko:transit_running_time | excluded: task (transit running times) |
| uko:RoadSegment | 61,175 | road_segment | enters |
| uko:PedestrianNetworkNode | 60,202 | pedestrian_node | enters |
| uko:IntersectionNode | 49,521 | intersection_node | enters |
| reo:HistoricalIncidentRecord | 41,517 | reo:av_crash_report, reo:av_crash_report_dmv, tims_crash | excluded: crash rule |
| uko:PedestrianNetworkEdge | 37,522 | pedestrian_edge | enters |
| uko:CurbRamp | 35,680 | comfort | enters |
| uko:ParkingMeter | 30,480 | uko:parking_meter | enters |
| uko:FingerprintDistance | 27,261 | fp:distance | excluded: fingerprint entities |
| uko:ServiceEstablishment | 25,069 | place | enters |
| uko:CurbPolicy | 23,603 | uko:curb_policy, uko:dc_curb_policy | enters (time rule) |
| uko:AccessPoint | 21,556 | access_point | enters |
| uko:Crosswalk | 16,081 | pedestrian_edge | enters |
| uko:SidewalkSegment | 15,399 | pedestrian_edge | enters |
| uko:TrafficVolumeObservation | 14,612 | hpms_volume | excluded: task (HPMS volume); see Q4 |
| uko:CurbRule | 12,979 | uko:curb_rule, uko:dc_curb_rule | enters with its policy |
| uko:TransitTrip | 12,733 | aux:trip | enters |
| uko:PointOfInterest | 9,745 | place | enters |
| uko:CityBlock | 6,528 | aux:city_block | enters |
| uko:TruckRouteDesignation | 6,391 | aux:truck_constraint | enters |
| uko:PlaceStatistic | 6,185 | stat:commute, stat:curbs, stat:curbshare, stat:lodes, stat:reach, stat:reach_city, stat:tract | enters, except task variables (jobs, jobs reachable, income, zero-vehicle share, mode share) |
| uko:InstalledCountermeasure | 5,839 | uko:countermeasure | enters (time rule) |
| uko:OfficeBuilding | 5,800 | place | enters |
| uko:Restaurant | 5,391 | place | enters |
| uko:FactorValue | 5,268 | fp:city_factor_value, fp:city_factor_value_f18, fp:factor_value, fp:factor_value_v2 | excluded: fingerprint entities |
| uko:Clinic | 4,804 | place | enters |
| uko:IntersectionRiskProfile | 4,158 | aux:risk_profile | excluded: crash rule |
| uko:Seating | 4,007 | comfort | enters |
| uko:WalkShedArea | 3,820 | walkshed_area | enters |
| uko:TransitStopSegment | 3,565 | uko:transit_stop_segment | excluded: task (transit running times) |
| uko:BusStop | 3,339 | transit_stop | enters |
| uko:FareProduct | 2,585 | aux:fare_product | enters |
| uko:SpecialtyStore | 2,386 | place | enters |
| uko:HealthcareFacility | 2,354 | place | enters |
| uko:Trail | 1,978 | pedestrian_edge | enters |
| uko:HighInjuryNetwork | 1,918 | aux:hin_feature, aux:hin_network | excluded: crash rule |
| uko:ClothingStore | 1,881 | place | enters |
| uko:BuildingEntrance | 1,817 | comfort | enters |
| uko:RegulatoryRoutingConstraint | 1,723 | aux:truck_constraint | enters |
| uko:Garden | 1,677 | aux:common_space, place | enters |
| uko:ParkingLot | 1,665 | aux:parking, place | enters |
| uko:RailSegment | 1,658 | rail_segment | enters |
| uko:Organization | 1,618 | aux:organization | enters |
| uko:SportsFacility | 1,584 | place | enters |
| uko:Cycleway | 1,502 | pedestrian_edge | enters |
| uko:FoodEstablishment | 1,409 | place | enters |
| uko:EducationalFacility | 1,313 | place | enters |
| uko:EntertainmentVenue | 1,258 | place | enters |
| uko:RetailEstablishment | 1,200 | place | enters |
| uko:Park | 1,022 | aux:common_space, place | enters |
| uko:Bar | 952 | place | enters |
| uko:ReligiousBuilding | 905 | place | enters |
| uko:HairSalon | 805 | place | enters |
| uko:DentalClinic | 803 | place | enters |
| uko:AutoRepair | 795 | place | enters |
| uko:ArtGallery | 658 | place | enters |
| uko:NaturalArea | 559 | aux:common_space, aux:natural_area | enters |
| uko:CoffeeShop | 554 | place | enters |
| uko:Hotel | 495 | place | enters |
| uko:Fingerprint | 489 | fp:city_fingerprint, fp:fingerprint, fp:fingerprint_v2 | excluded: fingerprint entities |
| uko:Cafe | 466 | place | enters |
| uko:GroceryStore | 437 | place | enters |
| uko:TransitStop | 421 | transit_stop | enters |
| uko:Accommodation | 413 | place | enters |
| uko:SharedMobilityStation | 410 | aux:gbfs_station | enters |
| uko:Playground | 401 | aux:common_space, place | enters |
| uko:GovernmentBuilding | 400 | place | enters |
| uko:Spa | 393 | place | enters |
| uko:ElectronicsStore | 371 | place | enters |
| uko:Bakery | 335 | place | enters |
| uko:ServiceException | 289 | aux:service_exception | enters |
| uko:CensusTract | 261 | census_tract | enters |
| uko:FurnitureStore | 260 | place | enters |
| uko:Preschool | 260 | place | enters |
| uko:ConvenienceStore | 216 | place | enters |
| uko:Bank | 207 | place | enters |
| uko:Museum | 199 | place | enters |
| uko:GridCell | 173 | stat:grid_cell | enters |
| uko:ElementarySchool | 173 | place | enters |
| uko:Hospital | 170 | place | enters |
| uko:ServiceArea | 170 | aux:service_area | enters |
| uko:Laundromat | 164 | place | enters |
| uko:Neighborhood | 158 | aux:neighborhood | enters |
| uko:School | 156 | place | enters |
| uko:YogaStudio | 152 | place | enters |
| uko:GasStation | 150 | place | enters |
| uko:FastFoodRestaurant | 145 | place | enters |
| uko:PediatricClinic | 137 | place | enters |
| uko:AutoDealership | 136 | place | enters |
| uko:BusRoute | 132 | transit_route | enters |
| uko:Pharmacy | 130 | place | enters |
| uko:BusStation | 128 | place | enters |
| uko:Library | 113 | place | enters |
| uko:CommunityCenter | 113 | place | enters |
| uko:Theater | 113 | place | enters |
| uko:Beach | 111 | place | enters |
| uko:ServiceCalendar | 106 | service_calendar | enters |
| uko:TrainStation | 105 | place | enters |
| uko:IceCreamShop | 100 | place | enters |
| uko:Monument | 99 | place | enters |
| uko:PostOffice | 97 | place | enters |
| uko:HardwareStore | 93 | place | enters |
| uko:DogPark | 76 | aux:common_space, place | enters |
| uko:MovieTheater | 72 | place | enters |
| uko:CoworkingSpace | 72 | place | enters |
| uko:FarmersMarket | 71 | place | enters |
| uko:HikingTrail | 68 | place | enters |
| uko:FireStation | 67 | place | enters |
| uko:DataSource | 62 | aux:data_source | enters |
| uko:ParkingGarage | 61 | place | enters |
| uko:HighSchool | 59 | place | enters |
| uko:PoliceStation | 57 | place | enters |
| uko:PrivateSchool | 56 | place | enters |
| uko:StationEntrance | 52 | transit_stop | enters |
| uko:Condominium | 51 | place | enters |
| uko:Bridge | 50 | place | enters |
| uko:ShoppingMall | 49 | place | enters |
| uko:TennisCourt | 42 | place | enters |
| uko:Resort | 40 | place | enters |
| uko:MiddleSchool | 35 | place | enters |
| uko:CarWash | 34 | place | enters |
| uko:HomeImprovementStore | 33 | place | enters |
| uko:BedAndBreakfast | 30 | place | enters |
| uko:DepartmentStore | 30 | place | enters |
| uko:SwimmingPool | 29 | place | enters |
| uko:NationalPark | 28 | place | enters |
| uko:Lake | 28 | place | enters |
| uko:Market | 28 | place | enters |
| uko:AmusementPark | 27 | place | enters |
| uko:Airport | 24 | place | enters |
| uko:FingerprintFactor | 24 | uko_individual | excluded: fingerprint entities |
| uko:StopLocation | 22 | transit_stop | enters |
| uko:Courthouse | 21 | place | enters |
| uko:AssistedLivingFacility | 20 | place | enters |
| uko:GolfCourse | 20 | place | enters |
| uko:TransitAgency | 19 | transit_agency | enters |
| uko:EstimationProcedure | 16 | reo_individual, uko_individual | enters |
| uko:InfrastructureInterventionType | 15 | uko_individual | enters |
| uko:TransitStation | 15 | transit_stop | enters |
| uko:PriorityDevelopmentArea | 15 | aux:pda | enters |
| uko:FerryRoute | 15 | transit_route | enters |
| uko:Stadium | 14 | place | enters |
| uko:City | 14 | aux:city | enters |
| reo:CurbRightOfWayViolation | 14 | reo_individual | enters |
| uko:PlaceVariable | 13 | uko_individual | enters |
| uko:TireShop | 13 | place | enters |
| uko:Zoo | 12 | place | enters |
| uko:Warehouse | 11 | place | enters |
| reo:CrashTypeGroup | 11 | reo_individual | enters |
| uko:SupervisorDistrict | 11 | aux:supervisor_district | enters |
| uko:LightRailRoute | 10 | transit_route | enters |
| uko:BowlingAlley | 10 | place | enters |
| uko:TravelMode | 10 | uko_individual | enters |
| uko:CurbUserClass | 9 | uko_individual | enters |
| uko:NatureReserve | 9 | place | enters |
| uko:OperaHouse | 9 | place | enters |
| uko:WeatherVariable | 9 | uko_individual | enters |
| uko:Aquarium | 9 | place | enters |
| uko:ComfortVariable | 8 | uko_individual | enters |
| uko:SubwayRoute | 8 | transit_route | enters |
| reo:RecordOrigin | 8 | reo_individual | enters |
| reo:WeatherCondition | 7 | reo_individual | enters |
| uko:FHWAFunctionalSystem | 7 | uko_individual | enters |
| reo:CollisionType | 7 | reo_individual | enters |
| uko:Casino | 7 | place | enters |
| uko:CityHall | 7 | place | enters |
| reo:DayOfWeek | 7 | reo_individual | enters |
| reo:CollisionCausationFactor | 6 | reo_individual | enters |
| uko:ConcertHall | 6 | place | enters |
| uko:CurbActivity | 6 | uko_individual | enters |
| uko:CurbColor | 6 | uko_individual | enters |
| reo:DangerousDrivingCategory | 6 | reo_individual | enters |
| uko:County | 5 | aux:county | enters |
| reo:ServiceRequestCategory | 5 | reo_individual | enters |
| uko:RailRoute | 5 | transit_route | enters |
| reo:LightingCondition | 5 | reo_individual | enters |
| reo:KABCOSeverity | 5 | reo_individual | enters |
| reo:RoadSurfaceCondition | 5 | reo_individual | enters |
| uko:River | 4 | place | enters |
| uko:BikewayClass | 4 | uko_individual | enters |
| mlo:PoolingRule | 3 | mlo_individual | excluded: AlphaEarth (Q2, decided December 12) |
| uko:Cemetery | 3 | place | enters |
| uko:ValueDerivation | 2 | uko_individual | enters |
| uko:TransitTimeVariable | 2 | uko_individual | enters |
| uko:WeatherStation | 2 | weather | enters |
| reo:CollisionCountCategory | 2 | reo_individual | enters |
| uko:Forest | 2 | place | enters |
| uko:SharedMobilitySystem | 1 | aux:gbfs_system | enters |
| uko:IntersectionControlType | 1 | uko_individual | enters |
| uko:ReferenceSet | 1 | fp:reference_set | excluded: fingerprint entities |
| uko:Arena | 1 | place | enters |
| uko:VolumeMethod | 1 | uko_individual | enters |
| uko:VolumeMode | 1 | uko_individual | enters |
| mlo:EmbeddingModel | 1 | mlo_individual | excluded: AlphaEarth (Q2, decided December 12) |

## Appendix B. Relations

| rid | Relation | San Francisco edges | Mark |
|---|---|---|---|
| 1 | uko:adjacentSegment | 122,350 | enters |
| 2 | uko:connectsTo | 77,856 | enters |
| 3 | uko:touches | 107,824 | enters |
| 4 | uko:withinCensusTract | 354,185 | enters |
| 5 | uko:within | 241,411 | enters |
| 6 | uko:overlaps | 1,324 | enters |
| 7 | uko:adjacentTo | 712 | enters |
| 8 | uko:near | 33,274,567 | enters |
| 9 | uko:crosses | 16,835 | enters |
| 10 | uko:crossesOver | 659 | enters |
| 11 | uko:intersectsRoad | 30,115 | enters |
| 12 | uko:hasJurisdiction | 383,972 | enters |
| 13 | uko:inNeighborhood | 661,704 | enters |
| 14 | uko:adjacentNeighborhood | 208 | enters |
| 15 | uko:inSupervisorDistrict | 330,806 | enters |
| 16 | uko:sharesWallWith | 118,315 | enters |
| 17 | uko:sharesBuildingWith | 1,396,967 | enters |
| 18 | uko:insideMall | 2,486 | enters |
| 19 | uko:continuesAs | 535 | enters |
| 20 | uko:branchesFrom | 492 | enters |
| 21 | uko:mergesInto | 486 | enters |
| 22 | uko:feedsInto | 27,256 | enters |
| 23 | uko:parallelTo | 3,708 | enters |
| 24 | uko:alongsideOf | 12,248 | enters |
| 25 | uko:onNorthSideOf | 3,131 | enters |
| 26 | uko:onSouthSideOf | 3,034 | enters |
| 27 | uko:onEastSideOf | 3,031 | enters |
| 28 | uko:onWestSideOf | 3,052 | enters |
| 29 | uko:servesStop | 6,404 | enters |
| 30 | uko:parentStation | 74 | enters |
| 31 | uko:atStop | 385,120 | enters |
| 32 | uko:hasStopTime | 385,120 | enters |
| 33 | uko:hasTrip | 12,733 | enters |
| 34 | uko:hasServiceCalendar | 12,733 | enters |
| 35 | uko:hasServiceException | 289 | enters |
| 36 | uko:gtfsOperatedBy | 170 | enters |
| 37 | uko:hasTransferTo | 12,990 | enters |
| 38 | uko:fareProductOfAgency | 2,582 | enters |
| 39 | uko:hasServiceArea | 170 | enters |
| 40 | uko:anchorStation | 10 | enters |
| 41 | uko:connectsToTransit | 3,828 | enters |
| 42 | uko:nearTransitStop | 3,071,070 | enters |
| 43 | uko:nearestTransitStop | 78,789 | enters |
| 44 | uko:hasTransitAccess | 5,669,979 | enters |
| 45 | uko:walkshedOrigin | 3,820 | enters |
| 46 | uko:operatedBySystem | 410 | enters |
| 47 | uko:hasAccessPoint | 43,112 | enters |
| 48 | uko:accessibleBy | 180,308 | enters |
| 49 | uko:frontageOn | 180,308 | enters |
| 50 | uko:providesAccessTo | 180,308 | enters |
| 51 | uko:servesAsMainAccess | 77,640 | enters |
| 52 | uko:accessibleByBikeLane | 2,718 | enters |
| 53 | uko:accessibleBySidewalk | 79,117 | enters |
| 54 | uko:hasParking | 70,944 | enters |
| 55 | uko:adjacentToCommonSpace | 5,014 | enters |
| 56 | uko:bordersCommonSpace | 10,238 | enters |
| 57 | uko:bordersNaturalArea | 406 | enters |
| 58 | uko:crossesThroughCommonSpace | 493 | enters |
| 59 | uko:hasTrailConnection | 1,580 | enters |
| 60 | uko:pathThroughCommonSpace | 17,473 | enters |
| 61 | uko:providesRecreationFor | 12,952 | enters |
| 62 | uko:partOfChain | 3,282 | enters |
| 63 | uko:operatedByOrg | 3,282 | enters |
| 64 | uko:inHighInjuryNetwork | 10,865 | excluded, because it is crash-derived (crash rule for the crash task) |
| 65 | uko:hinSegmentOf | 9,184 | excluded, because it is crash-derived (crash rule for the crash task) |
| 66 | uko:hasIntersectionRiskProfile | 4,158 | excluded, because it is crash-derived (crash rule for the crash task) |
| 67 | uko:hasVulnerablePopulationNearby | 245,374 | enters |
| 68 | uko:nearVulnerablePopulation | 71,000 | enters |
| 69 | uko:hasTruckRoutingConstraint | 8,114 | enters |
| 70 | uko:constrainsSegment | 8,114 | enters |
| 71 | uko:hasTruckParkingFacility | 0 | no San Francisco edges (no truck parking facility in the geofence) |
| 72 | uko:derivedFrom | 0 | no San Francisco edges (no URN lineage rows in San Francisco) |
| 73 | uko:hasDataSource | 1,012,385 | enters, except edges from crash records (crash rule) and from fingerprint entities |
| 74 | uko:hasDistanceMeasurement | 26,989,639 | enters (stored in gkg.distance_measurement: 24,005,926 to points and 2,983,713 to boundaries, each with straight and walking meters) |
| 75 | reo:atIntersectionNode | 20,294 | excluded, because it is crash-derived (crash rule for the crash task) |
| 76 | reo:hasCollisionCausationFactor | 16,999 | excluded, because it is crash-derived (crash rule for the crash task) |
| 77 | reo:incidentCollisionType | 38,772 | excluded, because it is crash-derived (crash rule for the crash task) |
| 78 | reo:incidentLighting | 39,596 | excluded, because it is crash-derived (crash rule for the crash task) |
| 79 | reo:incidentRoadSurface | 39,667 | excluded, because it is crash-derived (crash rule for the crash task) |
| 80 | reo:incidentWeatherCondition | 39,464 | excluded, because it is crash-derived (crash rule for the crash task) |
| 81 | reo:onRoadSegment | 39,614 | excluded, because it is crash-derived (crash rule for the crash task) |
| 82 | reo:hasKABCOSeverity | 39,669 | excluded, because it is crash-derived (crash rule for the crash task) |
| 83 | uko:hasPlaceStatistic | 6,185 | enters, except the held-back tract variables that are tasks (jobs, income, car ownership, mode share, and values computed from them) and fingerprint-only statistics |
| 84 | sosa:observedProperty | 2,835,666 | enters for every value that enters; follows its value |
| 85 | uko:valueSource | 6,134,840 | enters for every value that enters; edges of crash records leave with the records |
| 86 | sosa:usedProcedure | 5,496,579 | enters for every value that enters; follows its value |
| 87 | uko:travelMode | 3,263 | none enters: every edge links a task statistic (2,540 mode share, 723 jobs reachable; verification check of December 17) |
| 88 | uko:fingerprintOf | 489 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 89 | uko:usesReferenceSet | 488 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 90 | uko:hasReferenceMember | 234 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 91 | uko:hasFactorValue | 5,268 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 92 | uko:valueOfFactor | 5,268 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 93 | uko:distanceFrom | 27,261 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 94 | uko:distanceTo | 27,261 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 95 | uko:factorSetUsed | 109,044 | excluded, because it joins fingerprint entities (Evangelos, Dec 12: fingerprint entities stay out of the Teacher Model) |
| 96 | reo:incidentCrashTypeGroup | 39,306 | excluded, because it is crash-derived (crash rule for the crash task) |
| 97 | uko:fhwaFunctionalSystem | 37,479 | enters |
| 98 | uko:hasVolumeObservation | 14,612 | excluded, because HPMS volume is a task in the approved suite (D2) and a task's data never enters any model; conflicts with v20 M7a, see Q4 |
| 99 | uko:volumeMode | 14,612 | excluded, because HPMS volume is a task in the approved suite (D2) and a task's data never enters any model; conflicts with v20 M7a, see Q4 |
| 100 | uko:volumeMethod | 14,612 | excluded, because HPMS volume is a task in the approved suite (D2) and a task's data never enters any model; conflicts with v20 M7a, see Q4 |
| 101 | uko:volumeSource | 14,612 | excluded, because HPMS volume is a task in the approved suite (D2) and a task's data never enters any model; conflicts with v20 M7a, see Q4 |
| 102 | mlo:embeddingOf | 552,861 | excluded: AlphaEarth is a comparison set (Q2, decided December 12) |
| 103 | mlo:embeddingProducedBy | 552,861 | excluded: AlphaEarth is a comparison set (Q2, decided December 12) |
| 104 | mlo:poolingRule | 1,105,722 | excluded: AlphaEarth is a comparison set (Q2, decided December 12) |
| 105 | reo:countCategory | 2,656,064 | excluded with every incident count (decisions of December 12 and 16, 2026) |
| 106 | reo:countPlace | 2,656,064 | excluded with every incident count (decisions of December 12 and 16, 2026) |
| 107 | reo:recordOrigin | 2,657,912 | excluded with every incident count and with the crash reports (decisions of December 12 and 16, 2026) |
| 108 | reo:countDayOfWeek | 2,645,565 | excluded with every incident count (decisions of December 12 and 16, 2026) |
| 109 | uko:curbZoneOnSegment | 390,190 | enters |
| 110 | uko:curbColor | 0 | no San Francisco edges (no curb colors, by decision of Nov 30) |
| 111 | uko:hasCurbPolicy | 664,789 | enters; DataSF policies whose start date falls inside the outcome window leave (time rule); SFMTA Digital Curb policies are exempt (section 5, December 17) |
| 112 | uko:meterOnZone | 30,480 | enters |
| 113 | uko:hasCurbRule | 46,000 | follows its policy |
| 114 | uko:curbActivity | 12,979 | follows its rule |
| 115 | uko:curbUserClass | 9,813 | follows its rule |
| 116 | uko:ruleDayOfWeek | 40,388 | follows its rule |
| 117 | uko:countermeasureType | 5,839 | enters; countermeasures installed inside the outcome window leave (time rule) |
| 118 | uko:countermeasureOn | 8,110 | as 117 |
| 119 | uko:hasControlType | 1,226 | enters |
| 120 | uko:bikewayClass | 8,533 | enters; edges of segments whose bikeway install date falls inside the outcome window leave (time rule, section 5) |
| 121 | uko:workZoneOn | 547,474 | enters; work zones dated inside the outcome window leave (time rule) |
| 122 | reo:reportedInPlace | 1,658 | excluded, because it is crash-derived (crash rule for the crash task) |
| 123 | reo:avOperator | 1,848 | excluded, because it is crash-derived (crash rule for the crash task) |
| 124 | uko:segmentFromStop | 3,565 | excluded, because observed transit running times are a task (D2); the stop segments exist only where 511 observed runs, so they leave with the times |
| 125 | uko:segmentToStop | 3,565 | excluded, because observed transit running times are a task (D2); the stop segments exist only where 511 observed runs, so they leave with the times |
| 126 | uko:segmentOfRoute | 4,838 | excluded, because observed transit running times are a task (D2); the stop segments exist only where 511 observed runs, so they leave with the times |
| 127 | uko:runningTimeOf | 77,814 | excluded, because observed transit running times are a task (D2); the stop segments exist only where 511 observed runs, so they leave with the times |
| 128 | uko:runningTimeRoute | 76,622 | excluded, because observed transit running times are a task (D2); the stop segments exist only where 511 observed runs, so they leave with the times |
| 129 | tko:flowOrigin | 424,303 | excluded with every trip flow (time rule for taxi; task for Bay Wheels) |
| 130 | tko:flowDestination | 424,303 | excluded with every trip flow (time rule for taxi; task for Bay Wheels) |
| 131 | tko:flowMode | 424,303 | excluded with every trip flow (time rule for taxi; task for Bay Wheels) |
| 132 | tko:flowSource | 424,303 | excluded with every trip flow (time rule for taxi; task for Bay Wheels) |
| 133 | uko:comfortValueOf | 2,520,705 | enters |
| 134 | uko:valueDerivation | 2,751,667 | enters for every value that enters; follows its value |
| 135 | uko:seatingNear | 257,688 | enters |
| 136 | uko:curbRampAt | 35,405 | enters |
| 137 | uko:entranceOf | 230 | enters |
| 138 | sosa:hasFeatureOfInterest | 230,962 | weather values enter; values dated inside the outcome window leave (time rule) |

## Appendix C. Attribute columns and property keys

- **road_segment**: enter: road_classification, subclass, speed_limit_value, speed_limit_unit, surface_type, length_m, in_core, access_restrictions, geom, elev_from_m, elev_to_m, grade, max_abs_grade, is_bridge, is_tunnel, speed_limit_mph, speed_limit_source, level_of_traffic_stress, lts_low, lts_high, lts_inputs. Text, not read (text head off): name. Keys only: geofence_id, urn, gers_id, gers_from_frac, gers_to_frac, from_node, to_node, build_id.
- **intersection_node**: enter: degree, node_kind, in_core, geom, elevation_m. Keys only: geofence_id, urn, connector_id, build_id.
- **pedestrian_edge**: enter: edge_class, subclass, surface_type, length_m, in_core, geom, elev_from_m, elev_to_m, grade, max_abs_grade, is_bridge, is_tunnel. Keys only: geofence_id, urn, gers_id, gers_from_frac, gers_to_frac, from_node, to_node, build_id.
- **pedestrian_node**: enter: degree, in_core, geom, elevation_m. Keys only: geofence_id, urn, connector_id, build_id.
- **rail_segment**: enter: rail_class, length_m, in_core, geom. Text, not read (text head off): name. Keys only: geofence_id, urn, gers_id, gers_from_frac, gers_to_frac, from_connector, to_connector, build_id.
- **access_point**: enter: geom. Keys only: geofence_id, urn, intersection_node, pedestrian_node, build_id.
- **building**: enter: subtype, class, height, num_floors, area_m2, in_core, geom. Keys only: geofence_id, urn, gers_id, gers_from_frac, gers_to_frac, build_id.
- **place**: enter: basic_category, taxonomy_primary, confidence, operating_status, brand, uko_class, uko_class_via, classified_by, in_core, geom. Text, not read (text head off): name, taxonomy_hierarchy. Keys only: geofence_id, urn, gers_id, gers_from_frac, gers_to_frac, build_id.
- **transit_stop**: enter: uko_class, location_type, departures_on_service_day, wheelchair_boarding, in_core, geom. Text, not read (text head off): name. Keys only: geofence_id, urn, feed_id, stop_id, parent_urn, route_urns, build_id.
- **transit_route**: enter: route_type, uko_class, trips_on_service_day, service_day. Text, not read (text head off): short_name, long_name. Keys only: geofence_id, urn, feed_id, route_id, agency_urn, build_id.
- **transit_stop_time**: enter: arrival_time, departure_time, stop_sequence, service_day. Keys only: geofence_id, stop_urn, route_urn, feed_id, trip_id, build_id.
- **walkshed_area**: enter: distance_threshold_m, decay_method, beta, snap_m, nodes_reached, decay_weighted_nodes, area_m2, geom. Keys only: geofence_id, urn, origin_urn, build_id.
- **census_tract**: enter: share_in_core, population, households, acs5_end_year, geom. Leave (task rule: income, car ownership): median_household_income, zero_vehicle_share, households_below_35k, households_100k_plus. Keys only: geofence_id, urn, geoid, build_id.
- **segment_city_attr**: enter: city_speed_limit_mph, school_zone_limit_mph, pci, bikeway_classes. Dates for the time rule: speed_limit_mtab_date, pci_date, bikeway_install_date. Keys only: seg_eid, cnn.
- **node_city_attr**: enter: signal_type, ped_signal, aps, rlcam. Keys only: node_eid, sig_num, cnn.
- **osm_crosswalk**: enter: seg_from_frac, seg_to_frac. Keys only: geofence_id, layer, segment_urn, osm_way_id, osm_version, build_id.
- **segment_crash_stats, crash_attachment, tims_crash, tims_party**: leave (crash rule).

Property keys of auxiliary entities (gkg.aux_entity.props). Numeric and categorical keys enter with their entity; free-text keys (addresses, descriptions, names, URLs) are not read; identifier keys serve as keys only; date keys feed the time rule. Kinds that leave whole are marked.
- **av_crash_report** (leaves: crash rule): address, cp_precrash_movement, crash_with, engagement, highest_injury, incident_date, incident_time, involvesAutomatedVehicle, locationPrecision, operator, posted_speed_limit_mph, report_ids, report_month, report_year, reporting_entities, roadway_type, same_incident_id, source, sv_precrash_movement, sv_precrash_speed_mph, work_zone
- **av_crash_report_dmv** (leaves: crash rule): at_intersection, av_mode, day, first_street, flags, involved, involvesAutomatedVehicle, locationPrecision, month, moving, operator, other, permit, place_rule, second_street, source, stopped, table_row, time, v1, v2, vehicles, year, zip
- **city**: geoid
- **city_block**: area_m2
- **comfort_curb_ramp**: catchbasinfrontofcr, cnn, colorcontrast, conditionscore, crexist, crpossible, crtoonarrow, curbreturnloc, detectablesurf, flushtocorner, heavytraffic, insidecrosswalk, invenid, lastupdate, latitude, levellandbottom, levellandtop, liptoohigh, location_address, location_city, location_state, location_zip, locationdescription, locid, longitude, paintedred, positiononreturn, possbasementobstacle, prob, ... (38 keys; OpenStreetMap tags)
- **comfort_entrance**: @id, @type, access, access:conditional, addr:city, addr:country, addr:flats, addr:floor, addr:housename, addr:housenumber, addr:postcode, addr:state, addr:street, addr:unit, amenity, automatic_door, barrier, bicycle, brand, brand:wikidata, button_operated, check_date, colour, contact:email, contact:facebook, contact:instagram, contact:phone, contact:website, cuisine, description, dog, door, door:c, ... (83 keys; OpenStreetMap tags)
- **comfort_seating**: @id, @type, access, addr:housenumber, addr:postcode, addr:state, addr:street, addr:unit, amenity, armrest, artist_name, artwork_type, backrest, barrier, bench, bench:type, capacity, check_date, colour, covered, description, direction, ele, ele:ellipsoid, fixme, flickr, height, historic, image, indoor, informal, inscription, layer, leisure, level, level:ref, lit, manufacturer, material, maxlength, , ... (66 keys; OpenStreetMap tags)
- **common_space**: leisure
- **countermeasure**: city_measure, cnn, countermeasureStatus, countermeasureType, dataset, installDate, installDatePrecision, source, units
- **county**: geoid
- **cpuc_collision_count** (leaves: crash rule): archive, carrier, exclude_from_rates, file, operation, program, quality_note, tcpid, tract_reported
- **curb_policy**: meter_cap_class, policyEnactedBy, policyValidFrom, policyValidTo, rules, source, unmapped_schedule_rows
- **curb_rule**: curbActivity, curbUserClass, hourlyRateUSD, maxStayMinutes, permitArea, ruleDayOfWeek, ruleEndTime, ruleStartTime
- **curb_zone**: curbSide, curbZoneLengthM, length_from, locationPrecision, mapped_rows, regulation_rows, segment, snap_distance_m, source
- **data_source**: archives, dataset, doi, downloaded, fields_requested, files, licence, received, retrievedOn, rows_in_table, rows_san_francisco, sourceDate, sourceLicense, sourceQualityNote, spatialResolutionM, url
- **dc_curb_policy**: policy_category, policy_sub_category, policy_super_category, policyValidFrom, policyValidTo, rules, sfmta_curb_policy_id, source
- **dc_curb_rule**: curbActivity, curbUserClass, hourlyRateUSD, maxStayMinutes, not_in_uko, permitArea, ruleDayOfWeek, ruleEndTime, ruleStartTime
- **dc_curb_zone**: blockface_id, curbSide, curbZoneLengthM, locationPrecision, num_spaces, primary_policy_category, segment, sfmta_curb_zone_id, side_of_street, snap_distance_m, source, street_cnn
- **fare_product**: agency, currency, gtfs_fares_version, price
- **fingerprint** (leaves: fingerprint rule): area, computedOn, definedAs, factor18AddedOn, fingerprintVersion, inReferenceSet, tract
- **fingerprint_distance** (leaves: fingerprint rule): computedOn, distanceMetric, distanceValue, weightsVersion
- **gbfs_station**: capacity, station_id
- **grid_cell**: gridIndex, gridResolution, gridSystem
- **hin_feature** (leaves: crash rule): crash_derived, network
- **hin_network** (leaves: crash rule): crash_derived
- **natural_area**: natural
- **neighborhood**: scheme
- **organization**: role
- **parking_meter**: meterCapColor, meterPostId, meterStatus, parkingSpaceId, zone
- **pda**: jurisdiction
- **reference_set** (leaves: fingerprint rule): mean, members, referenceSetVersion, sd
- **risk_profile** (leaves: crash rule): crash_derived, crashes_2021_2025, crashes_all
- **service_area**: buffer_m, route
- **service_exception**: calendar, exception_type
- **stop_time**: stop, trip
- **supervisor_district**: scheme
- **transit_running_time** (leaves: task rule): hourBandEnd, hourBandStart, observationCount, route_511, route_mapped, serviceDayType
- **transit_stop_segment** (leaves: task rule): from_stop_511, to_stop_511
- **trip**: calendar, route
- **trip_flow_baywheels**: flowDayType, flowHourEnd, flowHourStart, flowPeriodEnd, flowPeriodStart, level, mode, tripCount
- **trip_flow_taxi**: flowDayType, flowHourEnd, flowHourStart, flowPeriodEnd, flowPeriodStart, level, mode, tripCount
- **truck_constraint**: rule, segment
- **weather_station**: elevation_m, ghcnh_id, isd_id
- **work_zone**: cnn, dataset, record_id, source, vehicle_impact, workZoneEnd, workZonePurpose, workZoneStart

---
*Synapse Partners, LLC — Confidential and Proprietary*
