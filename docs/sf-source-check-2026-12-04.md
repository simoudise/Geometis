# San Francisco data sources for the GKG: availability check (December 4, 2026)

Synapse Partners, LLC. Confidential and proprietary.

Evangelos approved this check at 10:25 Pacific ("go"). It confirms what each candidate source offers, under which licence, with which fields and coverage. Nothing was loaded. Checks ran from the Mac mini (status jobs s294-s299) against the San Francisco open data portal (data.sf.gov; its full catalog, 717 datasets, read from https://data.sf.gov/data.json) and from web searches for sources outside the portal. Row counts and date ranges were read on December 4, 2026.

## 1. Sources outside the city portal

| Source | What it holds | Licence and access | Coverage | Fit to the graph |
|---|---|---|---|---|
| NHTSA Standing General Order crash reports (ADS file) | One row per report of a crash involving an automated driving system: reporting entity, month and year, city and state, roadway type, speed, crash partner, damage, injury severity. A crash can have several reports (manufacturer and operator). Dates are month and year only | Public CSV on nhtsa.gov, released monthly; NHTSA warns that reports may be incomplete or unverified | July 2021 to the latest monthly release | Location is city level, not street level, so the reports attach to the City entity, not to segments. Counts of Waymo reports in San Francisco by month and crash partner |
| California DMV autonomous vehicle collision reports (form OL 316) | One PDF per collision: date and time, location by street names, both vehicles' movements, damage, narrative | Public PDFs on dmv.ca.gov; the DMV counted 966 reports as of March 27, 2026; reports before 2019 on request | 2019 to present; one form per collision | Street names and time allow attachment to an intersection or segment. The PDFs need text extraction; a model or a parser reads each form. This is the only public street-level record of Waymo collisions in San Francisco |
| California DMV disengagement and mileage reports | Annual CSV files of autonomous miles and disengagements by manufacturer and vehicle | Public CSVs | By reporting year | City-wide exposure only |
| CPUC AV quarterly reports | Passenger-service trips, miles and, since 2025, incident-level stoppage events; earlier pilot reports included trip-level and monthly tract reports | Public on cpuc.ca.gov; templates changed on January 1, 2025 | 2020 onward, by quarter | Tract-level trip activity where published: Waymo demand by tract. Needs a read of each quarter's files before any load |
| Bay Wheels trip histories (Lyft) | Each trip anonymized: start and end time, start and end station or coordinates, ride type, member or casual | Public monthly files under the Bay Wheels License Agreement (terms to read before loading) | 2017 onward | Observed bike trips between stations: the only public observed-trip source in San Francisco |
| 511 SF Bay open data (MTC) | GTFS, GTFS-realtime vehicle positions and trip updates for Muni and other operators; historic monthly regional GTFS with observed arrival times; Work Zone Data Exchange feed | Free with an API token that Evangelos must request himself; acknowledgment of 511.org required; 60 requests per hour by default | Live, plus monthly history | Historic observed arrivals give Muni travel times and delays by segment without live capture |
| Caltrans PeMS | Freeway detector volumes and speeds every 5 minutes | Free account that Evangelos must create himself | Freeways only (about 189 km of motorway in the San Francisco graph) | Exposure and speeds on freeways only |

## 2. City portal datasets (all under Open Data Commons PDDL 1.0 unless stated)

| Dataset (id) | Rows | Coverage or freshness | Key fields | Fit to the graph |
|---|---|---|---|---|
| Automated Speed Enforcement Citations (d5uh-bk84) | 27,734 daily rows | Apr 1, 2025 to Sep 30, 2026; 56 camera sites; 357,753 citations | date, site, direction, posted speed, average ticketed speed, counts 11-15, 16-20 and 21+ mph over | Speeding by segment and day; a before-and-after design like C2SMART's camera study |
| Red Light Camera Citations (uzmr-g2uc) | 722 | Jan 2024 to Sep 2026; 13 intersections | intersection, direction, violation type, month, count | Red-light running at 13 intersections |
| Traffic Crashes Resulting in Injury (ubvf-ztfx) | 66,991 | 2005 to Oct 31, 2026 | case id, CNN of the intersection and segment, date and time, weather, severity, parties | The city's own geocoding of each crash to a street centerline (CNN); a check on our TIMS attachment. Companion tables: parties (8gtc-pjc6), victims (nwes-mmgh), fatalities (dau3-4s8f) |
| 2024 High Injury Network (enwt-3u8m) | 5,917 segments | 2020-2024 crashes | CNN segment key, street, length | Replaces or updates the HIN layer now in the graph (check its vintage) |
| Speed Limits per Street Segment (3t7b-gebn) | 16,083 | Updated Nov 30, 2026 | CNN, speed limit, school zone and its limit, MTA Board date, install date | Official posted limits and school zones, replacing OSM and Overture limits where they differ |
| Mid-Block Traffic Calming Areas (abhw-ffzx) | 1,687 | Updated Nov 30, 2026 | CNN, measure (speed hump, cushion, raised crosswalk, chicane), units, install month and year, status | Countermeasures with install dates |
| Intersection-Level Traffic Calming Devices (bp3t-bd4t) | 355 | Apr 2026 | CNN, measure, install date, status | Countermeasures at intersections |
| Traffic Signals (ybh5-27n2) | 1,507 | Quarterly | CNN, signal type, pedestrian signal, accessible pedestrian signal, red-light camera, upgrade year | Intersection control (audit item O2) |
| Greenwave Bicycle Signals (a5zr-cehj), Traffic Circles (c5wg-gcqb) | 47; small | 2024-2025 | CNN | Countermeasures |
| MTA Bike Network Linear Features (ygmz-vaxd) | 5,484 | Quarterly; Oct 2026 | CNN, facility type, buffered, raised, contraflow, install year and month | Bikeway class and install date per segment |
| Slow Streets (hkz3-itiu) | 240 | Jan 2024 | CNN, status, install date | Countermeasure |
| Continental Crosswalks (g9zy-srvv) | 9,678 | Feb 2025 | intersection CNN, install year | Countermeasure |
| Painted Safety Zones (vtn2-q8ky) | 286 | Feb 2026 | CNN, install date, MTA Board date | Countermeasure |
| Curb Ramps (ch9w-7kih) | 50,098 | Public Works; quarterly | CNN, condition score, detectable surface, slope | Accessibility of crossings |
| Pavement Condition Index (5aye-4rtt; history 78va-8dhi) | 19,475 | Updated Dec 4, 2026 | CNN, PCI score, date, functional class | Pavement condition per segment |
| Street-Use Permits (b6tj-gt35) | 1,239,559 | Backfilled history; daily | CNN, permit type, purpose, start and end dates | Work zones and temporary obstructions by segment and date |
| Temporary Street Closures (8x25-yybr; WZDx form 4ftp-yz2f, CC0) | | Daily | closure geometry, dates | Closures for events and construction |
| 311 Cases (vw6y-z8j6) | 9,116,990 | Jul 2008 to today; nightly | service name and subtype, date, location | Blocked driveways, abandoned vehicles, street defects: counts by segment and month (aggregates only) |
| SFMTA Bike and Scooter Citations (yub4-8dgt) | 132,439 | Dec 2026 | violation type, device type, date, location | Micromobility parking and riding violations |
| Taxi Trips (m8hk-2ipk) | 4,129,083 | Dec 1, 2022 to May 31, 2024; not updated since Apr 2025 | pickup and drop-off coordinates and times, hail type, paratransit flag, fare, distance | Observed taxi trips. The table also holds driver and vehicle identifiers: load only aggregates (trips by origin and destination tract and hour), never records |
| Transit Vehicle Location History (x344-v6h6 and yearly tables) | | Latest table ends Dec 30, 2021 | vehicle, time, position, heading, speed | Stale; use 511 historic observed arrivals instead |
| Zoning Districts (3i4a-hu95), Parcels (acdm-wktn, 236,580) | | Daily | zoning code, parcel geometry | Land use for site profiles and the fingerprint |
| Bike Volume - Manual Counts (v4v2-5x7s) | 119 | 2006-2017 | location, yearly PM counts | Too old and thin |
| Speed Limit Compliance (wytw-dqq4) | | 2004-2009 | | Too old |

The portal has no public Muni ridership by stop: the SFMTA publishes boardings by route and month as dashboard downloads (sfmta.com/MuniData), based on automatic passenger counters. Route-level monthly boardings can attach to routes, not to stops.

## 3. One engineering step serves most of the city datasets

Almost every SFMTA and Public Works dataset above keys its rows to the city's street centerline network (CNN), the identifier of the city's Streets Active and Retired dataset (3psu-pn9h). The graph's segments come from Overture. A one-time crosswalk from CNN segments and intersections to our segments and intersection nodes (match by geometry, with the city's street names as a check) would let speed limits, calming, signals, bikeways, crosswalks, pavement, permits and the city's own crash geocoding attach without separate snapping for each dataset.

## 4. Gaps that public data cannot fill

Street-level automated-vehicle exposure (Waymo miles by segment), observed curb occupancy, pedestrian volumes, and speeds on surface streets. The NHTSA reports locate crashes only to a city. Intersection video, which C2SMART has in New York, has no public San Francisco counterpart.

## 5. Proposed load order (each a separate approval)

1. CNN crosswalk (prerequisite for 2-4).
2. Safety countermeasures with install dates, official speed limits and school zones, signals, bikeways, 2024 High Injury Network.
3. Automated speed enforcement and red-light camera citations.
4. Street-use permits and closures (work zones), pavement condition, 311 counts.
5. NHTSA ADS reports (city level) and DMV OL 316 collision reports (street level; needs a form reader).
6. 511 historic observed arrivals (needs Evangelos's 511 token); Bay Wheels trips (after reading its licence); taxi trips as aggregates; CPUC AV reports.

*Synapse Partners, LLC — Confidential and Proprietary*
