# Design note: ontology terms and load rules for the San Francisco city datasets (December 4, 2026)

Synapse Partners, LLC. Confidential and proprietary.

Evangelos approved the load order of docs/sf-source-check-2026-12-04.md (section 5) on December 4, 2026 at 10:41. Step 1, the street centerline (CNN) crosswalk, is done (job 288; results below). Steps 2 to 6 need ontology terms that UKO 15.9.0 and REO 1.8.6 lack, plus a few load rules. Each item below states what exists, what is missing, and a recommendation. Nothing in steps 2 to 6 loads until Evangelos approves the items.

## Step 1 result (done)

Tables gkg.cnn_segment_map and gkg.cnn_node_map (identifier maps, not ontology content). 14,939 of 16,378 active CNN segments map to at least one graph segment, covering 92 percent of CNN street length; 36,461 graph segments carry a CNN; street names agree on 32,499 of the 35,180 pairs where both sides have a name. 7,010 of 7,710 CNN intersections map to a graph intersection node (median 1.9 m, 90th percentile 5.3 m). Unmatched graph segments are mostly service roads (16,686); 1,174 primary and secondary segments stay unmatched, most likely divided roads whose two carriageways lie more than 10 m from the city's single centerline. A second pass with a wider buffer for divided roads can close part of that gap.

## Step 2: safety countermeasures, speed limits, signals, bikeways

What exists. uko:InfrastructureInterventionType with six individuals (signalized pedestrian crossing, speed table, curb extension, leading pedestrian interval, road diet, enhanced lighting), used by the Causal Effect Library; uko:speedLimit (integer on a road); uko:SchoolZoneSpeedLimit (a class with no link to a segment); uko:hasControlType with uko:CONTROL_SIGNAL (in UKO since 15.7 but never built); uko:hasBikeLane (boolean) and uko:ProtectedBikeLane (class); the 2024 High Injury Network is already in the graph.

Missing and recommended:

- **2a. Installed countermeasures.** A new class uko:InstalledCountermeasure (subclass of uko:GeographicFeature) with uko:countermeasureType (functional, range uko:InfrastructureInterventionType), uko:countermeasureOn (range road segment or intersection node), uko:installDate (uko:CalendarDate), uko:countermeasureStatus (string, the source's value such as "completed" or "pending"). New intervention individuals named after the city's own categories: speed hump, speed cushion, raised crosswalk, traffic island, chicane, traffic circle, median extension, left-turn traffic calming, continental crosswalk, painted safety zone, slow street, green-wave bicycle signal. Why: the install date lets a query compare crashes before and after a change on the same street, which is the SFMTA's own evaluation question and the Causal Effect Library's input.
- **2b. Official speed limits.** Store the SFMTA's posted limit per segment as a separate value with its source and MTA Board date, and do not overwrite the Overture limit already on the segment (which Tests 1 and 2 used). Add uko:schoolZoneSpeedLimit (integer, mph) on the segment, set where the city marks a school zone. Recommendation: keep both limits and let queries prefer the SFMTA value.
- **2c. Signals.** Build uko:hasControlType = uko:CONTROL_SIGNAL for every graph intersection node that a city signal maps to (through gkg.cnn_node_map). No new terms. Record pedestrian signals, accessible pedestrian signals and red-light cameras as properties of the node (strings in the node's properties), since UKO has no terms for them.
- **2d. Bikeways.** Add uko:BikewayClass with individuals for the four California classes (I shared-use path, II bike lane, III bike route, IV separated bikeway) and uko:bikewayClass (segment to class), plus uko:installDate reused for the bikeway's install year. Why: the city's file states class and install year per segment; the existing boolean loses both.

## Step 3: automated speed and red-light enforcement

What exists. reo:IncidentCount with reo:countCategory (reo:NC_SPEEDING, reo:NC_RED_LIGHT already exist), reo:countPlace, reo:recordOrigin, hour and day of week.

Missing and recommended:
- **3a.** A new record origin individual for automated enforcement cameras, so that camera citations stay separate from police citations. Speed-camera rows are daily counts per camera; red-light rows are monthly counts per intersection. Load them as incident counts at the month and day-of-week level (speed cameras) and month level (red-light), with the camera's posted speed and counts by mph over the limit kept as properties.
- **3b.** Camera counts are enforcement records, not crashes: crash_derived false, and kept out of crash-prediction inputs only if Evangelos wants (they are not crash-derived, so the current rule does not exclude them).

## Step 4: work zones, pavement, 311

- **4a. Work zones.** A new class uko:WorkZone (subclass of uko:GeographicFeature) with uko:workZoneOn (segment), uko:workZoneStart and uko:workZoneEnd (uko:CalendarDate), uko:workZonePurpose (string). Source: street-use permits that occupy the roadway or parking lane, and temporary closures. Recommendation: load only permits whose type occupies the roadway (excavation, street space for construction, closures), not sidewalk-only permits such as tables and chairs.
- **4b. Pavement.** uko:pavementConditionIndex and uko:pavementConditionDate already exist; no new terms.
- **4c. 311.** A new record origin individual for 311 requests and new categories for the requests that concern streets and curbs (blocked driveway, abandoned vehicle, street defect, sidewalk obstruction, illegal parking). Load as monthly counts per segment, like incident counts; no request-level rows.

## Step 5: automated-vehicle crash reports

- **5a.** New record origin individuals for NHTSA Standing General Order reports and California DMV OL 316 reports. Each DMV report becomes one reo:ReportedTrafficIncident at the intersection or segment named on the form, with date, time, movement of each vehicle, damage and injury; the reader that extracts the form fields runs on the Mac mini. NHTSA reports locate crashes only to a city, so they load as monthly counts on the City entity by crash partner.
- **5b.** Both are crash records of automated vehicles: crash_derived true, never inputs to crash prediction.

## Step 6: observed transit and trips

- **6a. Muni observed running times** (511 historic monthly GTFS with observed arrivals). A new measured-value variable: median observed running time and its 90th percentile per route segment between consecutive stops, by hour band and weekday or weekend, for one reference month. Needs the 511 token in ~/.geometis-env.
- **6b. Trip flows** (Bay Wheels trips; taxi trips). A new class uko:TripFlow with origin, destination (tract or station), mode, period and trip count, as aggregates only. Taxi records hold driver and vehicle identifiers and never leave the working schema. Bay Wheels terms to be read before loading.
- **6c. CPUC AV reports.** Read each quarter's files first; recommend loading only tract-level counts if the files provide them.

## Release

All terms above go into one coordinated release (UKO 15.10.0, REO 1.8.7, companions re-pinned), checked by check_stack and HermiT with witnesses, before any load. The audit chat may want to review the terms; Evangelos decides whether it should.

*Synapse Partners, LLC — Confidential and Proprietary*
