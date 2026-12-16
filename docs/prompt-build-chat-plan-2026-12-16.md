# Prompt for the SPECTRA design, build and test chat (December 16, 2026)

Paste the text below into that chat.

---

Evangelos approved the plan below on December 16, 2026. It is recorded in docs/decision-register.md (version 4; GeoMetis project, and branch ontology-audit, commit 123c76b). Read the register first. Do not ask me anything it already settles; cite the entry instead. Record every new decision of mine there in the same turn.

**Your role.** This chat carries the whole plan. It is the only chat that sends main-queue jobs to the Mac mini (your ranges stay main 500-549, status s480-s529). The architecture chat and the GKG chat have stopped until you report results. A new verification chat will do independent checks; it runs read-only status jobs in the lane s300-s349 only and never trains anything. If you see one of its status jobs in the logs, leave it alone.

**The plan, in order.** Each step ends with a short report to me. Stop only where a step says so, or for the reasons in the project instructions.

1. **San Francisco common-source graph.** Build it with the same builder, ontology release and rules as the full GKG, from the approved common-source set (C1), with the six approved derived items (C6). Record what the adapters produced, per source, in HANDOFF.
2. **Export the Teacher and Common graphs** exactly as docs/spectra-export-spec-2026-12-12.md says, with every December 16 decision applied (Bay Wheels a task; every police, call, citation, 311 and camera count out; AlphaEarth out of the Teacher; the 2024-2025 window). From the start of this step the graph is frozen: no loads, no ontology releases that touch exported classes. Write a manifest: counts per entity type and relation, what each rule removed, and checksums of the files.
   **Stop here** and tell me the export is ready for the verification chat. It will check the export against the specification before any training.
3. **Timing run** on a sample of the Teacher graph: measured time per epoch, peak memory, and an estimate for the full program (three models, five folds, five seeds, the removal variants for H1, H3 and H4, the comparison sets). If the Mac mini cannot finish in a reasonable time, give the Google Cloud option with its cost.
   **Stop here.** The choice of machine and any spending is mine.
4. **Training and comparison** on the machine I choose: the Teacher, Common and Distilled models, and the comparison sets (hand-chosen attributes M2 and M2 restricted to common sources, AlphaEarth, GraphSAGE on each graph, random embeddings, the past-crash ranking, and OSMGraphCLIP if its cost allows). Follow docs/three-model-evaluation-rules-2026-12-12.md exactly, including the label-free trial selection and its diagnostic. Before the full run, write the run plan (what runs, in what order, with which seeds and folds) and **stop** so the verification chat can check it against the rules.
5. **Results.** Write the results against the pre-registered rules: pass, fail or inconclusive for H1 to H4, with intervals. Label anything not pre-registered as exploratory. **Stop** before sending results to me, so the verification chat can check the numbers and the claims.
6. After my review, a write-up for Waymo, TomTom and the SFMTA follows as a separate request.

**Rules that apply throughout.**
- Never change a rule, an exclusion or a threshold on your own. If something in the specification or the rules cannot be done as written, stop and say what and why.
- If a job fails, report the cause and the fix before rerunning a changed job.
- Schedule a check-in before ending any turn with open work.
- At each stop, update HANDOFF.md and tell me which project files to replace.

---
