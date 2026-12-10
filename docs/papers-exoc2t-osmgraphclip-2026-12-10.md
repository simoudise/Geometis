# Two papers and what they change in the GeoMetis plan (December 10, 2026)

INTERNAL. Draft for Evangelos. Read: the main text of both papers, the experimental appendix of ExoC2T (B.1) and the discussion of OSMGraphCLIP. Not read: the remaining appendices (proofs and extra tables).

## 1. ExoC2T (Yu et al., NeurIPS 2026, USTC)

**What it does.** Predicts hourly traffic at sensors in a target city from "exogenous" context only, with no recent traffic history from that city at prediction time. Trains on source cities, then adapts with a small labeled set from the target (24 or 72 examples). Evaluation is leave-one-city-out over nine regions: six California counties from the LargeST PeMS freeway data (Alameda, **Contra Costa**, Los Angeles, Orange, Santa Clara, San Diego, all 2018), London, New Zealand and Suzhou Industrial Park.

**The context it uses (Appendix B, Table 3):** weather from NOAA ISD (temperature, dew point, humidity, wind); hour, weekday and holidays; a city "macro" vector (population, GDP, per-capita GDP, density, motor vehicles); and counts of six OpenStreetMap point-of-interest categories within 5 km of each sensor.

**Result.** Best error on all eight full-year targets against flow-based, transfer and foundation-model baselines (average MAE 16.8% lower than the best competitor per city). The authors list limits: the model needs a small labeled target set, and accuracy depends on point-of-interest coverage and weather alignment.

**What it changes for us:**
1. **Transfer test design (next-task items 11 and 13).** ExoC2T separates two regimes we have not separated: no labels in the target city, and a few labels. Our transfer pre-registration should state which regime each arm uses, and use leave-one-place-out when more than two places exist.
2. **A concrete role for the fingerprint (priority 2).** ExoC2T conditions its model on a crude city description (five macro numbers plus point-of-interest counts). The city fingerprint is a richer, documented version of that vector. A testable idea: use fingerprint factors as the city-context input of a transfer model and compare with ExoC2T-style macro numbers. This links GeoMetis and the fingerprint directly, and it is cheaper than embedding a whole graph.
3. **Not a baseline for our tasks.** ExoC2T forecasts hourly freeway sensor flow, 12 hours ahead. Our tasks are static, segment-level crash risk and volume on all streets. Its code would not run on our targets without redesign.
4. **Leads for the failed traffic-volume model** (from its related work; not yet read): Mahajan et al. 2023, IET Intelligent Transport Systems (link flows from speeds and open data, transferred Paris to Madrid); Boopathy et al. 2025, "Fast few-shot graph flow prediction" (OpenReview; estimates average edge flow or AADT proxies in unseen road networks from node and edge attributes); Erdol et al. 2025 (city-agnostic demand from OpenStreetMap points of interest).

## 2. OSMGraphCLIP (Michail et al., arXiv 2606.08046, June 2026; preprint, venue not confirmed)

**What it does.** Builds a heterogeneous graph of OpenStreetMap features (points, lines, polygons) around a location, with node text from the OSM tags encoded by Sentence-BERT and typed edges from topological relations (touches, crosses, within and others, DE-9IM). A graph attention encoder embeds the graph; a contrastive objective aligns it with a coordinate encoder, trained on about 180,000 locations worldwide (70 GPU-hours on one H200). Code and checkpoints are public.

**Result.** Across 24 tasks, it matches or beats satellite-based encoders on most, with the clearest gains on socioeconomic and public-health tasks (best on 7 of 12 CDC PLACES measures). AlphaEarth wins on physical tasks such as elevation and air temperature. The authors note that uneven OSM mapping makes embeddings richer where mapping is dense.

**What it changes for us:**
1. **A ready-made embedding arm for Gate 1.** It is the published method closest to our GKG: typed nodes and typed spatial relations, built from open data only. Adding it to Gate 1 answers a question the December 7 baseline could not: does our detailed San Francisco graph beat a typed graph embedding built from OpenStreetMap alone? That is the most direct test of priority 1 (the value of a detailed city graph).
2. **Use its graph encoder, not its location encoder.** Its evaluation units are coarse (US census tracts, ZIP code areas, global grids), and its coordinate encoder is designed for global smoothness. For street segments, the graph encoder should run on each segment's own neighborhood (its 200 m or 500 m box). That use is ours, not the authors'; it must be tested on a sample first. Inference cost on the Mac mini is unmeasured; it needs Sentence-BERT and an OSM extract, which we already have.
3. **Consistency with our baseline.** The paper finds AlphaEarth weaker than map-based embeddings on human-activity tasks. Our December 7 baseline found AlphaEarth added little once structured graph attributes were present. The two results point the same way, from different tasks.
4. **License.** Embeddings computed from OpenStreetMap are subject to ODbL questions if distributed outside Synapse; this joins the license item Evangelos deferred until the work goes beyond Synapse.
5. **It does not settle the architecture question.** The main text does not compare typed and untyped edges, so our typed-against-untyped arm in Gate 1 remains needed.

## 3. Draft brief for a targeted literature search (before the Gate 1 pre-registration is frozen)

For each paper found, give title, authors, venue and year, a link, and one sentence on the task, data and evaluation unit. Mark preprints. Topics:
1. Embeddings of road networks or urban graphs evaluated on street-segment or intersection tasks (crash risk, traffic volume, speed), 2023-2026.
2. Crash or injury-risk prediction from map, graph or street-network features, especially with spatial cross-validation or transfer between cities.
3. Estimating traffic volume (AADT) on unmeasured streets from network and map attributes, including transfer to new cities (start from Mahajan et al. 2023 and Boopathy et al. 2025).
4. Cross-city transfer with no or few target labels, where the target city is described by static context (start from ExoC2T's related work).
5. Typed (heterogeneous) versus untyped graph neural networks on geographic graphs: any direct comparison.
6. Evaluation practice for geospatial embeddings: probing, spatial leakage, and transfer without target labels (start from "Transferability of Geospatial Foundation Model Embeddings for Crop-Type Classification", NeurIPS 2026 REO-2 workshop).
Exclude: weather forecasting, 3D reconstruction, image geo-localization, remote-sensing change detection.

## Sources

- Yu, H., Zhou, Z., Zhang, L., Huang, Q., Yang, K., Zhang, Y., and Wang, Y. (2026). ExoC2T: An exogenous-driven spatio-temporal learning framework for cross-city transfer. NeurIPS 2026. Drive: LOCATION AND MOBILITY AI RELATED WORK.
- Michail, D., Saka, E., Giannopoulos, I., and Papoutsis, I. (2026). OSMGraphCLIP: Learning Global Location Representations from OpenStreetMap Graphs. arXiv:2606.08046. Drive: LOCATION AND MOBILITY AI RELATED WORK.

---
*Synapse Partners, LLC — Confidential and Proprietary*
