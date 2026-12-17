# SPECTRA timing run and compute estimate (plan step 3), December 17, 2026

INTERNAL. Build chat. Plan step 3 started after the verification chat passed the r2 export (docs/verification-export-check-r2-2026-12-17.md). Every job read `~/geometis-data/spectra-export/2026-12-17-r2/` only, after checking all 212 files against the r2 checksum list; the first export was not used. No label was read. Code: branch gkg-full, `07-gkg-builder/spectra/train/` (commits 581a215 and 4730cb8).

## 1. What was measured

**Memory (correction 3: full graphs, nothing reduced).** Both graphs load whole on the Mac mini (24 GB):

| | Teacher | Common |
|---|---|---|
| Entities | 4,210,701 | 3,485,398 |
| Directed edges (both directions, distances included) | 182,892,630 | 168,827,272 |
| Relation keys (relation and direction) | 184 | 144 |
| Load time | 34 s | 26 s |
| Peak memory while training | 12.4 GB | below 17 GB |

**Training step (job 533).** One step trains on 512 anchor entities and their 16 distance-matched negatives each (Test 2's settings), with a sampled neighborhood of up to 15, 10 and 5 neighbors per hop shared among the relations that reach each entity. Both views run forward and backward.

| Mean seconds per step, Mac mini processor (4 threads) | Teacher | Common |
|---|---|---|
| SPECTRA, 3 layers (about 190,000 entities per step) | 15.1 | 11.3 |
| SPECTRA, 2 layers | 4.3 | 3.5 |
| SPECTRA with the distillation term (Distilled Model and control) | n/a | 11.3 |
| GraphSAGE (one shared aggregator, GraphSAGE loss) | 0.94 | 0.85 |
| Inference, per 4,096 entities | 0.85 | 0.67 |

- The Mac mini's graphics processor (MPS) was slower in every configuration (Teacher, 3 layers: 24.4 s per step).
- Job 530 timed the first version of the encoder, which updated every sampled entity at every layer: 26.8 s per Teacher step. Job 533 updates at each layer only the entities that a later layer still reads (standard layer-wise trimming). Its result is the same function and the estimate uses it.
- The distillation term adds no measurable time.
- A crash head (Poisson gradient boosting, 300 trees, 61,175 segments, 264 numbers each) takes 5.1 s to fit.

**OSMGraphCLIP (correction 1).** The published checkpoint (osmgraphclip-ms-l40, code at commit 7c28143) runs without training. Two ways to use it were timed:

- **Location encoder only** (the authors' README calls this the inference path: coordinates in, no OpenStreetMap data at query time): 20 s for all 110,696 road segments and intersections.
- **Graph encoder with band features** (the full multiscale model, the use the December 10 note recommended): for each location, the authors' pipeline reads the OpenStreetMap features within 1 km and within bands of 2, 10 and 20 km from a local PostGIS copy of the Northern California extract (database `osm_norcal`, 11 GB, loaded in 4 minutes by job 531), encodes their text with a sentence encoder, and builds the graph. Job 536 measured 74 s of Mac mini time per location with 4 parallel workers (283 s per location per worker; 36 locations measured so far; the authors' text-encoding cache did not shorten it). For all 110,696 locations that is about **2,270 Mac mini hours (95 days)** for this step alone. Graph building and encoding are still being timed and come on top.

**Training-budget anchor.** San Francisco holds 93 two-km tiles with at least 16 entities (job s504). Test 2's training took one step per tile per epoch.

## 2. Runs the rules require (correction 2)

1,030 trained runs, counted per fold (5 folds) and per east-west split (2 directions and 2 size-matched control splits):

| Model | Trials (8 per split) | Seed runs (5 per split) |
|---|---|---|
| Teacher | yes | 5 |
| Common Data Model | yes | 10 (seeds 1-5 and the control's teachers, k+5) |
| Distilled Model, weight 1.0 | yes | 5 |
| Control (Common distilled from Common seed k+5) | yes | 5 |
| Distilled Model at weights 0.3 and 3.0 | no (settings of weight 1.0) | 10 |
| Teacher without the crash-responsive inputs | no (settings of the Teacher) | 5 |
| H1: Teacher with two-view pairs only; Teacher without the curb regulations | yes, each | 5 each |
| H3: Teacher with merged relations | yes | 5 |
| H4: Teacher with location in the encoder | yes | 5 |
| GraphSAGE on each graph | yes, each | 5 each |
| East-west (2 directions and 2 control splits): Teacher, Common (with k+5), Distilled, control, H4 variant | yes | as above |

Every trained run also embeds every entity once (for the trial criterion, the diagnostic and the heads). OSMGraphCLIP adds one embedding pass and no training. Heads: about 110,700 crash-head-sized fits (all embedding sets, the crash, volume, tract, running-time and Bay Wheels tasks, 8 head settings with 5-fold selection each), about 160 Mac mini hours. Probes and the bootstrap take minutes.

Two counting choices are mine and go to the verification chat with the run plan: each ablation (H1, H3, H4) gets its own 8 trials, as Test 2 tuned its untyped encoder; and the east-west splits get their own trials. The ablation trials alone are about a quarter of the cost.

## 3. Estimate on the Mac mini

No rule fixes how long each run trains; the run plan (step 4) must. Three budgets:

| Training budget per run | Mac mini hours (SPECTRA and GraphSAGE, all 1,030 runs) |
|---|---|
| Test 2's budget: 93 steps per epoch, 20 epochs (each run sees about a fifth of the entities as anchors) | about 4,100-4,500 (6 months) |
| One pass: every training entity is an anchor once | about 18,000 (2 years) |
| Twenty passes (20 epochs, an epoch being every entity once) | about 307,000 |

Add OSMGraphCLIP's graph encoder (about 2,270 hours if chosen) and the heads (about 160 hours).

**The Mac mini cannot do this work.** Even the smallest budget takes about half a year of uninterrupted computing.

## 4. What is not measured

- **Google Cloud speed.** Neither this workspace nor the Mac mini has Google Cloud credentials, so no cloud machine was timed. The project "geometis" has one L4 graphics card approved in us-central1. A g2-standard-8 machine (one L4, 8 processors, 32 GB) costs about $0.85 per hour on demand (Google Cloud price list, December 2026).
- **OSMGraphCLIP graph building and encoding** after the data step: job 536 is still running.

## 5. Decisions for Evangelos

1. **Machine.** The Mac mini is ruled out. Measuring the cloud needs a short paid test: run the same timing script on the approved L4 machine (about 2 hours, under $5), after Evangelos signs in to Google Cloud himself and the r2 Parquet files (1.3 GB of public data) go to a Cloud Storage bucket. The test gives the cloud cost for each budget in section 3.
2. **OSMGraphCLIP.** Location encoder only (20 seconds) or the full graph encoder with bands (about 95 Mac mini days for its data step; a cloud machine with more processors would shorten it, not measured). Correction 1 keeps OSMGraphCLIP in either case; the choice is how it is used.

The training budget (section 3) is a run-plan item for step 4, which the verification chat checks; the cloud test shows what each budget costs.
