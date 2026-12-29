-- The expert rules as SQL views (DuckDB with its spatial extension; the same functions exist in PostGIS). The SPARQL files are the rule text.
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
SELECT eid, g, category IN ('music_venue', 'theatre_venue', 'performing_arts_venue', 'jazz_and_blues_venue', 'comedy_club', 'dance_club', 'nightlife_venue', 'karaoke_venue', 'cabaret', 'dinner_theater') AS stage FROM thing
WHERE category IN ('music_venue', 'theatre_venue', 'performing_arts_venue', 'jazz_and_blues_venue', 'comedy_club', 'dance_club', 'nightlife_venue', 'karaoke_venue', 'cabaret', 'dinner_theater', 'bar', 'beer_bar', 'beer_garden', 'brewery', 'cocktail_bar', 'dive_bar', 'gastropub', 'gay_bar', 'hotel_bar', 'irish_pub', 'lounge', 'pub', 'sake_bar', 'sports_bar', 'tiki_bar', 'whiskey_bar', 'wine_bar') AND thing.status IS DISTINCT FROM 'permanently_closed';
CREATE OR REPLACE VIEW re_01_street AS
SELECT DISTINCT s.eid FROM street s JOIN (
  SELECT v.eid, any_value(v.g) AS g FROM re_venue v JOIN re_venue w ON ST_DWithin(v.g, w.g, 200)
  GROUP BY v.eid HAVING count(DISTINCT w.eid) >= 10 AND count(DISTINCT CASE WHEN w.stage THEN w.eid END) >= 2) d ON ST_DWithin(s.g, d.g, 50);
CREATE OR REPLACE VIEW re_stop AS
SELECT DISTINCT t.eid, t.g FROM thing t WHERE t.eid IN (SELECT t.eid FROM thing t JOIN is_a k ON k.class = t.uko_class WHERE k.ancestor = 'TransitStop') AND NOT t.eid IN (SELECT t.eid FROM thing t JOIN is_a k ON k.class = t.uko_class WHERE k.ancestor = 'StationEntrance') AND t.category IS NULL;
CREATE OR REPLACE VIEW re_line_02 AS
SELECT ST_MakeLine(v.g, t.g) AS g FROM (SELECT * FROM thing WHERE category IN ('music_venue', 'theatre_venue', 'performing_arts_venue', 'stadium_arena', 'arena', 'baseball_stadium', 'football_stadium', 'soccer_stadium', 'tennis_stadium', 'track_stadium', 'opera_and_ballet') AND thing.status IS DISTINCT FROM 'permanently_closed') v JOIN re_stop t ON ST_Distance(v.g, t.g) <= 400
QUALIFY rank() OVER (PARTITION BY v.eid ORDER BY ST_Distance(v.g, t.g)) = 1;
CREATE OR REPLACE VIEW re_line_03 AS
SELECT ST_MakeLine(v.g, t.g) AS g FROM (SELECT * FROM thing x WHERE x.eid IN (SELECT t.eid FROM thing t JOIN is_a k ON k.class = t.uko_class WHERE k.ancestor = 'School') AND NOT x.eid IN (SELECT t.eid FROM thing t JOIN is_a k ON k.class = t.uko_class WHERE k.ancestor = 'Preschool') AND x.status IS DISTINCT FROM 'permanently_closed') v
JOIN (SELECT * FROM thing WHERE category IN ('park', 'playground') AND thing.status IS DISTINCT FROM 'permanently_closed') t ON ST_Distance(v.g, t.g) <= 400
QUALIFY rank() OVER (PARTITION BY v.eid ORDER BY ST_Distance(v.g, t.g)) = 1;
CREATE OR REPLACE VIEW re_line_04 AS
SELECT ST_MakeLine(a.g, b.g) AS g FROM transfer x JOIN thing a ON a.eid = x.a JOIN thing b ON b.eid = x.b
WHERE ST_Distance(a.g, b.g) > 0 AND ST_Distance(a.g, b.g) <= 100
  AND EXISTS (SELECT 1 FROM serves r WHERE r.stop = x.a) AND EXISTS (SELECT 1 FROM serves r WHERE r.stop = x.b)
  AND NOT EXISTS (SELECT 1 FROM serves p JOIN serves q ON p.route = q.route WHERE p.stop = x.a AND q.stop = x.b);
CREATE OR REPLACE VIEW re_02_street AS SELECT DISTINCT s.eid FROM street s JOIN re_line_02 l ON ST_Intersects(s.g, l.g);
CREATE OR REPLACE VIEW re_03_street AS SELECT DISTINCT s.eid FROM street s JOIN re_line_03 l ON ST_Intersects(s.g, l.g);
CREATE OR REPLACE VIEW re_04_street AS SELECT DISTINCT s.eid FROM street s JOIN re_line_04 l ON ST_Intersects(s.g, l.g);
CREATE OR REPLACE VIEW re_05_street AS
SELECT DISTINCT s.eid FROM street s JOIN (
  SELECT g FROM building WHERE class = 'hospital'
  UNION ALL SELECT g FROM thing WHERE (uko_class = 'AssistedLivingFacility' OR category IN ('senior_citizen_service', 'retirement_home')) AND thing.status IS DISTINCT FROM 'permanently_closed') v ON ST_DWithin(s.g, v.g, 150)
WHERE s.class IN ('trunk', 'primary', 'secondary', 'tertiary');
CREATE OR REPLACE VIEW re_07_street AS SELECT s.eid FROM street s JOIN re_01_street d ON d.eid = s.eid WHERE s.class IN ('trunk', 'primary', 'secondary', 'tertiary');
-- each rule marks its streets and the intersections that they reach
CREATE OR REPLACE VIEW re_01 AS SELECT eid FROM re_01_street UNION SELECT e.node FROM re_reach e JOIN re_01_street s ON s.eid = e.seg;
CREATE OR REPLACE VIEW re_02 AS SELECT eid FROM re_02_street UNION SELECT e.node FROM re_reach e JOIN re_02_street s ON s.eid = e.seg;
CREATE OR REPLACE VIEW re_03 AS SELECT eid FROM re_03_street UNION SELECT e.node FROM re_reach e JOIN re_03_street s ON s.eid = e.seg;
CREATE OR REPLACE VIEW re_04 AS SELECT eid FROM re_04_street UNION SELECT e.node FROM re_reach e JOIN re_04_street s ON s.eid = e.seg;
CREATE OR REPLACE VIEW re_05 AS SELECT eid FROM re_05_street UNION SELECT e.node FROM re_reach e JOIN re_05_street s ON s.eid = e.seg;
CREATE OR REPLACE VIEW re_07 AS SELECT eid FROM re_07_street UNION SELECT e.node FROM re_reach e JOIN re_07_street s ON s.eid = e.seg;
