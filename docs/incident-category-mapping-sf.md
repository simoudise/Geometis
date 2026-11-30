# San Francisco incident category mapping (approved by Evangelos on November 30, 2026)

Draft of November 30, 2026, by the ontology audit chat. Nothing is loaded until Evangelos approves this mapping. The code lists and counts below come from status job s304 and main-queue job 301 (public DataSF code lists, counts only; no plate numbers, record numbers or coordinates were requested). Counts cover January 2018 onward unless a row says otherwise.

The three approved layers are:
- **Curb and right-of-way violations** (layer C): a vehicle blocks a curb space, a lane, a crossing or an intersection.
- **Dangerous-driving enforcement** (layer D): police action against unsafe driving. A secondary outcome only; never a crash-prediction input.
- **Automated-vehicle incidents** (layer A).

Records tied to a collision are **crash-derived** (layer X): they carry uko:valueCrashDerived true and never feed crash prediction.

## 1. Police incident reports (wg3w-h783)

| layer | incident descriptions | rows since 2018 |
|---|---|---|
| D | Driving While Under The Influence Of Alcohol; ... Of Drugs | 2,502 |
| D | Driving, Reckless; Driving, Speeding; Driving, Drag Racing; Driving, Stunt Vehicle/Street Racing; Driving, Reckless, Motorcycle Takeover | 1,379 |
| D | Evading a Police Officer Recklessly; Evading a Police Vehicle or Bicycle; Driving, Failure To Heed Red Light And Siren | 3,153 |
| excluded (Evangelos, Nov 30) | Traffic Violation Arrest (no further detail) | 10,337 |
| C | Vehicle, Disabled Placard Violation | 14 |
| X, not loaded | Traffic Collision; Traffic Collision, Hit & Run, Injury; ... Property Damage; Death, Non-manslaughter Vehicle Accident | 3,306 |
| X, not loaded | Driving While Under The Influence, w/Injury (alcohol and drugs); Driving, Reckless, with Injury | 472 |
| excluded | Driving, License Suspended or Revoked; Driving, No License Issued | 9,800 |
| excluded | vehicle theft, theft from vehicles, vandalism to vehicles, recovered and impounded vehicles | not traffic behavior |
| dropped, reported | two hit-and-run rows coded "Gaming & Horse Racing (general)"; rows with no category | coding errors |

Layer A: no category or description marks an automated vehicle.

## 2. Dispatched calls for service (2zdj-bwza)

| layer | final call types (code) | calls since 2018 |
|---|---|---|
| excluded (Evangelos, Nov 30) | BLOCKED SIDEWALK (921), Police, Sheriff and HEART (the city's Homeless Engagement Assistance Response Team): the call type cannot separate vehicles from encampments or objects | 8,449 |
| D | DRUNK DRIVER (152); Traffic Pursuit (TP) | 5,445 |
| excluded (Evangelos, Nov 30) | TRAFFIC STOP (585): the call records neither the violation nor a location finer than the nearest intersection | 288,169 |
| X, not loaded | VEH ACCIDENT (518); INJURY VEH ACCIDENT (519, 519L); H&R VEH ACCIDENT (518HR); H&R INJURY ACCIDENT (519HR) | 62,595 |
| excluded as duplicates | TRAF VIOLATION CITE (587), TRAF VIOLATION TOW (588) and TOW TRUCK (409) from the Municipal Transportation Agency: the citations themselves are in the parking citation dataset | 897,000 approx. |
| excluded | TRAFFIC HAZARD (586), SUSPICIOUS VEHICLE (916), STOLEN VEHICLE (851), WANTED VEHICLE (1030), ABANDONED VEHICLE (596), AUTO BOOST / STRIP (852), MUNI INSPECTION (908) | outside the three layers |

A few hundred calls of these types carry no location; the loader drops them and reports the number.

## 3. SFMTA parking citations (ab4h-6ztd)

Codes from 2025 (the code list does not change much between years). Counts are 2025 citations.

| layer | violation codes | 2025 citations |
|---|---|---|
| C, loading and pickup | TRC7.2.26 yellow (commercial loading) zone 40,355; TRC7.2.27 white (passenger loading) zone 10,021; TRC7.2.83 truck zone 17,883; TRC7.2.38 taxi stand 16,770; TRC7.2.28 green (short-term) zone 587 | 85,616 |
| C, blocking traffic or transit | V22500H double parking 19,599; TRC7.2.70 obstructing traffic 12,236; V22500I bus zone 8,901; TRC7.2.39 transit-only lane 8,347; V21211 bike lane 5,903; V22526A and B blocking an intersection 425; V22500A parked in an intersection 396; V22500.1 fire lane 163; V22521 railroad tracks 31 | 56,001 |
| C, blocking crossings and sidewalks | V22500F on sidewalk 22,077; V22500N within 20 feet of a crosswalk 10,748; V22500B on a crosswalk 4,309; V22500L wheelchair access ramp 3,384; V22522 within 3 feet of a wheelchair ramp 186 | 40,704 |
| C, red curbs and access | TRC7.2.25 red zone 26,896; V22500E driveway 27,538; V22514 fire hydrant 6,251; V22507.8A, B and C disabled-parking zone 1,738; V22500D near a fire station 8 | 62,431 |
| C | TRC7.2.40 and TRC7.2.41 parking prohibited (posted signs, including peak-hour tow-away lanes) | 49,626 |
| excluded | street cleaning, meters, residential permits and overtime, plates and registration, curb grade, 72-hour parking, other permit and payment codes | about 1,000,000 |

Quality notes:
- 2025 shows rows where the description does not match the code (for example code TRC7.2.37 with description "STR CLEAN"). The loader classifies by code and reports the mismatches.
- Rows without coordinates: 45,827 in 2018 falling to 24,655 in 2025 (1.8 to 3.4 percent a year). The loader drops them and reports the number.
- Yearly totals: 1.33 million in 2018, 0.79 million in 2020 (pandemic year), 1.36 million in 2025.

## 4. Gaps

- **Layer A has no source here.** None of the three datasets marks an automated vehicle. The California DMV autonomous-vehicle collision reports (form OL 316) are collisions and so crash-derived. A non-collision source for automated-vehicle incidents still needs to be found.
- **Enforcement intensity.** Layer D counts measure where police enforce as much as where people drive dangerously. Any use of layer D must say so.
- **Speed cameras.** DataSF also publishes Automated Speed Enforcement citations (daily counts by camera). They could strengthen layer D. This draft leaves them out because they are outside the approved three sources.

## 5. Decisions

Made by Evangelos on November 30, 2026:
1. The mapping is approved.
2. Police "Traffic Violation Arrest" records with no detail are excluded: a count with no offense attached adds nothing.
3. TRAFFIC STOP calls are excluded: the call type does not say which violation prompted the stop, and the location is only the nearest intersection.

4. The posted "parking prohibited" codes (TRC7.2.40 and TRC7.2.41) go in layer C.
5. Crash-derived counts (layer X) are not loaded: the crash records already sit in the graph, and the loader drops these rows.

## 6. Codes to REO categories

REO 1.8.4 names eleven categories in the curb and dangerous-driving groups. The approved mapping needs ten more. Adding them is an ontology edit, so it belongs to the GKG build chat.

| REO category | status | source codes |
|---|---|---|
| reo:NC_DOUBLE_PARKING | exists | V22500H |
| reo:NC_BLOCKING_BIKE_LANE | exists | V21211 |
| reo:NC_BLOCKING_BUS_ZONE | exists | V22500I |
| reo:NC_RED_ZONE | exists | TRC7.2.25 |
| reo:NC_LOADING_ZONE_MISUSE | exists | TRC7.2.26 (yellow), TRC7.2.27 (white), TRC7.2.83 (truck), TRC7.2.38 (taxi stand), TRC7.2.28 (green, short-term) |
| reo:NC_TRANSIT_LANE_BLOCKING | new | TRC7.2.39 |
| reo:NC_INTERSECTION_BLOCKING | new | V22526A, V22526B, V22500A |
| reo:NC_OBSTRUCTING_TRAFFIC | new | TRC7.2.70, V22521 (railroad tracks) |
| reo:NC_SIDEWALK_PARKING | new | V22500F |
| reo:NC_CROSSWALK_BLOCKING | new | V22500B, V22500N |
| reo:NC_ACCESSIBILITY_BLOCKING | new | V22500L, V22522, V22507.8A, V22507.8B, V22507.8C; police "Vehicle, Disabled Placard Violation" |
| reo:NC_DRIVEWAY_BLOCKING | new | V22500E |
| reo:NC_FIRE_ACCESS_BLOCKING | new | V22514 (hydrant), V22500.1 (fire lane), V22500D (fire station) |
| reo:NC_POSTED_NO_PARKING | new | TRC7.2.40, TRC7.2.41 |
| reo:NC_DUI | exists | police DUI (alcohol, drugs; no injury); call type 152 DRUNK DRIVER |
| reo:NC_RECKLESS_DRIVING | exists | police "Driving, Reckless" |
| reo:NC_SPEEDING | exists | police "Driving, Speeding" |
| reo:NC_SIDESHOW | exists | police "Driving, Drag Racing", "Driving, Stunt Vehicle/Street Racing", "Driving, Reckless, Motorcycle Takeover" |
| reo:NC_EVADING_POLICE | new | police "Evading a Police Officer Recklessly", "Evading a Police Vehicle or Bicycle", "Driving, Failure To Heed Red Light And Siren"; call type TP Traffic Pursuit |

Origins: parking citations take reo:ORIGIN_CITATION_OR_ARREST; every row from the police incident report dataset takes reo:ORIGIN_INCIDENT_REPORT; dispatched calls take reo:ORIGIN_CALL_FOR_SERVICE. The three origins stay separate counts and are never summed.

Correction flagged on November 30: the BLOCKED SIDEWALK calls (921) in section 2 are not mapped here. HEART, the city's homeless outreach team, handled 5,176 of the 8,449 calls, so most of them probably concern encampments or objects rather than vehicles. The call type cannot tell the two apart. Evangelos decided on November 30 to leave these calls out.
