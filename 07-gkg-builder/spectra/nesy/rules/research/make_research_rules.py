"""Writes the research rules (RR-*.rq, rules.json) and rules/sql/research.sql from one table of published values. Run from the folder nesy.

SPARQL 1.1 has no power function, so each rule lists the value for every count. The value is the coefficient's exponent times the count, rounded to two decimals, against the study's base case.
A count above the last one in the list keeps the last value. Austin saw at most six lanes; Report 1064 does not say how far its counts go, so the rule stops at the lowest count of its last class.
A rule whose number ends in m fires where the map records no one-way tag. Such rules enter experiment E2m only (docs/pass-rule-supplement-2026-12-27.md, section 4).
"""
import json
import math
from pathlib import Path

PRE = "".join(f"PREFIX {a}: <{b}>\n" for a, b in (("uko", "urn:urban-kg:"), ("reo", "urn:route-event-kg:"), ("mlo", "urn:mobility-label-kg:"), ("geo", "http://www.opengis.net/ont/geosparql#"),
                                                  ("geof", "http://www.opengis.net/def/function/geosparql/"), ("uom", "http://www.opengis.net/def/uom/OGC/1.0/"), ("rdfs", "http://www.w3.org/2000/01/rdf-schema#")))
AUS = "Texas study, Sustainability 2022, 14(12), 7164 (https://doi.org/10.3390/su14127164), City of Austin model, "
N1064 = "NCHRP Research Report 1064, Pedestrian and Bicycle Safety Performance Functions, "
N893 = "NCHRP Research Report 893, Systemic Pedestrian Safety Analysis, contractor's technical report (2018), Table 17, model of crashes in the dark"
MTL = "Morency et al. 2012, American Journal of Public Health (PMC3483951), Montreal, model 4 for injured cyclists"
ALC = "bar beer_bar beer_garden beer_wine_spirits_store brewery cigar_bar cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub liquor_store lounge pub sake_bar sports_bar tapas_bar tiki_bar whiskey_bar wine_bar winery bar_and_grill_restaurant".split()
v = lambda b, ks: [(k, round(math.exp(b * (k - ks[0] + 1)), 2)) for k in ks]
LANES = "A street without a lane tag gets no fact."
TWOWAY = "Only streets that the map records as two-way count; the twin rule covers streets without a one-way tag."
HALVES = "A one-way street in the graph may be half of a divided road, which the study treats as another type of road."
FREE = " The study leaves out freeways and highways; trunk streets count here."
COUNT = " Points must be plain well-known text in one coordinate system."
SEG = "?unit a uko:RoadSegment ."
STOP = '?x a/rdfs:subClassOf* uko:TransitStop . FILTER NOT EXISTS { ?x a/rdfs:subClassOf* uko:TransitStation } FILTER NOT EXISTS { ?x a/rdfs:subClassOf* uko:StationEntrance } FILTER NOT EXISTS { ?x uko:placeCategory ?any }'
SCH = '?x a/rdfs:subClassOf* uko:School . FILTER NOT EXISTS { ?x a uko:Preschool } FILTER NOT EXISTS { ?x uko:operatingStatus "permanently_closed" }'
BAR = '?x uko:placeCategory ?cat . FILTER(?cat IN (' + ", ".join(f'"{x}"' for x in ALC) + ')) FILTER NOT EXISTS { ?x uko:operatingStatus "permanently_closed" }'


def count(street, find):
    return f'''  {{ SELECT ?unit (COUNT(DISTINCT ?x) AS ?n) WHERE {{
      {SEG} {street}
      ?unit geo:hasGeometry/geo:asWKT ?gs . BIND(geof:centroid(?gs) AS ?mid)
      {find}
      ?x geo:hasGeometry/geo:asWKT ?gx . FILTER(geof:distance(?mid, ?gx, uom:metre) <= 304.8)
    }} GROUP BY ?unit }}'''


def table(vals):
    top = vals[-1][0]
    return "  BIND(IF(?n > %d, %d, ?n) AS ?k)\n  VALUES (?k0 ?value) { %s } FILTER(?k = ?k0)" % (top, top, " ".join(f"({k} {x})" for k, x in vals))


ONE = "?unit uko:isOneWay true ."
TWO = "?unit uko:isOneWay false ."
UNTAGGED = "FILTER NOT EXISTS { ?unit uko:isOneWay ?tag }"
PED, PEDX, BIKE, HURT, DARK = "vehicle-pedestrian crashes on street segments (midblock)", "vehicle-pedestrian crashes at intersections", "vehicle-bicycle crashes on street segments", "cyclists injured at intersections, counted when an ambulance was sent", "vehicle-pedestrian crashes on street segments in the dark"
MAJOR = '("trunk", "primary", "secondary", "tertiary")'
NOWAY = "FILTER NOT EXISTS { ?unit uko:adjacentSegment/uko:roadClassification \"motorway\" }"
NOSIG = "FILTER NOT EXISTS { ?unit uko:hasControlType uko:CONTROL_SIGNAL }"
SVC = '("service", "track", "unknown")'
W = lambda c: f"reo:riskCondition reo:{c}"
SF = lambda vals, col="n": f"CASE least({col}, {vals[-1][0]}) " + " ".join(f"WHEN {k} THEN {x}" for k, x in vals) + " END"
NEAR = lambda street, kind: f"(SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN {kind} x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE {street} GROUP BY s.eid)"
S1WAY, S2WAY = "s.oneway IS TRUE", "s.oneway IS FALSE"
L1, L5, SC, ST, AL = v(.411, range(2, 7)), v(.375, range(2, 7)), v(.160, range(1, 3)), v(.028, range(1, 12)), v(.023, range(1, 11))

legs = lambda test: f"""  {{ SELECT ?unit (COUNT(DISTINCT ?l) AS ?legs) WHERE {{
      ?unit a uko:IntersectionNode ; uko:adjacentSegment ?l . ?l uko:roadClassification ?class . FILTER(?class NOT IN {SVC})
    }} GROUP BY ?unit }}
  FILTER(?legs {test})"""

# id, title, risk, condition, label of the condition, direction, source, base case, reads, fires on missing data, caveat, SPARQL, SQL
D = [
 ("RR-01", "Lanes of a street", PED, "RC_MORE_THAN_ONE_LANE", "street with two or more lanes", "raises", AUS + "midblock crashes, coefficient 0.411 for each lane", "one lane", "uko:numberOfLanes, uko:isOneWay", "no",
  LANES + " " + TWOWAY + " One-way streets get no fact: there Report 1064, Table 91, finds fewer pedestrian crashes with three lanes than with one (0.45, 0.23 to 0.88), so the two studies conflict and the protocol gives no rule (section 3, point 5). The study saw one to six lanes, mean 2.27." + FREE,
  f"  {SEG} {TWO} ?unit uko:numberOfLanes ?n . FILTER(?n >= 2)\n{table(L1)}", f"SELECT eid, {SF(L1, 'lanes')} AS value FROM street s WHERE lanes >= 2 AND {S2WAY}"),
 ("RR-02", "Transit stop within a quarter mile of a street", PED, "RC_TRANSIT_STOP_WITHIN_QUARTER_MILE", "street with a transit stop within 0.25 mile", "raises", AUS + "midblock crashes, indicator of a stop within 0.25 mile, coefficient 0.647", "no stop within 0.25 mile", "uko:TransitStop and its subclasses without uko:TransitStation and uko:StationEntrance, geometry", "no",
  "The distance runs from the middle of the street, as in the study. In a dense city almost every street has a stop this near, so the rule tells few streets apart." + FREE + COUNT,
  f"""  {{ SELECT DISTINCT ?unit WHERE {{
      {STOP} ?x geo:hasGeometry/geo:asWKT ?gx .
      {SEG} ?unit geo:hasGeometry/geo:asWKT ?gs . FILTER(geof:distance(geof:centroid(?gs), ?gx, uom:metre) <= 402.336)
    }} }}
  BIND(1.91 AS ?value)""", "SELECT DISTINCT s.eid, 1.91 AS value FROM street s JOIN rr_stop x ON ST_DWithin(ST_Centroid(s.g), x.g, 402.336)"),
 ("RR-03", "Dense neighborhood", PED, "RC_DENSE_NEIGHBORHOOD", "street in a tract of 10,000 or more residents per square mile", "raises", AUS + "midblock crashes, population density, 1.70 for each 10,000 residents per square mile", "no residents; the rule gives the value of one full step of 10,000", "uko:CensusTract, uko:residentsPerSquareMile, geometry", "no",
  "The study measured density by traffic zone; the graph holds census tracts. The study's mean was 3,775 residents per square mile and its standard deviation 3,282, so the rule stops at one step of 10,000 and does not multiply further. A tract's area may include water." + FREE + COUNT,
  f"""  {SEG} ?unit geo:hasGeometry/geo:asWKT ?gs . BIND(geof:centroid(?gs) AS ?mid)
  ?tract a uko:CensusTract ; uko:residentsPerSquareMile ?d ; geo:hasGeometry/geo:asWKT ?gt . FILTER(?d >= 10000)
  FILTER(geof:sfContains(?gt, ?mid))
  BIND(1.70 AS ?value)""", "SELECT DISTINCT s.eid, 1.70 AS value FROM street s JOIN tract t ON ST_Contains(t.g, ST_Centroid(s.g)) WHERE t.density >= 10000"),
 ("RR-04", "One-way street", PED, "RC_ONE_WAY_STREET", "one-way street", "lowers", AUS + "midblock crashes, coefficient -1.437", "two-way street", "uko:isOneWay", "no",
  "The study's one-way streets probably include the halves of divided highways." + FREE, f"  {SEG} {ONE}\n  BIND(0.24 AS ?value)", f"SELECT eid, 0.24 AS value FROM street s WHERE {S1WAY}"),
 ("RR-05", "Lanes of the major street at an intersection", PEDX, "RC_MAJOR_STREET_LANES", "intersection whose major street has two or more lanes", "raises", AUS + "crashes at intersections, coefficient 0.375 for each lane of the major approach", "one lane", "uko:adjacentSegment, uko:roadClassification, uko:numberOfLanes", "no",
  "The rule covers intersections of three or more legs; service roads, tracks and unknown ways are not legs. The major street is the leg of the highest road class, without motorways and their ramps; the rule takes the largest lane tag among the legs of that class and gives no fact if none has a tag. The study pools intersections with and without signals. The study treats a divided road's crossing as one intersection, while the graph may hold two." + FREE,
  f"""  {{ SELECT ?unit (MAX(?lanes) AS ?n) WHERE {{
      {{ SELECT ?unit (MIN(?r) AS ?top) WHERE {{
        ?unit a uko:IntersectionNode ; uko:adjacentSegment/uko:roadClassification ?c .
        VALUES (?c ?r) {{ ("trunk" 1) ("primary" 2) ("secondary" 3) ("tertiary" 4) ("unclassified" 5) ("residential" 6) ("living_street" 7) }}
      }} GROUP BY ?unit }}
      ?unit uko:adjacentSegment ?leg . ?leg uko:roadClassification ?c2 ; uko:numberOfLanes ?lanes .
      VALUES (?c2 ?r2) {{ ("trunk" 1) ("primary" 2) ("secondary" 3) ("tertiary" 4) ("unclassified" 5) ("residential" 6) ("living_street" 7) }}
      FILTER(?r2 = ?top)
    }} GROUP BY ?unit }}
{legs(">= 3")}
  FILTER(?n >= 2)
{table(L5)}""",
  f"""SELECT node AS eid, {SF(L5, 'lanes')} AS value FROM (
  SELECT l.node, max(l.lanes) AS lanes FROM leg l JOIN road_rank r ON r.class = l.class
  JOIN (SELECT a.node, min(b.r) AS top FROM leg a JOIN road_rank b ON b.class = a.class GROUP BY a.node) t ON t.node = l.node AND t.top = r.r
  GROUP BY l.node) WHERE lanes >= 2 AND node IN (SELECT node FROM rr_legs WHERE n >= 3)"""),
 ("RR-06", "Schools near a four-lane street", PED, "RC_SCHOOLS_NEAR_FOUR_LANE_STREET", "four-lane two-way street with a school within 1,000 feet of its middle", "raises", N1064 + "Table 88, coefficient 0.160 for each school within 1,000 ft of the segment's center; Table 42", "no school within 1,000 feet", "uko:numberOfLanes, uko:isOneWay, uko:School and its subclasses without uko:Preschool, uko:operatingStatus, geometry", "no",
  LANES + " " + TWOWAY + " The report does not define a school; the rule leaves out preschools. The report's table ends at 'two or more' schools, so the rule stops at two." + COUNT,
  count(f"?unit uko:numberOfLanes 4 . {TWO}", SCH) + "\n" + table(SC), f"SELECT eid, {SF(SC)} AS value FROM {NEAR('s.lanes = 4 AND ' + S2WAY, 'rr_school')}"),
 ("RR-07", "Posted speed limit of 30 or 35 mph, in the dark", DARK, "RC_SPEED_LIMIT_30_OR_35", "street with a posted speed limit of 30 or 35 mph", "raises", N893 + ", coefficients 1.2872 (30 mph) and 1.6719 (35 mph)", "25 mph", "uko:speedLimit, uko:speedLimitSource", "no",
  "The study shows no significant effect at 40 mph and above, where it holds few segments, so the rule gives none. Only posted limits count. In the study the speed limit follows the road class closely.",
  f"""  {SEG} ?unit uko:speedLimit ?mph . FILTER EXISTS {{ ?unit uko:speedLimitSource "posted" }}
  VALUES (?limit ?value) {{ (30 3.62) (35 5.32) }} FILTER(?mph = ?limit)""", "SELECT eid, CASE mph WHEN 30 THEN 3.62 ELSE 5.32 END AS value FROM street WHERE mph IN (30, 35) AND mph_source = 'posted'"),
 ("RR-08", "One-way street, in the dark", DARK, "RC_ONE_WAY_STREET", "one-way street", "lowers", N893 + ", coefficient -0.5942", "two-way street", "uko:isOneWay", "no", HALVES + " The study covers Seattle, 2007 to 2014.",
  f"  {SEG} {ONE}\n  BIND(0.55 AS ?value)", f"SELECT eid, 0.55 AS value FROM street s WHERE {S1WAY}"),
 ("RR-09", "Two lanes on a one-way street", BIKE, "RC_TWO_LANE_ONE_WAY_STREET", "one-way street with two lanes", "lowers", N1064 + "Table 103, indicator for two lanes, coefficient -0.913", "one lane", "uko:isOneWay, uko:numberOfLanes", "no",
  LANES + " " + HALVES + " The report shows no effect for three lanes, so the rule gives none.", f"  {SEG} {ONE} ?unit uko:numberOfLanes 2 .\n  BIND(0.40 AS ?value)", f"SELECT eid, 0.40 AS value FROM street s WHERE {S1WAY} AND lanes = 2"),
 ("RR-10", "Transit stops near a two-lane street", BIKE, "RC_STOPS_NEAR_TWO_LANE_STREET", "two-lane two-way street with a transit stop within 1,000 feet of its middle", "raises", N1064 + "Table 99, coefficient 0.028 for each stop within 1,000 ft of the segment's center; Table 41", "no stop within 1,000 feet", "uko:numberOfLanes, uko:isOneWay, uko:TransitStop and its subclasses without uko:TransitStation and uko:StationEntrance, geometry", "no",
  LANES + " " + TWOWAY + " The report covers undivided streets; the graph does not map medians. The report's table ends at '11 or more' stops, so the rule stops at 11." + COUNT,
  count(f"?unit uko:numberOfLanes 2 . {TWO}", STOP) + "\n" + table(ST), f"SELECT eid, {SF(ST)} AS value FROM {NEAR('s.lanes = 2 AND ' + S2WAY, 'rr_stop')}"),
 ("RR-11", "Alcohol sales near a one-way street", BIKE, "RC_ALCOHOL_SALES_NEAR_ONE_WAY_STREET", "one-way street of one to three lanes with an alcohol seller within 1,000 feet of its middle", "raises", N1064 + "Table 103, coefficient 0.023 for each alcohol sales establishment within 1,000 ft of the segment's center; Table 43", "no seller within 1,000 feet", "uko:isOneWay, uko:numberOfLanes, uko:placeCategory, uko:operatingStatus, geometry", "no",
  LANES + " " + HALVES + " The report covers one-way streets of one to three lanes. The rule counts the same sure sellers as RC-03 and misses restaurants and shops that also sell alcohol. The report's table ends at '10 or more' sellers, so the rule stops at 10." + COUNT,
  count(f"{ONE} ?unit uko:numberOfLanes ?lanes . FILTER(?lanes <= 3)", BAR) + "\n" + table(AL), f"SELECT eid, {SF(AL)} AS value FROM {NEAR(S1WAY + ' AND s.lanes <= 3', 'rr_seller')}"),
 ("RR-12", "Four legs", HURT, "RC_FOUR_LEGS", "intersection of four legs", "raises", MTL + ", four legs against three, 2.41 (2.18 to 2.66)", "three legs", "uko:IntersectionNode, uko:adjacentSegment, uko:roadClassification, uko:hasControlType", "yes: an intersection without a mapped signal reads as unsignalized",
  "The study counts injured people, not crashes, and does not say how it treats signals. Report 1064, Table 117, ranks higher and shows no effect of a fourth leg at signalized intersections where a one-way street crosses a two-way street (1.57, 0.67 to 3.67). The rule goes further and leaves out every intersection whose mapped signal is known to stand before 2024 (register v64, v65). A divided street can show two four-leg nodes at one crossing. The rule leaves out nodes that touch a motorway or its ramp; ramps of other classes stay. The study compares four legs with three only, so five or more legs get no fact.",
  f"""{legs("= 4")} {NOWAY} {NOSIG}
  BIND(2.41 AS ?value)""", "SELECT node AS eid, 2.41 AS value FROM rr_legs WHERE n = 4 AND node NOT IN (SELECT node FROM leg WHERE class = 'motorway') AND node NOT IN (SELECT node FROM signal)"),
 ("RR-13", "Major road at an intersection", HURT, "RC_MAJOR_ROAD_AT_INTERSECTION", "intersection with at least one major road", "raises", MTL + ", at least one major road, 1.32 (1.17 to 1.50)", "only minor roads", "uko:IntersectionNode, uko:adjacentSegment, uko:roadClassification", "no",
  "The study counts injured people, not crashes. It reports intersections of three and four legs, and so does the rule. The study's major roads are major and minor arterials. The rule reads trunk, primary, secondary and tertiary streets as arterials, as the expert rules do; some tertiary streets may be collectors, which the study counts as minor. The rule leaves out nodes that touch a motorway or its ramp; ramps of other classes stay.",
  f"""  {{ SELECT DISTINCT ?unit WHERE {{ ?unit a uko:IntersectionNode ; uko:adjacentSegment/uko:roadClassification ?class . FILTER(?class IN {MAJOR}) }} }}
{legs("IN (3, 4)")} {NOWAY}
  BIND(1.32 AS ?value)""", "SELECT DISTINCT node AS eid, 1.32 AS value FROM leg WHERE class IN ('trunk', 'primary', 'secondary', 'tertiary') AND node NOT IN (SELECT node FROM leg WHERE class = 'motorway') AND node IN (SELECT node FROM rr_legs WHERE n IN (3, 4))"),
]
MISS = "yes: the map records no one-way tag, and the rule reads the street as two-way"
for k in ("RR-01", "RR-06", "RR-10"):          # the twins for streets without a one-way tag
    d = next(x for x in D if x[0] == k)
    D.append((k + "m", d[1] + " (no one-way tag)", *d[2:9], MISS, d[10].replace(TWOWAY, "Only streets without a one-way tag count; some of them may be one-way."), d[11].replace(TWO, UNTAGGED), d[12].replace(S2WAY, "s.oneway IS NULL")))
KIND = lambda a, c: f"{a}.uko_class IN (SELECT class FROM is_a WHERE ancestor = '{c}')"
sql = f"""-- The research rules RR-01 to RR-13, with the twins RR-01m, RR-06m and RR-10m, as SQL views (design decision N5). Written by rules/research/make_research_rules.py; the SPARQL files are the rule text.
-- Input tables (EPSG 3310): street(eid, class, length, lanes, oneway, mph, mph_source, g) holds T1's street segments only; leg(node, seg, class, lanes) holds every segment at T1's intersections;
-- signal(node) holds the intersections with a mapped signal; thing(eid, uko_class, category, status, g); tract(eid, density, g), residents per square mile; is_a(class, ancestor).
CREATE OR REPLACE VIEW road_rank AS SELECT * FROM (VALUES ('trunk', 1), ('primary', 2), ('secondary', 3), ('tertiary', 4), ('unclassified', 5), ('residential', 6), ('living_street', 7)) AS r(class, r);
CREATE OR REPLACE VIEW rr_legs AS SELECT node, count(DISTINCT seg) AS n FROM leg WHERE class NOT IN ('service', 'track', 'unknown') GROUP BY node;
CREATE OR REPLACE VIEW rr_stop AS SELECT DISTINCT t.eid, t.g FROM thing t WHERE {KIND('t', 'TransitStop')} AND NOT {KIND('t', 'TransitStation')} AND NOT {KIND('t', 'StationEntrance')} AND t.category IS NULL;
CREATE OR REPLACE VIEW rr_school AS SELECT DISTINCT t.eid, t.g FROM thing t WHERE {KIND('t', 'School')} AND t.uko_class <> 'Preschool' AND t.status IS DISTINCT FROM 'permanently_closed';
CREATE OR REPLACE VIEW rr_seller AS SELECT DISTINCT eid, g FROM thing WHERE category IN ({", ".join(f"'{x}'" for x in ALC)}) AND status IS DISTINCT FROM 'permanently_closed';
"""
out, here, ttl = [], Path("rules/research"), []
for i, title, risk, cond, label, dirn, src, base, reads, miss, cav, body, q in D:
    reads = ("uko:IntersectionNode, " if "uko:adjacentSegment" in reads and "uko:IntersectionNode" not in reads else "" if "uko:IntersectionNode" in reads else "uko:RoadSegment, ") + reads
    head = [("Rule", i), ("Title", title), ("Fact kind", "R1"), ("Risk type", risk), ("Source class", "codified (published research)"), ("Source", src), ("Base case", base), ("Claimed direction", dirn), ("Reads", reads), ("Writes", W(cond) + ", mlo:labelNumericValue (times the " + ("injured cyclists" if risk == HURT else "crashes") + " of the base case)"),
            ("Fires on Low", "yes" + (", where lanes are tagged" if "numberOfLanes" in reads else "")), ("Fires on missing data", miss), ("Caveat", cav + " The graph must hold only T1's street segments as uko:RoadSegment and only T1's intersections as uko:IntersectionNode.")]
    fact = f"  ?fact a mlo:LabelAssignment ; mlo:attachedTo ?unit ; mlo:producedByRule mlo:{i} ; mlo:labelNumericValue ?value ; {W(cond)} ."
    (here / f"{i}.rq").write_text("".join(f"# {a}: {b}\n" for a, b in head) + PRE + f"CONSTRUCT {{\n{fact}\n}} WHERE {{\n{body}\n" + f'  BIND(IRI(CONCAT("urn:mobility-label-kg:fact:{i}:", STRAFTER(STR(?unit), "urn:"))) AS ?fact)\n}}\n')
    out.append({"id": i, "condition_label": label, **{a.lower().replace(" ", "_"): b for a, b in head[1:]}})
    sql += f"CREATE OR REPLACE VIEW {i.lower().replace('-', '_')} AS\n{q};\n"
(here / "rules.json").write_text(json.dumps(out, indent=1) + "\n")
Path("rules/sql/research.sql").write_text(sql)
