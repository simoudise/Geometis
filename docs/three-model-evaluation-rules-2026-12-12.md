# GeoMetis three-model evaluation rules (December 12, 2026)

INTERNAL. Synapse Partners only. Revision 4.

**Status.** Evangelos Simoudis approved these rules on December 12, 2026, with these decisions: Bay Wheels flows are a task (corrected December 16, 2026: an earlier version of this line said "function-view input". On December 12 Evangelos answered "task" in the build chat and "input" in the architecture chat; on December 16 he decided "task"); police, call and citation counts enter no model; fingerprint entities stay out of all three models; the common-source set is fixed on the eight cities (New York would need a new Common and Distilled pair and a new H2 test); embeddings alone decide every pass; and the label-free choice of training trials is approved, accepted on reasoning rather than evidence. He also approved the diagnostic for that choice (below).

**History.** Revision 1 went to an independent devil's-advocate review (28 findings, numbers in brackets). Revision 2 answered them and went back for a second pass (prefix S). Revision 3 went back for a third pass (prefix T). Revision 4 answers the third pass, and its power figures come from a final simulation of this rule (prefix V).

## Shared definitions (used by every rule)

- **Folds and blocks [28, S10].** The five spatial folds of the December 7, 2026 San Francisco baseline, with 1 km by 1 km blocks in EPSG:3310, as in Test 2. The build chat records the fold file's hash in the pre-registration before any training.
- **Per-fold training [16].** All three models, the control of R-H2 and every baseline train per fold on source entities only, with the 1 km buffer and the crossing edges cut. The Teacher Model therefore never sees the held-out area, and its vectors for the training entities carry nothing from the held-out area.
- **Seed pairing [5].** Each network trains with seeds 1 to 5. Distilled Model seed k distills Teacher Model seed k in the same fold. Every comparison involving distillation uses these seed pairs.
- **Intervals [4, S1, T1].** Seeds and blocks are crossed, and five seeds are too few to resample (a resampling test in the review covered the true value 90 percent of the time, not 95). Every interval therefore adds two variance components:
  - the block component: the variance of the seed-averaged difference across B = 9,999 block-bootstrap draws (1 km blocks resampled within each fold);
  - the seed component: the variance of the difference across the five seeds, estimated within each fold (5 seeds in 5 folds, 20 degrees of freedom) and scaled to the pooled difference, divided by 5;
  - the interval is the estimate plus or minus the t critical value at the Welch-Satterthwaite degrees of freedom of the two components, times the square root of their sum. In the review's simulation this covered the true value 93.5 to 98 percent of the time; applying t with 4 degrees of freedom to the whole sum (revision 3) covered 99 percent and made every interval about 40 percent wider than needed.
  The bootstrap seed is recorded, and the analysis script is frozen by hash before any held-out result is read, as in Test 2. Seed pairs (distillation) enter the seed component as pairs.
- **Standard error (SE).** SE of a difference is the square root of the sum of the two components above.
- **Tuning criterion for every learned encoder [S13, 14, T3, T4] (approved December 12, 2026).** Decision D3 keeps the Teacher Model free of task labels in its loss; selecting its trials by crash deviance, as Test 2's tune.py did, would let labels shape it through the choice of trial. Recommended: every learned encoder (the four SPECTRA networks and GraphSAGE) chooses among its eight trials per fold by a label-free criterion, so that no encoder gets label-tuned selection that another lacks. OSMGraphCLIP runs as its published checkpoint and has no trials. Only the heads that read the embeddings use labels, tuned as in Test 2.
  - Criterion: cross-view Recall@10 on held-out source blocks, computed on the 256-dimension relational block only (the fixed location and shape blocks would identify each entity and push recall to 1), against a fixed candidate pool of 1,000 entities of the same type; ties go to the trial with the lower final training loss.
  - For the Distilled Model and the control, the criterion is the mean of normalized recall and normalized distillation fidelity (cosine similarity to the teacher's relational block) on the held-out source blocks. Recall alone would favor trials in which distillation pulls least, which would bias G_D and G_D − G_C downward.
  - Limit, stated in the report: v20's open item R5 notes that cross-view retrieval measures the training task, not usefulness. A trial that retrieves well may not predict best.
  - Diagnostic (approved by Evangelos Simoudis, December 12, 2026): in each fold, the eight trials are also scored by crash deviance on a held-out source group. This score selects nothing. The criterion passes the check when its chosen trial ranks in the better half of the eight trials by that deviance in at least four of the five folds. If it fails, the choice of criterion returns to Evangelos Simoudis before any held-out area is scored.

## R-TC. Crash measures (revised) [24, 25, 26, 7]

- **Primary measure:** raw Poisson deviance within road-class strata, with segment length as an offset for segments, summed over the segment head and the intersection head and pooled over the five folds. This is v20's task T1 measure. Refitting one intercept per held-out area is reported as a sensitivity check, not as the primary measure, because all areas lie in one city with one police department.
- **Top-10 percent crash capture (co-primary, reported separately for segments and intersections, never pooled):**
  - Segments: rank by predicted crashes per kilometer; add segments until 10 percent of the held-out network length is reached; a straddling segment counts by its fraction.
  - Intersections: rank by predicted count; take the top 10 percent of intersections.
  - Each capture has its own minimum gain and interval. The 5 percent figure is also reported, for comparison with v20.
- **Past-crash ranking (Patel 2026):** compared on capture, where it needs no model. For deviance, the past counts pass through the same Poisson gradient-boosted-tree head as every other feature set.
- **H2 is decided on the primary deviance only.** Capture is reported beside it without a pass role.
- **Implementation [S9].** Deviance adds across strata, so the pooled value equals the total; each road-class stratum is also reported (no pass role in H2). The head (scikit-learn histogram gradient boosting) has no offset parameter, so segment heads predict crashes per kilometer with sample weight equal to length.

## R-MG. Minimum gain (revised) [10, 11, 12]

- **The formula is frozen before the run; values come from the run.**
- **Models against baselines:** MG(measure) = the larger of (a) 2 × SE of the difference being tested and (b) 10 percent of the gap between B0 and the hand-chosen GKG attributes on that measure. B0 is the source mean by road class and area type for the crash and volume tasks, and the source mean for tract and running-time tasks; every task can compute it. One MG per task and measure. Baselines run first, and part (b) is frozen from them before any SPECTRA held-out result is read.
- **Ablations (H1, H3, H4) [S2]:** an equivalence margin E, fixed before the run and independent of the estimate's own SE: E = the larger of 5 percent of the gap between B0 and the hand-chosen GKG attributes on that measure and 1 percent of B0's deviance on that measure, frozen from the baselines [T6]. Where the gap is not positive, the measure is reported as unusable for ablations. The part "helps" when the interval excludes zero and the estimate exceeds E. The two versions "match" when the whole interval lies inside plus or minus E. The part "hurts" when the interval excludes zero and the estimate is below −E. Anything else is inconclusive. A margin of half the baseline-sized one keeps small real effects detectable, which matters for H3.
- **Feature-set definition [S5]:** the pass rules use embeddings alone, as the owner confirmed for Test 2 on November 17, 2026. Each embedding is also reported combined with the identical common-source attribute set for all three models, as a secondary result.

## R-H2. Pass rule for H2 (revised) [1, 2, 3, 6, 8, 9]

Let G_T = Teacher Model gain over the Common Data Model, G_D = Distilled Model gain over the Common Data Model, and G_C = gain of a control over the Common Data Model, all on the primary deviance of the crash task. The control is the Common Data Model distilled from another Common Data Model (Common seed k+5 as teacher), with the same distillation weight and its own eight tuning trials per fold under the same criterion [6, S4]; its runs (five extra Common seeds and five control runs per fold) count in the compute estimate. The control measures what distillation gives as a training signal, whatever the teacher knows (Furlanello et al. 2018, Born-Again Neural Networks, ICML).

- **Testable only if** the lower bound of G_T's 95 percent interval exceeds MG [3]. Otherwise H2 is reported as untestable, with G_D and its interval still reported.
- **Pass** requires all of:
  - the lower bound of L = G_D − 0.25 × G_T exceeds zero [3] (a linear contrast, defined in every bootstrap draw, unlike the ratio G_D / G_T);
  - G_D ≥ MG and G_D's interval excludes zero [1];
  - G_D − G_C ≥ MG and its interval excludes zero [6] (the gain comes from the Teacher's content, not from distillation alone);
  - no other task is worse: a task counts as worse when its whole 95 percent interval lies below −MG for that task [8].
- **Strong pass:** as pass, with 0.5 × G_T in place of 0.25 × G_T.
- **Fail** [2, S3, V1]: the upper bound of L is below zero, or the upper bound of G_D is below MG_b, or the upper bound of G_D − G_C is below MG_b, where MG_b is part (b) of MG (10 percent of the B0-to-attributes gap). Revision 3 asked the whole interval to lie inside plus or minus MG_b; the final simulation showed that this branch can never fire at Test 2's noise level (the interval is wider than the margin), so a Teacher that adds nothing always ended inconclusive. The one-sided form fires when the evidence shows the gain is below the minimum gain. By a normal approximation (not simulated), it fires in about 20 percent of runs when the Teacher adds nothing; a reliable fail outcome would need more seeds or a larger MG_b, and the report says so.
- **Inconclusive:** every other outcome.
- **Crash proxies [9]:** G_T is also reported with and without the inputs that respond to crashes (safety countermeasures installed before the outcome window; camera counts enter no model). The Teacher Model must also beat the past-crash ranking on capture for H2 to be described as showing that the detailed graph carries information beyond past crashes.
- **Power, stated before the run [S8, T2]:** the review's final simulation used this interval and this rule, with Test 2's noise (one SE of a gain about 0.012 deviance) and MG_b set to 10 percent of Test 2's B0-to-B2 gap (0.014), an assumption until the baselines fix it. z_T is the Teacher's gain over the Common Data Model in SEs.
  - z_T = 5 (G_T about 0.06): testable in 77 to 80 percent of runs; a true share of 0.5 passes 20 percent (strong 1.5 percent), 0.75 passes 60 percent (strong 24 percent), 1.0 passes 78 percent (strong 62 percent).
  - z_T = 8 (G_T about 0.10): always testable; share 0.5 passes 56 percent (strong 2 percent), 0.75 passes 99.5 percent (strong 59 percent), 1.0 always passes (strong 100 percent).
  - z_T = 12 (G_T about 0.15): share 0.5 passes 91 percent (strong 2 percent); 0.75 passes 100 percent (strong 93 percent).
  - False passes: 0.7 to 2.0 percent at a true share of 0.25, and 0.7 to 2.0 percent when the Teacher's content adds nothing.
  - The interval covered the true value 94.3 to 97.5 percent of the time (mean about 96 percent).
  - So a likely pass at a true share of 0.5 needs the Teacher to beat the Common Data Model by about 0.15 deviance on Test 2's scale (about the size of Test 2's whole B0-to-B2 gain); a strong pass needs a true share of about 0.75 or more. A smaller Teacher advantage ends untestable or inconclusive, and the report says so.

## R-W. Distillation weight (revised) [14, 15]

- Loss term: cosine distance between the Distilled Model's 256-dimension relational block and the paired Teacher seed's relational block.
- **Entities distilled [15, S7]:** only entities present in both graphs. Road segments match on the Overture GERS id plus the from and to fractions (gers_id, gers_from_frac, gers_to_frac), with a 1 m endpoint tolerance; intersections match on the set of Overture connector ids that each node merges, or on a node within 1 m; many-to-one cases are reported [T7]. Pedestrian entities are left out of distillation until a probe build shows that the two graphs split them the same way, because the GKG's sidewalks and crosswalks partly come from city inventories. The matched share per type is reported before training.
- **Weight [14, S13, T5]:** a fixed weight of 1.0, set before the run, as the design document says. The two loss terms have different scales (the contrastive loss grows with the logarithm of the batch size; cosine distance lies between 0 and 2), so 1.0 does not mean equal influence; it means one stated value. A label-free criterion cannot choose the weight well (the review argues that scoring the distillation loss favors the largest weight and scoring the contrastive loss the smallest), and a task-based criterion would bring crash labels into training. H2 is decided at 1.0 only. The held-out results at 0.3 and 3.0 are reported as a sensitivity check and never change the verdict.

## R-EW. East-west split (revised) [17, 18, 19]

- **Claim narrowed [17]:** the split tests transfer between the east and the west of San Francisco, not across street form. Before scoring, the report publishes form descriptors for each side (intersection density, block length, grid-orientation entropy, grade) and the held-out crash count per side.
- **Rule:** assign each tract by its network-length-weighted centroid (so that Golden Gate Park and Presidio tracts with little network do not set the line); cut where each side holds half the network length; 1 km buffer; crossing edges cut.
- **Directions [18, S12]:** both directions are reported separately. A transfer claim requires each direction's interval to exclude zero in the same direction.
- **Size-matched control [18]:** random-block folds with the same training fraction (about 45 percent of the city), so that a worse east-west result can be separated from less training data.
- **Scope [19]:** the split serves H4 and the transfer report only. Its runs (models × 5 seeds × 2 directions, plus the control) are counted in the compute estimate.

## R-CS. Common-source rule (revised) [20, 21, 22, 23]

- **Shared, defined [23]:** a source counts as shared when one builder adapter maps it, with no manual step, to the same ontology class, using the categories present in all eight cities, over overlapping years. San Francisco's instance is cut to that category subset and those years.
- **Drop "any US geofence".** The eight cities define the set.
- **New York [20]:** decide before the inventory is frozen. Recommended: freeze on the eight cities now; a New York version needs a new Common and Distilled pair and a rerun of H2. Adding New York later would otherwise change the inputs and void the H2 result.
- **Fingerprint-distance test [21]:** its three or more target cities with crash records are chosen from the eight, so that the Distilled Model can run there. Whether three of the eight have usable crash records is checked during the inventory.
- **Task leakage [22]:** the task rule extends to any source that measures a task variable or feeds its production, listed by name [S6]: local traffic counts (HPMS volume); median household income and the income bands, zero-vehicle share, commute mode share, jobs and jobs reachable (tract tasks); observed arrival feeds (running times). Tract population and households, which come from the ACS, stay as inputs. Tier D enters only item by item, each listed and approved. Tier S stays out. Tier R and Tier T enter when shared and not excluded by the crash, task or time rule.

## Task suite change [13]

- **Running times [13, S11]:** score the natural logarithm of the ratio of the observed median running time to the scheduled running time, per stop segment, hour band and day type; the same ratio for the 90th percentile is secondary. The raw observed time would be nearly determined by the scheduled stop times, which are inputs.

## Decisions these rules depend on, outside this document [9, 27]

1. **Incident counts as Teacher inputs (decided December 12, 2026).** The export specification let police, call and citation counts enter, against the owner's rule of November 22, 2026 that dangerous-driving enforcement is never an input to crash prediction. The owner decided that police, call and citation counts enter no model. Decided December 16, 2026 (export specification Q9): 311 request counts and red-light and speed camera counts also enter no model, in every month.
2. **Outcome window (export specification Q5; decided December 12, 2026, 11:25 Pacific).** The window runs from January 1, 2024 to December 31, 2025, and values dated after it stay. Under that window every taxi flow leaves, because the taxi period (June 2023 to May 2024) overlaps the window. Camera counts are monthly, so the window alone would remove only their 2024-2025 months; the Q9 decision removes all of them. Bay Wheels flows are a task (Q8, decided December 16, 2026). H1's function view therefore holds curb regulations only, and H1 is reworded to test regulations (docs/spectra-novelty-and-design-2026-12-12.md, section 3).
3. **AlphaEarth (Q2) and dated snapshots (Q7) (decided December 12, 2026, 11:25 Pacific).** AlphaEarth is excluded from the Teacher Model because it is a comparison set. Dated snapshots are kept whole under the November 23 rule. Also decided then: the City entity and the 261 tracts stay in the Teacher Model (Q1), and one Teacher Model leaves out the data of every task (Q6).
4. **311 request counts (export specification Q9; decided December 16, 2026).** 311 counts enter no model, in every month.

## References added by the review (not yet read in full by Claude)

- Owen, A. B. (2007). The pigeonhole bootstrap. Annals of Applied Statistics 1(2).
- McCullagh, P. (2000). Resampling and exchangeable arrays. Bernoulli 6(2).
- Furlanello, T., Lipton, Z. C., Tschannen, M., Itti, L., and Anandkumar, A. (2018). Born-Again Neural Networks. ICML 2018.
