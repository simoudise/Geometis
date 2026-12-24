# Literature review for the transfer plan (December 23, 2026)

INTERNAL. Build chat. Approved by Evangelos on December 23 (register v38) as a gate before step 3 of docs/transfer-plan-2026-12-23.md. Searches: alphaXiv (arXiv and related servers) and the web, four topics. I read the abstract and the relevant sections of each source below. Most of the recent machine-learning sources are arXiv preprints and are not peer reviewed; the safety-performance-function sources are peer reviewed. This is a focused review, not a systematic one.

## 1. Conclusions

1. **Crash models moving between places is an old problem in highway safety.** Practice transfers a safety performance function and fits a calibration factor in the target. Our cross-city test should beat that practice, not only a model trained without the teacher.
2. **"Places that differ more transfer worse" is already published.** Two 2026 preprints show it: one across 2,265 US counties, one across 210 country pairs. The fingerprint's claim is therefore not that distance predicts transfer, but that the fingerprint predicts it better than the known measures. Our F test must include those measures.
3. **Teacher-student transfer to data-poor cities exists at the region level (MoRAX).** I found no study that distills from a detailed city knowledge graph to street-segment crash predictions with a self-distillation control. D remains open as a contribution, subject to a wider search before any external claim.
4. **Road-level crash models are fragile.** A 2026 replication found that published graph-network gains over a past-crash ranking vanish when the ranking uses a matched history window. Our past-crash baseline and seed reporting must follow that lesson.
5. **The outside check named in section 7 of the plan rests on a citation I could not find.** Waymo's published benchmarks cover counties in four states, not 50 urban areas.

## 2. Sources and what each shows

**Transferring crash models (highway safety, peer reviewed)**
- Farid, Abdel-Aty, Lee, Eluru and Wang (2016), "Exploring the transferability of safety performance functions", Accident Analysis and Prevention 94, 143-152. They transfer negative binomial safety performance functions for rural divided multilane highway segments among Florida, Ohio and California. They measure transfer with a transfer index, and propose a segment-level empirical Bayes measure that beats the Highway Safety Manual's single calibration factor.
- National Academies of Sciences, Engineering, and Medicine (2024), Calibration and Development of State-DOT-Specific Safety Performance Functions, doi 10.17226/27906. The calibration factor is a multiplicative scalar that adjusts the manual's predictions to an agency's reported crashes.

**Dissimilarity predicts transfer (preprints)**
- Zhou et al. (2026), "Quantifying geographic domain shift to decouple the geospatial transferability of human mobility flow generation models", arXiv 2608.21567. Across tract-level commuting flows in 2,265 US counties, two shift measures (mutual information and a spatial-autocorrelation shift) each explain transfer performance in a linear mixed-effects model.
- Liu, Wang, Dong, Sha et al. (2026), "Urban functional knowledge transfer through global representations amid uneven data", arXiv 2611.01327. Across 210 country pairs, transfer gains are larger between pairs that are similar in AlphaEarth embeddings and closer geographically.

**Teacher-student transfer with privileged data (preprint)**
- Wen et al. (2026), "MoRAX: Mobility-based Representation Augmentation for Geospatial Foundation Models", arXiv 2608.17848. A teacher sees mobility flows; a student sees only geospatial-foundation-model embeddings and distances, and approaches the teacher on most of eight regional tasks in four target cities in two countries. I did not find a self-distillation control in the sections I read.

**Road-level crash prediction (preprints)**
- Patel (2026), "Replication Failure and Trivial Baselines in Road-Level Crash Prediction", arXiv 2609.35917 (the past-crash ranking the December 12 rules cite). Seven of eleven design decisions of a graph-network crash model fail to replicate on a second London borough. A ranking by past crash counts matches every published figure once its history window is one to five years. The author recommends horizon-matched baselines and multi-seed reporting.
- Elallaf, Sizemore, Zhang, Jacobs and Liang (2026), "Location-Conditioned Crash Risk Estimation from Satellite Imagery", arXiv 2612.12323. Conditioning on location improves crash-risk estimates from imagery; on nine held-out US cities it beats the image-only model in six, with weaker transfer in California.
- Avci, Vadlamudi et al. (2026), "uTECH-Link: Transferable Road-Link Speed Estimation Across Cities", arXiv 2612.23367. Leave-one-city-out validation across 20 US cities; adding upstream and downstream neighborhood attributes to gradient-boosted trees cuts city-averaged error by about 20%.

**Waymo's human-driver benchmarks**
- Scanlon et al. (2024), "Benchmarks for Retrospective Automated Driving System Crash Rate Analysis Using Police-Reported Crash Data", Traffic Injury Prevention 25(sup1), S51-S65. Multiple counties with Waymo deployments.
- Scanlon, McMurry, Chen, Kusano and Victor (2025), "From Stoplights to On-Ramps", arXiv 2508.19425. Surface-street and freeway benchmarks for counties in Arizona, California, Georgia and Texas, from 2023 police-reported crashes; California's data come from the California Crash Reporting System (CCRS), formerly SWITRS.
- Not found: the "Scanlon et al. 2026, 50 urban areas" paper named in the November 23 conclusions and in section 7 of the plan.

## 3. Changes this review supports (each needs Evangelos's approval; the plan is approved without them)

1. **Comparison distances in F** (sections 6 and 7). Test fingerprint distance against geographic distance, AlphaEarth embedding distance, a census-only distance, and the two shift measures of Zhou et al. F then passes only if the fingerprint explains transfer error beyond these measures (its added effect in the same model). Without them, a pass shows only what Zhou et al. and Liu et al. already show.
2. **A calibration-factor baseline in cross-city D** (step 6). Add the San Francisco common model rescaled by one calibration factor fitted on the target's own crashes, as highway-safety practice does. The student must beat it where the target has enough crashes to fit the factor.
3. **A horizon-matched past-crash ranking** (stage 0). Report the ranking at several history windows, and use the window that matches the labels' window as the reference, as Patel recommends. Five seeds per neural model are already in the plan.
4. **Correct the outside check** (section 7, item 5). Replace the unverified 50-area citation with Scanlon et al. 2024 and 2025. With counties in four states, that check stays descriptive.
5. **Optional: trees with neighborhood attributes** beside the graph neural network, as uTECH-Link does. It tests whether graph structure helps without a neural model.

## 4. Limits of this review

- One pass of searches on four topics; transportation journals were covered only through the safety-performance-function work.
- Most machine-learning sources are 2026 preprints. Their findings can change before publication.
- Before any external claim of novelty, a wider search must cover transportation journals (Accident Analysis and Prevention, Transportation Research Part C, Analytic Methods in Accident Research) and cross-city transfer surveys.

**Correction (December 24, 2026).** The "50 urban areas" paper exists: Scanlon, Kusano, McMurry, Campolettano and Victor (2026), "High-resolution urban fatal crash rate benchmarks for automated driving system assessment", listed on Waymo's research page (https://waymo.com/research/high-resolution-urban-fatal-crash-rate-benchmarks/) as peer-reviewed; the November 23 note cites it as Traffic Injury Prevention 27(sup1):S251-S262. It sets fatal crash involvement rates per vehicle mile for the 50 most populous US urban areas, by road type. The statements above and in the verification report that it could not be found were wrong; the outside check can use its 50 areas, which makes it more than descriptive. The volume and page numbers still need a check against the journal before external use.
