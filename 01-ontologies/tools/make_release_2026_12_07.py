"""Coordinated patch release 2026-12-07: UKO 15.13.1, TKO 8.6.3, FKO 1.2.12, MLO 1.10.1, REO 1.8.13.

Source: the comfort build of 2026-12-07 (jobs 413-426) and the NOAA weather load of the comfort brief.
- UKO 15.13.1: uko:seatingNear's domain adds uko:Trail (the domain check removed 3,778 bench links from trails in
  job 419); uko:PROC_DEWPOINT_RELATIVE_HUMIDITY, the procedure for relative humidity computed from a station's air
  temperature and dew point.
- TKO 8.6.3, FKO 1.2.12, MLO 1.10.1, REO 1.8.13: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.13.1, TKO v8.6.3, MLO v1.10.1, REO v1.8.13, FKO v1.2.12"
NOTE = "Import alignment only; no term added or changed"

e = Edit("uko_ontology_v15_13_0.ttl")
e.rep("#    Version 15.13.0 - Neurosymbolic Urban Mobility System", "#    Version 15.13.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.13.1: Coordinated patch release 2026-12-07 ({SET}; Synapse Partners).
#               (1) uko:seatingNear's domain adds uko:Trail.
#               (2) uko:PROC_DEWPOINT_RELATIVE_HUMIDITY for relative humidity computed from air temperature and dew point.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.13.0> ;\n    owl:priorVersion <urn:urban-kg:15.12.0> ;",
      "owl:versionIRI <urn:urban-kg:15.13.1> ;\n    owl:priorVersion <urn:urban-kg:15.13.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.13.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.13.1"@en ;')
e.rep("Companion ontologies: TKO v8.6.2, MLO v1.10.0, REO v1.8.12, FKO v1.2.11 (coordinated release 2026-12-06).",
      "Companion ontologies: TKO v8.6.3, MLO v1.10.1, REO v1.8.13, FKO v1.2.12 (coordinated release 2026-12-07).")
e.rep('rdfs:comment "Version 15.13.0 adds', 'rdfs:comment "Version 15.13.1 adds uko:Trail to the domain of uko:seatingNear and a relative-humidity procedure. Version 15.13.0 adds')
e.rep("rdfs:domain [ rdf:type owl:Class ; owl:unionOf ( uko:RoadSegment uko:PedestrianNetworkEdge uko:Cycleway uko:Stairs ) ] ;",
      "rdfs:domain [ rdf:type owl:Class ; owl:unionOf ( uko:RoadSegment uko:PedestrianNetworkEdge uko:Cycleway uko:Stairs uko:Trail ) ] ;")
e.before_end("#    END OF UKO v15.13.0 ONTOLOGY", """
### Added in v15.13.1 ###

uko:PROC_DEWPOINT_RELATIVE_HUMIDITY rdf:type owl:NamedIndividual, uko:EstimationProcedure ;
    rdfs:label "relative humidity from air temperature and dew point"@en ;
    rdfs:comment "Relative humidity computed from a station's reported air temperature T and dew point Td (degrees Celsius) with the Magnus formula, 100 * exp(a*Td/(b+Td)) / exp(a*T/(b+T)), a = 17.625, b = 243.04 degrees Celsius (Alduchov and Eskridge 1996, Journal of Applied Meteorology 35(4): 601-609)."@en .
""")
e.rep("#    END OF UKO v15.13.0 ONTOLOGY", "#    END OF UKO v15.13.1 ONTOLOGY")
e.write("uko_ontology_v15_13_1.ttl")

e = Edit("tko_ontology_v8_6_2.ttl")
e.rep("#    Version 8.6.2 - Neurosymbolic Urban Mobility System", "#    Version 8.6.3 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.6.3: Coordinated patch release 2026-12-07 ({SET}).\n#             (1) Imports UKO v15.13.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.6.2> ;\n    owl:priorVersion <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:urban-kg:15.13.0> ;",
      "owl:versionIRI <urn:trip-kg:8.6.3> ;\n    owl:priorVersion <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:urban-kg:15.13.1> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.6.2 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.6.3 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.6.2 imports', 'rdfs:comment "Version 8.6.3 imports UKO v15.13.1; no term changes. Version 8.6.2 imports')
e.rep("#    END OF TKO v8.6.2 ONTOLOGY", "#    END OF TKO v8.6.3 ONTOLOGY")
e.write("tko_ontology_v8_6_3.ttl")

e = Edit("fko_ontology_v1_2_11.ttl")
e.rep("#    Version 1.2.11 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.12 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.6.2 because fko:hasFreightLoad has", "#    FKO imports TKO v8.6.3 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.12: Coordinated patch release 2026-12-07 ({SET}).\n#              (1) Imports TKO v8.6.3. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.11> ;\n    owl:priorVersion <urn:freight-kg:1.2.10> ;\n    owl:imports <urn:trip-kg:8.6.2> ;",
      "owl:versionIRI <urn:freight-kg:1.2.12> ;\n    owl:priorVersion <urn:freight-kg:1.2.11> ;\n    owl:imports <urn:trip-kg:8.6.3> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.11"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.12"@en ;')
e.rep("FKO imports TKO v8.6.2 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.6.3 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.11 —', 'rdfs:comment "Version 1.2.12 — coordinated-release import alignment (TKO v8.6.3, release set 2026-12-07); no term changes. Version 1.2.11 —')
e.rep("#    END OF FKO v1.2.11 ONTOLOGY", "#    END OF FKO v1.2.12 ONTOLOGY")
e.write("fko_ontology_v1_2_12.ttl")

e = Edit("mlo_ontology_v1_10_0.ttl")
e.rep("#    Version 1.10.0 - Neurosymbolic Urban Mobility System", "#    Version 1.10.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.10.1: Coordinated patch release 2026-12-07 ({SET}).\n#              (1) Imports UKO v15.13.1, TKO v8.6.3 and FKO v1.2.12. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.10.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.5> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.10.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.10.0> ;")
e.rep("owl:imports <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:urban-kg:15.13.0> ;\n    owl:imports <urn:freight-kg:1.2.11> ;",
      "owl:imports <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:urban-kg:15.13.1> ;\n    owl:imports <urn:freight-kg:1.2.12> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.10.0"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.10.1"@en ;')
e.rep('rdfs:comment "Version 1.10.0 adds', 'rdfs:comment "Version 1.10.1 imports UKO v15.13.1; no term changes. Version 1.10.0 adds')
e.rep("#    END OF MLO v1.10.0 ONTOLOGY", "#    END OF MLO v1.10.1 ONTOLOGY")
e.write("mlo_ontology_v1_10_1.ttl")

e = Edit("reo_ontology_v1_8_12.ttl")
e.rep("#    Version 1.8.12 - Neurosymbolic Urban Mobility System", "#    Version 1.8.13 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.13.0 ← (imported by) REO v1.8.12
#    TKO v8.6.2  ← (imported by) REO v1.8.12
#    MLO v1.10.0 ← (imported by) REO v1.8.12""", """#    UKO v15.13.1 ← (imported by) REO v1.8.13
#    TKO v8.6.3  ← (imported by) REO v1.8.13
#    MLO v1.10.1 ← (imported by) REO v1.8.13""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.13: Coordinated patch release 2026-12-07 ({SET}).\n#              (1) Imports UKO v15.13.1, TKO v8.6.3 and MLO v1.10.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.12> ;\n    owl:priorVersion <urn:route-event-kg:1.8.11> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.13> ;\n    owl:priorVersion <urn:route-event-kg:1.8.12> ;")
e.rep("owl:imports <urn:urban-kg:15.13.0> ;\n    owl:imports <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:mobility-label-kg:1.10.0> ;",
      "owl:imports <urn:urban-kg:15.13.1> ;\n    owl:imports <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:mobility-label-kg:1.10.1> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.12"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.13"@en ;')
e.rep('rdfs:comment "v1.8.12 imports', 'rdfs:comment "v1.8.13 imports UKO v15.13.1, TKO v8.6.3 and MLO v1.10.1; no term changes. v1.8.12 imports')
e.rep("#    END OF REO v1.8.12 ONTOLOGY", "#    END OF REO v1.8.13 ONTOLOGY")
e.write("reo_ontology_v1_8_13.ttl")
