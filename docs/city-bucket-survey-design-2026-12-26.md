# City bucket survey: design (December 26, 2026)

INTERNAL. Build chat. Approved in outline by Evangelos (register v48); this document fixes the details before any result is read. A devil's-advocate review checks it before the measurement jobs (601 onward) run. Job 600 downloads public files only and was sent first.

## 1. Purpose

The survey measures, for about 36 US cities, how much open data and how much city-published data each one has, with its size, urban form and form of government. Evangelos then decides how to group the cities into buckets. Each bucket later defines a Common Data Model, and San Francisco's graph is thinned to each bucket's coverage for the comparison with the full-detail graph (register v47).

The survey answers three questions before any bucket exists:
1. Does city size predict open-data coverage?
2. Does form of government, or evidence of a digital strategy, predict how much data a city publishes (the claim in Evangelos's published paper)?
3. Where inside a city are the open-data gaps (by road class and by distance from downtown)? The thinning step needs this.

## 2. Cities (36)

- San Francisco and the eight graded cities: Kansas City, Pittsburgh, Seattle, Portland, Sacramento, Oakland, Fresno, Riverside. They are re-measured on the same snapshot as the new cities.
- Cities where Waymo serves the public (15 by Waymo's 2026 year-in-review, December 2026): Phoenix, San Francisco, Los Angeles, Austin, Atlanta, Dallas, Denver, Houston, Las Vegas, Miami, Nashville, Orlando, San Antonio, San Diego, Tampa. Waymo's post names ten of the 2026 additions; the five earlier cities come from earlier Waymo service pages.
- Cities Waymo has announced or tests in, as reported in the press (not confirmed on a Waymo page): Washington DC, Detroit, Minneapolis, New Orleans, Baltimore, Philadelphia, St. Louis, Boston, New York, Chicago. Seattle and Pittsburgh are already in the graded set.
- Smaller cities for size spread: Chattanooga, Boise, Madison. The build chat chose them; Evangelos may replace them.

Each city is its TIGER 2024 incorporated-place polygon (the legal city limit, not the metro area). Nashville is the consolidated city balance; Washington is the District.

## 3. Measures

### (a) Open-data coverage (automatic, jobs 601-602)

- OpenStreetMap: the job 503 measures, unchanged (shares of road length with maxspeed, lanes, surface, oneway, sidewalk, cycleway and lit tags; sidewalk km per road km; crossings, kerbs, benches, entrances and signal nodes per km or km²).
- Overture release 2026-10-21.0 (the release the GKG uses): the job 505 measures (speed limits and surface on segments; building counts, heights and floors; places, brands, confidence).
- New, for the thinning step: each OpenStreetMap share by road class group (major: motorway to tertiary; local: unclassified, residential, living street) and by distance band from downtown (0-2, 2-5, 5-10, over 10 km). Downtown is the 1 km grid cell with the most Overture places, so the definition does not depend on the OpenStreetMap tags being measured.

### (b) City-published data (manual, cited)

For each kind of data that only the full San Francisco graph holds: curb regulations, parking meters, traffic signals with type, posted speed limits, pavement condition, bikeway network, work zones or street-use permits, safety countermeasures or traffic calming, and curb ramps. For each city and kind: published (yes, no, not verified), the URL, the last update, the format (portal dataset, map service, PDF), and whether records carry dates. A "no" needs a search of the city's portal and of the web; a portal that refuses automated reads gives "not verified", never "no".

### (c) Size and urban form (automatic)

Population (ACS 2020-2024 five-year), land area (TIGER), density, road km and intersections per km² (OpenStreetMap).

### (d) Government and digital strategy (manual, cited)

Form of government (mayor-council, council-manager, commission, consolidated city-county), from the city charter or the city's official site. Digital-strategy evidence: a published digital, data or smart-city strategy (year); a chief data officer or data office; an open-data policy or ordinance (year); an open-data portal (platform). Each entry carries its source.

## 4. What the report shows (no buckets proposed)

- One table per measure group, every city a row.
- For question 1: rank correlation (Spearman) of population and density with each coverage measure, and a plot.
- For question 2: counts of published city-data kinds by form of government and by digital-strategy evidence. With 36 cities this is descriptive, not a test.
- For question 3: coverage by road class and distance band.
- Evangelos then chooses the buckets and what a bucket's coverage means (its weakest or its typical city). The build chat proposes no grouping before he has seen the data.

## 5. Checks

- An independent agent recomputes a sample of the automatic measures from the job outputs and checks every manual "no" and a random third of the manual "yes" entries against their sources.
- Job outputs are counts and shares of public data; they stay in work/buckets on the Mac mini and in the report. Nothing touches the geometis databases or the frozen exports.

## 6. Known limits

- City limits differ in how much suburb they hold (Jacksonville-style consolidations are absent from the list, but Nashville and Phoenix are large).
- OpenStreetMap snapshot: the Geofabrik extract of December 26, 2026; the eight graded cities were measured on December 12, so small changes between the two snapshots are expected.
- Manual entries depend on what cities publish online and on search; "not verified" cells are reported as such.
- Form of government is coarse: two cities of the same form can differ widely in practice.
