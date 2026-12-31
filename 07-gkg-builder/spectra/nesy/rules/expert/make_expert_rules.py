"""Writes the expert rules (RE-*.rq, rules.json) and rules/sql/expert.sql from one set of category lists. Run from the folder nesy."""
import json
PRE="".join(f"PREFIX {a}: <{b}>\n" for a,b in (("uko","urn:urban-kg:"),("reo","urn:route-event-kg:"),("mlo","urn:mobility-label-kg:"),("geo","http://www.opengis.net/ont/geosparql#"),("geof","http://www.opengis.net/def/function/geosparql/"),("uom","http://www.opengis.net/def/uom/OGC/1.0/"),("rdfs","http://www.w3.org/2000/01/rdf-schema#")))
STAGE="music_venue theatre_venue performing_arts_venue jazz_and_blues_venue comedy_club dance_club nightlife_venue karaoke_venue cabaret dinner_theater".split()
BARS="bar beer_bar beer_garden brewery cocktail_bar dive_bar gastropub gay_bar hotel_bar irish_pub lounge pub sake_bar sports_bar tiki_bar whiskey_bar wine_bar".split()
HALL="music_venue theatre_venue performing_arts_venue stadium_arena arena baseball_stadium football_stadium soccer_stadium tennis_stadium track_stadium opera_and_ballet".split()
q=lambda l:", ".join(f'"{x}"' for x in l)
SEG='?seg a uko:RoadSegment ; geo:hasGeometry/geo:asWKT ?gs .'
ENDS='''  # the street itself, and the intersections at its ends or up to 20 m on along the street (register v82, M; v83, P)
  ?seg uko:reachesIntersection? ?unit .'''
OPEN='FILTER NOT EXISTS {{ ?{0} uko:operatingStatus "permanently_closed" }}'
LINE='BIND(STRDT(CONCAT("LINESTRING(", STRBEFORE(STRAFTER(STR(?{0}), "("), ")"), ", ", STRBEFORE(STRAFTER(STR(?{1}), "("), ")"), ")"), geo:wktLiteral) AS ?line)'
STOP='?t a/rdfs:subClassOf* uko:TransitStop ; geo:hasGeometry/geo:asWKT ?gt .\n      FILTER NOT EXISTS { ?t a/rdfs:subClassOf* uko:StationEntrance } FILTER NOT EXISTS { ?t uko:placeCategory ?any }'
def nearest(a,ga,find_a,gb,find_b):
    f=lambda i:"\n      ".join(i.split("\n"))
    return f'''    {{ SELECT ?{a} ?{ga} (MIN(?d) AS ?dmin) WHERE {{
      {find_a}
      {find_b}
      BIND(geof:distance(?{ga}, ?{gb}, uom:metre) AS ?d) FILTER(?d <= 400)
    }} GROUP BY ?{a} ?{ga} }}
    {find_b}
    FILTER(geof:distance(?{ga}, ?{gb}, uom:metre) = ?dmin)'''
VEN=f'?v uko:placeCategory ?cv ; geo:hasGeometry/geo:asWKT ?gv . FILTER(?cv IN ({q(HALL)}))\n      '+OPEN.format("v")
SCH='?v a/rdfs:subClassOf* uko:School ; geo:hasGeometry/geo:asWKT ?gv . FILTER NOT EXISTS { ?v a uko:Preschool }\n      '+OPEN.format("v")
PARK='?t uko:placeCategory ?ct ; geo:hasGeometry/geo:asWKT ?gt . FILTER(?ct IN ("park", "playground"))\n      '+OPEN.format("t")
ART='("trunk", "primary", "secondary", "tertiary")'
D=[
("RE-01","Entertainment district street","R2","none","reo:functionalRole reo:ROLE_ENTERTAINMENT_DISTRICT_STREET","uko:placeCategory, uko:operatingStatus, geometry",
 "The number of streets depends strongly on the count of venues. The rule claims nothing about crashes. It marks dense venues; the Tenderloin stays in, although Evangelos does not consider it an entertainment district (register v85, S).",
 f'''  {{ SELECT DISTINCT ?seg WHERE {{
    {{ SELECT ?v ?gv (COUNT(DISTINCT ?w) AS ?n) (COUNT(DISTINCT ?sw) AS ?stages) WHERE {{
      ?v uko:placeCategory ?cv ; geo:hasGeometry/geo:asWKT ?gv . FILTER(?cv IN ({q(STAGE+BARS)}))
      {OPEN.format("v")}
      ?w uko:placeCategory ?cw ; geo:hasGeometry/geo:asWKT ?gw . FILTER(?cw IN ({q(STAGE+BARS)}))
      {OPEN.format("w")}
      FILTER(geof:distance(?gv, ?gw, uom:metre) <= 200)          # the venue counts itself
      BIND(IF(?cw IN ({q(STAGE)}), ?w, ?none) AS ?sw)
    }} GROUP BY ?v ?gv }}
    FILTER(?n >= 10 && ?stages >= 2)
    {SEG}
    FILTER(geof:distance(?gs, ?gv, uom:metre) <= 50)
  }} }}'''),
("RE-02","Street between a venue and its stop","R1","vehicle-pedestrian crashes","reo:riskCondition reo:RC_BETWEEN_VENUE_AND_STOP","uko:placeCategory, uko:operatingStatus, uko:TransitStop and its subclasses without uko:StationEntrance, geometry",
 "A straight line is not a walking route. The graph holds no venue capacity, so small venues count too. A stop comes from the transit schedules; a station that only the place data list does not count. Two stops at the same distance both count as nearest.",
 f'''  {{ SELECT DISTINCT ?seg WHERE {{
    {{ SELECT DISTINCT ?line WHERE {{
{nearest("v","gv",VEN,"gt",STOP)}
    {LINE.format("gv","gt")}
    }} }}
    {SEG}
    FILTER(geof:sfIntersects(?gs, ?line))
  }} }}'''),
("RE-03","Street between a school and a park","R1","vehicle-pedestrian crashes","reo:riskCondition reo:RC_BETWEEN_SCHOOL_AND_PARK","uko:School and its subclasses without uko:Preschool, uko:placeCategory, uko:operatingStatus, geometry",
 "A park is one point here, not its edge. The research search found no usable value for parks.",
 f'''  {{ SELECT DISTINCT ?seg WHERE {{
    {{ SELECT DISTINCT ?line WHERE {{
{nearest("v","gv",SCH,"gt",PARK)}
    {LINE.format("gv","gt")}
    }} }}
    {SEG}
    FILTER(geof:sfIntersects(?gs, ?line))
  }} }}'''),
("RE-04","Street between stops of two routes","R1","vehicle-pedestrian crashes","reo:riskCondition reo:RC_BETWEEN_STOPS_OF_TWO_ROUTES","uko:hasTransferTo, uko:servesStop, geometry",
 "The graph computed almost all of these links from distance, and no data show that riders change there. The rule mostly marks places with many stops. It reads only pairs that the graph links as a transfer. It tests that no shared route is recorded, so a missing route link could make it fire.",
 f'''  {{ SELECT DISTINCT ?seg WHERE {{
    {{ SELECT DISTINCT ?line WHERE {{
    ?a uko:hasTransferTo ?b ; geo:hasGeometry/geo:asWKT ?ga . ?b geo:hasGeometry/geo:asWKT ?gb .
    BIND(geof:distance(?ga, ?gb, uom:metre) AS ?d) FILTER(?d > 0 && ?d <= 100)
    FILTER EXISTS {{ ?r1 uko:servesStop ?a }} FILTER EXISTS {{ ?r2 uko:servesStop ?b }}
    FILTER NOT EXISTS {{ ?r uko:servesStop ?a . ?r uko:servesStop ?b }}
    {LINE.format("ga","gb")}
    }} }}
    {SEG}
    FILTER(geof:sfIntersects(?gs, ?line))
  }} }}'''),
("RE-05","Arterial near older walkers","R1","vehicle-pedestrian crashes","reo:riskCondition reo:RC_OLDER_WALKERS_NEAR_ARTERIAL","uko:Building, uko:buildingClass, uko:AssistedLivingFacility, uko:placeCategory, uko:operatingStatus, uko:roadClassification, geometry",
 "A hospital is a building that the map marks as one (register v85, T); the map lacks some real hospitals, such as Laguna Honda. Some senior-service listings are doubtful. The distance runs to the edge of a hospital building and to the map point of any other place.",
 f'''  {{ SELECT DISTINCT ?seg WHERE {{
    {{ ?v a uko:Building ; uko:buildingClass "hospital" }} UNION {{ ?v a/rdfs:subClassOf* uko:AssistedLivingFacility }}
    UNION {{ ?v uko:placeCategory "senior_citizen_service" }} UNION {{ ?v uko:placeCategory "retirement_home" }}
    ?v geo:hasGeometry/geo:asWKT ?gv .
    {OPEN.format("v")}
    {SEG} ?seg uko:roadClassification ?class . FILTER(?class IN {ART})
    FILTER(geof:distance(?gs, ?gv, uom:metre) <= 150)
  }} }}'''),
("RE-07","Arterial in an entertainment district","R1","vehicle-pedestrian crashes","reo:riskCondition reo:RC_ARTERIAL_IN_ENTERTAINMENT_DISTRICT","the facts that RE-01 writes, uko:roadClassification",
 "It rests on the same evidence as RE-01 and runs after it. The Tenderloin stays in, although Evangelos does not consider it an entertainment district (register v85, S).",
 f'''  ?f mlo:producedByRule mlo:RE-01 ; mlo:attachedTo ?seg ; reo:functionalRole reo:ROLE_ENTERTAINMENT_DISTRICT_STREET .
  ?seg a uko:RoadSegment ; uko:roadClassification ?class . FILTER(?class IN {ART})'''),
]
LIM=" Points must be plain well-known text in one coordinate system. The graph must hold only T1's units in the core: its street segments as uko:RoadSegment and its intersections as uko:IntersectionNode. The rule text does not check this. uko:reachesIntersection must be computed first: the intersection where a street ends, or the first one up to 20 m on where the map only splits the street."
out=[]
SRC="Evangelos Simoudis, accepted on December 29, 2026 (register v75 to v85); proposed by the build chat, docs/rule-set-expert-2026-12-29.md"
for i,t,k,risk,w,reads,cav,body in D:
    reads="uko:RoadSegment, uko:IntersectionNode, uko:reachesIntersection, "+reads; cav+=LIM
    h=[("Rule",i),("Title",t),("Fact kind",k),("Risk type",risk),("Source class","expert-defined"),("Source",SRC),("Claimed direction","none" if i=="RE-01" else "raises"),("Reads",reads),("Writes",w),("Fires on Low","yes"),("Fires on missing data","no"),("Caveat",cav)]
    open(f"rules/expert/{i}.rq","w").write("".join(f"# {a}: {b}\n" for a,b in h)+PRE+f'''CONSTRUCT {{
  ?fact a mlo:LabelAssignment ; mlo:attachedTo ?unit ; mlo:producedByRule mlo:{i} ; {w} .
}} WHERE {{
{body}
{ENDS}
  BIND(IRI(CONCAT("urn:mobility-label-kg:fact:{i}:", STRAFTER(STR(?unit), "urn:"))) AS ?fact)
}}
''')
    out.append(dict(zip("id title kind risk source_class source reads writes fires_on_low fires_on_missing caveat direction".split(),[i,t,k,risk,"expert-defined",SRC,reads,w,"yes","no",cav,"none" if i=="RE-01" else "raises"])))
json.dump(out,open("rules/expert/rules.json","w"),indent=1,ensure_ascii=False)
s=lambda l:", ".join(f"'{x}'" for x in l)
OP="{0}.status IS DISTINCT FROM 'permanently_closed'"
KIND="{0}.eid IN (SELECT t.eid FROM thing t JOIN is_a k ON k.class = t.uko_class WHERE k.ancestor = '{1}')"
A="('trunk', 'primary', 'secondary', 'tertiary')"
sql=f'''-- The expert rules as SQL views (DuckDB with its spatial extension; the same functions exist in PostGIS). The SPARQL files are the rule text.
-- Input tables: street(eid, class, length, g), T1's street segments in the core; street_end(seg, node, t1), both ends of each and whether the end is one of T1's intersections;
-- thing(eid, uko_class, category, status, g), places and stops; building(eid, class, g); transfer(a, b); serves(route, stop); is_a(class, ancestor). Coordinates are meters (EPSG 3310).
-- the intersections that a street reaches: at its end, or up to 20 m on along the street while exactly one other street goes on (register v83, P)
CREATE OR REPLACE VIEW re_reach AS
WITH RECURSIVE w(seg, at_seg, node, t1, d, hops) AS (
  SELECT seg, seg, node, t1, 0.0::DOUBLE, 0 FROM street_end
  UNION ALL
  SELECT w.seg, n.seg, e.node, e.t1, w.d + s.length, w.hops + 1
  FROM w JOIN (SELECT a.node, a.seg AS from_seg, min(b.seg) AS seg FROM street_end a JOIN street_end b ON b.node = a.node AND b.seg <> a.seg GROUP BY a.node, a.seg HAVING count(DISTINCT b.seg) = 1) n
    ON n.node = w.node AND n.from_seg = w.at_seg
  JOIN street s ON s.eid = n.seg JOIN street_end e ON e.seg = n.seg AND e.node <> w.node
  WHERE NOT w.t1 AND w.d + s.length <= 20 AND w.hops < 50)
SELECT DISTINCT seg, node FROM w WHERE t1;
CREATE OR REPLACE VIEW re_venue AS
SELECT eid, g, category IN ({s(STAGE)}) AS stage FROM thing
WHERE category IN ({s(STAGE+BARS)}) AND {OP.format("thing")};
CREATE OR REPLACE VIEW re_01_street AS
SELECT DISTINCT s.eid FROM street s JOIN (
  SELECT v.eid, any_value(v.g) AS g FROM re_venue v JOIN re_venue w ON ST_DWithin(v.g, w.g, 200)
  GROUP BY v.eid HAVING count(DISTINCT w.eid) >= 10 AND count(DISTINCT CASE WHEN w.stage THEN w.eid END) >= 2) d ON ST_DWithin(s.g, d.g, 50);
CREATE OR REPLACE VIEW re_stop AS
SELECT DISTINCT t.eid, t.g FROM thing t WHERE {KIND.format("t","TransitStop")} AND NOT {KIND.format("t","StationEntrance")} AND t.category IS NULL;
CREATE OR REPLACE VIEW re_line_02 AS
SELECT ST_MakeLine(v.g, t.g) AS g FROM (SELECT * FROM thing WHERE category IN ({s(HALL)}) AND {OP.format("thing")}) v JOIN re_stop t ON ST_Distance(v.g, t.g) <= 400
QUALIFY rank() OVER (PARTITION BY v.eid ORDER BY ST_Distance(v.g, t.g)) = 1;
CREATE OR REPLACE VIEW re_line_03 AS
SELECT ST_MakeLine(v.g, t.g) AS g FROM (SELECT * FROM thing x WHERE {KIND.format("x","School")} AND NOT {KIND.format("x","Preschool")} AND {OP.format("x")}) v
JOIN (SELECT * FROM thing WHERE category IN ('park', 'playground') AND {OP.format("thing")}) t ON ST_Distance(v.g, t.g) <= 400
QUALIFY rank() OVER (PARTITION BY v.eid ORDER BY ST_Distance(v.g, t.g)) = 1;
CREATE OR REPLACE VIEW re_line_04 AS
SELECT ST_MakeLine(a.g, b.g) AS g FROM transfer x JOIN thing a ON a.eid = x.a JOIN thing b ON b.eid = x.b
WHERE ST_Distance(a.g, b.g) > 0 AND ST_Distance(a.g, b.g) <= 100
  AND EXISTS (SELECT 1 FROM serves r WHERE r.stop = x.a) AND EXISTS (SELECT 1 FROM serves r WHERE r.stop = x.b)
  AND NOT EXISTS (SELECT 1 FROM serves p JOIN serves q ON p.route = q.route WHERE p.stop = x.a AND q.stop = x.b);
'''
for n in("02","03","04"): sql+=f"CREATE OR REPLACE VIEW re_{n}_street AS SELECT DISTINCT s.eid FROM street s JOIN re_line_{n} l ON ST_Intersects(s.g, l.g);\n"
sql+=f'''CREATE OR REPLACE VIEW re_05_street AS
SELECT DISTINCT s.eid FROM street s JOIN (
  SELECT g FROM building WHERE class = 'hospital'
  UNION ALL SELECT g FROM thing WHERE (uko_class = 'AssistedLivingFacility' OR category IN ('senior_citizen_service', 'retirement_home')) AND {OP.format("thing")}) v ON ST_DWithin(s.g, v.g, 150)
WHERE s.class IN {A};
CREATE OR REPLACE VIEW re_07_street AS SELECT s.eid FROM street s JOIN re_01_street d ON d.eid = s.eid WHERE s.class IN {A};
-- each rule marks its streets and the intersections that they reach
'''
for n in("01","02","03","04","05","07"): sql+=f"CREATE OR REPLACE VIEW re_{n} AS SELECT eid FROM re_{n}_street UNION SELECT e.node FROM re_reach e JOIN re_{n}_street s ON s.eid = e.seg;\n"
open("rules/sql/expert.sql","w").write(sql)
