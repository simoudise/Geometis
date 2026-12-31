# Prompt for the Verification Chat: Item B4 (December 31, 2026)

Paste everything below the line into the existing GeoMetis verification chat.

---

Run check B4 of Part B now: the rule set and the ontology release. B1 to B3 passed on December 28. B5 and B6 are not ready. Nothing trains until B1 to B6 pass.

**Rules.** Follow the Method section of your December 27 prompt (docs/prompt-verification-chat-2026-12-27.md, branch gkg-full), with these changes:
1. **Status numbers.** Use only numbers of s760 to s799 that you have not used. If they run out, tell me.
2. **Access to the Mac mini.** If the shell tool on my MacBook does not start, copy each script to /Volumes/Geometis-mini/jobs/status-inbox and read its log from /Volumes/Geometis-mini/jobs/status-logs with the file tools.
3. **Independence.** The build chat's own agents have already checked the rules and the release. Do not rely on their counts or scripts. Write your own code.
4. **Limits.** Read no crash record and no crash count, train nothing, print counts only, and change nothing that you did not create.

**Reading order.** Update your clone first.
1. The register, docs/decision-register.md, version 87 (branch ontology-audit, or the project copy). Versions 73 to 87 hold every ruling since your last report.
2. On branch gkg-full: docs/HANDOFF.md (newest entry); docs/rule-set-freeze-2026-12-31.md; docs/rule-set-codified-2026-12-27.md; docs/rule-set-expert-2026-12-29.md (section 12 gives the final form); docs/rule-set-research-2026-12-31.md; docs/research-rule-search-2026-12-28.md (the frozen search protocol); docs/research-rule-findings-2026-12-28.md; docs/ontology-release-proposal-2026-12-31.md; docs/step0-specification-2026-12-31.md; docs/pass-rule-supplement-2026-12-27.md (frozen).

## B4. Rule Set and Ontology Release

**The freeze**
- Recompute rule_set_sha256 and every file hash of docs/rule-set-freeze-2026-12-31.md. Confirm that the change log of docs/test-plan-2026-11.md records the hash.

**The rules against their sources**
- Check each value, base case, direction and kind of place of the five codified and 15 research rules against its primary source. If you cannot open a source, mark the rule NOT CHECKED. Values of the Highway Safety Manual come from its April 2009 text.
- Check that the research rules follow the frozen search protocol, the eight readings of version 73, and versions 74, 86 and 87. Check whether any study found after December 30, 2026, 23:59 UTC, entered.
- Check that the six expert rules say what I accepted in versions 75 to 85.

**The rules on Low**
- Run the rules with your own code on both Low draws (r4) and compare the counts with the notes. These counts cover the units in the city's core area: 35,478 street segments and 16,640 intersections. RC-01 to RC-03 leave out signals that are not known to stand before 2024 (versions 64 and 65).
- Check the "Fires on Low" mark of every rule: does Low hold each input that the rule reads?
- Check the marks on inputs that follow past crashes. No rule may bring back an input that the deciding run leaves out (versions 65, 68, 70 and 71).
- Count the uko:CrashModificationFactor instances in the full graph, as your December 27 prompt asks.
- Check whether any rule reads a crash record, a name or free text, city-published data or an AlphaEarth value.
- Check which rules can fire because a map feature is missing, and compare your list with the marks in the rule texts.
- Check whether each SQL view gives the facts of its SPARQL text, at least in small windows.

**The ontology release**
- Check whether the five new files (UKO 15.17.0, TKO 8.7.4, MLO 1.13.0, REO 1.9.0, FKO 1.2.17) add exactly the 71 approved terms, that they change and remove no released term, that their imports agree, and that MLO does not depend on REO.
- Check whether every rule text uses only terms that a release declares.

**A separate test, not part of the pass.** T1's label table holds 62,977 units, and 10,859 of them lie outside the city's core area. Test independently, without reading crash counts, whether the coverage of the crash table ends at the city line, and say what should follow for T1's units and margins.

## Report

Mark each item CONFIRMED, DISCREPANCY (with evidence) or NOT CHECKED (with the reason). Write the report as docs/verification-b4-2026-12-31.md on branch gkg-full, and put a copy in the project. Then tell me in plain English what passed, what failed, and which questions need my decision, each with a recommendation.
