-- The codified rules RC-01 to RC-05 as SQL views (design decision N5). The SPARQL files are the rule text; run_rules_on_low.py checks that each view gives the same facts.
-- Input tables, prepared by run_rules_on_low.py after the loader's removals: signal_node(eid, x, y), leg(node, seg), segment(eid, class, lanes, mph, oneway, arterial_core),
-- (arterial_core: the segment lies in the core area. The SPARQL text has no such condition, so its graph must hold lanes, speed and one-way values for core segments only.)
-- thing(eid, uko_class, category, status, x, y) and is_a(class, ancestor), the subclass closure of UKO with each class as its own ancestor. x and y are meters (EPSG 3310).
CREATE OR REPLACE VIEW rc_site AS          -- four legs without service roads, one of them an arterial
SELECT l.node AS eid, n.x, n.y
FROM (SELECT DISTINCT node, seg FROM leg) l JOIN signal_node n ON n.eid = l.node JOIN segment s ON s.eid = l.seg
WHERE s.class NOT IN ('service', 'track', 'unknown')
GROUP BY l.node, n.x, n.y
HAVING count(DISTINCT l.seg) = 4 AND max(CASE WHEN s.class IN ('primary', 'secondary', 'tertiary') THEN 1 ELSE 0 END) = 1;
CREATE OR REPLACE VIEW rc_01 AS
SELECT q.eid, CASE WHEN q.n >= 3 THEN 4.15 ELSE 2.78 END AS value FROM (
  SELECT r.eid, count(DISTINCT t.eid) AS n FROM rc_site r JOIN thing t ON sqrt((t.x - r.x) * (t.x - r.x) + (t.y - r.y) * (t.y - r.y)) <= 304.8
  WHERE t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'TransitStop')
    AND NOT EXISTS (SELECT 1 FROM thing b JOIN is_a k ON k.class = b.uko_class WHERE b.eid = t.eid AND k.ancestor IN ('TransitStation', 'StationEntrance'))
  GROUP BY r.eid) q;
CREATE OR REPLACE VIEW rc_02 AS
SELECT q.eid, 1.35 AS value FROM (
  SELECT r.eid, count(DISTINCT t.eid) AS n FROM rc_site r JOIN thing t ON sqrt((t.x - r.x) * (t.x - r.x) + (t.y - r.y) * (t.y - r.y)) <= 304.8
  WHERE t.uko_class IN (SELECT class FROM is_a WHERE ancestor = 'School') AND t.status IS DISTINCT FROM 'permanently_closed'
  GROUP BY r.eid) q;
CREATE OR REPLACE VIEW rc_03 AS
SELECT q.eid, CASE WHEN q.n >= 9 THEN 1.56 ELSE 1.12 END AS value FROM (
  SELECT r.eid, count(DISTINCT t.eid) AS n FROM rc_site r JOIN thing t ON sqrt((t.x - r.x) * (t.x - r.x) + (t.y - r.y) * (t.y - r.y)) <= 304.8
  WHERE t.category IN ('bar', 'beer_bar', 'beer_garden', 'beer_wine_spirits_store', 'brewery', 'cigar_bar', 'cocktail_bar', 'dive_bar', 'gastropub', 'gay_bar', 'hotel_bar', 'irish_pub', 'liquor_store', 'lounge', 'pub', 'sake_bar', 'sports_bar', 'tapas_bar', 'tiki_bar', 'whiskey_bar', 'wine_bar', 'winery', 'bar_and_grill_restaurant') AND t.status IS DISTINCT FROM 'permanently_closed'
  GROUP BY r.eid) q;
CREATE OR REPLACE VIEW rc_04 AS
SELECT s.eid, CASE WHEN s.mph <= 30 THEN f.slow ELSE f.fast END AS value
FROM segment s JOIN (VALUES (2, 0.036, 0.005), (3, 0.041, 0.013), (4, 0.022, 0.009), (5, 0.030, 0.023)) AS f(lanes, slow, fast) ON f.lanes = s.lanes
WHERE s.arterial_core AND s.class IN ('primary', 'secondary', 'tertiary') AND s.mph IS NOT NULL AND NOT EXISTS (SELECT 1 FROM segment o WHERE o.eid = s.eid AND o.oneway);
CREATE OR REPLACE VIEW rc_05 AS
SELECT s.eid, CASE WHEN s.mph <= 30 THEN f.slow ELSE f.fast END AS value
FROM segment s JOIN (VALUES (2, 0.018, 0.004), (3, 0.027, 0.007), (4, 0.011, 0.002), (5, 0.050, 0.012)) AS f(lanes, slow, fast) ON f.lanes = s.lanes
WHERE s.arterial_core AND s.class IN ('primary', 'secondary', 'tertiary') AND s.mph IS NOT NULL AND NOT EXISTS (SELECT 1 FROM segment o WHERE o.eid = s.eid AND o.oneway);
