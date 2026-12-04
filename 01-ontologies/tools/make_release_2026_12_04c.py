"""Coordinated release 2026-12-04c: TKO 8.6.0, FKO 1.2.9, MLO 1.9.4, REO 1.8.9 (UKO stays 15.11.0).

Source: docs/design-note-sf-city-datasets-2026-12-04.md, item 6b (trip flows), approved by Evangelos; placed in TKO as a
kind of tko:TemporalTripAggregate by his decision of 2026-12-04 14:56.
- TKO 8.6.0: tko:TripFlow with flowOrigin, flowDestination, flowMode, flowSource, period, hour band and day type
  (tools/tko_8_6_0_additions.ttl); tko:tripCount already applies.
- FKO 1.2.9, MLO 1.9.4, REO 1.8.9: import alignment only.
UKO 15.11.0 is unchanged; its comment still names the 2026-12-04b companions.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.11.0, TKO v8.6.0, MLO v1.9.4, REO v1.8.9, FKO v1.2.9"
NOTE = "Import alignment only; no term added or changed"

# ---------------- TKO 8.5.6 -> 8.6.0
e = Edit("tko_ontology_v8_5_6.ttl")
e.rep("#    Version 8.5.6 - Neurosymbolic Urban Mobility System", "#    Version 8.6.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v8.6.0: Coordinated release 2026-12-04c ({SET}), from the design note of 2026-12-04 on the San Francisco city
#             datasets (item 6b), placed in TKO by Evangelos's decision of 2026-12-04 14:56.
#             (1) tko:TripFlow (a tko:TemporalTripAggregate) with tko:flowOrigin, tko:flowDestination, tko:flowMode,
#                 tko:flowSource, tko:flowPeriodStart, tko:flowPeriodEnd, tko:flowHourStart, tko:flowHourEnd and
#                 tko:flowDayType; the count uses tko:tripCount.
""", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.5.6> ;\n    owl:priorVersion <urn:trip-kg:8.5.5> ;",
      "owl:versionIRI <urn:trip-kg:8.6.0> ;\n    owl:priorVersion <urn:trip-kg:8.5.6> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.5.6 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.6.0 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.5.6 imports', 'rdfs:comment "Version 8.6.0 adds trip flows (origin-destination trip counts). Version 8.5.6 imports')
e.before_end("#    END OF TKO v8.5.6 ONTOLOGY", open("tools/tko_8_6_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF TKO v8.5.6 ONTOLOGY", "#    END OF TKO v8.6.0 ONTOLOGY")
e.write("tko_ontology_v8_6_0.ttl")

# ---------------- FKO 1.2.8 -> 1.2.9
e = Edit("fko_ontology_v1_2_8.ttl")
e.rep("#    Version 1.2.8 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.9 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.5.6 because fko:hasFreightLoad has", "#    FKO imports TKO v8.6.0 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.9: Coordinated release 2026-12-04c ({SET}).\n#              (1) Imports TKO v8.6.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.8> ;\n    owl:priorVersion <urn:freight-kg:1.2.7> ;\n    owl:imports <urn:trip-kg:8.5.6> ;",
      "owl:versionIRI <urn:freight-kg:1.2.9> ;\n    owl:priorVersion <urn:freight-kg:1.2.8> ;\n    owl:imports <urn:trip-kg:8.6.0> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.8"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.9"@en ;')
e.rep("FKO imports TKO v8.5.6 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.6.0 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.8 —', 'rdfs:comment "Version 1.2.9 — coordinated-release import alignment (TKO v8.6.0, release set 2026-12-04c); no term changes. Version 1.2.8 —')
e.rep("#    END OF FKO v1.2.8 ONTOLOGY", "#    END OF FKO v1.2.9 ONTOLOGY")
e.write("fko_ontology_v1_2_9.ttl")

# ---------------- MLO 1.9.3 -> 1.9.4
e = Edit("mlo_ontology_v1_9_3.ttl")
e.rep("#    Version 1.9.3 - Neurosymbolic Urban Mobility System", "#    Version 1.9.4 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.9.4: Coordinated release 2026-12-04c ({SET}).\n#              (1) Imports TKO v8.6.0 and FKO v1.2.9. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.3> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.2> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.4> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.3> ;")
e.rep("owl:imports <urn:trip-kg:8.5.6> ;\n    owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:freight-kg:1.2.8> ;",
      "owl:imports <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:freight-kg:1.2.9> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.3"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.4"@en ;')
e.rep('rdfs:comment "Version 1.9.3 imports', 'rdfs:comment "Version 1.9.4 imports TKO v8.6.0 and FKO v1.2.9; no term changes. Version 1.9.3 imports')
e.rep("#    END OF MLO v1.9.3 ONTOLOGY", "#    END OF MLO v1.9.4 ONTOLOGY")
e.write("mlo_ontology_v1_9_4.ttl")

# ---------------- REO 1.8.8 -> 1.8.9
e = Edit("reo_ontology_v1_8_8.ttl")
e.rep("#    Version 1.8.8 - Neurosymbolic Urban Mobility System", "#    Version 1.8.9 - Neurosymbolic Urban Mobility System")
e.rep("""#    TKO v8.5.6  ← (imported by) REO v1.8.8
#    MLO v1.9.3  ← (imported by) REO v1.8.8""", """#    TKO v8.6.0  ← (imported by) REO v1.8.9
#    MLO v1.9.4  ← (imported by) REO v1.8.9""")
e.rep("#    UKO v15.11.0 ← (imported by) REO v1.8.8", "#    UKO v15.11.0 ← (imported by) REO v1.8.9")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.9: Coordinated release 2026-12-04c ({SET}).\n#              (1) Imports TKO v8.6.0 and MLO v1.9.4. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.8> ;\n    owl:priorVersion <urn:route-event-kg:1.8.7> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.9> ;\n    owl:priorVersion <urn:route-event-kg:1.8.8> ;")
e.rep("owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:trip-kg:8.5.6> ;\n    owl:imports <urn:mobility-label-kg:1.9.3> ;",
      "owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:mobility-label-kg:1.9.4> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.8"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.9"@en ;')
e.rep('rdfs:comment "v1.8.8 imports', 'rdfs:comment "v1.8.9 imports TKO v8.6.0 and MLO v1.9.4; no term changes. v1.8.8 imports')
e.rep("#    END OF REO v1.8.8 ONTOLOGY", "#    END OF REO v1.8.9 ONTOLOGY")
e.write("reo_ontology_v1_8_9.ttl")
