"""Coordinated release 2026-12-04b: UKO 15.11.0, TKO 8.5.6, FKO 1.2.8, MLO 1.9.3, REO 1.8.8.

Source: docs/design-note-sf-city-datasets-2026-12-04.md, item 6a (observed transit running times), approved by
Evangelos on 2026-12-04. Release 2026-12-04 left item 6a out; this release adds it.
- UKO 15.11.0: uko:TransitStopSegment, uko:TransitRunningTimeObservation, uko:TransitTimeVariable with the median and
  90th-percentile variables, hour band, service-day type and observation count, uko:PROC_OBSERVED_ARRIVALS
  (tools/uko_15_11_0_additions.ttl); uko:valueSource may describe any uko:MeasuredValue already, so no domain change.
- TKO 8.5.6, FKO 1.2.8, MLO 1.9.3, REO 1.8.8: import alignment only.
Item 6b (trip flows) is NOT in this release: TKO 8.5.x already has tko:TemporalTripAggregate with tko:tripCount,
tko:aggregateTimePeriod and tko:aggregateLocation, so where trip flows belong waits on Evangelos.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.11.0, TKO v8.5.6, MLO v1.9.3, REO v1.8.8, FKO v1.2.8"
NOTE = "Import alignment only; no term added or changed"
DN = "design note of 2026-12-04 on the San Francisco city datasets (item 6a), approved by Evangelos"

# ---------------- UKO 15.10.0 -> 15.11.0
e = Edit("uko_ontology_v15_10_0.ttl")
e.rep("#    Version 15.10.0 - Neurosymbolic Urban Mobility System", "#    Version 15.11.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.11.0: Coordinated release 2026-12-04b ({SET}; Synapse Partners), from the {DN}.
#               (1) uko:TransitStopSegment (two consecutive stops of a route) with uko:segmentFromStop,
#                   uko:segmentToStop and uko:segmentOfRoute.
#               (2) uko:TransitRunningTimeObservation (a uko:MeasuredValue) with uko:runningTimeOf, uko:runningTimeRoute,
#                   uko:hourBandStart, uko:hourBandEnd, uko:serviceDayType and uko:observationCount.
#               (3) uko:TransitTimeVariable with uko:VAR_RUNNING_TIME_MEDIAN and uko:VAR_RUNNING_TIME_P90;
#                   uko:PROC_OBSERVED_ARRIVALS.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.10.0> ;\n    owl:priorVersion <urn:urban-kg:15.9.0> ;",
      "owl:versionIRI <urn:urban-kg:15.11.0> ;\n    owl:priorVersion <urn:urban-kg:15.10.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.10.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.11.0"@en ;')
e.rep("Companion ontologies: TKO v8.5.5, MLO v1.9.2, REO v1.8.7, FKO v1.2.7 (coordinated release 2026-12-04).",
      "Companion ontologies: TKO v8.5.6, MLO v1.9.3, REO v1.8.8, FKO v1.2.8 (coordinated release 2026-12-04b).")
e.rep('rdfs:comment "Version 15.10.0 adds', 'rdfs:comment "Version 15.11.0 adds observed transit running times between consecutive stops. Version 15.10.0 adds')
e.before_end("#    END OF UKO v15.10.0 ONTOLOGY", open("tools/uko_15_11_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.10.0 ONTOLOGY", "#    END OF UKO v15.11.0 ONTOLOGY")
e.write("uko_ontology_v15_11_0.ttl")

# ---------------- TKO 8.5.5 -> 8.5.6
e = Edit("tko_ontology_v8_5_5.ttl")
e.rep("#    Version 8.5.5 - Neurosymbolic Urban Mobility System", "#    Version 8.5.6 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.5.6: Coordinated release 2026-12-04b ({SET}).\n#             (1) Imports UKO v15.11.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.5.5> ;\n    owl:priorVersion <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:urban-kg:15.10.0> ;",
      "owl:versionIRI <urn:trip-kg:8.5.6> ;\n    owl:priorVersion <urn:trip-kg:8.5.5> ;\n    owl:imports <urn:urban-kg:15.11.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.5.5 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.5.6 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.5.5 imports UKO v15.10.0; no term changes.', 'rdfs:comment "Version 8.5.6 imports UKO v15.11.0; no term changes. Version 8.5.5 imports UKO v15.10.0; no term changes.')
e.rep("#    END OF TKO v8.5.5 ONTOLOGY", "#    END OF TKO v8.5.6 ONTOLOGY")
e.write("tko_ontology_v8_5_6.ttl")

# ---------------- FKO 1.2.7 -> 1.2.8
e = Edit("fko_ontology_v1_2_7.ttl")
e.rep("#    Version 1.2.7 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.8 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.5.5 because fko:hasFreightLoad has", "#    FKO imports TKO v8.5.6 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.8: Coordinated release 2026-12-04b ({SET}).\n#              (1) Imports TKO v8.5.6 (and through it UKO v15.11.0). {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.7> ;\n    owl:priorVersion <urn:freight-kg:1.2.6> ;\n    owl:imports <urn:trip-kg:8.5.5> ;",
      "owl:versionIRI <urn:freight-kg:1.2.8> ;\n    owl:priorVersion <urn:freight-kg:1.2.7> ;\n    owl:imports <urn:trip-kg:8.5.6> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.7"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.8"@en ;')
e.rep("FKO imports TKO v8.5.5 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.5.6 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.7 —', 'rdfs:comment "Version 1.2.8 — coordinated-release import alignment (TKO v8.5.6, release set 2026-12-04b); no term changes. Version 1.2.7 —')
e.rep("#    END OF FKO v1.2.7 ONTOLOGY", "#    END OF FKO v1.2.8 ONTOLOGY")
e.write("fko_ontology_v1_2_8.ttl")

# ---------------- MLO 1.9.2 -> 1.9.3
e = Edit("mlo_ontology_v1_9_2.ttl")
e.rep("#    Version 1.9.2 - Neurosymbolic Urban Mobility System", "#    Version 1.9.3 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.9.3: Coordinated release 2026-12-04b ({SET}).\n#              (1) Imports UKO v15.11.0, TKO v8.5.6 and FKO v1.2.8. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.2> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.1> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.3> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.2> ;")
e.rep("owl:imports <urn:trip-kg:8.5.5> ;\n    owl:imports <urn:urban-kg:15.10.0> ;\n    owl:imports <urn:freight-kg:1.2.7> ;",
      "owl:imports <urn:trip-kg:8.5.6> ;\n    owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:freight-kg:1.2.8> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.2"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.3"@en ;')
e.rep('rdfs:comment "Version 1.9.2 imports', 'rdfs:comment "Version 1.9.3 imports UKO v15.11.0, TKO v8.5.6 and FKO v1.2.8; no term changes. Version 1.9.2 imports')
e.rep("#    END OF MLO v1.9.2 ONTOLOGY", "#    END OF MLO v1.9.3 ONTOLOGY")
e.write("mlo_ontology_v1_9_3.ttl")

# ---------------- REO 1.8.7 -> 1.8.8
e = Edit("reo_ontology_v1_8_7.ttl")
e.rep("#    Version 1.8.7 - Neurosymbolic Urban Mobility System", "#    Version 1.8.8 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.10.0 ← (imported by) REO v1.8.7
#    TKO v8.5.5  ← (imported by) REO v1.8.7
#    MLO v1.9.2  ← (imported by) REO v1.8.7""", """#    UKO v15.11.0 ← (imported by) REO v1.8.8
#    TKO v8.5.6  ← (imported by) REO v1.8.8
#    MLO v1.9.3  ← (imported by) REO v1.8.8""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.8: Coordinated release 2026-12-04b ({SET}).\n#              (1) Imports UKO v15.11.0, TKO v8.5.6 and MLO v1.9.3. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.7> ;\n    owl:priorVersion <urn:route-event-kg:1.8.6> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.8> ;\n    owl:priorVersion <urn:route-event-kg:1.8.7> ;")
e.rep("owl:imports <urn:urban-kg:15.10.0> ;\n    owl:imports <urn:trip-kg:8.5.5> ;\n    owl:imports <urn:mobility-label-kg:1.9.2> ;",
      "owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:trip-kg:8.5.6> ;\n    owl:imports <urn:mobility-label-kg:1.9.3> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.7"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.8"@en ;')
e.rep('rdfs:comment "v1.8.7 adds', 'rdfs:comment "v1.8.8 imports UKO v15.11.0, TKO v8.5.6 and MLO v1.9.3; no term changes. v1.8.7 adds')
e.rep("#    END OF REO v1.8.7 ONTOLOGY", "#    END OF REO v1.8.8 ONTOLOGY")
e.write("reo_ontology_v1_8_8.ttl")
