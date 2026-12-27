# San Francisco Common Data Models at three data levels: definition and build plan (December 26, 2026)

INTERNAL. Build chat. **Status, December 27, 2026 (register v63):** Evangelos approved the Low column of section 2 and the thinning procedure for Low as written: two random draws, multiplied road-class and distance effects, capped and rescaled strata, and downtown as the densest 1 km cell of places. On the same day he added signals and other walking ways to Low (register v64; targets in docs/rule-inputs-low-2026-12-27.md), and job 621 rebuilt both draws. An independent agent confirmed the draws, but item B2 waits on one decision about walking distances (section 4 of that note). The graph stores crossing lines only, so Low's crossing target is the 25th percentile of lines alone, 1.92 per road km. The survey used extracts of December 2026, and the graph uses the extract of October 21, so San Francisco's column below is higher than the graph's own starting values. The Typical and High levels stay drafts, and nothing of them has been built.

## 1. Basis

**City survey.** 46 US cities were surveyed for open-data coverage and city-published street data (docs/city-bucket-survey-design-2026-12-26.md).

**Evangelos's decisions this plan applies:**
- **Register v47:** grouping cities by data before defining the Common Data Model.
- **v52:** three nested levels, defined by the spread of the cities.
- **v52:** cut-offs of about 85%, 50% and 25% for city-published kinds.
- **v52:** county and regional publishers count.
- **v53:** currency rules.
- **v54:** only complete, current, downloadable layers count; remaining city checks shelved; borderline kinds included with a run without them.

**The four models.** Each is built from San Francisco's graph, so all four describe the same streets and only the data differs:

| Model | Open-data coverage | City-published data |
|---|---|---|
| Low | the 25th-percentile city on each attribute | kinds that about 85% or more of cities publish completely and currently |
| Typical | the median city | kinds that half or more publish so |
| High | the 75th-percentile city | kinds that a quarter or more publish so |
| Full | San Francisco's full-detail GKG (geospatial knowledge graph), unchanged | everything |

The December 16-17 Common graph (database geometis_common) is the starting point for the three thinned levels. It already holds only open sources. However, it fills them with San Francisco's own OpenStreetMap detail, which is far richer than most cities' on pedestrian features.

## 2. Open-data coverage targets

**How the targets were measured.** The survey used OpenStreetMap extracts of December 25-26, 2026 and Overture release 2026-12-16.0. Each target is the 25th, 50th or 75th percentile of the 46 cities. San Francisco's own value is shown for comparison.

| Measure | Low (p25) | Typical (p50) | High (p75) | San Francisco |
|---|---|---|---|---|
| Road length with a speed-limit tag | 22% | 33% | 42% | 34% |
| with a lanes tag | 29% | 40% | 53% | 51% |
| with a surface tag | 27% | 48% | 69% | 60% |
| with a lighting tag | 2% | 4% | 7% | 39% |
| with a one-way tag | 26% | 32% | 43% | 39% |
| with a sidewalk tag | 11% | 21% | 40% | 62% |
| with a cycleway tag | 7% | 13% | 20% | 38% |
| Sidewalk km per road km | 0.30 | 0.51 | 0.87 | 1.07 |
| Crossings per road km | 5.4 | 7.7 | 12.1 | 20.9 |
| Kerb points per road km | 0.6 | 1.6 | 4.6 | 12.3 |
| Benches per km² | 1.3 | 3.0 | 6.3 | 33.4 |
| Building entrances per km² | 0.7 | 1.7 | 5.6 | 15.3 |
| Overture buildings with a height | 69% | 85% | 93% | 96% |

**Where San Francisco is below a target, nothing is thinned.** On speed-limit tags, for example, San Francisco is at 34%, below the High target of 42%, so High keeps San Francisco's 34% (thinning cannot add data). Width tags and floor counts are nearly absent everywhere (median 0% and 2%); San Francisco's are kept as they are. Overture places differ little between cities (the share with confidence 0.5 or more is 89-91% at every percentile) and are not thinned.

**Where the detail sits.** Thinning follows the measured pattern of where detail sits in a city:
- Tags concentrate on major roads (median 64% of major-road length carries a speed-limit tag, against 14% of local roads).
- Tags also concentrate near downtown: the median sidewalk tag share is 47% in the inner quarter of a city's radius and 12% beyond it.

Section 4 shows how the thinning keeps that pattern.

## 3. City-published data in each level

The shares below are estimated from the survey with the independent check's corrections applied to 382 cells in 35 cities. The share of complete and current layers comes from the check's sample of "yes" cells. A kind enters a level if its estimated share of cities with a complete, current, downloadable layer reaches the level's cut-off.

| Kind | Estimated share complete and current | Low (85%) | Typical (50%) | High (25%) | Where San Francisco's full graph holds it |
|---|---|---|---|---|---|
| Bikeway network | about 68% | no | yes | yes | bikeway classes on segments (relation 120, SFMTA) |
| Work zones or street permits | about 54% | no | yes | yes | work zones ended before 2024 (relation 121; register v44) |
| Posted speed limits | about 50% (borderline) | no | yes* | yes | city speed limits on segments (city attribute table) |
| Pavement condition | about 48% | no | no | yes | pavement condition index on segments (city attribute table) |
| Sidewalk inventory | about 47% | no | no | yes | DataSF sidewalk widths (comfort values that use them) |
| Curb ramps | about 42% | no | no | yes | curb ramps (relation 136) |
| Traffic signals | about 40% | no | no | yes | signal type at intersections (city attribute table) |
| Neighborhood boundaries | about 40% | no | no | yes | neighborhoods and supervisor districts (relations 13-15) |
| Parking meters | about 34% | no | no | yes | parking meters (relations 109, 112) |
| Traffic calming or safety countermeasures | about 27% (borderline) | no | no | yes* | countermeasures installed before 2024 (relation 118; v44) |
| Curb regulations, truck routes, accessible pedestrian signals, enforcement cameras, school zones | 7-21% | no | no | no | full graph only |
| Seating, curb zone inventory | none found complete and current | no | no | no | full graph only |

\* Borderline: each comparison that includes it is also run once without it (register v54).

**Low has no city-published data.** No kind of street data is published completely and currently by 85% of cities, so the Low level holds open data only. That is a finding worth stating to cities: a city at the 25th percentile has, in practice, no usable published street inventories.

**Seating is open data, not city data.** In the full graph, seating comes from OpenStreetMap benches (the class is in both graphs), so it is thinned with the open data. The same check applies to every class: step A below confirms the source of each class before anything is thinned.

## 4. How the three levels are built

**Step A: source audit (read-only).** One Mac mini job reads geometis_common and the full export. It lists, for every class, relation and attribute, the source it came from (OpenStreetMap, Overture, Census, transit feeds, lidar and so on) through the graph's provenance links. It writes counts only. Anything whose source cannot be established is listed for Evangelos, not guessed.

**Step B: thin the open data.** For each level and each OpenStreetMap or Overture attribute in the table of section 2:
- Every feature is placed in a stratum: road class (major or local) × distance from downtown, scaled by the city's radius (four bands). Downtown is the densest 1 km cell of places, as in the survey.
- **Per-stratum targets.** Within each stratum, the target is the level's share multiplied by that stratum's measured ratio to the city-wide share in the median surveyed city. This keeps the "major roads and downtown first" pattern.
- **What gets removed.** Removal is random within a stratum, with fixed seeds. Tags are removed from features. Point features (crossings, kerbs, benches, entrances) and sidewalk ways are removed, with their edges.
- **Two random draws per level** give a check on how much the draw itself matters.

Assumption, stated now: real gaps also cluster by neighborhood and by mapper, which random removal within a stratum does not reproduce.

**Step C: recompute what depends on the open data.** Several values in the Common graph are computed from OpenStreetMap:
- level of traffic stress, from speed, lanes and cycleway tags;
- walking distances and walksheds, from the pedestrian network;
- reach measures.

If they are not recomputed after thinning, they carry San Francisco's richness into the thinned graph (decision 1).

**Step D: add the level's city-published data.** Copy the classes, relations and attribute columns listed in section 3 from the full export into each level, with the register v44 cuts.

**Step E: verify.** An independent agent checks the following against the targets:
- every measured share in each level (within 2 points or 10%, whichever is larger);
- that no city-published data beyond the level's list is present;
- that each level contains the next lower level's content: Low within Typical within High.

**Freeze.** Each level is exported with a hash and frozen, like the December 17 exports. The geometis and geometis_common databases are not changed; thinning works on copies of the exports.

**Machine and cost.** Mac mini only. Steps A, B, D and E take hours; step C takes longer if network distances are recomputed (decision 1).

## 5. After the build

The comparison of the four models on the five tasks follows the model part of docs/full-gkg-vs-common-plan-2026-12-26.md (revision 2, on hold): one structure-reading model per graph, the new loader that reads every table, and the pass rule Evangelos chose. That plan's open decisions (D1-D11) and its feature manifest still need his approval before any training. The Common side of that plan is now these three levels instead of the December 16-17 Common graph.

## 6. Decisions for Evangelos

| No. | Decision | Options | Recommendation |
|---|---|---|---|
| 1 | Recompute values derived from OpenStreetMap after thinning | (a) Recompute all: traffic stress, walking distances, walksheds, reach measures. (b) Recompute traffic stress only; keep San Francisco's distances. | (a). Distances computed on San Francisco's full sidewalk and crossing network would carry back the detail that thinning removed. It costs Mac mini time, not money. |
| 2 | Number of random draws per level | 1, 2 or 3 | 2. One draw cannot show whether a result depends on chance; three adds run time with little gain. |
| 3 | Approve the level contents in sections 2 and 3 | approve, or change any row | Approve. |

## 7. Limits

- The shares of complete and current layers are estimates from a sample: a third of "yes" cells in 35 checked cities. Kinds near a cut-off may move with more checking.
- Thinning San Francisco removes data but keeps San Francisco's streets, land use and travel. The comparison therefore measures what data is worth in San Francisco. It does not predict how a model would perform in another city.
- Eleven cities were not independently re-checked: Albuquerque, Baltimore, Boston, Des Moines, Houston, Minneapolis, New Orleans, Philadelphia, Salt Lake City, San Antonio and Spokane. Three cities (San Francisco, Washington DC and Tucson) and Austin were checked on layer lists cut at 3,000 layers; full re-reads are running.
