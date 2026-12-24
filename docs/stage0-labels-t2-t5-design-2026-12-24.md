# Stage 0: label tables for tasks T2-T5 (design, December 24, 2026)

INTERNAL. Build chat. Step 1 of the stage 0 plan's order of work (docs/stage0-task-suite-plan-2026-12-18.md section 5). The definitions come from that plan's section 2, approved by Evangelos on December 18 (register v21 answer 6 and v22), with the Bay Wheels rule from register v39. Nothing here has run. The builder starts after job 589 ends, because the main queue runs one job at a time.

## What the builder does

One main-queue job per task, each with a read-only connection to database geometis (the task data were removed from the exports, so they come from the database). Each job writes a Parquet label table and a manifest of counts per task, fold and role to ~/geometis-data/stage0/labels/. Fold roles follow the fold file (SHA-256 736a5b4d...) and the 1 km buffer, as in labels_crash.py. A unit that spans space counts as held out only if every part lies in the held-out area, and as source only if every part lies in the source area; otherwise it is not scored in that fold.

| Task | Unit | Label | Source in the database |
|---|---|---|---|
| T2 traffic volume | HPMS section (14,612 segments carry an AADT, the average annual daily traffic) | natural log of AADT per section; squared error | gkg.hpms_section and gkg.segment_volume_match (job 250 fix applied) |
| T3 tract attributes | census tract in the fold file (254) | log jobs (LODES), log median household income, zero-vehicle household share, and each of the 10 commute mode shares (v22); shares on the logit scale | place statistics in gkg.measured_value (src stat:tract, stat:commute) |
| T4 transit running time | stop segment × hour band × day type (38,907 rows on 3,565 stop segments) | log(observed median running time / scheduled running time); the 90th percentile as secondary | gkg.measured_value kind transit_running_time; scheduled times from the 2024 GTFS feed in the graph |
| T5 Bay Wheels | origin-destination dock pair | trip count over the data's period; Poisson deviance; top-10 percent share secondary | tko:TripFlow entities from the October 2026 Bay Wheels file (station-to-station flows) |

## T5 sampling rule (register v39)

For each origin dock, the table keeps every pair with at least one trip and adds 20 pairs with no trips, drawn without replacement from the docks it never reached, with seed 20261218. An origin with fewer than 20 unreached docks keeps all of them. The draw happens once, before any model runs, and its seed and counts go into the manifest.

## Checks before any baseline runs

- Counts per fold and role agree with the stage 0 plan's figures (14,612 sections' segments; 254 tracts; 38,907 running-time rows).
- No label value or derived value enters any feature table (the builder writes labels only).
- A synthetic-database test of each builder runs in the cloud workspace before the job goes to the Mac mini.

## Open points for the verification chat (not for Evangelos)

1. T3 shares of exactly 0 or 1 cannot take the logit. Proposed: clip at 0.5 divided by the tract's household or worker count.
2. T4 needs the scheduled time for each stop segment, hour band and day type. Proposed: the median scheduled time over the trips of the 2024 feed's representative weekday and weekend day.
3. Bay Wheels data cover October 2026 only. The period is after the outcome window, so the time rule keeps them, but T5 then measures one month.

## Results of the builders (December 24, 17:20 UTC)

Jobs 590 (labels_t2_t3.py, commit fe134e2) and 591 (labels_t4_t5.py, commit bf93d36) ran on the Mac mini with read-only connections; unit tests passed in both.

- **T2:** 1,666 HPMS sections from 14,612 matched segments. Per fold: 134-367 held, 657-1,278 source, 254-655 not scored (they straddle roles).
- **T3:** 254 tracts, 13 labels. Per fold: 27-65 held, 85-168 source (the 1 km buffer takes 59-111). Motorcycle (171 tracts) and taxi (140) commute shares are zero in most tracts and were clipped.
- **T4:** 38,739 rows on 3,556 stop segments (168 of the loaded 38,907 groups lack scheduled times in enough runs). Change from open point 2: the scheduled time comes from the same October 2026 archive rows as the observed time (the archive carries both, for 99.5 percent of Muni rows), not from the 2024 feed, so both describe the same runs. The rebuilt observed medians equal the loaded ones (median difference 0 s). Label median 0.0, 5th and 95th percentiles -0.41 and 0.56. Per fold: 4,202-8,982 held, 15,029-26,789 source.
- **T5:** 395 docks; 63,887 dock pairs with at least one trip (399,978 trips in October 2026) plus 7,900 sampled zero pairs (20 per origin). The rule that both docks must share a role leaves few scored pairs in some folds: held pairs per fold 1,508 / 4,605 / 2,995 / 114 / 14,173, and source pairs 32,130 / 10,056 / 18,857 / 55,753 / 2,865. Fold 3 has too few held pairs, and fold 4 too few source pairs, for a stable score. This is a consequence of the approved rule, raised here for the verification chat and Evangelos; nothing is changed.
