# Novelty check for the transfer plan (second pass, December 23, 2026)

INTERNAL. Build chat. Evangelos asked on December 23: "Dig deeper to ensure that we are not repeating the contributions of other people and we are instead making contributions that people will find as important and fundamental" (register v39). This memo extends docs/literature-review-transfer-2026-12-23.md. A devil's-advocate agent checked a first draft against the sources and searched for missed work (about 20 further searches); this version applies its corrections.

Coverage: cross-city transfer in urban computing; cross-city and cross-state crash prediction; the transportation practice for moving crash models (safety performance functions, SPFs); teacher-student training where only the teacher sees some data ("learning using privileged information", LUPI); and distances between places or datasets that predict transfer. Searches used alphaXiv (arXiv and related servers), the web, and TRID (Transport Research International Documentation, the TRB database). Full texts read: GeoSpOT, Meyer and Pebesma (arXiv version), Verbii et al., MoRAX, and Nanni et al. Other sources are cited from abstracts, records or press releases, and the source list says which.

## 1. Conclusions

1. **Cross-city crash prediction is published, including San Francisco.**
   - CARPG (Yang et al., CIKM 2023, the ACM Conference on Information and Knowledge Management) transfers region-level accident prediction to data-scarce cities.
   - Zhao et al. (Transportation Research Part C 191, 2026, 105844; abstract read) predict zone-level crashes in Chicago, New York and San Francisco and report "qualified cross-city transferability" with local calibration needed. Lane configuration and speed limits are among their key predictors, and both are teacher attributes in our plan.
   - Nippani et al. (NeurIPS 2023 Datasets and Benchmarks) put 9 million official crash records from 8 state departments of transportation on OpenStreetMap roads and report a cross-state transfer matrix.
   - TAP (Huang, Hooi and Shu, ACM SIGSPATIAL 2023) builds OpenStreetMap-only features for intersections in 1,000 US cities, with labels from a commercial traffic feed.
   - So neither cross-city crash transfer nor an open-data crash model is new.
2. **A teacher with extra data and a student without it is published for cities, and so is a measured share of value carried.**
   - MoRAX (Wen, Cai, Zhou and Kirkley, arXiv 2608.17848) trains a teacher on mobility graphs and a student on AlphaEarth embeddings and distances, and applies the student in held-out cities, including census-tract crime in New York and Chicago.
   - Liu et al. (arXiv 2611.01327) report that 87.9 percent of the gain from point-of-interest data remains when the target city's point-of-interest data are withheld.
   - Provodin et al. (arXiv 2408.14319, 2024) find that LUPI and generalized-distillation gains often disappear with adequate training or larger samples, and come from training budget or architecture rather than from the privileged data. On four real datasets, generalized distillation did not beat a model without the privileged data.
   - D therefore keeps three elements that we did not find together in urban or crash work: (a) municipal inventories (curb rules, signals, pavement, bikeways) as the privileged data; (b) street-segment and intersection injury crashes with an exposure term; (c) a control student that receives the common model's own predictions, which removes the smoothing effect that Provodin et al. warn about. Born-Again networks and the LUPI literature use such controls; the urban and crash papers we found do not. A null result for D is a real possibility, and with this control it would still be informative.
3. **The transportation field already has a standard way to move a crash model: the Highway Safety Manual's calibration factor.** Farid et al. (Accident Analysis and Prevention 94, 2016) find that SPFs pooled over states transfer better, and propose segment-specific calibration. Wang, Tang and Pei (TRB paper 19-04352, 2019) find that k-nearest-neighbor and empirical Bayes calibration beat one factor (Shanghai to Guangzhou). An NCHRP synthesis (National Cooperative Highway Research Program, 2024, doi 10.17226/27906) reviews state practice. Transportation reviewers will expect a recalibrated model as a baseline, and register v39 already adds one to cross-city D.
4. **"Places that differ more transfer worse" is established, with one open conflict.**
   - Theory: domain-adaptation bounds tie target error to source error plus a distance between the two distributions (Ben-David et al., Machine Learning 79, 2010).
   - Optimal-transport (OT) dataset distances predict transfer (Alvarez-Melis and Fusi, NeurIPS 2020).
   - GeoSpOT (Zhang, Betti, Klemmer, Rolf and Alvarez-Melis, arXiv 2604.16220) computes OT distances between countries from image, text and location embeddings. On image and text classification, its distances correlate with the accuracy lost in transfer (Spearman magnitude up to 0.74). OT with a great-circle ground cost does worst (0.17 to 0.42).
   - Liu et al. find the opposite for geography in their setting: geographic distance is strongly associated with transfer gain (standardized coefficient −0.601, against 0.734 for AlphaEarth similarity). Whether geography is a weak or a strong baseline is not settled.
   - Within one area, Meyer and Pebesma (Methods in Ecology and Evolution 12(9):1620-1633, 2021) define a dissimilarity index: the distance from a new point to the nearest training point in importance-weighted predictor space, divided by the mean distance between training points. In their simulated case study it correlates with absolute error at r = 0.71. They answer the transferability challenge set out by Yates et al. (Trends in Ecology and Evolution 33(10), 2018).
   - Zhou et al. (arXiv 2608.21567) train on one state, test on 2,265 counties, and relate error to mutual-information and spatial-autocorrelation shift with mixed-effects models.
5. **Interpretable city similarity has also been used to transfer models.**
   - Nanni et al. (GeoInformatica 26(4):581-612, 2022) build city indicators from mobility data and road-network measures and use their similarity to choose or weight source provinces for driver crash models. The single most similar province was weak; a similarity-weighted ensemble of provinces did best for a neural network (AUC 0.885 against 0.836 unweighted), but not for a random forest (0.887 against 0.893).
   - Yu et al. (Geo-Spatial Information Science 29(1):599-617, 2026; abstract read) report that geographic similarity metrics correlate with how well deep networks transfer.
   - Weaker sources, venue or text not confirmed: Suel et al. (UCL repository: density and distance to the center explain cross-city transfer error across 12 cities); Sikder, Augustin, Pinjari and Eluru 2014 (more similar regions transfer travel-demand models better); a 2026 Engineering Management paper on e-scooter parking in 25 European cities (press release only).
   - The fingerprint is therefore not the first interpretable city description used for transfer.
6. **A statistical caution.** Across all source-target pairs, the covariance of distance and transfer loss splits into a within-target part and a between-target part (the law of total covariance). A city choosing among source cities makes a within-target decision, while a test pooled over all pairs mixes both parts. Verbii et al. (arXiv 2610.35314; an exploratory, non-peer-reviewed study of ten cryptocurrency assets) illustrate the split: for three of six model families, the mean correlation with the source fixed and the mean correlation with the target fixed have opposite signs.
7. **What the work can still contribute.** We frame these as a first controlled measurement, not yet a fundamental result, because one city has a teacher and few cities have labels.
   - For D: how much accuracy an open-data student gains in held-out areas from training on predictions of a teacher that sees municipal inventories, for street-level injury crashes, after the self-distillation control removes the smoothing effect. The share needs a formula fixed in advance (change 6).
   - For F: whether an interpretable, planning-based fingerprint predicts street-level safety transfer as well as OT, embedding and geographic distances, or adds to them. A fingerprint that matches an OT distance while staying interpretable is useful on its own terms. Beating geographic distance alone would tell a reader little, because published work disagrees on how strong that baseline is.
   - A result that would matter more widely needs many cities. Nippani et al.'s official state records and TAP's 1,000 cities could test F with the open-data model across dozens of places. That test lies outside the approved plan (question in section 3).
   - Neither contribution needs a new algorithm. Evangelos said on December 23 that the novelty lies in the questions.

## 2. Changes this check supports (each needs Evangelos's approval)

Change 1 amends v39's change 1; the others are new.

1. **Comparison distances: where the "beyond" test applies.** Add a label-free OT distance on the common-source features to the comparison set. Within San Francisco, where tracts are many, F passes only if fingerprint distance explains tract skill beyond one combined baseline fixed in advance: the cross-validated prediction of skill from all comparison distances together. Across cities, with few cities, the "beyond" comparison is reported as description only, together with how much of the OT distance's explanatory power the fingerprint keeps.
2. **Dissimilarity index within San Francisco.** Add Meyer and Pebesma's index (mean over each tract's units, in the common model's importance-weighted feature space) to the combined baseline of change 1. Its overlap with the fingerprint is reported as the partial R² of each.
3. **Within-target analysis across cities.** Beside the approved pair test (QAP, the quadratic assignment procedure), report a regression of transfer gap on fingerprint distance with target-city fixed effects, which uses only within-target variation. The QAP result stays primary, as approved.
4. **Transfer error before and after recalibration.** F across cities reports each pair's gap twice: as defined, and after a one-parameter local calibration factor (Highway Safety Manual practice). Otherwise the fingerprint might predict only a level shift that calibration removes.
5. **Two extra D checks, reported without a pass role.** (a) The student and the control use the same configuration search and the same training budget; the plan states it. (b) A placebo teacher, trained with its privileged columns permuted within each fold, feeds a placebo student. If the placebo student gains as much as the real student, the gain does not come from the inventories. This adds one teacher fit and one student fit per fold for the trees, and the same for the graph neural network arm if the timing allows.
6. **The share, fixed in advance.** Within San Francisco: share = (student gain − control gain) ÷ teacher gain, where every gain is measured over the common model on the same held-out blocks. Across cities: (student gain − control gain) in the target ÷ the teacher's gain on San Francisco's held-out blocks. The second formula mixes two places; the report says so.
7. **Name the prior work in every external description.** The works in section 1 are stated as prior work, and the claims are those of conclusion 7.

## 3. Question outside the plan

**A many-city test of F.** Nippani et al. publish official crash records from 8 states on OpenStreetMap roads, and TAP covers 1,000 cities with OpenStreetMap features. Either could test F with the open-data model in many places, which would raise the result from a first measurement toward a general one. The fingerprint would have to be computed for those places from public data (register v37, plan section 8, decision 2). This needs Evangelos's approval before any work, and the license of each dataset must be read first.

## 4. Claims the work can and cannot make

| Claim | Status |
|---|---|
| We are first to transfer crash prediction across cities. | Cannot claim (CARPG; Zhao et al.; Nippani et al.; Nanni et al.) |
| We are first to train a student without data that its teacher saw and use it in other cities. | Cannot claim (MoRAX; Liu et al.) |
| Distance between places predicts transfer error. | Cannot claim (theory; GeoSpOT; Meyer and Pebesma; Zhou et al.; Liu et al.) |
| We are first to use interpretable city similarity for transfer. | Cannot claim (Nanni et al.; Yu et al.) |
| An open-data student gains accuracy in held-out areas from a teacher that sees municipal inventories, for street-level injury crashes, beyond a self-distillation control. | Not found in our searches; candidate claim, whatever the sign of the result |
| An interpretable planning fingerprint predicts street-level safety transfer as well as OT, embedding and geographic distances, or adds to them. | Not found; candidate claim, if the result supports it |

## 5. Limits of this check

- Transportation journals were reached through web and TRID searches, not a full journal database; Scopus and Web of Science were not available.
- CARPG, Zhao et al., Yu et al., Nippani et al., TAP, Farid et al., Wang et al. and Man et al. (Accident Analysis and Prevention 165, 2022) were read only as abstracts or records. Ben-David et al. and Alvarez-Melis and Fusi are standard works cited without rereading.
- Most machine-learning sources are 2026 preprints and may change.
- Before any external claim, a search of the transportation journals through a library database should repeat this check.

## Sources

- Alvarez-Melis and Fusi 2020, Geometric Dataset Distances via Optimal Transport, NeurIPS 33: https://arxiv.org/abs/2002.02923
- Ben-David et al. 2010, A theory of learning from different domains, Machine Learning 79:151-175, doi 10.1007/s10994-009-5152-4
- Farid, Abdel-Aty, Lee, Eluru and Wang 2016, Exploring the transferability of safety performance functions, Accident Analysis and Prevention 94:143-152, doi 10.1016/j.aap.2016.04.031
- Huang, Hooi and Shu 2023, TAP, ACM SIGSPATIAL, doi 10.1145/3589132.3625655: https://arxiv.org/abs/2304.08640
- Liu et al. 2026: https://arxiv.org/abs/2611.01327
- Meyer and Pebesma 2021, Methods in Ecology and Evolution 12(9):1620-1633: https://arxiv.org/abs/2005.07939
- Nanni, Guidotti, Bonavita and Isfahani Alamdari 2022, GeoInformatica 26(4):581-612, doi 10.1007/s10707-022-00464-3: https://ricerca.sns.it/bitstream/11384/135063/1/BONAVITA_Paper_05.pdf
- NCHRP 2024, Calibration and Development of State-DOT-Specific Safety Performance Functions, doi 10.17226/27906
- Nippani, Li, Ju, Koutsopoulos and Zhang 2023, Graph Neural Networks for Road Safety Modeling, NeurIPS Datasets and Benchmarks: https://arxiv.org/abs/2311.00164
- Provodin, van den Akker, Katsimerou, Kaptein and Pechenizkiy 2024, Rethinking Knowledge Transfer in Learning Using Privileged Information: https://arxiv.org/abs/2408.14319
- Verbii, Killinkarov and Yafarov 2026: https://arxiv.org/abs/2610.35314
- Wang, Tang and Pei 2019, TRB paper 19-04352: https://trid.trb.org/view/1573388
- Wen, Cai, Zhou and Kirkley 2026, MoRAX: https://arxiv.org/abs/2608.17848
- Yang et al. 2023, CARPG, CIKM, pp. 2939-2948, doi 10.1145/3583780.3614802
- Yates et al. 2018, Outstanding Challenges in the Transferability of Ecological Models, Trends in Ecology and Evolution 33(10):790-802
- Yu et al. 2026, Geo-Spatial Information Science 29(1):599-617: https://www.sciopen.com/article/10.1080/10095020.2025.2505551
- Zhang, Betti, Klemmer, Rolf and Alvarez-Melis 2026, OT on the Map (GeoSpOT): https://arxiv.org/abs/2604.16220
- Zhao, Zhai, Chen, Li and Liu 2026, Zone-level urban crash prediction via multimodal heterogeneous graph transformer, Transportation Research Part C 191:105844: https://trid.trb.org/View/2720725
- Zhou et al. 2026: https://arxiv.org/abs/2608.21567
- Weaker sources: Suel et al. (https://discovery.ucl.ac.uk/10171823/1/multicity_mainpaper_revised.pdf); Sikder, Augustin, Pinjari and Eluru 2014 (https://people.cecs.ucf.edu/neluru/wp-content/uploads/2022/04/TOD_Sikder_Augustin_Pinjari_Eluru_Final.pdf); Engineering Management 2026 press release (https://www.eurekalert.org/news-releases/1138012)

**Correction (December 24, 2026).** The "50 urban areas" paper exists: Scanlon, Kusano, McMurry, Campolettano and Victor (2026), "High-resolution urban fatal crash rate benchmarks for automated driving system assessment", listed on Waymo's research page (https://waymo.com/research/high-resolution-urban-fatal-crash-rate-benchmarks/) as peer-reviewed; the November 23 note cites it as Traffic Injury Prevention 27(sup1):S251-S262. It sets fatal crash involvement rates per vehicle mile for the 50 most populous US urban areas, by road type. The statements above and in the verification report that it could not be found were wrong; the outside check can use its 50 areas, which makes it more than descriptive. The volume and page numbers still need a check against the journal before external use.
