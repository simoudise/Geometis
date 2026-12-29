# Prompt for the Verification Chat: Items B1, B2 and B3 (December 28, 2026)

Paste everything below the line into the existing GeoMetis verification chat.

---

Run checks B1, B2 and B3 of Part B now. The build chat reports all three ready. Items B4, B5 and B6 are not ready. Nothing trains until B1 to B6 pass.

**Rules.** Follow the Method section of your December 27 prompt (docs/prompt-verification-chat-2026-12-27.md, branch gkg-full), with four changes:
1. **Status numbers.** Your lane s300 to s349 has one number left (s349). I give you s760 to s799 from the build chat's range. Use each number once.
2. **Access to the Mac mini.** If the shell tool on my MacBook does not start, copy each script to /Volumes/Geometis-mini/jobs/status-inbox and read its log from /Volumes/Geometis-mini/jobs/status-logs with the file tools.
3. **Independence.** The build chat's own checking agents have already looked at B2 and B3. Do not rely on their counts or their scripts. Write your own code.
4. **Limits.** Read no crash outcome, train nothing, print counts only, and change nothing that you did not create.

**Reading order.** Update your clone first.
1. The register, docs/decision-register.md, version 72 (branch ontology-audit, or the project copy). Versions 63 to 72 hold every ruling since your last report. Versions 65, 68, 70, 71 and 72 govern B3.
2. On branch gkg-full: docs/HANDOFF.md (newest entries); docs/decision-class-criteria-2026-12-27.md; docs/sf-common-levels-definition-2026-12-26.md, section 2, Low column; docs/rule-inputs-low-2026-12-27.md; docs/crash-following-inputs-and-kerbs-2026-12-27.md, section 1.
3. The code on branch gkg-full: 07-gkg-builder/spectra/low/thin_low.py and 07-gkg-builder/spectra/nesy (fields.py, gkgload.py, crash_marks.py, test_gkgload.py).

## B1. Decision-Class Criteria

- Confirm that docs/decision-class-criteria-2026-12-27.md has SHA-256 eb915bc4d4875dad33b49e9367c06d9bb98e639779a77ecedbdb1f1392849ca1, and that the change log of docs/test-plan-2026-11.md records this hash before any run.
- Confirm that the document gives all three criteria of design section 5 for each decision class, and that a result can refute its prediction.

## B2. Low Graph Draws

| Draw (folder in ~/geometis-data/low) | draw_sha256 |
|---|---|
| low-draw1-2026-12-27-r4 | 16aca7698fa03192538fd18f1b66e790241152b7b1e4a28d2571a2ec2e30066f |
| low-draw2-2026-12-27-r4 | dfceb677b252b1ce0a462eb79ee63b79ea577d190fab5393fc886a3b57d193cb |

- Confirm each hash. Each draw's manifest.json explains what the hash covers.
- Compare each draw with the Low targets, including the three targets that register version 64 added for other walking ways and the signal target. Check the pattern by road class and by distance from downtown.
- Check that speeds, traffic stress, walking distances and walksheds are recomputed on the thinned map (register version 56), and that a walk stays blank where the place was off the main walking network before thinning (version 65).
- Confirm that Low holds no city-published data and no AlphaEarth values.

## B3. The Loader

The run that decides the claims is called the deciding run. It leaves out inputs that may follow past crashes. The other run, called "every", keeps them. The files of job 638 are in ~/Geometis-mini/work/spectra/r638.

| File | SHA-256 begins |
|---|---|
| gkgload.py | 66470871643c |
| fields.py | af87d7da2971 |
| crash_marks.py | 21ff402c70ab |
| features-full-deciding.json; features-full-every.json | 9791d4b61ece; 67967175d655 |
| features-low1-deciding.json; features-low1-every.json | 7a78645b48a9; f372d5549c54 |
| features-low2-deciding.json; features-low2-every.json | 330b5c91191a; b8d025340444 |
| ~/geometis-data/low/crash-marks-2026-12-28.parquet | a6c96f44b6d5 |
| ~/geometis-data/low/signal-marks-2026-12-27-r3.parquet | add755af67da |

The full graph is ~/geometis-data/spectra-export/2026-12-17-r2/teacher. One load of the full graph takes about 60 seconds and one of Low about 40, so each load fits in one status job.

- Confirm that the loader reads every table and column of each export, and that each field it leaves out has a rule of mine behind it. List any field without one.
- Recompute the crash-following marks from the export with your own code. The build chat's last two checks took the marks file as given.
- Confirm that the deciding run leaves out exactly what versions 65, 68, 70 and 71 name, on all three graphs, and that no other value changes.
- Confirm that dates inside 2024 and 2025, signals without a year, pending marks, names and free text stay out of every run.
- Look for traces of removed inputs that the build chat missed. I have accepted those in section 1 of the crash-following note as stated limits (versions 71 and 72). Say whether any new trace could change a verdict, above all by favoring the full graph over Low.

## Report

Mark each item CONFIRMED, DISCREPANCY (with evidence) or NOT CHECKED (with the reason). Write the report as docs/verification-b1-b3-2026-12-28.md on branch gkg-full, and put a copy in the project. Then tell me in plain English which items passed, which failed, and which questions need my decision, each with a recommendation.
