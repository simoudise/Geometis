# Step 0: Specification of the Rule Tests Without Training (Draft, December 31, 2026)

INTERNAL. Build chat. **DRAFT. Evangelos has approved nothing here.** The draft assumes no answer to questions U to Y of docs/rule-set-research-2026-12-31.md; where an answer matters, the text says so. Step 0 is section 6.1 of the design (docs/neurosymbolic-design-2026-12-26.md) and item B5 of the verification chat's list. No job of this specification has run, and nobody has read a crash record for it. A devil's-advocate agent reviewed the first draft on December 31; this version holds its corrections.

**Terms.** T1 is the injury-crash task: crashes of 2024 and 2025 on 35,478 street segments and 16,640 intersections. Low is the San Francisco graph thinned to a data-poor city. A cell is a road class joined with an area type (low, middle or high population density). B0 is the mean crash rate of each cell. E1 to E9 are the design's experiments and C1 to C5 its claims. A source block is a 1 km block of a fold's training area.

## 1. What Is Left to Test

| Item of design section 6.1 | State |
|---|---|
| Inferred values (R3) | No rule writes an inferred value: RC-06, the only candidate, left the set (docs/rule-set-codified-2026-12-27.md, section 4). Step 0 has nothing to score, E2 holds R1 and R2 facts only, and the report says that the stand-in channel went untested. |
| Expert review | Done for the six expert rules (register v75 to v85). The research rules wait for his acceptance. |
| Reasoned labels (R5) | Sections 3 and 4 |
| Freeze | Section 2 |

Register v63 adds one item: how often the rules that fire on missing data fire wrongly (section 5). The supplement adds another: the list of input changes for claim C5 (section 6).

## 2. Order: Freeze First, Then Score

The design lists the scoring of R5 before the freeze. This draft turns the order around: the build chat freezes and hashes the rule set, the R5 formula and the scoring script, and only then does the script read crash labels. **No score of Step 0 changes a rule, a value or the formula.** Every block of the city is a source block in some fold, so a choice made after the scores would use nearly every crash of the test.

## 3. The Reasoned Label (R5)

**Formula.** The label of a unit is its expected number of injury crashes in two years. The script computes it apart for three crash types and adds them: crashes with a pedestrian, crashes with a cyclist and no pedestrian, and all others.

> expected crashes of type t on unit u = exposure(u) × rate(t, cell of u) × F(t, u) ÷ mean F(t, cell and group of u)

Exposure is kilometers for a segment and 1 for an intersection. The rate is the crashes of that type in the cell divided by the cell's exposure, on source blocks only. F is the product of the rule values that fire on the unit for that crash type. The mean F is weighted by exposure and taken on source blocks over the units of the same cell and group. Dividing by it does what section 4 of the research note asks: the cell's mean already includes streets with stops and several lanes, so the label must take their average effect out.

**Groups.** A group holds the units for which one study's model can be read from recorded data. A unit is compared only with units of its own group, so the label never sets one study's base case against another's, and a missing tag never counts as a value.

| Crash type | Group | Values that enter F |
|---|---|---|
| Pedestrian | Streets recorded as one-way, and streets recorded as two-way with a lane tag | RR-01, RR-02, RR-03, RR-04 (Austin, midblock) |
| Pedestrian | All other streets | RR-02, RR-03 (Austin, midblock) |
| Pedestrian | Four-leg arterial intersections with a mapped signal | RC-01, RC-02, RC-03 (Highway Safety Manual) |
| Pedestrian | Other intersections of three or more legs whose major street has a lane tag | RR-05 (Austin, intersections) |
| Cyclist | One-way streets with a lane tag of one to three | RR-09, RR-11 (Report 1064, Table 103) |
| Cyclist | Streets recorded as two-way with two lanes | RR-10 (Report 1064, Table 99) |
| All types | Every unit not named above | None; F is 1 |

**Match with B0.** If every F were 1, the label would equal B0. The script tests this, within rounding, before it reads any rule value. Segments and intersections get separate rates, because their cells share names. A cell without source units takes the rate of its road class, and then the overall rate, as B0 does.

**What stays out of the label, and why**
- RR-06: Report 1064, Table 88, covers the same pedestrian crashes as the Austin model.
- RR-07 and RR-08: they speak of crashes in the dark, which the Austin model already counts.
- RR-13: a cell already holds the class of an intersection's highest street, so the rule would only separate intersections with three or four legs from other nodes. Montreal did not study that contrast.
- RR-12: it fires on missing data. It can enter only if question X keeps it for all intersections.
- RE-01 to RE-07: they carry no value.
- RR-01m, RR-06m and RR-10m: they fire on missing data, and claim C4 rests on this label.

**RC-04 and RC-05 (question Z).** The codified rule set names these two rules as inputs to R5. They give the shares of pedestrian and cyclist crashes on arterials by lanes and speed. The draft leaves them out for three reasons:
- They describe the same crashes as the research rules, and one label cannot use both.
- They read a missing one-way tag as two-way, and some of their speed limits are class medians that nobody posted.
- The manual may apply the shares to crashes of all severities, while T1 counts injury crashes only. The build chat has not checked this point against the manual.

No experiment of step 1 would then use RC-04 or RC-05.

**Limits**
- The label uses the training blocks' crash counts by cell, so it is not free of labels (design section 3.3).
- The values are associations between places in other cities.
- **Few units get a lane value.** RR-01 fires on 777 streets in draw 1 (2.2%). Another 4,705 streets have two or more lanes but no one-way tag.
- **RR-03 acts in few cells.** The cells already split tracts by density. RR-03's limit of 10,000 residents per square mile (3,861 per square kilometer) falls inside the middle density class (1,000 to 5,000), so the rule separates streets only there.
- **RR-04 rests on few recorded two-way streets.** Low records 7,414 one-way streets in draw 1 and far fewer two-way ones.

## 4. Scoring the Label

**Data.** The existing label table (t1-crash.parquet) holds no crash type. A new job builds one on the Mac mini with labels_crash.py's own query plus the pedestrian and bicycle flags of the crash records. The three types must add up to the frozen counts for every unit. The job prints only that check and the three city totals.

**Procedure.** For each of the five folds and both Low draws, the script takes the fold's source units and their five groups of 1 km blocks (the cv columns). It computes the rates on four groups and predicts the fifth, until every source unit has a prediction. It never opens a held-out unit's label for its fold.

**Report, without a pass rule.** For R5 and B0:
- Poisson deviance for all injury crashes and for each crash type, by segments and intersections;
- the share of crashes on the top 10% of units;
- the ratio of observed to expected crashes where each rule fires and where it does not, with an interval. The bootstrap resamples 1 km blocks of the whole city and takes each block's folds and draws together, because the same unit appears in several folds.

**Cells without a crash of one type.** Such a cell would predict zero, and a single crash there would dominate the score. For the scores by crash type only, both R5 and B0 pull each cell's rate toward the rate of its road class, with the same weight. The weight is fixed in the script before it reads labels. The score for all injury crashes uses the plain rates, so B0 stays as frozen.

The design sets no threshold for R5. The label enters E6 and E9 whatever its score, and claim C4 judges it on held-out blocks. If R5 does no better than B0, the report says so before the gate runs.

## 5. Rules That Fire on Missing Data

The full map shows what thinning removed. For each marked rule the job counts, on both draws and without any crash data:
- **RR-01m, RR-06m and RR-10m:** of the units where the rule fires on a missing one-way tag, how many are one-way in the unthinned map, how many are two-way, and how many have no tag there either;
- **RR-12**, if it stays: how many of its intersections have a signal in the city's inventory that stood before 2024.

## 6. Input Changes for Claim C5

The supplement (section 3) asks for this list before the freeze: for each rule with a direction, one input, its old and new value, and the expected move. The change makes the rule fire on a held-out unit where it did not fire. Rules with fewer than 100 possible units are reported only. After each change the build chat reruns every rule, so another rule can change too; the report gives the share of units where that happens.

| Rule | Units | Change | Expected move |
|---|---|---|---|
| RC-01 (reported only: too few units) | Signalized four-leg arterial intersections without a stop within 1,000 feet | Add one stop 100 m away | Up |
| RC-02 (reported only) | The same, without a school | Add one school 100 m away | Up |
| RC-03 (reported only) | The same, without a sure alcohol seller | Add one bar 100 m away | Up |
| RE-02 | Streets that lie nearer to a venue than the venue's nearest stop, within 380 m | Add one stop just beyond the street, which becomes the venue's nearest stop | Up |
| RE-03 | Streets that lie nearer to a school than its nearest park or playground, within 380 m | Add one playground just beyond the street, which becomes the nearest | Up |
| RE-04 | Streets with a served stop within 80 m | Add one stop beyond the street, with its route and its transfer link, as one change | Up |
| RE-05 | Arterials without a care building within 150 m | Add one retirement home 100 m away | Up |
| RE-07 | Arterials where one more dance club makes RE-01 fire | Add that dance club; a bar would also set off RC-03 and RR-11 | Up |
| RR-01 | Recorded two-way streets with one lane | 1 lane to 2 | Up |
| RR-02 | Streets without a stop within 0.25 mile | Add one stop 350 m from the middle; a nearer stop would also set off RR-10 | Up |
| RR-03 | Streets in tracts under 10,000 residents per square mile | Raise the tract to 12,000; the change covers every street of the tract, so the limit of 100 counts tracts | Up |
| RR-04 and RR-08 | Recorded two-way streets | Two-way to one-way; one change for both rules, counted once if question Y says so. RR-01, RR-06 and RR-10 fall silent on the street, and RR-09 or RR-11 can fire. | Down |
| RR-05 | Intersections of three or more legs whose major street has one lane | 1 lane to 2 | Up |
| RR-06 | Recorded two-way four-lane streets without a school within 1,000 feet | Add one school 200 m away | Up |
| RR-07 | Streets with a posted limit of 25 mph | 25 to 35 mph | Up |
| RR-09 | One-way streets with one lane | 1 lane to 2 | Down |
| RR-10 | Recorded two-way two-lane streets without a stop within 1,000 feet | Add one stop 200 m away | Up |
| RR-11 | One-way streets of one to three lanes without a seller | Add one bar 200 m away | Up |
| RR-13 | Intersections of three or four legs without a major road | One leg from residential to secondary; this can also change the major street that RR-05 reads | Up |

The expert rules also mark intersections. For those, the change applies to a street that reaches the intersection. The mean move is signed by each rule's expected direction.

**A weak point of C5.** The models predict all injury crashes, while every rule here speaks of pedestrians or cyclists. A street can carry fewer cyclist crashes and more crashes in total. RR-09 shows the problem: the rule expects fewer cyclist crashes with a second lane, but a second lane can bring more crashes of other types. About 15 rules may have enough units. If three of them miss on every unit, C5 can reach 80% at most, which is the bar. C5 can therefore fail even if the network follows the rules (question CC).

## 7. Order of Work

1. Evangelos answers questions U to Y, the ontology release goes to him, and the build chat freezes the rule set with this specification (hash in the test plan's change log).
2. The verification chat checks item B4.
3. The build chat runs section 5 (no crash data), then builds the label table by type, then runs section 4.
4. An independent agent recomputes every number. The verification chat checks item B5. Its prompt will say that the check of inferred values is void, because no such rule exists.
5. The build chat reports the power estimates of item B6 before any training. The gate's training starts only after B1 to B5 pass.

If item B4 forces a change to a rule, the build chat freezes the set again before it reads any label.

## 8. Questions for Evangelos

| Letter | Question | Recommendation |
|---|---|---|
| Z | Leave RC-04 and RC-05 out of the reasoned label? No experiment of step 1 would then use them. | Yes, for the reasons in section 3. |
| AA | Freeze first, then score, and let no score change a rule? | Yes. |
| BB | System-generated rules: none exists. Run step 1 without them? | Yes. The mining would need new choices and one rule set for each fold. |
| CC | C5: keep the approved test on all injury crashes, or have every model predict pedestrian, cyclist and other crashes apart, so that each rule is tested on its own crash type? | Keep the approved test. The other choice changes every model after the pass rules froze, and the frozen margin was set for all injury crashes. |

---
*Synapse Partners, LLC — Confidential and Proprietary*
