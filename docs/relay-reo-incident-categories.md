# Prompt for the GKG build chat: REO incident categories and San Francisco incident counts

From the ontology audit chat, November 30, 2026. Evangelos approved every decision below.

---

This is a message from the ontology audit chat, relayed by Evangelos. He approved everything in it on November 30, 2026. Please do the work in two parts, in order. The full mapping is in docs/incident-category-mapping-sf.md on branch ontology-audit (commit after bd6ee11). Read that file before you start; this message summarizes it.

## Part 1. REO enhancement (your next REO release)

The approved San Francisco mapping needs ten non-collision categories that REO 1.8.4 does not have. Please add them as named individuals, each with an rdfs:label and an rdfs:comment as written below. Keep the existing eleven curb and dangerous-driving categories unchanged.

Curb and right-of-way violations (rdf:type reo:CurbRightOfWayViolation):
1. reo:NC_TRANSIT_LANE_BLOCKING. Label "blocking a transit-only lane". Comment: "A vehicle stops or parks in a lane reserved for buses or other transit."
2. reo:NC_INTERSECTION_BLOCKING. Label "blocking an intersection". Comment: "A vehicle stops or parks inside an intersection or enters one without room to clear it."
3. reo:NC_OBSTRUCTING_TRAFFIC. Label "obstructing traffic". Comment: "A stopped or parked vehicle blocks a travel lane or railroad tracks."
4. reo:NC_SIDEWALK_PARKING. Label "parking on a sidewalk". Comment: "A vehicle parks on a sidewalk and blocks the pedestrian path."
5. reo:NC_CROSSWALK_BLOCKING. Label "blocking a crosswalk". Comment: "A vehicle parks on a crosswalk or within the legal clearance distance of one (20 feet in California)."
6. reo:NC_ACCESSIBILITY_BLOCKING. Label "blocking accessible access". Comment: "A vehicle blocks a wheelchair ramp or uses a disabled-parking space or placard without entitlement."
7. reo:NC_DRIVEWAY_BLOCKING. Label "blocking a driveway". Comment: "A vehicle parks across a driveway."
8. reo:NC_FIRE_ACCESS_BLOCKING. Label "blocking fire access". Comment: "A vehicle parks at a fire hydrant, in a fire lane or at a fire station entrance."
9. reo:NC_POSTED_NO_PARKING. Label "parking where signs prohibit it". Comment: "A vehicle parks where posted signs prohibit parking, including peak-hour tow-away lanes."

Dangerous driving (rdf:type reo:DangerousDrivingCategory):
10. reo:NC_EVADING_POLICE. Label "evading police". Comment: "A driver flees or fails to yield to a police vehicle, including a vehicle pursuit."

Please also widen the comment on reo:NC_LOADING_ZONE_MISUSE to say that it covers commercial (yellow), passenger (white), truck, taxi-stand and short-term (green) zones.

Run the HermiT consistency check as for the November 29 release and record the result in HANDOFF.md.

## Part 2. Load San Francisco incident counts

Load reo:IncidentCount values from three DataSF sources. All three are public domain (Open Data Commons PDDL 1.0). Use the endpoint data.sf.gov; the old data.sfgov.org addresses redirect there.

**Rules for all three sources**
- Window: January 1, 2018 through the last complete month.
- Store counts only: one count per category, origin, place, month, hour of day (reo:countHourOfDay) and day of week (reo:countDayOfWeek), in local time. Do not use the deprecated time-of-day bands.
- Keep the three origins separate. Never sum counts across origins.
- Set reo:locationPrecision on every count. Set uko:valueCrashDerived false on every count.
- Record a uko:DataSource for each dataset, with its DataSF identifier and the PDDL licence.
- Drop rows with no location, rows with impossible dates, and rows whose code is not in the mapping. Report how many rows each rule dropped, per source and year.
- Keep individual rows only in working tables on the Mac mini, and delete those tables after the counts are checked. Export nothing at the record level.
- San Francisco only.

**1. Police Department Incident Reports (wg3w-h783).** Origin reo:ORIGIN_INCIDENT_REPORT. Place: the GKG intersection node nearest the record's point. The department changed its intersection list on April 24, 2024, so snap to the GKG's own nodes and do not rely on the cnn field. reo:locationPrecision "nearest intersection". Request only incident_datetime, incident_category, incident_subcategory, incident_description, latitude and longitude. Map these incident descriptions:
- reo:NC_DUI: "Driving While Under The Influence Of Alcohol", "Driving While Under The Influence Of Drugs" (only the versions without "w/Injury").
- reo:NC_RECKLESS_DRIVING: "Driving, Reckless" (only the version without "with Injury").
- reo:NC_SPEEDING: "Driving, Speeding".
- reo:NC_SIDESHOW: "Driving, Drag Racing", "Driving, Stunt Vehicle/Street Racing", "Driving, Reckless, Motorcycle Takeover (Dirt Bike, ATV, OHV)".
- reo:NC_EVADING_POLICE: "Evading a Police Officer Recklessly", "Evading a Police Vehicle or Bicycle", "Driving, Failure To Heed Red Light And Siren".
- reo:NC_ACCESSIBILITY_BLOCKING: "Vehicle, Disabled Placard Violation".
- Everything else is excluded. That includes "Traffic Violation Arrest" (no detail), licence offenses, every collision and hit-and-run record, and the "with injury" offenses.

**2. Law Enforcement Dispatched Calls for Service: Closed (2zdj-bwza).** Origin reo:ORIGIN_CALL_FOR_SERVICE. Place: the GKG intersection node nearest intersection_point. reo:locationPrecision "nearest intersection". Request only received_datetime, call_type_final, agency and intersection_point. Map these final call types:
- reo:NC_DUI: 152 DRUNK DRIVER.
- reo:NC_EVADING_POLICE: TP Traffic Pursuit.
- Everything else is excluded. That includes TRAFFIC STOP (585), BLOCKED SIDEWALK (921), every collision call (518, 519, 518HR, 519HR, 519L), and the Municipal Transportation Agency's citation and tow calls (587, 588, 409), which duplicate the citations in source 3.

**3. SFMTA Parking Citations and Fines (ab4h-6ztd).** Origin reo:ORIGIN_CITATION_OR_ARREST. Place: the GKG road segment nearest the point. reo:locationPrecision "point at issuance, snapped to the nearest segment".
- **Privacy:** this dataset publishes licence plate numbers. Request only citation_issued_datetime, violation, latitude and longitude through a $select list, so that plate numbers, plate states and citation numbers never reach the Mac mini.
- The full table holds about 24 million rows, and DataSF drops long aggregate queries on it. Download month by month.
- Classify by the violation code, not the description; some rows carry a mismatched description.
- Map these codes:
  - reo:NC_DOUBLE_PARKING: V22500H.
  - reo:NC_BLOCKING_BIKE_LANE: V21211.
  - reo:NC_BLOCKING_BUS_ZONE: V22500I.
  - reo:NC_RED_ZONE: TRC7.2.25.
  - reo:NC_LOADING_ZONE_MISUSE: TRC7.2.26, TRC7.2.27, TRC7.2.83, TRC7.2.38, TRC7.2.28.
  - reo:NC_TRANSIT_LANE_BLOCKING: TRC7.2.39.
  - reo:NC_INTERSECTION_BLOCKING: V22526A, V22526B, V22500A.
  - reo:NC_OBSTRUCTING_TRAFFIC: TRC7.2.70, V22521.
  - reo:NC_SIDEWALK_PARKING: V22500F.
  - reo:NC_CROSSWALK_BLOCKING: V22500B, V22500N.
  - reo:NC_ACCESSIBILITY_BLOCKING: V22500L, V22522, V22507.8A, V22507.8B, V22507.8C.
  - reo:NC_DRIVEWAY_BLOCKING: V22500E.
  - reo:NC_FIRE_ACCESS_BLOCKING: V22514, V22500.1, V22500D.
  - reo:NC_POSTED_NO_PARKING: TRC7.2.40, TRC7.2.41.
  - Every other code is excluded (street cleaning, meters, permits, overtime, plates and registration, and similar).

**Expected sizes, for your checks:** about 85,600 loading-zone citations in 2025, and about 1.2 to 1.4 million citations of all codes per year (0.79 million in 2020). Rows without coordinates run from 3.4 percent (2018) to 1.8 percent (2025). The police categories mapped above total about 7,000 records since 2018.

**Not covered:** none of the three sources marks an automated vehicle, so the automated-vehicle categories stay empty. The audit chat records this as a data gap.

When the load is done, please record the counts per category and source in HANDOFF.md. The audit chat will then run its acceptance queries as status jobs s305 onward. Your job numbers stay your own.
