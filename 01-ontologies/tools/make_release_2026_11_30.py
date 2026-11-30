"""Coordinated release 2026-11-30: UKO 15.9.0, TKO 8.5.4, FKO 1.2.6, MLO 1.9.1, REO 1.8.6.

Source: the design note docs/ontology-design-note-o8-curbs.md (branch ontology-audit, commit b2b395f), approved by
Evangelos on 2026-11-30 and relayed from the ontology audit chat at 13:09 Pacific.
- UKO 15.9.0: curb zones, parking meters, curb policies and rules (tools/uko_15_9_0_additions.ttl); uko:valueSource
  may describe curb zones and curb policies as well as measured values.
- REO 1.8.6: reo:locationPrecision may describe curb zones; states the range of uko:ruleDayOfWeek (reo:DayOfWeek),
  which UKO cannot state because UKO does not import REO.
- TKO 8.5.4, FKO 1.2.6, MLO 1.9.1: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.9.0, TKO v8.5.4, MLO v1.9.1, REO v1.8.6, FKO v1.2.6"
NOTE = "Import alignment only; no term added or changed"

# ---------------- UKO 15.8.1 -> 15.9.0
e = Edit("uko_ontology_v15_8_1.ttl")
e.rep("#    Version 15.8.1 - Neurosymbolic Urban Mobility System", "#    Version 15.9.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.9.0: Coordinated release 2026-11-30 ({SET}; Synapse Partners), from design note O8
#               (curbs), approved by Evangelos on 2026-11-30. Aligned with the Curbs API of the Open Mobility
#               Foundation's Curb Data Specification; no CDS artifact is imported.
#               (1) uko:CurbZone (a subclass of uko:AccessPoint) with uko:curbZoneOnSegment, uko:curbSide,
#                   uko:curbZoneLengthM, uko:curbColor and uko:hasCurbPolicy; uko:CurbColor with six colors.
#               (2) uko:ParkingMeter (a subclass of uko:GeographicFeature) with uko:meterPostId,
#                   uko:parkingSpaceId, uko:meterCapColor, uko:meterStatus and uko:meterOnZone.
#               (3) uko:CurbPolicy (uko:hasCurbRule, uko:policyValidFrom, uko:policyValidTo,
#                   uko:policyEnactedBy) and uko:CurbRule (uko:curbActivity, uko:curbUserClass, uko:permitArea,
#                   uko:maxStayMinutes, uko:ruleDayOfWeek, uko:ruleStartTime, uko:ruleEndTime,
#                   uko:hourlyRateUSD); uko:CurbActivity (six) and uko:CurbUserClass (nine).
#               (4) uko:valueSource may describe curb zones and curb policies as well as measured values.
#               (5) Additions beyond the note, needed to carry its content: uko:sourceQualityNote on
#                   uko:DataSource (the note puts each publisher's accuracy warning on the data source), and two
#                   place variables for fingerprint factor 10, uko:VAR_METERED_CURB_SHARE and
#                   uko:VAR_MEDIAN_WEEKDAY_NOON_METER_RATE. Dates and times use uko:CalendarDate and
#                   uko:TimeOfDay instead of xsd:date and xsd:time (outside the OWL 2 datatype map). REO v1.8.6
#                   states the range of uko:ruleDayOfWeek and widens reo:locationPrecision to curb zones.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.8.1> ;\n    owl:priorVersion <urn:urban-kg:15.8.0> ;",
      "owl:versionIRI <urn:urban-kg:15.9.0> ;\n    owl:priorVersion <urn:urban-kg:15.8.1> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.8.1"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.9.0"@en ;')
e.rep("Companion ontologies: TKO v8.5.3, MLO v1.8.1, REO v1.8.3, FKO v1.2.5 (coordinated release 2026-11-23c).",
      "Companion ontologies: TKO v8.5.4, MLO v1.9.1, REO v1.8.6, FKO v1.2.6 (coordinated release 2026-11-30).")
e.rep('rdfs:comment "Version 15.8.1 adds', 'rdfs:comment "Version 15.9.0 adds curb zones, parking meters, curb policies and curb rules, aligned with the Curb Data Specification. Version 15.8.1 adds')
e.rep("""uko:valueSource rdf:type owl:ObjectProperty ;
    rdfs:domain uko:MeasuredValue ;""", """uko:valueSource rdf:type owl:ObjectProperty ;
    rdfs:domain [ rdf:type owl:Class ; owl:unionOf ( uko:MeasuredValue uko:CurbZone uko:CurbPolicy ) ] ;""")
e.before_end("#    END OF UKO v15.8.1 ONTOLOGY", open("tools/uko_15_9_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.8.1 ONTOLOGY", "#    END OF UKO v15.9.0 ONTOLOGY")
e.write("uko_ontology_v15_9_0.ttl")

# ---------------- TKO 8.5.3 -> 8.5.4
e = Edit("tko_ontology_v8_5_3.ttl")
e.rep("#    Version 8.5.3 - Neurosymbolic Urban Mobility System", "#    Version 8.5.4 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.5.4: Coordinated release 2026-11-30 ({SET}).\n#             (1) Imports UKO v15.9.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.5.3> ;\n    owl:priorVersion <urn:trip-kg:8.5.2> ;\n    owl:imports <urn:urban-kg:15.8.1> ;",
      "owl:versionIRI <urn:trip-kg:8.5.4> ;\n    owl:priorVersion <urn:trip-kg:8.5.3> ;\n    owl:imports <urn:urban-kg:15.9.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.5.3 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.5.4 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.5.3 imports UKO v15.8.1; no term changes.', 'rdfs:comment "Version 8.5.4 imports UKO v15.9.0; no term changes. Version 8.5.3 imports UKO v15.8.1; no term changes.')
e.rep("#    END OF TKO v8.5.3 ONTOLOGY", "#    END OF TKO v8.5.4 ONTOLOGY")
e.write("tko_ontology_v8_5_4.ttl")

# ---------------- FKO 1.2.5 -> 1.2.6
e = Edit("fko_ontology_v1_2_5.ttl")
e.rep("#    Version 1.2.5 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.6 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.5.3 because fko:hasFreightLoad has", "#    FKO imports TKO v8.5.4 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.6: Coordinated release 2026-11-30 ({SET}).\n#              (1) Imports TKO v8.5.4 (and through it UKO v15.9.0). {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.5> ;\n    owl:priorVersion <urn:freight-kg:1.2.4> ;\n    owl:imports <urn:trip-kg:8.5.3> ;",
      "owl:versionIRI <urn:freight-kg:1.2.6> ;\n    owl:priorVersion <urn:freight-kg:1.2.5> ;\n    owl:imports <urn:trip-kg:8.5.4> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.5"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.6"@en ;')
e.rep("FKO imports TKO v8.5.3 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.5.4 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.5 —', 'rdfs:comment "Version 1.2.6 — coordinated-release import alignment (TKO v8.5.4, release set 2026-11-30); no term changes. Version 1.2.5 —')
e.rep("#    END OF FKO v1.2.5 ONTOLOGY", "#    END OF FKO v1.2.6 ONTOLOGY")
e.write("fko_ontology_v1_2_6.ttl")

# ---------------- MLO 1.9.0 -> 1.9.1
e = Edit("mlo_ontology_v1_9_0.ttl")
e.rep("#    Version 1.9.0 - Neurosymbolic Urban Mobility System", "#    Version 1.9.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.9.1: Coordinated release 2026-11-30 ({SET}).\n#              (1) Imports UKO v15.9.0, TKO v8.5.4 and FKO v1.2.6. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.8.1> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.0> ;")
e.rep("owl:imports <urn:trip-kg:8.5.3> ;\n    owl:imports <urn:urban-kg:15.8.1> ;\n    owl:imports <urn:freight-kg:1.2.5> ;",
      "owl:imports <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:urban-kg:15.9.0> ;\n    owl:imports <urn:freight-kg:1.2.6> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.0"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.1"@en ;')
e.rep('rdfs:comment "Version 1.9.0 adds', 'rdfs:comment "Version 1.9.1 imports UKO v15.9.0, TKO v8.5.4 and FKO v1.2.6; no term changes. Version 1.9.0 adds')
e.rep("#    END OF MLO v1.9.0 ONTOLOGY", "#    END OF MLO v1.9.1 ONTOLOGY")
e.write("mlo_ontology_v1_9_1.ttl")

# ---------------- REO 1.8.5 -> 1.8.6
e = Edit("reo_ontology_v1_8_5.ttl")
e.rep("#    Version 1.8.5 - Neurosymbolic Urban Mobility System", "#    Version 1.8.6 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.8.1 ← (imported by) REO v1.8.3
#    TKO v8.5.3  ← (imported by) REO v1.8.3
#    MLO v1.9.0  ← (imported by) REO v1.8.5""", """#    UKO v15.9.0 ← (imported by) REO v1.8.6
#    TKO v8.5.4  ← (imported by) REO v1.8.6
#    MLO v1.9.1  ← (imported by) REO v1.8.6""")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.8.6: Coordinated release 2026-11-30 ({SET}). From design note O8 (curbs), approved by
#              Evangelos on 2026-11-30: (1) imports UKO v15.9.0, TKO v8.5.4 and MLO v1.9.1; (2) reo:locationPrecision
#              may describe uko:CurbZone; (3) uko:ruleDayOfWeek has range reo:DayOfWeek, stated here because UKO
#              does not import REO.
""", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.5> ;\n    owl:priorVersion <urn:route-event-kg:1.8.4> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.6> ;\n    owl:priorVersion <urn:route-event-kg:1.8.5> ;")
e.rep("owl:imports <urn:urban-kg:15.8.1> ;\n    owl:imports <urn:trip-kg:8.5.3> ;\n    owl:imports <urn:mobility-label-kg:1.9.0> ;",
      "owl:imports <urn:urban-kg:15.9.0> ;\n    owl:imports <urn:trip-kg:8.5.4> ;\n    owl:imports <urn:mobility-label-kg:1.9.1> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.5"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.6"@en ;')
e.rep('rdfs:comment "v1.8.5 adds', 'rdfs:comment "v1.8.6 imports UKO v15.9.0, TKO v8.5.4 and MLO v1.9.1, lets reo:locationPrecision describe curb zones and states the range of uko:ruleDayOfWeek. v1.8.5 adds')
e.rep("""reo:locationPrecision rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain [ rdf:type owl:Class ; owl:unionOf ( reo:ReportedTrafficIncident reo:IncidentCount ) ] ;""",
      """reo:locationPrecision rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain [ rdf:type owl:Class ; owl:unionOf ( reo:ReportedTrafficIncident reo:IncidentCount uko:CurbZone ) ] ;""")
e.before_end("#    END OF REO v1.8.5 ONTOLOGY", """
### v1.8.6: curb rule days (design note O8) ###

uko:ruleDayOfWeek rdfs:range reo:DayOfWeek .

""")
e.rep("#    END OF REO v1.8.5 ONTOLOGY", "#    END OF REO v1.8.6 ONTOLOGY")
e.write("reo_ontology_v1_8_6.ttl")
