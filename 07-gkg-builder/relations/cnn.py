"""Crosswalk from San Francisco's street centerline network (CNN) to the graph's road segments and intersection nodes.

python -m relations.cnn STEP ...      (from 07-gkg-builder/, on the Mac mini, through the job runner)
Steps: download match check

Why: most SFMTA and Public Works datasets key their rows to the CNN of a street segment or an intersection (see
docs/sf-source-check-2026-12-04.md, section 3). Evangelos approved the load order on 2026-12-04 10:41; this crosswalk is
step 1. The crosswalk is an identifier map, not ontology content: later loaders use it to attach their rows to graph
entities and then build ontology edges.

Sources (data.sf.gov, Open Data Commons PDDL 1.0): Streets - Active and Retired (3psu-pn9h; active rows only) and Street
Nodes (vd6w-dq8r; node layer INTERSECTIONS).

Rules set by this loader (recorded in the check output):
- A graph segment maps to the active CNN segment that holds the longest part of it within SEG_BUFFER_M, if the two
  lines run within ANGLE_MAX degrees of each other and the shared part is at least half the graph segment or MIN_SHARED_M.
  A CNN segment usually maps to several graph segments (Overture splits streets more finely).
- A CNN intersection maps to the nearest graph intersection node within NODE_MAX_M.
- Street names are compared after normalization (suffix words, case, punctuation) and reported, not used to decide.
Distances in EPSG:3310.
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date

from relations import build as B
from relations.build import X, Q, log

G = "us-ca-san-francisco"
W = "gkg_cnnwork"
API = "https://data.sf.gov/resource/"
SEG_BUFFER_M = 10.0
ANGLE_MAX = 30.0
MIN_SHARED_M = 20.0
NODE_MAX_M = 15.0
TODAY = date.today().isoformat()
SUFFIX = {"STREET": "ST", "AVENUE": "AVE", "BOULEVARD": "BLVD", "DRIVE": "DR", "ROAD": "RD", "PLACE": "PL", "COURT": "CT",
          "TERRACE": "TER", "LANE": "LN", "WAY": "WY", "ALLEY": "AL", "HIGHWAY": "HWY", "PLAZA": "PLZ", "CIRCLE": "CIR",
          "EXPRESSWAY": "EXPY", "PARKWAY": "PKWY", "SAINT": "ST", "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W"}


def soda(ds, params, tries=5):
    url = API + ds + ".json?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return json.load(r)
        except Exception as e:
            log(step="soda_retry", ds=ds, attempt=i + 1, error=str(e)[:200])
            time.sleep(10 * (i + 1))
    raise SystemExit(f"DataSF request failed: {ds}")


def norm(name):
    w = re.sub(r"[^A-Z0-9 ]", " ", (name or "").upper()).split()
    return " ".join(SUFFIX.get(x, x) for x in w)


def step_download():
    X(f"create schema if not exists {W}")
    X(f"drop table if exists {W}.cnn_seg; drop table if exists {W}.cnn_node")
    X(f"""create table {W}.cnn_seg (cnn text primary key, streetname text, classcode text, layer text, f_node text,
          t_node text, gj text, geom geometry(LineString, 4326))""")
    X(f"create table {W}.cnn_node (cnn text primary key, gj text, geom geometry(Point, 4326))")
    rows, off = [], 0
    while True:
        page = soda("3psu-pn9h", {"$select": "cnn,streetname,classcode,layer,f_node_cnn,t_node_cnn,line,active",
                                  "$where": "active=true", "$order": "cnn", "$limit": 50000, "$offset": off})
        rows += page
        if len(page) < 50000:
            break
        off += 50000
    with B.conn.cursor().copy(f"copy {W}.cnn_seg (cnn, streetname, classcode, layer, f_node, t_node, gj) from stdin") as cp:
        seen = set()
        for r in rows:
            c = str(int(float(r["cnn"])))
            if c in seen or not r.get("line"):
                continue
            seen.add(c)
            f = lambda k: str(int(float(r[k]))) if r.get(k) else None
            cp.write_row((c, r.get("streetname"), r.get("classcode"), r.get("layer"), f("f_node_cnn"), f("t_node_cnn"),
                          json.dumps(r["line"])))
    X(f"update {W}.cnn_seg set geom = ST_SetSRID(ST_GeomFromGeoJSON(gj), 4326)")
    nodes = soda("vd6w-dq8r", {"$select": "cnn,nodelayer,the_geom", "$where": "nodelayer='INTERSECTIONS'", "$limit": 50000})
    with B.conn.cursor().copy(f"copy {W}.cnn_node (cnn, gj) from stdin") as cp:
        seen = set()
        for r in nodes:
            c = str(int(float(r["cnn"])))
            if c in seen or not r.get("the_geom"):
                continue
            seen.add(c)
            cp.write_row((c, json.dumps(r["the_geom"])))
    X(f"update {W}.cnn_node set geom = ST_SetSRID(ST_GeomFromGeoJSON(gj), 4326)")
    log(step="download", cnn_segments=Q(f"select count(*) from {W}.cnn_seg")[0][0],
        cnn_intersections=Q(f"select count(*) from {W}.cnn_node")[0][0])


def step_match():
    X(f"drop table if exists {W}.c; drop table if exists {W}.s; drop table if exists {W}.n")
    X(f"create table {W}.c as select cnn, streetname, classcode, ST_Transform(geom, 3310) g from {W}.cnn_seg")
    X(f"""create table {W}.s as select e.eid, s.name, s.road_classification rc, ST_Transform(s.geom, 3310) g
          from gkg.road_segment s join gkg.entity e on e.geofence_id=s.geofence_id and e.urn=s.urn where s.geofence_id='{G}'""")
    X(f"""create table {W}.n as select e.eid, ST_Transform(n.geom, 3310) g from gkg.intersection_node n
          join gkg.entity e on e.geofence_id=n.geofence_id and e.urn=n.urn
          where n.geofence_id='{G}' and n.node_kind='intersection'""")
    for t in ("c", "s", "n"):
        X(f"create index on {W}.{t} using gist (g); analyze {W}.{t}")
    # bearing of a line from its first to its last point, folded to 0-180 degrees
    brg = lambda g: f"mod(degrees(ST_Azimuth(ST_StartPoint({g}), ST_EndPoint({g})))::numeric, 180)"
    X("drop table if exists gkg.cnn_segment_map")
    X(f"""create table gkg.cnn_segment_map as
          select s.eid seg_eid, k.cnn, k.shared_m, ST_Length(s.g) seg_m, k.cnn_name, s.name seg_name
          from {W}.s s join lateral (
              select c.cnn, c.streetname cnn_name, ST_Length(ST_Intersection(s.g, ST_Buffer(c.g, {SEG_BUFFER_M}))) shared_m
              from {W}.c c where ST_DWithin(c.g, s.g, {SEG_BUFFER_M})
                and least(abs({brg('c.g')} - {brg('s.g')}), 180 - abs({brg('c.g')} - {brg('s.g')})) <= {ANGLE_MAX}
              order by 3 desc limit 1) k on true
          where k.shared_m >= least(0.5 * ST_Length(s.g), {MIN_SHARED_M})""")
    X("create index on gkg.cnn_segment_map (cnn); create index on gkg.cnn_segment_map (seg_eid)")
    X("alter table gkg.cnn_segment_map add column name_match boolean")
    names = Q("select seg_eid, cnn_name, seg_name from gkg.cnn_segment_map")
    X("create temporary table _nm (seg_eid bigint, ok boolean)")
    with B.conn.cursor().copy("copy _nm from stdin") as cp:
        for e, a, b in names:
            cp.write_row((e, None if not a or not b else norm(a) == norm(b)))
    X("update gkg.cnn_segment_map m set name_match = n.ok from _nm n where n.seg_eid = m.seg_eid")
    X("drop table if exists gkg.cnn_node_map")
    X(f"""create table gkg.cnn_node_map as
          select x.cnn, k.eid node_eid, k.d dist_m from (select cnn, ST_Transform(geom, 3310) g from {W}.cnn_node) x
          join lateral (select n.eid, ST_Distance(n.g, x.g) d from {W}.n n where ST_DWithin(n.g, x.g, {NODE_MAX_M})
                        order by n.g <-> x.g limit 1) k on true""")
    X("create index on gkg.cnn_node_map (cnn); create index on gkg.cnn_node_map (node_eid)")
    log(step="match", segment_rows=Q("select count(*) from gkg.cnn_segment_map")[0][0],
        node_rows=Q("select count(*) from gkg.cnn_node_map")[0][0])


def step_check():
    o = {"parameters": dict(seg_buffer_m=SEG_BUFFER_M, angle_max=ANGLE_MAX, min_shared_m=MIN_SHARED_M, node_max_m=NODE_MAX_M)}
    o["cnn_segments"] = Q(f"select count(*) from {W}.c")[0][0]
    o["cnn_segments_matched"] = Q("select count(distinct cnn) from gkg.cnn_segment_map")[0][0]
    o["cnn_unmatched_by_class"] = dict(Q(f"""select coalesce(classcode,'?'), count(*) from {W}.c c
        where not exists (select 1 from gkg.cnn_segment_map m where m.cnn=c.cnn) group by 1 order by 1"""))
    o["cnn_all_by_class"] = dict(Q(f"select coalesce(classcode,'?'), count(*) from {W}.c group by 1 order by 1"))
    o["graph_segments"] = Q(f"select count(*) from {W}.s")[0][0]
    o["graph_segments_matched"] = Q("select count(*) from gkg.cnn_segment_map")[0][0]
    o["graph_unmatched_by_class"] = dict(Q(f"""select rc, count(*) from {W}.s s
        where not exists (select 1 from gkg.cnn_segment_map m where m.seg_eid=s.eid) group by 1 order by 2 desc"""))
    o["graph_matched_by_class"] = dict(Q(f"""select rc, count(*) from {W}.s s
        join gkg.cnn_segment_map m on m.seg_eid=s.eid group by 1 order by 2 desc"""))
    o["name_match"] = dict((str(k), v) for k, v in Q("select name_match, count(*) from gkg.cnn_segment_map group by 1"))
    o["cnn_length_covered_share"] = float(Q(f"""select sum(least(m.shared_m, m.seg_m)) / (select sum(ST_Length(g)) from {W}.c)
        from gkg.cnn_segment_map m""")[0][0] or 0)
    o["cnn_intersections"] = Q(f"select count(*) from {W}.cnn_node")[0][0]
    o["cnn_intersections_matched"] = Q("select count(*) from gkg.cnn_node_map")[0][0]
    o["node_dist_m"] = [float(x) for x in Q("""select percentile_cont(array[0.5,0.9,0.99]) within group (order by dist_m)
        from gkg.cnn_node_map""")[0][0]]
    o["graph_nodes_hit_by_two_cnn"] = Q("select count(*) from (select node_eid from gkg.cnn_node_map group by 1 having count(*)>1) x")[0][0]
    json.dump(o, open(f"cnn-check-{TODAY}.json", "w"), indent=1, default=str)
    log(step="check", **o)


STEPS = {"download": step_download, "match": step_match, "check": step_check}

if __name__ == "__main__":
    t0 = time.time()
    STEPS[sys.argv[1]]()
    log(step=sys.argv[1], status="done", seconds=round(time.time() - t0, 1))
