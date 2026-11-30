# Prompt for the GKG build chat: curb zones, curb rules and parking prices (O8)

From the ontology audit chat, November 30, 2026. Evangelos approved the design at 13:03 Pacific.

---

This is a message from the ontology audit chat, relayed by Evangelos. He approved the design on November 30, 2026. The full design is in docs/ontology-design-note-o8-curbs.md on branch ontology-audit (latest commit). Please read it before you start; this message summarizes it. Do the work in two parts, in order. You may adjust term names to fit your generators, but keep the structure and the acceptance tests in section 6 of the note.

## Part 1. UKO enhancement (your next UKO release)

Add these terms. The design follows the Open Mobility Foundation's Curb Data Specification (CDS) Curbs API (curb zones, policies, rules, time spans, rates), so that any city publishing CDS can be loaded later without a new design. Do not import a CDS ontology; CDS is a JSON interface.

Classes:
- uko:CurbZone, a subclass of uko:AccessPoint (Evangelos's decision). One continuous stretch of curb on one side of one road segment, under one set of rules.
- uko:CurbColor, with individuals CURB_WHITE (passenger loading), CURB_YELLOW (commercial loading), CURB_GREEN (short-term parking), CURB_RED (no stopping), CURB_BLUE (accessible parking), CURB_UNPAINTED.
- uko:ParkingMeter, a subclass of uko:GeographicFeature. One meter, or one space at a multi-space pay station.
- uko:CurbPolicy. A set of rules from one legal source, with the dates it is in force.
- uko:CurbRule. One rule inside a policy.
- uko:CurbActivity, with individuals ACT_PARKING, ACT_LOADING_PASSENGERS, ACT_LOADING_GOODS, ACT_NO_STOPPING, ACT_NO_PARKING, ACT_TOW_AWAY.
- uko:CurbUserClass, with individuals USER_ANY, USER_COMMERCIAL, USER_PERMIT_HOLDER, USER_ACCESSIBLE_PLACARD, USER_TAXI, USER_BUS, USER_MOTORCYCLE, USER_GOVERNMENT_PERMIT, USER_OVERSIZED_VEHICLE.

Properties:
- On uko:CurbZone: uko:curbZoneOnSegment (object, functional, range uko:RoadSegment); uko:curbSide (string, "left" or "right" relative to the segment's digitized direction); uko:curbZoneLengthM (decimal); uko:curbColor (object, functional, range uko:CurbColor); uko:hasCurbPolicy (object, range uko:CurbPolicy). Widen the domains of reo:locationPrecision and uko:valueSource to include uko:CurbZone.
- On uko:ParkingMeter: uko:meterPostId (string); uko:parkingSpaceId (string); uko:meterCapColor (string); uko:meterStatus (string); uko:meterOnZone (object, range uko:CurbZone).
- On uko:CurbPolicy: uko:hasCurbRule (object, range uko:CurbRule); uko:policyValidFrom and uko:policyValidTo (xsd:date; an open-ended policy has no end date); uko:policyEnactedBy (string, the MTA Board resolution when known); uko:valueSource.
- On uko:CurbRule: uko:curbActivity (object, functional, range uko:CurbActivity); uko:curbUserClass (object, range uko:CurbUserClass); uko:permitArea (string); uko:maxStayMinutes (integer; zero means no parking); uko:ruleDayOfWeek (object, range reo:DayOfWeek, reused from REO so that curb rules and incident counts share days); uko:ruleStartTime and uko:ruleEndTime (xsd:time, local time); uko:hourlyRateUSD (decimal).

Factor 10 of the fingerprint uses existing uko:PlaceStatistic values: the share of curb length that is metered, and the median weekday noon meter rate, for the main business district and for each tract. No new terms are needed for these.

Run the HermiT consistency check with witness individuals (a metered curb zone with a priced weekday rule; a blockface zone with a residential-permit rule; a tow-away rule) and record the result in HANDOFF.md.

## Part 2. Load San Francisco curb data

Sources (all on data.sf.gov; the PDDL licence covers the first three; confirm Blue Curb Spaces' licence before loading it):
1. **Parking regulations (hi6h-neyh).** Blockface lines with regulation, days, hours, hrlimit, rpparea1 to rpparea3, exceptions, from_time, to_time and enacted (the MTA Board resolution month). Evangelos decided to load them despite the city's warning that the dataset "has not been comprehensively updated or vetted for accuracy". Record that warning in the uko:DataSource.
2. **Parking Meters (8vzz-qzz9).** Points with post_id, parking_space_id, cap_color, active_meter_flag (keep M and T), on_offstreet_type (keep on-street), jurisdiction, blockface_id, street_seg_ctrln_id.
3. **Meter Policies (qq7v-hds4).** About 885,000 schedule rows with startdate, enddate (2200-12-31 means open-ended), dayofweek, starttime, endtime, scheduletype, hourlyrate, timelimitminutes, keyed by post_id and parking_space_id.
4. **Blue Curb Spaces (g69s-9jxr),** if its licence is public. Accessible spaces from SFpark surveys of 2008 to 2011; record the survey years.

Do not load the SFMTA Digital Curb. Its reuse terms are unknown, and Evangelos has asked the SFMTA for permission.

Loader rules:
- Meters snap to the nearest GKG road segment and side of street. Each metered space becomes one curb zone about 6 m long; record that assumption in the data source.
- Blockface lines become curb zones along the segment they overlap most.
- Store each distinct schedule once as a uko:CurbPolicy and link every zone that uses it.
- Schedule types: OP becomes a priced parking rule, FREE an unpriced parking rule, TOW a tow-away rule. Leave PRE and ALT unmapped, and report their row counts and a few example schedules, so that their meaning can be confirmed.
- Keep past policies with their dates; do not keep only the current one.
- Report, per tract, the share of meters and blockfaces that could not be snapped.
- San Francisco only.

When the load is done, record in HANDOFF.md the counts of curb zones, policies and rules by source and color, the unmapped schedule types, and the snap failures. The audit chat will then run the acceptance tests in section 6 of the design note as status jobs from s308. Your job numbers stay your own.
