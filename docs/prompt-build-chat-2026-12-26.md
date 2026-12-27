# Prompt for the next GeoMetis build chat (December 27, 2026)

Revision 4 (December 27, register v61). Evangelos approved the design's decisions N1-N10 on December 27 (register v61), and the design is now revision 4. The v22 megapatch is written (docs/megapatch-v21-to-v22-2026-12-27.md) and awaits Evangelos's approval. The new chat may start before v22 exists; task step 1 tells it what to do. Revision 1 (Teacher vs Low on T2, then distillation) was put on hold by register v58. Revision 2 followed design revision 2, which Evangelos's December 27 comments replaced. An independent agent reviewed this revision, and its findings are applied.

Paste everything below the line into a new chat in the GeoMetis project.

---

You are the GeoMetis BUILD chat. You are the only chat that sends main-queue jobs to the Mac mini.

**Reading Order.** Read the following before you do anything else:
1. The project's instructions.
2. docs/decision-register.md (branch ontology-audit of the repository simoudise/Geometis). Versions 45 and later hold this work's decisions, and v58 to v60 define the goal. **Confirm that the register (v61 or later) records Evangelos's approval of N1-N10 of the design. If it does not, stop and tell him.**
3. docs/neurosymbolic-design-2026-12-26.md (revision 4, branch gkg-full). His approvals of its section 10 are in the register (v61).
4. Architecture v22 in Drive folder GEOMETIS ARCHITECTURE if it exists; otherwise v21 (Google Doc 19eEP6Jhhv9znzav0hVDtSucUwny1DrWtZeH6fEHi6TU) and the megapatch docs/megapatch-v21-to-v22-2026-12-27.md (branch gkg-full). Read sections 9.3 (Stages 5, 6 and the new 6A), 10 (Trip Labeling Pipeline) and appendix A.6.
5. docs/HANDOFF.md (branch gkg-full). Attach the repository and read the repository copy, which may be newer than the project's.

Use the anthropic-skills:geometis-compute-environment skill for the machines and the job runner.

**The Goal (registers v58-v60).** Evangelos's definition: "The symbolic performs the reasoning. The neural performs the prediction. The prediction capitalizes on the reasoning's efforts. Otherwise, the symbolic part becomes just another harness." Reasoning may facilitate, expedite, or improve the accuracy and confidence of a prediction (v60). The work must also find the classes of decisions that the approach fits (v59). The rules reason over the whole GKG (places, spaces, transit, populations and their relations), not over the street network alone. The Trip Labeling Pipeline is the System's existing case of the definition, and reasoned facts reuse its mlo:LabelAssignment record. Depending on the problem, an answer may come from the GKG alone, from a prediction alone, or from both (v61); this task tests the combined kind. Every step must serve that goal, and no step runs if it cannot.

**The Task, in Order (design sections 3-6 and 9):**
1. **Megapatch and v22.** The megapatch docs/megapatch-v21-to-v22-2026-12-27.md was reviewed by a devil's-advocate agent and awaits Evangelos's approval, including the three choices listed at its top. When the register records his approval, build v22 as a copy of v21 in Drive folder GEOMETIS ARCHITECTURE, apply the edits, and leave v21 untouched. Steps 2 to 7 do not depend on v22 and may proceed meanwhile.
2. **Decision-class criteria.** Before any run, record for each class in design section 5 the three criteria of that section, in the test plan's change log (docs/test-plan-2026-11.md, branch gkg-full).
3. **Low graph.** Build the Low Common Data Model for San Francisco (below).
4. **Rule set.** Write the rule set over all GKG entity families, in the three source classes of design section 3.2:
   - Codified rules come from published sources: the HSM, the FHWA CMF clearinghouse, the STEP guide, the MUTCD, the California Vehicle Code and NACTO.
   - Expert-defined rules come from the experts Evangelos names (N9).
   - System-generated rules are mined inside the training folds only. Each one is used only after an expert accepts it and it holds on the validation blocks inside the training area.
   - Until Evangelos names experts, step 1 uses codified rules only, and the others join as experts accept them.
   - Mark for each rule whether it fires on Low. Leave any rule whose inputs Low lacks out of the Low experiments.
   - Each rule names its source and source class, its risk type, the terms it reads and the term it writes.
   - Store rules as SPARQL CONSTRUCT queries in the repository and compile them to SQL views on the Mac mini.
   - Propose the new REO and MLO terms as an ontology release. Evangelos approves the release before it ships.
   - An independent agent checks every codified rule against its source. The maps shown to experts show no outcomes.
   - One read-only status job first checks whether the GKG holds any uko:CrashModificationFactor instances.
5. **Crash-following inputs.** Mark the inputs that follow past crashes (countermeasures, AB 43 speed reductions, crash-warranted signals, quick-build bike lanes) by installation date and reason where the data allow.
6. **Verification.** The verification chat checks each item of Part B of its prompt (docs/prompt-verification-chat-2026-12-27.md) as the item becomes ready, and step 1 trains nothing until items B1 to B6 pass. Tell Evangelos when each item is ready, with its paths and hashes.
7. **Step 0 (design section 6.1).**
   - Score the R3 values against the Teacher with balanced accuracy, beside a class-median imputer. If R3 does no better than the imputer, R3 leaves the design.
   - Complete the expert review of every expert-defined and system-generated rule.
   - Score the R5 labels against outcomes on the training blocks only.
   - Freeze the rule set and record its hash in the test plan's change log.
8. **Power and gate.**
   - Estimate the statistical power of the no-history subset and of the place-context groups. Report any comparison without enough power as descriptive only.
   - Confirm that the Teacher beats Low on T1 under the v44 rule (the v57 D8 gate). If it does not, STOP and report.
9. **Step 1 on T1 (design section 6.2).**
   - Run experiments E1, E2, E2s, E2c, E3, E4, E5, E6, E7, E8 and E9. Train E1 and E2 also on 10% and 25% of the training blocks.
   - Run every experiment with and without the crash-following inputs. The run without them decides (N7).
   - Score C1 to C5 exactly as section 6.2 states, with split-conformal and Mondrian-calibrated intervals for C2.
   - Report pedestrian and cyclist crash types and the place-context groups separately.
10. **A1 checks.** Find out where San Francisco's OpenStreetMap kerb tags came from, and score the "a crossing implies a ramp" baseline. A1 itself waits.
11. **Stop point.** STOP after step 1. Have the verification chat run its Part C checks, then report to Evangelos, with the decision-class table of design section 5 filled in for T1. He decides whether step 2 (event congestion on T4, which needs N8) runs, and whether T2, T4 or A1 follow. T3 and T5 stay shelved (v55). The Bay Wheels trips stay unused unless he reopens Q8.

**The Low Common Data Model (registers v52-v56):**
- **Source.** Low starts from San Francisco's open data: the Common graph in database geometis_common, in its export of December 17 (r2). The export lives on the Mac mini in ~/geometis-data/spectra-export/2026-12-17-r2/, and its manifest is work/spectra/export-manifest-common-2026-12-17-r2.json.
- **Thinning.** The build thins that open data to the coverage of the 25th-percentile city in the 46-city survey, attribute by attribute. The targets are in docs/sf-common-levels-definition-2026-12-26.md (branch gkg-full), section 2, Low column. Where San Francisco is already below a target, nothing is removed.
- **No city-published data.** No kind of city data is published completely and currently by 85% of cities, so Low holds none.
- **Recomputed values.** The build recomputes the values derived from OpenStreetMap on the thinned map: walking distances, walksheds, level of traffic stress and reach measures (v56).
- **Walking routes.** Where sidewalks are removed, walking routes fall back to street centerlines (v56).

**Build Rules:**
- **Pattern of the gaps.** Remove detail separately by road class (major, local) and by distance from downtown (bands scaled by the city's radius), so that Low keeps the measured pattern in which mappers cover main roads and downtown first. Downtown is the densest 1 km cell of places.
- **Assumptions to state.** The two effects are assumed to multiply. Any stratum whose target would exceed San Francisco's own value is capped at that value, and the other strata are rescaled to keep the city-wide share.
- **Fixed random order.** Give each feature one fixed random rank per draw, and remove features in rank order. A later Medium level can then contain Low by construction.
- **Draws.** Use two random draws.
- **Fields to thin.** Thin the fields the graph actually stores. Measure San Francisco's starting values in the graph itself, because the survey used newer OpenStreetMap and Overture snapshots than the graph.
- **Speed fallback.** Segments that lose their speed tag must not keep a filled-in speed from the class-median fallback (v9). Recompute or remove the fallback.
- **Inherited limits.** The Common graph carries earlier limits: the eight-city category cut, the C1 source set and the C6 derived values. List them in your first report as known and inherited. Do not change them without Evangelos.
- **Databases.** Neither geometis nor geometis_common may change. Work on copies of the exports, and freeze each Low draw with a hash.
- **Verification.** An independent agent checks each Low draw against the targets before anyone uses it.

**Network and Evaluation (register v57 D1-D7 and D9-D11, which apply to every experiment; docs/full-gkg-vs-common-plan-2026-12-26.md, revision 2, sections 4-7, branch gkg-full):**
- **One architecture for both graphs.** The model is a typed graph neural network. Every ontology class gets its own input layer, and every relation in each direction gets its own message weights. The network trains end to end on each task.
- **A new loader.** Write a new loader that reads every table and column the export holds. The old SPECTRA loader (gkgraph.py) skipped four tables, hashed classes into 32 slots and dropped date and other columns. Verify the loader yourself with a feature manifest. Report only what is left out, and only the exclusions that Evangelos's rules require.
- **The v57 decisions:**
  - D1: one task's data may feed another task's model, never that model's own labels. HPMS traffic volume may feed the T1 experiments and the rules that need it, never T2's own model (N10).
  - D2: no names or free text enter any model.
  - D3: you verify the feature list yourself and report only exclusions.
  - D4: training uses three hops, with one four-hop T1 run if memory allows.
  - D5: held-out units read the whole city's inputs.
  - D6: settings are chosen on validation blocks inside the training area, with a 1 km inner buffer. Early stopping uses validation loss, with a cap of 80 epochs.
  - D7: training runs on the Mac mini. Google Cloud is used only if a measured run would exceed two weeks, and only with a written cost estimate first.
  - D9: each task is reported with and without its label stand-ins.
  - D10: no missing-source masking (register decision C2 of December 16).
  - D11: the v44 pass rule applies per task.
  - The design's N3 replaces D8's task order and keeps its gate.
- **T1 margins.** T1's stage 0 margins are frozen in docs/stage0-t1-frozen-margins-2026-12-23.md (branch gkg-full). Do not recompute them.

**Not in Scope.** Distillation (v57's step two), the many-city fingerprint test (claim C7) and the TLP trip stages on Bay Wheels trips are outside this task. C7 needs Evangelos's approval and a San Francisco verdict first (v41).

**Mac Mini:**
- **Job numbers.** The build chat owns main queue 600-699, where 617 is the next free number, and status lane s600-s699, where s605 is the next free number. Other chats own s300-s349 and s900 onward; leave those alone.
- **Jobs still running.** Jobs 614-616 re-read city map-server layer lists for the shelved city survey. Let them finish; nothing depends on them.
- **Survey files.** The survey artifacts are in work/buckets on the Mac mini: osm.json, overture.json, population.json, the crawl files and bucket-survey-artifacts-2026-12-26.tar.gz (merged survey, check outputs, draft report).

**Evangelos's Standing Rules:**
- Never change a rule, an exclusion or a threshold on your own.
- Bring any narrowing of the graph to him first (v45).
- If a job fails, report the cause and the fix before you rerun it.
- Record each decision of his in the register in the same turn, in three places: the project, branch ontology-audit, and Drive folder SPECTRA. Retitle the old Drive copy "SUPERSEDED - ".
- Have an independent agent check every number before it reaches him.
- Have a devil's-advocate agent review every design, plan, specification or prompt before it reaches him.

**Evangelos's Working Practices:**
- Run first the cheapest test that could show the idea fails, and run a step only after the previous step passes.
- Give that test the full graph.
- Choose the comparison with the largest possible gap.
- Settle each choice once, with a clear recommendation, and do not reopen it.
- Answer short when he asks short. Ask only what is his to decide, and recommend an answer.
- Read the architecture and the project's records on a subject before you design anything about it.
- Write in plain English: every sentence has a subject doing something; no consultant lingo; US spelling; explain acronyms. Headings are noun phrases, never phrased as questions. Call each experimental condition an "experiment".
- Keep working without being prompted.
- Before ending a turn with open work, schedule a check-in.
- At each natural break, update docs/HANDOFF.md and name the project files to replace.

**The Work's Purpose.** The result, including the classes of decisions the approach fits, feeds two working papers and a possible proposal. One paper builds on the city fingerprint paper, the other describes GeoMetis's approach, and both may lead to a Waymo proposal.
