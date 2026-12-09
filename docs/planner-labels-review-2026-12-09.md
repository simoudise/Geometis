# Transportation Planner labels against the San Francisco GKG: review of December 9, 2026

INTERNAL. Synapse Partners only.

Evangelos asked (December 9) whether the labels in his Google Sheet "Transportation Planner Annotation Taxonomy Table" (August 2025; Drive id 1rd3qFJdWuVjOK70aHD-6PGYwtctrkR_QurxTSwTmhHc) still matter, whether the San Francisco GKG (geospatial knowledge graph) can now derive them, and whether the ontologies need changes. This review computed nothing and stored nothing. Two read-only status jobs (s443 and s444) counted what the graph holds; every count below comes from s443 unless another source is named.

## 1. What the sheet holds

The sheet lists 12 labels in two families and six planning models that would use them.
- Infrastructure and safety (6 labels): pedestrian_infrastructure_score, cycling_infrastructure_score, traffic_incident_density, vulnerable_road_user_incident_density, segment_traffic_risk_score, community_crime_risk_index.
- Active mobility (6 labels): active_mobility_route, active_mobility_density, active_mobility_intent, traveler_active_mobility_ratio, traveler_active_mobility_temporal_profile, traveler_primary_active_intent.

Every one of the 12 labels already exists as an mlo:LabelDefinition in MLO 1.11.2 (lines 1205-1437), with the same names and values as the sheet. The model sheet also names labels that MLO defines elsewhere: active_mobility_segment_risk_score, active_mobility_route_risk_score, shortest_route, fastest_route, safest_route and congested_route. So the question is not whether to add these labels to the ontology, but whether their definitions still match the graph.

## 2. What the graph holds that bears on these labels (status job s443, December 9)

Pedestrian network:
- 21,837 sidewalk segments (uko:SidewalkSegment), 49,472 other pedestrian network edges, 3,914 trails.
- 17,267 uko:alongsideOf edges tie a sidewalk to its road. The graph has 49,387 core road segments, so many roads lack a mapped sidewalk link. This review did not measure how many roads have a sidewalk on either side; OpenStreetMap maps sidewalks unevenly (the December 8 tract work found 15 tracts with almost no mapped pedestrian network).
- 18,980 crosswalks (uko:Crosswalk); 3,570 continental (ladder) crosswalks and 169 raised crosswalks from the city's traffic-calming data; signal control type on 1,226 intersections.
- 35,680 curb ramps, each with a condition score, and 35,405 curb-ramp-to-intersection edges.
- Comfort values: sidewalk width on 24,250 features (DataSF), surface on 62,603, lighting tag on 31,511 (OpenStreetMap; the December 7 work found it on only 24.6% of core pedestrian length), grade and summer shade on 115,979, road noise on 47,081.
- Not in the graph: sidewalk condition, buffer between sidewalk and traffic, pedestrian hybrid beacons, rectangular rapid flashing beacons, pedestrian counts.

Cycling:
- Level of traffic stress (Mekuria, Furth and Nixon 2012, MTI Report 11-19): one value on 25,127 core road segments, a lower and upper bound on 8,483 more, nothing on the remaining 15,777.
- SFMTA bikeway class on 7,624 segments (1,037 carry Class IV, a separated bikeway, as their only class), 2,589 cycleways, and 47 green-wave bicycle signals.

Crashes and other incidents:
- California crash records (TIMS) attached to road segments: 63,333 reo:onRoadSegment edges and 26,658 reo:atIntersectionNode edges; the table gkg.segment_crash_stats already holds counts per segment.
- Crash-type groups (Kusano et al. 2025) on 39,306 records, including 7,823 pedestrian and 5,085 cyclist crashes.
- The 2024 High Injury Network: 10,865 uko:inHighInjuryNetwork edges. The city's Department of Public Health built it from severe and fatal injuries in 2020-2024; it covers 13% of city streets, where 74% of severe and fatal injuries occurred (SFMTA, March 30, 2026).
- Police incident counts cover traffic categories only (DUI, evading police, reckless driving, sideshow, speeding) plus parking and right-of-way citations. The November 30 loader dropped every crime category, so the graph holds no crime data.

Volumes and trips:
- HPMS (federal Highway Performance Monitoring System) 2024 traffic volume on 14,612 segments. The modeled volume for other segments failed its rule on December 8 (job 461).
- No traveler trips. The graph holds trip flows aggregated by place: 205,950 Bay Wheels bike-share flows (October 2026) and 218,353 taxi flows (June 2023 to May 2024), plus ACS (American Community Survey) commute mode shares per tract.

## 3. Label by label

| Label | Still useful? | Can the graph derive it now? | Recommendation |
|---|---|---|---|
| pedestrian_infrastructure_score | Yes, for gap analysis | Partly: presence of sidewalks, crosswalks, curb ramps, signals, width and lighting exist; condition, buffers and beacons do not | Decision 1 |
| cycling_infrastructure_score | Yes | Yes, as level of traffic stress, already stored on 33,610 segments | Redefine the label as level of traffic stress; store nothing new |
| traffic_incident_density | Partly; the High Injury Network covers the main planning use | Yes, from the crash records | Decision 2 |
| vulnerable_road_user_incident_density | Partly, for the same reason | Yes, from the pedestrian and cyclist crash-type groups | Decision 2 |
| segment_traffic_risk_score | Yes; it is the crash-prediction target | No: local streets lack an exposure term | Keep as the target of Gate 1 (next-tasks item 8); store nothing |
| community_crime_risk_index | Low for the current priorities | No: no crime data in the graph | Decision 3; recommendation: do not build now |
| active_mobility_route | Yes, if trips arrive | No: needs traveler routes | Keep; fix the rule (section 4, change F) |
| active_mobility_density | Yes, if trips arrive | No; proxies exist but measure other things | Keep; do not relabel the proxies |
| active_mobility_intent | Yes, if trips arrive | No: needs GPS traces and stops | Keep |
| traveler_active_mobility_ratio | Yes, if trips arrive | No: needs a trip history per traveler | Keep |
| traveler_active_mobility_temporal_profile | Yes, if trips arrive | No: same | Keep |
| traveler_primary_active_intent | Yes, if trips arrive | No: same | Keep |

### 3.1 pedestrian_infrastructure_score

MLO defines the score as a 0-1 combination of sidewalk presence on both sides, coverage, condition, crosswalk density and type, beacons, buffers and curb ramps, with Mapillary images where the graph has gaps. The graph can supply sidewalk presence (where OpenStreetMap maps it), crosswalk counts and types, curb ramps and their condition, signals, width and partial lighting. It cannot supply condition, buffers or beacons. The 311 counts of street and sidewalk defects (reo:SR_STREET_DEFECT) mix pavement, sidewalk and curb defects, so they do not measure sidewalk condition.

The MLO definition gives no weights. Any weights would be an assumption, and the sheet names no published method. The closest published instrument is the Pedestrian Environmental Quality Index (PEQI) of the San Francisco Department of Public Health (2008; version 2.0 2010-2012): an observer survey of 31 indicators in five categories (intersection safety, traffic, street design, land use, perceived safety) combined into a weighted index. The graph holds data for part of the intersection-safety and street-design categories only; PEQI's perceived-safety and much of its land-use data come from street audits.

Overlap: factor 18 (walking comfort) already measures step-free crossings, climb, shade and rest at tract level, so a tract-level pedestrian score would partly repeat it.

### 3.2 cycling_infrastructure_score

MLO already names level of traffic stress as an input. Level of traffic stress is the peer-reviewed measure of what the label describes, and the graph stores it with bounds where inputs are missing. A 0-1 rescaling of a 1-4 level would add nothing. Recommendation: redefine the label as the level of traffic stress (ordinal 1-4, with the stored bounds) and store no new attribute. The 15,777 segments without a value are mostly the service roads and unclassified segments that blocked design step 3.4.

### 3.3 traffic_incident_density and vulnerable_road_user_incident_density

Both labels can be counted from the crash records now. Three problems need decisions before any value is stored:
- The MLO definitions contradict themselves: they describe an area (census block) but attach the label to a road segment.
- A count is not a rate. Without traffic volumes on local streets (the modeled volume failed), a density shows where crashes happen, not where streets are more dangerous per traveler.
- The city already publishes the planner's version of these labels: the 2024 High Injury Network, which the graph holds. A second, cruder segment density would compete with the city's own map.

If Evangelos wants them anyway, the cheapest form is a tract statistic: crashes per kilometer of road per year, all modes and pedestrian plus cyclist, with Low, Medium and High set by his choice of cut points (for example thirds of the tract distribution). Both values are crash-derived, so they must stay out of every crash-prediction input. The ontology also has to say whether motorcyclists count as vulnerable road users: reo:isVulnerableUserCollision includes them only "where the jurisdictional definition includes them".

### 3.4 segment_traffic_risk_score

This label is the crash-prediction model's output. The December 7 baseline (M2) and Gate 1 in docs/next-tasks-2026-12-08.md already address it. It cannot become a stored attribute until an exposure term passes a check (next-tasks decision 4), and design step 3.5 (excess crash risk) did not start for the same reason. MLO's definition names four UKO terms that no UKO version declares (section 4, change A).

### 3.5 community_crime_risk_index

The graph holds no crime data. DataSF publishes Police Department Incident Reports from 2018 (dataset wg3w-h783, PDDL licence), with each incident moved to a nearby intersection for anonymity. REO already has reo:PublicSafetyEvent with CRIME_AGAINST_PERSON and PROPERTY_CRIME, and UKO has uko:segmentTheftRiskScore. Recommendation: do not build it now. It serves neither December 8 priority. Incident reports record crimes that someone reported or that police found, so a 0-1 index per segment would also rank streets by reporting and patrol activity, and planners would read it as a property of the street. If Evangelos wants it, the safer form is counts per tract by category with that caveat attached, not an index.

### 3.6 The six active mobility labels

All six need traveler trips: routes, stops, GPS traces or a trip history per traveler. The graph has none; INRIX has not supplied San Francisco trips, and the CITYDATA trips were set aside on November 23. Two stored data sets touch the same subject but measure other things: ACS walk and bike commute shares per tract count usual commute modes of workers, and Bay Wheels flows count one operator's bike-share trips in one month. Neither is a count of active mobility trip origins, so neither should carry the label. The labels stay in MLO for the day trips exist. The three traveler-level labels describe individual people, so they would need a privacy review before use.

## 4. Ontology changes these labels need

None of the changes below adds data. They make the MLO definitions name what the graph actually stores. Each needs Evangelos's approval before a release (proposed: MLO 1.12.0, with UKO 15.17.0 only if decision 2 or 3 adds place variables).

A. **Repoint label dependencies to terms the graph populates.** MLO's dependency fields for these labels name UKO and REO terms that UKO mostly declares but the graph mostly leaves empty, such as uko:hasSidewalk, uko:hasRRFB, uko:bikeFacilityType and uko:onHIN (status job s444 found no table column or relation for them). Four are declared nowhere: uko:averageDailyTraffic, uko:annualVMT, uko:pedestrianAADT and uko:p85Speed (cited by segment_traffic_risk_score and active_mobility_segment_risk_score). MLO also cites uko:PEDESTRIAN_COLLISION and uko:BICYCLE_COLLISION, which no UKO version declares. The graph stores the same facts under other terms: uko:SidewalkSegment with uko:alongsideOf, uko:Crosswalk, uko:CurbRamp with uko:curbRampAt, uko:InstalledCountermeasure, uko:hasControlType, uko:bikewayClass, uko:levelOfTrafficStress, uko:TrafficVolumeObservation through uko:hasVolumeObservation, uko:inHighInjuryNetwork, reo:onRoadSegment and reo:incidentCrashTypeGroup with reo:CTG_PEDESTRIAN and reo:CTG_CYCLIST. Change A rewrites the dependency fields and marks inputs that have no source (sidewalk condition, buffers, beacons, 85th-percentile speed, pedestrian counts) as missing. This is the same kind of gap as uko:levelOfTrafficStress, which MLO 1.10 cited before UKO 15.16.0 declared it.

B. **Add a place granularity to MLO.** mlo:AttachmentGranularity has trip, leg, stop, segment, route, event, vehicle, driver, fleet, traveler and temporal aggregate, but no census tract, neighborhood or city. The two density labels, active_mobility_density and any crime count need it. Proposed: mlo:GRANULARITY_PLACE, with values stored as uko:PlaceStatistic, as factor 18 and the curb statistics already are.

C. **Mark crash-derived labels.** UKO and REO mark crash-derived terms with uko:derivedFromCrashData; no MLO label carries the mark. (Correction, December 9: the crash-prediction view does not read these marks. It uses a crash flag that relations/build.py sets by hand for each relation, so the marks are documentation until an export reads them.) Change C adds it to traffic_incident_density, vulnerable_road_user_incident_density, segment_traffic_risk_score, active_mobility_segment_risk_score and active_mobility_route_risk_score, so that any stored label value stays out of crash-prediction inputs. (As built, MLO 1.12.0 also marks safest_route, which averages segment_traffic_risk_score: six labels in all.)

D. **Redefine cycling_infrastructure_score as level of traffic stress** (ordinal 1-4 with lower and upper bounds, MTI Report 11-19), or deprecate it with a pointer to uko:levelOfTrafficStress.

E. **Fix the two density labels:** attach them to places (change B), replace "county-wide" thresholds with thresholds over the study area (San Francisco is one city and county), and say whether motorcyclists count.

F. **Fix the active_mobility_route rule.** The rule reads "permittedModalities for WALKING or BICYCLING AND bikeFacilityType != NO_BIKE_FACILITY OR hasSidewalk = true" without brackets, so it can be read two ways, and it uses terms the graph does not populate. The fix needs Evangelos's definition of a "designated active mobility facility" (for example: sidewalk alongside, Class I or IV bikeway, path, or level of traffic stress 1 or 2). Nothing depends on it until trips exist.

## 5. Decisions for Evangelos

1. pedestrian_infrastructure_score: (a) keep the stored components and build no composite score (recommended); (b) build a score with weights you set; (c) build a partial PEQI from the indicators the graph holds, labeled as partial.
2. The two incident densities: (a) rely on the 2024 High Injury Network and store nothing (recommended); (b) store crash-derived tract statistics per kilometer per year with cut points you choose; and in either case whether motorcyclists count as vulnerable road users.
3. community_crime_risk_index: (a) not now (recommended); (b) load DataSF incident reports as tract counts by category with the reporting caveat.
4. Ontology changes A to F: approve all, some or none. A, B and C can go in one release without new data; D, E and F follow decisions 1 and 2.

## 6. Decisions and implementation (December 9, 2026)

Evangelos accepted recommendations 1a, 2a, 3a and changes A to F. An independent review of the first build found further defects, and he decided each one.
- G, H, I, J (approved): the Infrastructure & Safety Risk Model no longer lists its own target as an input. The Active Mobility Intent Model no longer takes traveler_primary_active_intent. The route labels no longer cite undeclared terms. traveler_active_mobility_ratio names mlo:ld_active_mobility_route correctly.
- F: designated facilities are sidewalks, crosswalks, footways, trails and cycleways, plus road segments with a Class I, II or IV bikeway. Class III routes do not count. For a walking leg, a road segment with a mapped sidewalk alongside also counts.
- K: an active mobility trip is one whose every leg is walking, bicycling, bike share or scooter. The traveler ratio, the weekday profile, the density and the route risk score use this definition.
- L: the High Injury Network is no longer an input to either segment risk score, because it is built from the injuries those scores predict.
- Labels that San Francisco will not compute are recorded in the sheet and in this document only; MLO stays general for any city.
- Crash rule (decided after the second review): crash-derived values may enter a crash-prediction input only when computed over a window that ends before the predicted period. UKO 15.16.1's comment on uko:derivedFromCrashData, the MLO density and risk-score definitions and the sheet all state this one rule.
- Confirmed readings: motorcyclists are not counted in the vulnerable-road-user density, which uses the SWITRS involvement flags; safest_route uses segment_traffic_risk_score only; trip_purpose replaces version 1's trip_intent as an input to the Active Mobility Intent Model.

The release is 2026-12-09: UKO 15.16.1, TKO 8.7.3, MLO 1.12.0, REO 1.8.17 and FKO 1.2.16, built by tools/make_release_2026_12_09.py. The version 2 spreadsheet "Transportation Planner Annotation Taxonomy Table v2" (Drive, next to version 1) lists the complete label set with its status in the San Francisco GKG.

Two independent review passes checked the release and the sheet; every finding was fixed, decided by Evangelos, or is listed below.

Open items, not changed:
- TKO has no property that links a trip's route segment (tko:RouteSegment) to a pedestrian network edge, trail or cycleway; tko:segmentOnRoad reaches only uko:RoadSegment. active_mobility_route therefore cannot yet be stated for sidewalk, crosswalk or path segments. A TKO property to any GKG network edge would close this gap.
- uko:PedestrianNetworkEdge in the GKG also covers steps, bridleways, pedestrian plazas and possibly unmarked crossings, so active_mobility_route counts them as designated. Bikeway classes are stored per segment, not per direction. Read literally, the facility definition also gives Yes to a bicycle, bike-share or scooter leg on a sidewalk and to a walking leg in a painted Class II lane.
- The Infrastructure & Safety Risk Model's target is a Setup-phase label, but one input (active_mobility_route_risk_score) is a Stage 4 route label that needs trips.
- trip_purpose is itself a purpose classification, so feeding it to the Active Mobility Intent Model hands that model much of its answer; Evangelos confirmed the input on December 9.
- active_mobility_density now attaches to a place, while area_comfort_tradeoff_share, an aggregate of the same shape, stays a temporal aggregate because the comfort family's axiom allows only trips and temporal aggregates.
- MLO defines job_accessibility as jobs reachable within 45 minutes by transit (uko:jobAccessibility); the GKG does not fill that property and stores jobs reachable within 30 minutes by car and by transit (VAR_JOBS_REACHABLE) instead.
- shortest_route compares an observed route on the GKG network (Overture) with an OSRM route (OpenStreetMap); the two need a common network.
- MLO's walk_steps_avoided counts uko:Stairs edges, but the GKG types its 2,863 steps edges as pedestrian network edges, so no uko:Stairs entity exists; UKO also does not make uko:Stairs a kind of uko:PedestrianNetworkEdge.
- The density geography has no rule for streets that form a tract boundary.
- The fleet labels still cite terms no UKO version declares (uko:p85Speed, uko:segmentRiskScore and others), and about 30 fleet model links lack their inverse in the closure section; the Commercial Fleet Planner table needs the same review.

## Sources

- Transportation Planner Annotation Taxonomy Table (Google Sheet, Evangelos Simoudis, August 2025).
- MLO 1.11.2, UKO 15.16.0 and REO 1.8.16 in 01-ontologies (branch gkg-full).
- Status jobs s443 to s447 (December 9, 2026; read-only counts and column lists on the Mac mini).
- Mekuria, M. C., Furth, P. G., and Nixon, H. (2012). Low-Stress Bicycling and Network Connectivity. Mineta Transportation Institute Report 11-19.
- Kusano, K. D., et al. (2025). Crash-type groups used in reo:CrashTypeGroup.
- San Francisco Department of Public Health (2008; version 2.0 2010-2012). Pedestrian Environmental Quality Index (descriptions at naccho.org and coeh.ph.ucla.edu).
- SFMTA (March 30, 2026). "The New High Injury Network Map Helps Guide Us to a Safer City"; DataSF 2024 High Injury Network dataset (PDDL).
- DataSF, Police Department Incident Reports: 2018 to Present (wg3w-h783, PDDL), and its dataset explainer.
- docs/derived-attributes-results-2026-12-08.md and docs/next-tasks-2026-12-08.md.

---
*Synapse Partners, LLC — Confidential and Proprietary*
