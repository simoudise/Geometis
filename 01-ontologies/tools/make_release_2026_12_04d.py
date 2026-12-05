"""Release 2026-12-04d: REO 1.8.10 (UKO 15.11.0, TKO 8.6.0, MLO 1.9.4, FKO 1.2.9 unchanged; no ontology imports REO).

Source: design note of 2026-12-04, item 6c; Evangelos's instruction of 2026-12-04 16:20 ("Load per tract for all available
quarters. Perform the necessary REO addition").
- reo:CollisionCountCategory with reo:CC_AV_COLLISION and reo:CC_AV_COLLISION_PUDO; reo:countCategory's range widens from
  reo:NonCollisionCategory to the union of the two category classes; reo:ORIGIN_CPUC_AV_REPORT;
  reo:PROC_CARRIER_REPORTED_COUNT (tools/reo_1_8_10_additions.ttl).
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.11.0, TKO v8.6.0, MLO v1.9.4, REO v1.8.10, FKO v1.2.9"

e = Edit("reo_ontology_v1_8_9.ttl")
e.rep("#    Version 1.8.9 - Neurosymbolic Urban Mobility System", "#    Version 1.8.10 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.11.0 ← (imported by) REO v1.8.9
#    TKO v8.6.0  ← (imported by) REO v1.8.9
#    MLO v1.9.4  ← (imported by) REO v1.8.9""", """#    UKO v15.11.0 ← (imported by) REO v1.8.10
#    TKO v8.6.0  ← (imported by) REO v1.8.10
#    MLO v1.9.4  ← (imported by) REO v1.8.10""")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.8.10: Release 2026-12-04d ({SET}), for the CPUC autonomous-vehicle collision counts per tract (design note
#              of 2026-12-04, item 6c; Evangelos, 2026-12-04 16:20): (1) reo:CollisionCountCategory with
#              reo:CC_AV_COLLISION and reo:CC_AV_COLLISION_PUDO; (2) reo:countCategory's range is now the union of
#              reo:NonCollisionCategory and reo:CollisionCountCategory; (3) reo:ORIGIN_CPUC_AV_REPORT;
#              (4) reo:PROC_CARRIER_REPORTED_COUNT.
""", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.9> ;\n    owl:priorVersion <urn:route-event-kg:1.8.8> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.10> ;\n    owl:priorVersion <urn:route-event-kg:1.8.9> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.9"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.10"@en ;')
e.rep('rdfs:comment "v1.8.9 imports', 'rdfs:comment "v1.8.10 adds collision-count categories, the CPUC record origin and the carrier-reported-count procedure. v1.8.9 imports')
e.rep("""    rdfs:domain reo:IncidentCount ;
    rdfs:range reo:NonCollisionCategory ;
    rdfs:label "count category"@en .""", """    rdfs:domain reo:IncidentCount ;
    rdfs:range [ rdf:type owl:Class ; owl:unionOf ( reo:NonCollisionCategory reo:CollisionCountCategory ) ] ;
    rdfs:label "count category"@en .""")
e.before_end("#    END OF REO v1.8.9 ONTOLOGY", open("tools/reo_1_8_10_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF REO v1.8.9 ONTOLOGY", "#    END OF REO v1.8.10 ONTOLOGY")
e.write("reo_ontology_v1_8_10.ttl")
