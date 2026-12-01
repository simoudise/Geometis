# Design note: curb zones, curb rules and parking prices (O8) (November 30, 2026)

Status: APPROVED by Evangelos on November 30, 2026 (13:03 Pacific), with the decisions in section 7. Written by the ontology audit chat. After approval, the GKG build chat implements the terms in its next UKO release and loads San Francisco data. The build chat may adjust names to fit its generators, but it should keep the structure and the acceptance tests in section 6.

Scope: San Francisco only. The design serves two catalog questions:
- **T3-8** (Test 3, research question 3; hypothesis H8): which curb locations near destinations serve pickups and drop-offs, and what rules govern each curb?
- **F10** (factor 10 of the fingerprint): what does on-street parking cost in the main business district, and how much curb is metered?

## 1. What UKO has now, and what is missing

UKO 15.8.1 records parking only coarsely. uko:StreetParking is a kind of uko:ParkingFacility (a point of interest). uko:hasOnStreetParking (true or false) and uko:parkingConfiguration (parallel, diagonal, none) describe a road segment. uko:AccessPoint mentions curbside parking zones in its comment, but no class records a stretch of curb, the rules that apply to it, the hours of those rules, who may use the curb, or what it costs.

The incident counts loaded on November 30 make the gap concrete. The graph now counts loading-zone, double-parking and red-zone citations on each road segment, but it cannot say whether that segment has a loading zone at all.

## 2. Alignment with the Curb Data Specification

The Open Mobility Foundation publishes the Curb Data Specification (CDS), an open standard for publishing curb locations and regulations. Its board approved version 1.0 in May 2022, and a version 1.1 followed. Its Curbs API describes curb zones, curb policies, the rules inside a policy, time spans and rates. The SFMTA's Digital Curb publishes San Francisco's curb inventory in CDS form.

This note copies the CDS structure, for the same reason the November 22 note aligned measured values with SOSA: the GKG can then take curb data from any city that publishes CDS without a new design. The note does not import a CDS ontology, because CDS is a JSON interface, not an OWL ontology.

## 3. Proposed UKO terms

**uko:CurbZone**, a subclass of uko:AccessPoint. One continuous stretch of curb on one side of one street segment, under one set of rules. Properties:
- uko:curbZoneOnSegment (object, functional): the uko:RoadSegment the zone lies along.
- uko:curbSide (string): "left" or "right" relative to the segment's digitized direction.
- uko:curbZoneLengthM (decimal): length in meters.
- uko:curbColor (object, functional): one uko:CurbColor individual (see below).
- uko:hasCurbPolicy (object): the uko:CurbPolicy that applies.
- uko:locationPrecision (string, as in REO): for example "meter point" or "blockface line".
- uko:valueSource (as for measured values): the uko:DataSource the zone came from.

**uko:CurbColor**, with individuals CURB_WHITE (passenger loading), CURB_YELLOW (commercial loading), CURB_GREEN (short-term parking), CURB_RED (no stopping), CURB_BLUE (accessible parking), CURB_UNPAINTED. The colors follow the California Vehicle Code and San Francisco's color-curb program.

**uko:ParkingMeter**, a subclass of uko:GeographicFeature. One meter or one space at a multi-space pay station. Properties: uko:meterPostId (string), uko:parkingSpaceId (string), uko:meterCapColor (string), uko:meterStatus (string: active, temporarily inactive, pay by plate), uko:meterOnZone (object: the uko:CurbZone the space belongs to).

**uko:CurbPolicy**. A named set of rules from one legal source. Properties:
- uko:hasCurbRule (object): the rules, in priority order.
- uko:policyValidFrom and uko:policyValidTo (date): the dates the policy is in force. An open-ended policy has no end date. Keeping both dates gives the graph a history of rates and rules, which hypothesis H10 (before and after an intervention) needs.
- uko:policyEnactedBy (string): the MTA Board resolution, when the source names one.
- uko:valueSource: the data source.

Many meters share identical schedules. The loader stores each distinct policy once and links every zone that uses it, so the graph holds thousands of policies, not 885,000 schedule rows.

**uko:CurbRule**. One rule inside a policy. Properties:
- uko:curbActivity (object): one uko:CurbActivity individual: ACT_PARKING, ACT_LOADING_PASSENGERS, ACT_LOADING_GOODS, ACT_NO_STOPPING, ACT_NO_PARKING, ACT_TOW_AWAY.
- uko:curbUserClass (object, any number): who the rule admits or excludes. Individuals: USER_ANY, USER_COMMERCIAL, USER_PERMIT_HOLDER, USER_ACCESSIBLE_PLACARD, USER_TAXI, USER_BUS, USER_MOTORCYCLE, USER_GOVERNMENT_PERMIT, USER_OVERSIZED_VEHICLE.
- uko:permitArea (string, any number): the residential permit area letters, when USER_PERMIT_HOLDER applies.
- uko:maxStayMinutes (integer): the time limit. Zero means no parking.
- uko:ruleDayOfWeek (object, any number): reo:DayOfWeek individuals, reused from REO so that curb rules and incident counts use the same days.
- uko:ruleStartTime and uko:ruleEndTime (time): the hours the rule applies, local time.
- uko:hourlyRateUSD (decimal): the price per hour, when the rule charges one.

**Place statistics for F10.** Factor 10 enters the fingerprint as uko:PlaceStatistic values, as the November 22 note set out: the share of curb length that is metered, and the median hourly meter rate on weekdays at noon, for the main business district and for each tract. The statistics are computed from the curb zones and rules, so they need no new terms.

## 4. San Francisco sources

| source | licence | supplies | known limits |
|---|---|---|---|
| Parking regulations (DataSF hi6h-neyh) | PDDL | blockface lines with time limits, permit areas, no-parking and tow-away rules, days, hours, MTA Board resolution date | excludes non-metered color curbs and curb cuts; the city says it "has not been comprehensively updated or vetted for accuracy" |
| Parking Meters (DataSF 8vzz-qzz9) | PDDL | meter points, post and space identifiers, cap colors, status, blockface and centerline identifiers; weekly updates | no schedules or rates |
| Meter Policies (DataSF qq7v-hds4) | PDDL | 884,797 schedule rows: dates in force, day, start and end time, schedule type, hourly rate, time limit; daily updates | DataSF does not define the schedule types (OP, FREE, PRE, ALT, TOW); about 503,000 rows carry no rate |
| Blue Curb Spaces (DataSF g69s-9jxr) | to confirm | accessible spaces | surveyed 2008 to 2011 |
| SFMTA Digital Curb | not stated; site reserves all rights | white, yellow, green and red curbs, taxi stands, transit zones, rates and hours, in CDS form | reuse permission requested by Evangelos on November 30; not loaded without it |

**What the public sources can and cannot answer.**
- F10 can be answered fully from the meters and meter policies.
- T3-8 can be answered only partly. Without the Digital Curb, the GKG knows metered spaces, time limits, tow-away hours and permit areas, but not where the white (passenger loading) and yellow (commercial loading) curbs are, except where a meter carries a loading schedule. T3-8 stays "partly covered" until the SFMTA grants reuse.

## 5. Places and the loader

- Meters snap to the nearest GKG road segment and side of street; each metered space becomes one short curb zone (about 6 m, the typical space length; the loader records the assumption).
- Blockface lines from the regulations dataset become curb zones along the segment they overlap most.
- The loader reports the share of meters and blockfaces it could not snap, per tract.
- Schedule types: the loader maps OP to a priced parking rule, FREE to an unpriced parking rule, TOW to a tow-away rule, and leaves PRE and ALT unmapped until their meaning is confirmed. It reports their row counts.
- Each source's quality warning goes into uko:valueSource, so that a query can see it.

## 6. Acceptance tests (San Francisco)

1. For every road segment with loading-zone citations (reo:NC_LOADING_ZONE_MISUSE), how many have a curb zone with a loading rule? A low share shows the color-curb gap, not a loader error.
2. Median weekday noon meter rate in the main business district (the tract set used for factor 10), with the count of meters behind it.
3. Share of curb length metered, by tract.
4. Every curb rule has an activity, at least one day, a start and end time, and a policy date in force.
5. For one meter, list its rate history from policyValidFrom dates.
6. No curb zone lacks a segment or a source.

## 7. Decisions recorded (Evangelos, November 30, 2026, 13:03 Pacific)

1. The structure in section 3 is approved.
2. uko:CurbZone is a subclass of uko:AccessPoint.
3. The blockface regulations are loaded, with the city's accuracy warning attached to their uko:DataSource.
4. The GKG proceeds with the public DataSF sources now. The Digital Curb is added only if the SFMTA grants reuse.

## 8. Implementation notes and later decisions (November 30, 2026, evening)

The GKG build chat released UKO 15.9.0 (commit a26f732) and loaded the San Francisco curb data (jobs 274 to 278, commit b5f1e31). It reported four deviations from the relay, each forced by an existing rule:
1. Dates and times use uko:CalendarDate and uko:TimeOfDay, not xsd:date and xsd:time, which lie outside the OWL 2 datatype map.
2. REO 1.8.6 states the range of uko:ruleDayOfWeek as reo:DayOfWeek, because UKO cannot import REO.
3. REO 1.8.6 widens the domain of reo:locationPrecision.
4. Three terms the note needed but did not name: uko:sourceQualityNote on uko:DataSource, and the place variables uko:VAR_METERED_CURB_SHARE and uko:VAR_MEDIAN_WEEKDAY_NOON_METER_RATE.

The audit chat accepts all four: none changes the design's structure.

Decisions by Evangelos (relayed at 17:46 Pacific):
5. Meters with yellow or red caps carry a commercial goods-loading rule (ACT_LOADING_GOODS for USER_COMMERCIAL), following the SFMTA's definition of those cap colors.
6. No curb paint color is set on meter zones; uko:curbColor stays empty for them.
7. Blue Curb Spaces (g69s-9jxr) is not loaded. It is a sign inventory rather than a curb inventory.
8. "The main business district" for factor 10 and acceptance test 2 is the set of census tracts in the city's Analysis Neighborhood "Financial District/South Beach".
