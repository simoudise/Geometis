"""Coordinated release 2026-12-04: UKO 15.10.0, TKO 8.5.5, FKO 1.2.7, MLO 1.9.2, REO 1.8.7.

Source: docs/design-note-sf-city-datasets-2026-12-04.md, approved by Evangelos on 2026-12-04 at 10:51.
- UKO 15.10.0: installed countermeasures with type and install date, new intervention types, city posted and school-zone
  speed limits, bikeway classes, work zones (tools/uko_15_10_0_additions.ttl); uko:valueSource may describe installed
  countermeasures and work zones.
- REO 1.8.7: record origins for automated enforcement, 311 requests, NHTSA SGO and DMV OL 316 reports; street and curb
  service-request categories; reo:reportedInPlace (tools/reo_1_8_7_additions.ttl).
- TKO 8.5.5, FKO 1.2.7, MLO 1.9.2: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.10.0, TKO v8.5.5, MLO v1.9.2, REO v1.8.7, FKO v1.2.7"
NOTE = "Import alignment only; no term added or changed"
DN = "design note of 2026-12-04 on the San Francisco city datasets, approved by Evangelos at 10:51"

# ---------------- UKO 15.9.0 -> 15.10.0
e = Edit("uko_ontology_v15_9_0.ttl")
e.rep("#    Version 15.9.0 - Neurosymbolic Urban Mobility System", "#    Version 15.10.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.10.0: Coordinated release 2026-12-04 ({SET}; Synapse Partners), from the {DN}.
#               (1) uko:InstalledCountermeasure (a subclass of uko:GeographicFeature) with uko:countermeasureType,
#                   uko:countermeasureOn, uko:installDate, uko:installDatePrecision and uko:countermeasureStatus; thirteen
#                   new uko:InfrastructureInterventionType individuals named after the city's categories.
#               (2) uko:cityPostedSpeedLimit and uko:schoolZoneSpeedLimit on road segments.
#               (3) uko:BikewayClass (California classes I to IV), uko:bikewayClass and uko:bikewayInstallDate.
#               (4) uko:WorkZone with uko:workZoneOn, uko:workZoneStart, uko:workZoneEnd and uko:workZonePurpose.
#               (5) uko:valueSource may describe installed countermeasures and work zones.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.9.0> ;\n    owl:priorVersion <urn:urban-kg:15.8.1> ;",
      "owl:versionIRI <urn:urban-kg:15.10.0> ;\n    owl:priorVersion <urn:urban-kg:15.9.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.9.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.10.0"@en ;')
e.rep("Companion ontologies: TKO v8.5.4, MLO v1.9.1, REO v1.8.6, FKO v1.2.6 (coordinated release 2026-11-30).",
      "Companion ontologies: TKO v8.5.5, MLO v1.9.2, REO v1.8.7, FKO v1.2.7 (coordinated release 2026-12-04).")
e.rep('rdfs:comment "Version 15.9.0 adds', 'rdfs:comment "Version 15.10.0 adds installed countermeasures, city speed limits, bikeway classes and work zones. Version 15.9.0 adds')
e.rep("owl:unionOf ( uko:MeasuredValue uko:CurbZone uko:CurbPolicy ) ] ;",
      "owl:unionOf ( uko:MeasuredValue uko:CurbZone uko:CurbPolicy uko:InstalledCountermeasure uko:WorkZone ) ] ;")
e.before_end("#    END OF UKO v15.9.0 ONTOLOGY", open("tools/uko_15_10_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.9.0 ONTOLOGY", "#    END OF UKO v15.10.0 ONTOLOGY")
e.write("uko_ontology_v15_10_0.ttl")

# ---------------- TKO 8.5.4 -> 8.5.5
e = Edit("tko_ontology_v8_5_4.ttl")
e.rep("#    Version 8.5.4 - Neurosymbolic Urban Mobility System", "#    Version 8.5.5 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.5.5: Coordinated release 2026-12-04 ({SET}).\n#             (1) Imports UKO v15.10.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.5.4> ;\n    owl:priorVersion <urn:trip-kg:8.5.3> ;\n    owl:imports <urn:urban-kg:15.9.0> ;",
      "owl:versionIRI <urn:trip-kg:8.5.5> ;\n    owl:priorVersion <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:urban-kg:15.10.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.5.4 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.5.5 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.5.4 imports UKO v15.9.0; no term changes.', 'rdfs:comment "Version 8.5.5 imports UKO v15.10.0; no term changes. Version 8.5.4 imports UKO v15.9.0; no term changes.')
e.rep("#    END OF TKO v8.5.4 ONTOLOGY", "#    END OF TKO v8.5.5 ONTOLOGY")
e.write("tko_ontology_v8_5_5.ttl")

# ---------------- FKO 1.2.6 -> 1.2.7
e = Edit("fko_ontology_v1_2_6.ttl")
e.rep("#    Version 1.2.6 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.7 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.5.4 because fko:hasFreightLoad has", "#    FKO imports TKO v8.5.5 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.7: Coordinated release 2026-12-04 ({SET}).\n#              (1) Imports TKO v8.5.5 (and through it UKO v15.10.0). {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.6> ;\n    owl:priorVersion <urn:freight-kg:1.2.5> ;\n    owl:imports <urn:trip-kg:8.5.4> ;",
      "owl:versionIRI <urn:freight-kg:1.2.7> ;\n    owl:priorVersion <urn:freight-kg:1.2.6> ;\n    owl:imports <urn:trip-kg:8.5.5> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.6"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.7"@en ;')
e.rep("FKO imports TKO v8.5.4 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.5.5 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.6 —', 'rdfs:comment "Version 1.2.7 — coordinated-release import alignment (TKO v8.5.5, release set 2026-12-04); no term changes. Version 1.2.6 —')
e.rep("#    END OF FKO v1.2.6 ONTOLOGY", "#    END OF FKO v1.2.7 ONTOLOGY")
e.write("fko_ontology_v1_2_7.ttl")

# ---------------- MLO 1.9.1 -> 1.9.2
e = Edit("mlo_ontology_v1_9_1.ttl")
e.rep("#    Version 1.9.1 - Neurosymbolic Urban Mobility System", "#    Version 1.9.2 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.9.2: Coordinated release 2026-12-04 ({SET}).\n#              (1) Imports UKO v15.10.0, TKO v8.5.5 and FKO v1.2.7. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.0> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.2> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.1> ;")
e.rep("owl:imports <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:urban-kg:15.9.0> ;\n    owl:imports <urn:freight-kg:1.2.6> ;",
      "owl:imports <urn:trip-kg:8.5.5> ;\n    owl:imports <urn:urban-kg:15.10.0> ;\n    owl:imports <urn:freight-kg:1.2.7> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.1"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.2"@en ;')
e.rep('rdfs:comment "Version 1.9.1 imports', 'rdfs:comment "Version 1.9.2 imports UKO v15.10.0, TKO v8.5.5 and FKO v1.2.7; no term changes. Version 1.9.1 imports')
e.rep("#    END OF MLO v1.9.1 ONTOLOGY", "#    END OF MLO v1.9.2 ONTOLOGY")
e.write("mlo_ontology_v1_9_2.ttl")

# ---------------- REO 1.8.6 -> 1.8.7
e = Edit("reo_ontology_v1_8_6.ttl")
e.rep("#    Version 1.8.6 - Neurosymbolic Urban Mobility System", "#    Version 1.8.7 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.9.0 ← (imported by) REO v1.8.6
#    TKO v8.5.4  ← (imported by) REO v1.8.6
#    MLO v1.9.1  ← (imported by) REO v1.8.6""", """#    UKO v15.10.0 ← (imported by) REO v1.8.7
#    TKO v8.5.5  ← (imported by) REO v1.8.7
#    MLO v1.9.2  ← (imported by) REO v1.8.7""")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.8.7: Coordinated release 2026-12-04 ({SET}), from the {DN}: (1) imports UKO v15.10.0, TKO v8.5.5 and
#              MLO v1.9.2; (2) record origins reo:ORIGIN_AUTOMATED_ENFORCEMENT, reo:ORIGIN_SERVICE_REQUEST,
#              reo:ORIGIN_NHTSA_SGO and reo:ORIGIN_DMV_OL316; (3) reo:ServiceRequestCategory with five street and curb
#              categories; (4) reo:reportedInPlace for reports located only to a city.
""", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.6> ;\n    owl:priorVersion <urn:route-event-kg:1.8.5> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.7> ;\n    owl:priorVersion <urn:route-event-kg:1.8.6> ;")
e.rep("owl:imports <urn:urban-kg:15.9.0> ;\n    owl:imports <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:mobility-label-kg:1.9.1> ;",
      "owl:imports <urn:urban-kg:15.10.0> ;\n    owl:imports <urn:trip-kg:8.5.5> ;\n    owl:imports <urn:mobility-label-kg:1.9.2> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.6"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.7"@en ;')
e.rep('rdfs:comment "v1.8.6 imports', 'rdfs:comment "v1.8.7 adds record origins for cameras, 311, NHTSA and DMV reports, street and curb service-request categories and reo:reportedInPlace. v1.8.6 imports')
e.before_end("#    END OF REO v1.8.6 ONTOLOGY", open("tools/reo_1_8_7_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF REO v1.8.6 ONTOLOGY", "#    END OF REO v1.8.7 ONTOLOGY")
e.write("reo_ontology_v1_8_7.ttl")
