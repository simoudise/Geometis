# GKG full build: methodology

Version: November 22, 2026, 14:15 Pacific (ontology release 2026-11-22b). This file is the complete method for the full geospatial knowledge graph (GKG) of San
Francisco and the five Contra Costa cities (Antioch, Concord, Pittsburg, Pleasant Hill, Walnut Creek). It replaces
the method notes scattered across the Step 1 inventory, `docs/gkg-full-decisions.md`, the Step 2 feasibility study
and the Step 3 build report; those files remain as the record of how each decision was reached. The relation-by-relation
definitions with counts are in the data dictionary (`docs/gkg-full-data-dictionary.md`; the Drive copy carries counts).

## 1. Purpose and scope

The GKG stores every relation from Synapse's ontologies that public data supports for the two geofences
`us-ca-san-francisco` and `us-ca-contra-costa-5`. Each edge records where it came from (source, method, code version,
ontology release) so that a reader can trace and reproduce it. The graph holds no client trip data: every input is
public data (Tier P), and crash records (Tier R) appear only in relations marked crash-derived.

The build ran in three steps, and each step stopped for Evangelos's approval:

1. Inventory (November 20): all object properties in the ontologies, classified by whether the data supports them.
2. Feasibility (November 20): sample runs that sized every relation family and timed the build.
3. Build (November 20, revised November 22): entities, edges, provenance, distance measurements, checks.

## 2. Inputs

| Input | Version | Used for |
|---|---|---|
| Overture Maps transportation, buildings, places | release 2026-10-21.0 | road segments, intersections, pedestrian network, rail, buildings, places, brands, truck access rules |
| OpenStreetMap, Northern California extract (`norcal.osm.pbf`) | 2026-10-21 | parks and other common spaces, natural areas, parking facilities |
| US Census TIGER/Line 2024; ACS 5-year | 2024; 2019-2023 | census tracts, cities (places with legal/statistical area code 25 or 57), counties |
| GTFS feeds from the Mobility Database archive | one dataset per feed, nearest to the reference service day (listed in `gkg.build.source_versions`) | stops, routes, agencies, trips, stop times, calendars, exceptions, transfers, Fares v1 |
| Bay Wheels GBFS 2.3 | downloaded 2026-11-20 | bike-share system and stations |
| DataSF: SF Find Neighborhoods (pty2-tcw4), Analysis Neighborhoods (j2bu-swwd), Supervisor Districts 2022 (f2zs-jevy), 2024 High Injury Network (enwt-3u8m) | downloaded 2026-11-20 | neighborhoods, supervisor districts, High Injury Network |
| MTC Priority Development Areas, Plan Bay Area 2050+ | downloaded 2026-11-20 | districts and transit-station anchors |
| TIMS (SafeTREC) SWITRS crash records | downloaded 2026-11-10 | crash records, collision factors, lighting, weather, road surface (crash-derived only) |

| American Community Survey (ACS) 5-year, table-based summary files | 2020-2024 | tract statistics with margins of error: B01003 population, B19013 median household income, B19001 households by income, B25044 vehicles available, B08301 means of transportation to work |
| LEHD Origin-Destination Employment Statistics (LODES8), workplace area characteristics, all jobs (S000, JT00), with the LODES8 block crosswalk | 2024 | job counts by block, summed to tracts, the city and H3 cells |
| 2020 Census block populations and internal points (TIGER/Line 2020 tabblock20, California file) | 2020 | population weights inside San Francisco tracts (factors 3 and 5) |
| TIGER/Line 2024 tracts and places (ALAND) | 2024 | land area |

The public downloads sit on the Mac mini in `~/geometis-data/gkg/public/2026-11-20/` with `MANIFEST.tsv` (URL, time,
size, SHA-256 and feature count of each file); the November 22 downloads sit in `~/geometis-data/gkg/public/2026-11-22b/`
and are listed with their SHA-256 in `gkg.download_manifest`. The ACS files are those the tract stage cached.

## 3. Ontologies

The build classifies and checks against the coordinated release 2026-11-22b: UKO 15.8.0, TKO 8.5.2, MLO 1.8.0,
REO 1.8.0 and FKO 1.2.4 (`01-ontologies/`, commit 3531fef). UKO 15.8 imports the SOSA module (Sensor, Observation,
Sample, and Actuator, the core of the W3C Semantic Sensor Network ontology, Recommendation of October 19, 2017),
stored with its provenance in `01-ontologies/external/`. `tools/make_release_2026_11_22b.py` produces 15.8 and its
companions from the earlier release of the same day, which `tools/make_uko_15_7.py` and
`tools/make_companions_2026_11_22.py` produce from the November 20 release; each file's header carries its change log.
UKO 15.8, MLO 1.8.0 and REO 1.8.0 implement the design note "O4 O5 incidents" that Evangelos approved on November 22:
measured values aligned with SOSA, place statistics (O4), the fingerprint (O5), transfer evaluations, and
police-reported incidents other than collisions, stored as monthly counts. `tools/check_stack.py` reports zero problems (no undeclared term, every property with a domain and a
range, OWL 2 datatypes only, every import present), and the HermiT reasoner finds the five ontologies consistent,
also with test individuals of every class and property that 15.7 changed or added.

UKO 15.7 exists because the November 20 build showed eight property domains to be narrower than the data
(sharesBuildingWith, insideMall, partOfChain, operatedByOrg, nearestTransitStop, hasDataSource,
pathThroughCommonSpace, constrainsSegment) and two subclass axioms to be missing (schools and hospitals as
vulnerable-population facilities, Evangelos's decision B1). At Evangelos's request it also carries items O2, O3 and
O12 of the ontology sufficiency audit, part 1 (November 22, section 4): an intersection control type on graph nodes
(uko:hasControlType), traffic, pedestrian and cyclist volume observations (uko:TrafficVolumeObservation), and smaller
additions (numeric maximum grade, typical lane width, pavement condition index, a real-time flag on data sources,
airport enplanements). REO 1.7.0 carries item O1: a crash-to-segment relation (reo:onRoadSegment), the KABCO
severity scale with a per-state mapping table (reo:SeverityCodeMapping; California SWITRS rows included),
source-neutral crash fields, and crash-derived marks on every crash-record term. TKO, MLO and FKO change only
because each imports UKO by version; TKO also corrects one comment that cited the old domain of uko:hasDataSource.
Tests 1 and 2 stay frozen on UKO 15.5 and its companions.

## 4. Entities

- Every entity gets one row in `gkg.entity`: an integer key (`eid`), its URN, its geofence, its UKO or REO class and
  its source table. The Contra Costa and San Francisco extents overlap, so an entity is unique by geofence and URN,
  and the same Overture feature can have one key in each geofence.
- Entities from the earlier builder stages keep their URNs and classes. Pedestrian edges become uko:SidewalkSegment,
  uko:Crosswalk, uko:Cycleway, uko:Trail (Overture class `path`) or uko:PedestrianNetworkEdge.
- Landmark classes (decision 5 of Step 3): a place with Overture category `performing_arts_venue` is a uko:Theater;
  within `performing_arts_venue` and `music_venue`, a name containing "opera" makes it a uko:OperaHouse, and a name
  containing "symphony", "concert hall", "philharmonic" or "music hall" makes it a uko:ConcertHall; a government
  place named "city hall" is a uko:CityHall. These overrides live in `gkg.entity` only; the stage-3 place mapping
  does not yet carry them.
- New entities from public data sit in `gkg.aux_entity` with their geometry: neighborhoods, supervisor districts,
  Priority Development Areas, cities and counties, city blocks, common spaces, natural areas, parking facilities,
  brand organizations, data-source records, High Injury Network features and the network itself, intersection risk
  profiles, truck restrictions, trips, stop times, service exceptions, fare products, service areas and Bay Wheels
  stations and system.
- New URNs follow `urn:urban-kg:<Class>:<scheme>:<id>`. The id is the publisher's identifier where one exists (DataSF,
  MTC, TIGER GEOID, OpenStreetMap id, GBFS station id); otherwise it is a hash, with the scheme `gkgfull` for derived
  entities such as city blocks and service areas. GTFS-derived entities use the builder's UUID-5 namespace, so a
  trip's URN is the same whenever the same feed and trip id are loaded.
- City blocks (decision 4): the faces of the street network formed by all named-class roads except service roads,
  tracks, motorways, ramps, tunnels and bridges, kept when their area lies between 200 m² and 2 km².
- Truck restrictions: one entity per Overture access rule whose mode list contains `hgv`. A rule of access type
  `designated` is a uko:TruckRouteDesignation; any other is a uko:RegulatoryRoutingConstraint.
- Brand organizations: one uko:Organization per distinct brand name (case-insensitive) in each geofence.
- Crash records: one reo:HistoricalIncidentRecord per TIMS case attached to the network in that geofence (stage 4).
- `gkg.entity_type` holds extra asserted types. Under UKO 15.7 it is empty; the November 20 build used it for the
  types that 15.7 now states as axioms.

## 5. Edges and provenance

- `gkg.edge` holds one row per edge: relation code, subject key, object key, provenance code and, for relations that
  carry a distance, `value_m` in meters.
- A symmetric relation is stored once, with subject key < object key. Of an inverse pair only one property is stored
  (for example uko:within, not uko:contains).
- An edge never joins two geofences.
- `gkg.provenance` has one row per way of producing a relation's edges: source, method, code version, ontology release
  and the crash flag. `gkg.relation_type` holds each relation's domain and range as read from the ontology, its
  symmetry, its inverse and the rule in words.
- `gkg.distance_measurement` holds each uko:DistanceMeasurement: subject, target, straight-line meters, walking meters,
  whether the measure goes to a point or a boundary, and whether the subject lies inside the target.
- uko:veryNear is not stored separately: it is uko:near with `value_m` of 50 m or less (view `gkg.rel_very_near`).
  uko:onSameBlock is computed at query time from uko:within building -> city block.

## 6. Geometry and networks

- All metric work uses California Albers (EPSG:3310); stored geometry stays in WGS 84 (EPSG:4326).
- Points: places and stops use their points; buildings use a point on their surface; road segments use their
  midpoint where a relation needs a point.
- Walking network: road segments except motorways, pedestrian edges and the access points that join the two layers
  (zero length). Walking distances use Dijkstra's algorithm (SciPy) with a 2 km limit; each end snaps to its nearest
  network node, and the snap distances are added. A walking distance is left empty when the walk exceeds 2 km.
- Districts: the straight distance goes to the district boundary (zero inside); the walking distance goes to the
  nearest network node inside the district or within 20 m of it, so it can be up to about 20 m shorter than the
  straight distance.

## 7. Relation rules

Section 14 lists every relation with its ontology domain and range and the rule the build applies. The rules carry
Evangelos's decisions: the distances of decision B1 (near 200 m, veryNear 50 m, nearTransitStop 400 m, vulnerable
facilities 200 m, street access 30 m, bike lane and sidewalk 50 m, parking 100 m, truck parking 500 m), the road
hierarchy of B3, the commercial rule of B4, the transit rules of B5, the High Injury Network rule of B6, the
recreation rule of B7, the landmark and district distances (2 km, straight and walking), and on November 22 the
crosswalk rule and government buildings as landmarks.

Two rules rest on measurements made for this purpose:

- Crosswalks (November 22): Overture crosswalk edges seldom cross the road centerline, so a geometric crossing test
  found 11 to 44 of 18,980. The build links a crosswalk to the road segment nearest its midpoint when that segment
  lies within 7 m and runs within 30 degrees of perpendicular to the crosswalk. The cut-offs come from the measured
  distribution (status job s222): 79 to 95 percent of crosswalks within 7 m run across the road, against 53 percent
  at 7 to 8 m and less beyond. Evangelos asked for the tightest constraint that keeps accuracy.
- Government buildings stay landmarks for distance measurements (Evangelos, November 22): many kinds of traveler go
  to them, and governments build mobility infrastructure around them quickly (for example under the Americans with
  Disabilities Act).

Crash records link to REO individuals through SWITRS codes, exact matches only:

| SWITRS field | Codes -> REO individual |
|---|---|
| Collision type | A head-on, B sideswipe, C rear end, D broadside, F overturned, G vehicle-pedestrian, E and H other |
| Lighting | A daylight, B dusk or dawn, C dark with street lights, D dark without street lights, '-' not stated |
| Road surface | A dry, B wet, C snowy or icy, D slippery, '-' not stated |
| Weather (WEATHER_1) | A clear, B cloudy, C raining, D snowing, E fog, G windy, '-' not stated |
| Primary collision factor category | 01 DUI, 03 unsafe speed, 04 following too closely, 07 unsafe lane change, 21 unsafe starting or backing, 00 unknown; other codes get no edge |
| Collision severity -> KABCO | 1 fatal K, 2 severe injury A, 3 other visible injury B, 4 complaint of pain C, 0 property damage only O (REO rows reo:SEVMAP_SWITRS_CA_*) |

## 8. Place statistics and fingerprints (UKO 15.8)

`relations/stats_build.py` loads these for the San Francisco geofence, in the order Evangelos set: statistics from
`gkg.census_tract`, then LODES and ACS B08301, then the tract fingerprints.

- **Storage.** Every measured value is an entity (uko:PlaceStatistic or uko:FactorValue) with one row in
  `gkg.measured_value`: number, unit, margin of error and confidence level, period, procedure, source table and the
  other value properties of UKO 15.8. Its area, variable, source, procedure and mode are edges.
- **Tract statistics** (all 261 tracts of the geofence): population, households, median household income,
  households below 35,000 dollars and at 100,000 dollars or more, share of households with no vehicle (ACS
  2020-2024), land area (TIGER 2024 ALAND). Margins come from the summary files at the 90 percent level. A sum of
  lines takes the square root of the summed squared margins; a share uses the Census Bureau's proportion formula and
  falls back to the ratio formula when the proportion formula fails.
- **City of San Francisco:** the same figures summed over its 244 tracts (the city and the county coincide), and
  the land area of the TIGER place (GEOID 0667000). The city's median income is not derived from tract medians.
- **Jobs:** LODES8 2024 jobs by block, placed by the block's internal point from the LODES crosswalk, summed per
  tract, for the city, and per H3 cell at resolution 8 for every cell of the city that holds a job. The period
  recorded is the second quarter of 2024, the LODES reference quarter; this reading of the LODES documentation still
  needs checking.
- **Commute mode shares:** ACS B08301, workers 16 and over and the share of each of ten modes per tract and for the
  city, with margins.
- **Jobs reachable on foot within 30 minutes** (variable uko:VAR_JOBS_REACHABLE, mode walk, threshold 30): from the
  tract's population-weighted centroid (2020 block populations), on the walking network, at 4.8 km/h (2,400 m).
  The walking speed is an assumption; jobs at blocks more than 200 m from the network are not counted. Car and
  transit reach wait for a router.
- **Tract fingerprints**, version `sf-tract-v1`, for the 244 San Francisco tracts, with nine components from the
  factors defined at tract level in the Fingerprint Factor Specification (draft v0.1):
  - Factor 1, street pattern, on vehicular segments (all road classes except tracks, parking aisles and driveways),
    each assigned to the tract that holds its midpoint: (a) orientation order phi = 1 - ((H - 1.386)/(3.584 -
    1.386))^2, with H the Shannon entropy of segment bearings (start to end, on the ellipsoid) in 36 bins of 10
    degrees centered on multiples of 10, weighted by length and counted in both directions (Boeing 2019); (b)
    circuity = total segment length / total straight-line distance between segment ends; (c) the shares of
    intersection nodes with four or more ways and of dead ends, among nodes whose degree is not 2; (d) the median
    block shape factor (block area / area of the circle on the block's longest internal distance) over the city
    blocks whose point on surface lies in the tract. Part (d) stores the median, not the full histogram in
    logarithmic area bins that the specification describes.
  - Factor 3: jobs reachable on foot within 30 minutes, as above.
  - Factor 5: share of residents (2020 block populations; the specification's scaling to ACS totals cancels in a
    share) within 400 m of network walking of a stop with at least four departures in each hour from 07:00 to 19:00,
    on each feed's stored reference service day (most San Francisco feeds: Wednesday, April 17, 2024; the
    specification asks for the second Tuesday of the target month). The snap distance of the stop is not added.
  - Factor 8: median household income and the share of households with no vehicle. The income segregation index
    is a city-level measure and is computed at query time from the tract income bands.
  - Reference set `sf-tracts-2026-11-22`: the tracts with population and all nine components (234 of 244). Each
    component is standardized against it (sample standard deviation). Tracts outside the set keep their raw values
    and no standardized value.
  - Distances between every pair of reference-set tracts: weighted Euclidean over the standardized components; each
    factor weighs 1, split equally over its components (weights version `equal-factor-v1`). Each pair is stored once.
  - Factor 7's scaling adjustment applies across cities and is not used at tract level (uko:scalingResidual false).
- **Incident counts** (REO 1.8.0) are not loaded: they wait for the ontology audit chat to confirm each source's
  fields and licence.

### 8a. AlphaEarth embeddings (MLO 1.9.0, November 29, 2026)

Source: Google's AlphaEarth Foundations Satellite Embedding V1 annual layers for 2017 to 2025 (bucket
gs://alphaearth_foundations, read over HTTPS, CC-BY 4.0). `aef/fetch_aef.py` stores the raw 8-bit values for one
window: the extent of San Francisco's road segments plus 1 km, on the 10 m grid of UTM zone 10N (EPSG:32610). The
source tiles store rows from south to north; the script reads them through a warped view with nearest-neighbour
sampling, which copies pixels one to one because both grids lie on multiples of 10 m.

`aef/aef_pool.py` applies the rules Evangelos set on November 29. A road segment takes every pixel whose centre lies
within 15 m of its line. A census tract takes every pixel whose centre lies on its land, after TIGER/Line 2024 area water
of its county is removed; a tract that extends past the window is pooled over the part inside it, and its coverage share
records how much of its land the window holds. Pooling follows Google's published procedure: each value q becomes
(q / 127.5)^2 times the sign of q, no-data values (-128) are skipped, the vectors are added element by element, and the
sum is rescaled to length 1.

Result (jobs 265 to 268): 550,575 segment vectors (61,175 segments, 9 years) and 2,286 tract vectors (254 of 261 tracts,
9 years). The seven tracts without a vector are six water-only tracts and the Farallon Islands tract (06075980401),
which lies outside the window. One Marin tract (06041131100) is 19 percent covered. Plausibility check: segments that
share an end node have a median cosine of 0.990, against 0.794 for random pairs; the same segment's 2017 and 2025
vectors have a median cosine of 0.970.

Storage: each vector is an mlo:Embedding entity with mlo:embeddingOf (to its feature), mlo:embeddingProducedBy (to
mlo:model_alphaearth_annual_v1) and two mlo:poolingRule edges (its spatial rule and mlo:SUM_THEN_UNIT_LENGTH). The
values sit in `gkg.embedding` (pgvector 0.8.7, keyed by the embedding's URN), not in the edge table.

### 8b. Non-collision incident counts (REO 1.8.5, November 30, 2026)

Source: three DataSF datasets, all under the Open Data Commons PDDL 1.0: Police Department Incident Reports
(wg3w-h783), Law Enforcement Dispatched Calls for Service: Closed (2zdj-bwza) and SFMTA Parking Citations and Fines
(ab4h-6ztd). The category mapping is the ontology audit's, approved by Evangelos on November 30
(docs/incident-category-mapping-sf.md on branch ontology-audit). `relations/incidents.py` requests only the fields the
mapping needs; for citations it never requests plate numbers, plate states or citation numbers.

The window runs from January 2018 through October 2026, the last complete month. The loader drops rows in this order and
counts each drop per source and year: no date or a date after the download; no location (for citations, also a zero
coordinate); a code outside the mapping; a point outside the city boundary widened by 50 m. Police reports and calls
snap to the nearest intersection node (node_kind 'intersection'), citations to the nearest road segment, by distance in
EPSG:3310. Median snap distances are 2 m for police reports and calls and 12 m for citations.

Each reo:IncidentCount holds the number of records of one category and one origin at one place in one month, hour of
day and day of week, in local time. The three origins are never summed. Every count carries reo:locationPrecision and
uko:valueCrashDerived false. Record-level rows lived only in a working schema on the Mac mini, which was dropped after
the checks passed. The view gkg.edge_for_crash_prediction excludes every incident count; crash-prediction code that
reads gkg.measured_value directly must also exclude kind 'incident_count'.

Result: 1,579,696 counts covering 2,019,360 records (police 6,915; calls 5,388; citations 2,007,057).

## 9. Crash-derived relations

Eleven relations come from crash data: uko:inHighInjuryNetwork, uko:hinSegmentOf, uko:hasIntersectionRiskProfile and
the eight REO crash relations, including reo:onRoadSegment and reo:hasKABCOSeverity (REO 1.7.0). Each is marked in `gkg.relation_type` and `gkg.provenance`. A crash-prediction model
reads edges only through the view `gkg.edge_for_crash_prediction`, which drops these relations and every edge that
touches a crash record, a risk profile or a High Injury Network entity. Crash records may serve as labels only.

## 10. Checks

`relations/validate.py` writes a JSON file of counts and checks to the Mac mini share (never to the repository):

- Invariants that must be zero: edges without provenance, provenance of another relation, edges to missing entities,
  symmetric edges out of order, self-loops, edges between geofences, duplicate edges, crash flags that disagree,
  near edges beyond 200 m, distance rows beyond 2 km.
- Domain and range: the enforce step removes every edge whose subject or object is not an instance of the property's
  domain or range under the class hierarchy (`gkg.class_closure`, built from UKO and REO); `gkg.edge_rejected` counts
  the removals. The check then re-tests a 1 percent sample.
- Geometry: 500 random near distances and 500 random building-in-tract links recomputed from the source geometry.
- Examples: five random edges for each of 13 relations, with names, for reading by eye.

## 11. Reproducing the build

On the Mac mini, from `~/Geometis-mini/work/07-gkg-builder`, through the job runner:
`~/geometis-venv/bin/python -m relations.build [STEP ...]`. The steps run in this order: schema, catalogue,
entities, aux, blocks, work, stored, containment, proximity, topology, roadnet, access, commons, other, tims,
transit, distances, recreation, retype, index, enforce, views, cleanup. Place statistics and fingerprints follow with
`python -m relations.stats_build` (steps schema, individuals, tracts, downloads, lodes, commute, blocks,
fingerprints, statedges, check), then the build's work, enforce and views steps. Each step deletes and rewrites its own
output, so a failed step can run again alone; the entities step renumbers every key, so after it every later step
must run. The relation catalogue (`relations/catalogue/*.tsv`) comes from the ontology files:
`python -m relations.build --catalogue` in the cloud workspace, then copy the files to the Mac mini. Then run
`python -m relations.validate OUT.json` before the cleanup step, because the geometry checks read the work tables.

## 12. Not built

- uko:hasControlType: OpenStreetMap signal, roundabout, stop and give-way tags are not loaded (audit data gap D3).
- uko:TrafficVolumeObservation: no volume source is loaded (audit data gap; public HPMS volumes cover arterials only).
- O12 values: the maximum grade already sits in `gkg.road_segment.max_abs_grade` and maps to uko:maxGradePercent;
  lane width, pavement condition and airport enplanements have no loaded source; the build does not yet set
  uko:isRealTime on its data-source records (all loaded sources are static).

- uko:hasStreetAddress, and the address rule of uko:servesAsMainAccess: the loaded place files have no address
  fields; servesAsMainAccess uses the nearest street.
- uko:hasAccessToCommonSpace: no distance rule approved.
- uko:servesNeighborhood: needs a rule.
- uko:servesVehicleType: Bay Wheels lists vehicle types per system, not per station.
- North, south, east and west of (decision B2); acrossFrom, nearbyLandmark, segmentBetween, from and to cross
  street, and the commercial competition relations (skipped by decision).
- Incident counts (REO 1.8.0): waiting for the audit chat's check of each source's fields and licence.
- City-level fingerprints, factor values for factors other than 1, 3, 5 and 8, transfer evaluations
  (mlo:TransferEvaluation) and a second fingerprint version: not computed yet. With one city, no city-to-city
  distance exists.
- uko:derivedFrom has no edges: `gkg.urn_lineage` is empty because one Overture release has been loaded.

## 13. Known limits

- Overture place classes are noisy (some places classed ShoppingMall are shops).
- Transit relations cover the reference service day only.
- uko:continuesAs follows the digitized direction of segments, so it misses name changes where two segments point
  against each other.
- Only one feed has transfers.txt, and its pairs fall outside the stored stops; all transfer edges come from the
  200 m rule.
- The architecture document (v19) lists uko:connectsToTransit from stop to road; the build follows UKO (road to
  stop). v19 has not been checked section by section against the build.

## 14. Relations
