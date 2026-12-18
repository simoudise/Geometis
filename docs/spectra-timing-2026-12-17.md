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
- **Graph encoder with band features** (the full multiscale model; Evangelos chose this use on December 17, register version 13): for each location, the authors' pipeline reads the OpenStreetMap features within 1 km and within bands of 2, 10 and 20 km from a local PostGIS copy of the Northern California extract (database `osm_norcal`, 11 GB, loaded in 4 minutes by job 531), encodes their text with a sentence encoder, and builds the graph. Job 536 ran 100 sampled locations with 4 parallel workers on the Mac mini:

| Stage | Time for 100 locations | Per location |
|---|---|---|
| Map data and band features | 7,521 s | 75 s |
| Graph building | 1,527 s | 15 s |
| Encoding with the checkpoint | 6 s | under 0.1 s |
| Total | 9,054 s | 91 s |

  Graph building failed for 12 of the 100 locations: the authors' shared text-encoding cache (an SQLite file) raised "bad parameter or other API misuse" errors when 4 workers used it at once. The cache did not shorten the map-data stage. The cloud test therefore runs without the cache. At 91 s per location, all 110,696 segments and intersections take about **2,800 Mac mini hours (about 115 days)**. Job 536 was stopped after this half (this chat, status job s509); the second half would have measured the same pipeline again.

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

Add OSMGraphCLIP's graph encoder (about 2,800 hours) and the heads (about 160 hours).

**The Mac mini cannot do this work.** Even the smallest budget takes about half a year of uninterrupted computing.

## 4. What is not measured

- **Google Cloud speed.** Neither this workspace nor the Mac mini has Google Cloud credentials, so no cloud machine was timed. The project "geometis" has one L4 graphics card approved in us-central1. A g2-standard-8 machine (one L4, 8 processors, 32 GB) costs about $0.85 per hour on demand (Google Cloud price list, December 2026).

## 5. Decisions for Evangelos

1. **Machine.** DECIDED December 17 (register version 13): Google Cloud; setup in docs/google-cloud-setup-2026-12-17.md. The Mac mini is ruled out. Measuring the cloud needs a short paid test: run the same timing script on the approved L4 machine (about 2 hours, under $5), after Evangelos signs in to Google Cloud himself and the r2 Parquet files (1.3 GB of public data) go to a Cloud Storage bucket. The test gives the cloud cost for each budget in section 3.
2. **OSMGraphCLIP.** DECIDED December 17 (register version 13): the full map-graph encoder with bands.

The training budget (section 3) is a run-plan item for step 4, which the verification chat checks; the cloud test shows what each budget costs.

## 6. Google Cloud results and stage 1 (added December 18, 2026, 00:40 UTC)

**L4 timing (job 545, us-west1-b; 9 other zones had no free L4).** Same script as job 533 on one NVIDIA L4 (PyTorch 2.9.1): Teacher 5.63 s per step, Common 4.34 s, GraphSAGE about 1.1 s, inference 1.0 s per 4,096 entities. The L4 was only 2.7 times faster than the Mac mini, which showed that the code, not arithmetic, set the pace.

**Stage 1: faster encoder with the same function** (register version 15). `fastmodel.FastEncoder` keeps the parameters and the function of the encoder above and changes how it computes: it averages source states per (destination, relation) pair through one sparse product before applying each relation's weights (averaging is linear, so the result is the same), builds the pair indices on the processor, computes every gate in one product, and splits the pairs by relation in one operation. The equivalence test (`equiv_test.py`, float64) found a worst relative difference of 5e-13 in embeddings, gate entropy, loss and every gradient on the real Teacher graph.

| Seconds per step, 3 layers | Old code | Fast code |
|---|---|---|
| Teacher, Mac mini processor | 15.1 | 4.0 |
| Teacher, L4 (job 547) | 5.63 | 1.99 (training 1.02, sampling 0.51, batch building 0.46) |
| Common, L4 | 4.34 | 1.62 |
| GraphSAGE, L4 (Teacher / Common) | 1.12 / 1.02 | 0.72 / 0.69 |

About half of the remaining L4 step is sampling and batch building on the processor, which a later change can overlap with training.

**Estimate with the fast code and rule change a** (ablations and east-west models reuse their parent's settings; register version 15): 710 trained runs.

| Training budget per run | L4-hours | On-demand cost ($0.85 per hour) | Of which stages 3-4 (H2) |
|---|---|---|---|
| Test 2's budget | about 520 | about $440 | about 250 L4-hours, $210 |
| One pass over every training entity | about 1,820 | about $1,560 | about 920 L4-hours, $780 |

The stage 2 pilot (one Teacher, one Common and one Distilled run on fold 1, one pass each) needs about 8.5 L4-hours, about $7. Spot machines would cut these costs further (the cost reviewer's figure: about 40 percent; not yet confirmed here). Rule change b would skip stages 5 and 6 if H2 fails or cannot be tested.

**OSMGraphCLIP on a 32-processor machine.** Job 543 failed on Ubuntu 22.04 (Python 3.10; torchgeo 0.7 needs 3.11). Job 546 on Ubuntu 24.04 ran out of memory with 32 workers (OOM killer, 128 GB) after 23 minutes and built nothing; database queries took up to 12 minutes with 32 workers sharing one PostgreSQL. Job 548 reruns with 16 workers and larger database memory. Job 548 (16 workers, 128 GB, PostgreSQL shared_buffers 16 GB) ran without errors but slowly. It loaded the OpenStreetMap extract in 4 minutes 36 seconds, then finished the map-data stage for 36 locations in 57 minutes (00:40 to 01:37 UTC): about 38 locations per hour, or 95 seconds per location. The Mac mini with 4 workers managed 75 seconds per location for the same stage, so four times the workers gave no gain. Single locations took 45 to 172 seconds, and the 20 km band queries reached the authors' cap of 50,000 rows per table. At that rate the map-data stage alone needs about 2,900 machine-hours for the 110,696 locations: about $4,200 on demand at $1.4528 per hour (us-central1), or about $840 at the Spot price of about $0.29 per hour, before graph building. The build chat deleted the machine at 01:38 UTC (status job s536), because the timed half could not finish inside the 4-hour limit and the throughput already answered the question. Job 549 profiled three locations on the Mac mini with one worker (free): about 120 s per location, of which the 1 km map data took 2-7 s and the 2, 10 and 20 km bands 113-120 s. Across the three locations, the database queries took about 17 s, turning rows into tables about 105 s, describing each map feature row by row about 104 s, and the sentence encoder about 97 s. One worker peaked at 12 GB of memory, so 16 workers exceeded the machine's 128 GB; that explains why more workers gave no gain. The build chat will rewrite those steps to give the same output faster (each distinct description encoded once) and check exact agreement with the authors' code on a sample. The authors' 20 km band stops at 50,000 rows per table with no fixed order, so dense areas see an arbitrary subset; the design is kept as published and the report states it. OSMGraphCLIP stays required (correction 1); the cost goes to Evangelos with the profile.

**Cloud spending through job 548:** about $4 (job 548: about one hour of c2d-standard-32).

**OSMGraphCLIP map-data stage after the execution changes (jobs 557 and 560, Mac mini, free).** osmgc_fast.py applies the authors' own rules column by column (row-level test identical to the authors' functions). Per location: authors' code 120 s (job 549); fast code, one process 78-80 s (jobs 557 and 560); fast code, two processes on separate shares of the locations 43 s per location (8 locations in 346 s; about 9 GB in total). The authors run locations in threads, which never use a second processor for their Python code, so separate processes are what scales. Projection, not a measurement: about 16 processes on a 32-processor cloud machine would give about 5 s per location, about 150 machine-hours for 110,696 locations before graph building: about $225 on demand or about $45 on Spot. The authors' code also gives different outputs on two runs of the same location (job 558; the 20 km queries stop at 50,000 rows with no fixed order); the choice between keeping that and fixing the order is Evangelos's.

