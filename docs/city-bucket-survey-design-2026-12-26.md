# City bucket survey: design (December 26, 2026)

INTERNAL. Build chat. Approved in outline by Evangelos (register v48); this document fixes the details before any result is read. Job 600 downloads public files only and was sent first. Revision 2 (same day) applies a devil's-advocate review and Evangelos's four answers (register v49); section 7 lists the changes.

## 1. Purpose

The survey measures, for about 36 US cities, how much open data and how much city-published data each one has, with its size, urban form and form of government. Evangelos then decides how to group the cities into buckets. Each bucket later defines a Common Data Model, and San Francisco's graph is thinned to each bucket's coverage for the comparison with the full-detail graph (register v47).

The survey answers three questions before any bucket exists:
1. Does city size predict open-data coverage?
2. How much street data does each city publish? Register v50: this count is reported as a measured indicator of the fingerprint's factor (b), adopting the right technologies for instrumenting and managing the transportation system, beside the graded ratings where both exist. Form of government is a descriptive column only; the published paper does not tie the transition to form of government.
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

## 7. Revision 2: changes after the review and Evangelos's answers (register v49)

- **City data may enter a bucket's Common Data Model** when every city in the bucket publishes that kind as a downloadable map layer (his answer 1). Measure (b) therefore matters for the models, not only for description.
- **Ten more cities of 100,000-500,000 people** (his answer 2): Tacoma, Spokane, Salt Lake City, Tucson, Albuquerque, Bakersfield, Providence, Lexington, Des Moines, Ann Arbor (job 601; research batch E). The survey now has 46 cities.
- **Government categories** (his answer 3): strong mayor, weak mayor, council-manager, commission, consolidated city-county, each with its source.
- **Primary measures for the size question** (his answer 4), fixed before any result: share of road length with a speed-limit tag; share with a sidewalk tag; crossings per road km; Overture places per 1,000 residents. Every other measure is descriptive.
- **Measure (b) list widened** to every San Francisco class that comes from city data: curb zone inventory, seating, sidewalk widths or inventory, truck routes, school zones, accessible pedestrian signals, red-light and speed camera locations, neighborhood boundaries, in addition to the original nine. Each cell records a level (none; document only; map viewer only; downloadable with geometry; downloadable with geometry and dates, updated within two years) and the publishing body (city, county, consolidated government, state, regional).
- **OpenStreetMap imports of city data** are recorded two ways: road km carrying TIGER-import, source:maxspeed or source tags (with the top values), and a manual check of the OpenStreetMap import catalogue per city.
- **Overture** shares use the OpenStreetMap-equivalent road classes (service roads reported apart), are broken out by road class and distance band like OpenStreetMap, and tally the source datasets of segments and buildings.
- **Strata** (code: 07-gkg-builder/spectra/common/bucket_measures.py, commit 68e5461): fixed distance bands and bands scaled by each city's equivalent radius; inside and outside the 2020 Census urban area. Downtown stays the densest 1 km cell of Overture places; the nearest Overture city hall and its distance are reported beside it. The choice can change after Evangelos sees both.
- **Thinning assumption, stated now:** matching coverage by stratum removes detail at random within each stratum. Real gaps cluster by neighborhood and by mapper; the thinning design will say how it handles that before it runs.
- **Script fixes:** cities are matched by name and each polygon's GEOID and land area are listed for checking (job 601); the snapshot date of every state extract is recorded; per-city extracts stay in the data folder that jobs 602-603 read.
- **Manual checks:** each research agent logs its searches; "not verified" cells are never counted as "no"; the independent check codes six cities blind and reports the agreement rate.
