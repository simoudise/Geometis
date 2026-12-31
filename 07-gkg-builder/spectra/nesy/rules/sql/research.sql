-- The research rules RR-01 to RR-13, with the twins RR-01m, RR-06m and RR-10m, as SQL views (design decision N5). Written by rules/research/make_research_rules.py; the SPARQL files are the rule text.
-- Input tables (EPSG 3310): street(eid, class, length, lanes, oneway, mph, mph_source, g) holds T1's street segments only; leg(node, seg, class, lanes) holds every segment at T1's intersections;
-- signal(node) holds the intersections with a mapped signal; thing(eid, uko_class, category, status, g); tract(eid, density, g), residents per square mile; is_a(class, ancestor).
CREATE OR REPLACE VIEW road_rank AS SELECT * FROM (VALUES ('trunk', 1), ('primary', 2), ('secondary', 3), ('tertiary', 4), ('unclassified', 5), ('residential', 6), ('living_street', 7)) AS r(class, r);
CREATE OR REPLACE VIEW rr_legs AS SELECT node, count(DISTINCT seg) AS n FROM leg WHERE class NOT IN ('service', 'track', 'unknown') GROUP BY node;
CREATE OR REPLACE VIEW rr_stop AS SELECT DISTINCT t.eid, t.g FROM thing t WHERE t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'TransitStop') AND NOT t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'TransitStation') AND NOT t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'StationEntrance') AND t.category IS NULL;
CREATE OR REPLACE VIEW rr_school AS SELECT DISTINCT t.eid, t.g FROM thing t WHERE t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'School') AND t.uko_class <> 'Preschool' AND t.status IS DISTINCT FROM 'permanently_closed';
CREATE OR REPLACE VIEW rr_seller AS SELECT DISTINCT eid, g FROM thing WHERE category IN ('bar', 'beer_bar', 'beer_garden', 'beer_wine_spirits_store', 'brewery', 'cigar_bar', 'cocktail_bar', 'dive_bar', 'gastropub', 'gay_bar', 'hotel_bar', 'irish_pub', 'liquor_store', 'lounge', 'pub', 'sake_bar', 'sports_bar', 'tapas_bar', 'tiki_bar', 'whiskey_bar', 'wine_bar', 'winery', 'bar_and_grill_restaurant') AND status IS DISTINCT FROM 'permanently_closed';
CREATE OR REPLACE VIEW rr_01 AS
SELECT eid, CASE least(lanes, 6) WHEN 2 THEN 1.51 WHEN 3 THEN 2.28 WHEN 4 THEN 3.43 WHEN 5 THEN 5.18 WHEN 6 THEN 7.81 END AS value FROM street s WHERE lanes >= 2 AND s.oneway IS FALSE;
CREATE OR REPLACE VIEW rr_02 AS
SELECT DISTINCT s.eid, 1.91 AS value FROM street s JOIN rr_stop x ON ST_DWithin(ST_Centroid(s.g), x.g, 402.336);
CREATE OR REPLACE VIEW rr_03 AS
SELECT DISTINCT s.eid, 1.70 AS value FROM street s JOIN tract t ON ST_Contains(t.g, ST_Centroid(s.g)) WHERE t.density >= 10000;
CREATE OR REPLACE VIEW rr_04 AS
SELECT eid, 0.24 AS value FROM street s WHERE s.oneway IS TRUE;
CREATE OR REPLACE VIEW rr_05 AS
SELECT node AS eid, CASE least(lanes, 6) WHEN 2 THEN 1.45 WHEN 3 THEN 2.12 WHEN 4 THEN 3.08 WHEN 5 THEN 4.48 WHEN 6 THEN 6.52 END AS value FROM (
  SELECT l.node, max(l.lanes) AS lanes FROM leg l JOIN road_rank r ON r.class = l.class
  JOIN (SELECT a.node, min(b.r) AS top FROM leg a JOIN road_rank b ON b.class = a.class GROUP BY a.node) t ON t.node = l.node AND t.top = r.r
  GROUP BY l.node) WHERE lanes >= 2 AND node IN (SELECT node FROM rr_legs WHERE n >= 3);
CREATE OR REPLACE VIEW rr_06 AS
SELECT eid, CASE least(n, 2) WHEN 1 THEN 1.17 WHEN 2 THEN 1.38 END AS value FROM (SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN rr_school x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE s.lanes = 4 AND s.oneway IS FALSE GROUP BY s.eid);
CREATE OR REPLACE VIEW rr_07 AS
SELECT eid, CASE mph WHEN 30 THEN 3.62 ELSE 5.32 END AS value FROM street WHERE mph IN (30, 35) AND mph_source = 'posted';
CREATE OR REPLACE VIEW rr_08 AS
SELECT eid, 0.55 AS value FROM street s WHERE s.oneway IS TRUE;
CREATE OR REPLACE VIEW rr_09 AS
SELECT eid, 0.40 AS value FROM street s WHERE s.oneway IS TRUE AND lanes = 2;
CREATE OR REPLACE VIEW rr_10 AS
SELECT eid, CASE least(n, 11) WHEN 1 THEN 1.03 WHEN 2 THEN 1.06 WHEN 3 THEN 1.09 WHEN 4 THEN 1.12 WHEN 5 THEN 1.15 WHEN 6 THEN 1.18 WHEN 7 THEN 1.22 WHEN 8 THEN 1.25 WHEN 9 THEN 1.29 WHEN 10 THEN 1.32 WHEN 11 THEN 1.36 END AS value FROM (SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN rr_stop x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE s.lanes = 2 AND s.oneway IS FALSE GROUP BY s.eid);
CREATE OR REPLACE VIEW rr_11 AS
SELECT eid, CASE least(n, 10) WHEN 1 THEN 1.02 WHEN 2 THEN 1.05 WHEN 3 THEN 1.07 WHEN 4 THEN 1.1 WHEN 5 THEN 1.12 WHEN 6 THEN 1.15 WHEN 7 THEN 1.17 WHEN 8 THEN 1.2 WHEN 9 THEN 1.23 WHEN 10 THEN 1.26 END AS value FROM (SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN rr_seller x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE s.oneway IS TRUE AND s.lanes <= 3 GROUP BY s.eid);
CREATE OR REPLACE VIEW rr_12 AS
SELECT node AS eid, 2.41 AS value FROM rr_legs WHERE n = 4 AND node NOT IN (SELECT node FROM leg WHERE class = 'motorway') AND node NOT IN (SELECT node FROM signal);
CREATE OR REPLACE VIEW rr_13 AS
SELECT DISTINCT node AS eid, 1.32 AS value FROM leg WHERE class IN ('trunk', 'primary', 'secondary', 'tertiary') AND node NOT IN (SELECT node FROM leg WHERE class = 'motorway') AND node IN (SELECT node FROM rr_legs WHERE n IN (3, 4));
CREATE OR REPLACE VIEW rr_01m AS
SELECT eid, CASE least(lanes, 6) WHEN 2 THEN 1.51 WHEN 3 THEN 2.28 WHEN 4 THEN 3.43 WHEN 5 THEN 5.18 WHEN 6 THEN 7.81 END AS value FROM street s WHERE lanes >= 2 AND s.oneway IS NULL;
CREATE OR REPLACE VIEW rr_06m AS
SELECT eid, CASE least(n, 2) WHEN 1 THEN 1.17 WHEN 2 THEN 1.38 END AS value FROM (SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN rr_school x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE s.lanes = 4 AND s.oneway IS NULL GROUP BY s.eid);
CREATE OR REPLACE VIEW rr_10m AS
SELECT eid, CASE least(n, 11) WHEN 1 THEN 1.03 WHEN 2 THEN 1.06 WHEN 3 THEN 1.09 WHEN 4 THEN 1.12 WHEN 5 THEN 1.15 WHEN 6 THEN 1.18 WHEN 7 THEN 1.22 WHEN 8 THEN 1.25 WHEN 9 THEN 1.29 WHEN 10 THEN 1.32 WHEN 11 THEN 1.36 END AS value FROM (SELECT s.eid, count(DISTINCT x.eid) AS n FROM street s JOIN rr_stop x ON ST_Distance(ST_Centroid(s.g), x.g) <= 304.8 WHERE s.lanes = 2 AND s.oneway IS NULL GROUP BY s.eid);
