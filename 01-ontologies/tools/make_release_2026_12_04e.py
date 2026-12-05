"""Release 2026-12-04e: UKO 15.12.0, TKO 8.6.1, FKO 1.2.10, MLO 1.9.5, REO 1.8.11.

Source: ontology audit items O13 and O14 (audit chat, docs/ontology-audit.md commit c38a17c), approved by Evangelos on
2026-12-04 at 17:09.
- O13: uko:SourcedRecord; uko:valueSource's domain adds it; REO 1.8.11 makes reo:ReportedTrafficIncident a subclass, so
  NHTSA and DMV crash records can name their data source.
- O14: uko:CalendarDate's pattern now rejects month 00 or 13+ and day 00 or 32+; tools/check_stack.py adds a calendar
  check (it rejects dates such as February 30, which no pattern can).
- TKO 8.6.1, FKO 1.2.10, MLO 1.9.5: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.12.0, TKO v8.6.1, MLO v1.9.5, REO v1.8.11, FKO v1.2.10"
NOTE = "Import alignment only; no term added or changed"
AU = "ontology audit items O13 and O14, approved by Evangelos on 2026-12-04 at 17:09"

e = Edit("uko_ontology_v15_11_0.ttl")
e.rep("#    Version 15.11.0 - Neurosymbolic Urban Mobility System", "#    Version 15.12.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.12.0: Coordinated release 2026-12-04e ({SET}; Synapse Partners), from the {AU}.
#               (1) O13: uko:SourcedRecord; uko:valueSource may describe it (REO makes reported incidents sourced records).
#               (2) O14: uko:CalendarDate's pattern rejects month 00 or 13 and above and day 00 or 32 and above;
#                   tools/check_stack.py checks that each date exists in the calendar.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.11.0> ;\n    owl:priorVersion <urn:urban-kg:15.10.0> ;",
      "owl:versionIRI <urn:urban-kg:15.12.0> ;\n    owl:priorVersion <urn:urban-kg:15.11.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.11.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.12.0"@en ;')
e.rep("Companion ontologies: TKO v8.5.6, MLO v1.9.3, REO v1.8.8, FKO v1.2.8 (coordinated release 2026-12-04b).",
      "Companion ontologies: TKO v8.6.1, MLO v1.9.5, REO v1.8.11, FKO v1.2.10 (coordinated release 2026-12-04e).")
e.rep('rdfs:comment "Version 15.11.0 adds', 'rdfs:comment "Version 15.12.0 adds uko:SourcedRecord and tightens uko:CalendarDate. Version 15.11.0 adds')
e.rep("owl:unionOf ( uko:MeasuredValue uko:CurbZone uko:CurbPolicy uko:InstalledCountermeasure uko:WorkZone ) ] ;",
      "owl:unionOf ( uko:MeasuredValue uko:CurbZone uko:CurbPolicy uko:InstalledCountermeasure uko:WorkZone uko:SourcedRecord ) ] ;")
e.rep('owl:withRestrictions ( [ xsd:pattern "[0-9]{4}-[0-9]{2}-[0-9]{2}" ] ) ] ;',
      'owl:withRestrictions ( [ xsd:pattern "[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])" ] ) ] ;')
e.before_end("#    END OF UKO v15.11.0 ONTOLOGY", open("tools/uko_15_12_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.11.0 ONTOLOGY", "#    END OF UKO v15.12.0 ONTOLOGY")
e.write("uko_ontology_v15_12_0.ttl")

e = Edit("tko_ontology_v8_6_0.ttl")
e.rep("#    Version 8.6.0 - Neurosymbolic Urban Mobility System", "#    Version 8.6.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.6.1: Coordinated release 2026-12-04e ({SET}).\n#             (1) Imports UKO v15.12.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.6.0> ;\n    owl:priorVersion <urn:trip-kg:8.5.6> ;\n    owl:imports <urn:urban-kg:15.11.0> ;",
      "owl:versionIRI <urn:trip-kg:8.6.1> ;\n    owl:priorVersion <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:urban-kg:15.12.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.6.0 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.6.1 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.6.0 adds', 'rdfs:comment "Version 8.6.1 imports UKO v15.12.0; no term changes. Version 8.6.0 adds')
e.rep("#    END OF TKO v8.6.0 ONTOLOGY", "#    END OF TKO v8.6.1 ONTOLOGY")
e.write("tko_ontology_v8_6_1.ttl")

e = Edit("fko_ontology_v1_2_9.ttl")
e.rep("#    Version 1.2.9 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.10 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.6.0 because fko:hasFreightLoad has", "#    FKO imports TKO v8.6.1 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.10: Coordinated release 2026-12-04e ({SET}).\n#              (1) Imports TKO v8.6.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.9> ;\n    owl:priorVersion <urn:freight-kg:1.2.8> ;\n    owl:imports <urn:trip-kg:8.6.0> ;",
      "owl:versionIRI <urn:freight-kg:1.2.10> ;\n    owl:priorVersion <urn:freight-kg:1.2.9> ;\n    owl:imports <urn:trip-kg:8.6.1> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.9"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.10"@en ;')
e.rep("FKO imports TKO v8.6.0 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.6.1 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.9 —', 'rdfs:comment "Version 1.2.10 — coordinated-release import alignment (TKO v8.6.1, release set 2026-12-04e); no term changes. Version 1.2.9 —')
e.rep("#    END OF FKO v1.2.9 ONTOLOGY", "#    END OF FKO v1.2.10 ONTOLOGY")
e.write("fko_ontology_v1_2_10.ttl")

e = Edit("mlo_ontology_v1_9_4.ttl")
e.rep("#    Version 1.9.4 - Neurosymbolic Urban Mobility System", "#    Version 1.9.5 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.9.5: Coordinated release 2026-12-04e ({SET}).\n#              (1) Imports UKO v15.12.0, TKO v8.6.1 and FKO v1.2.10. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.4> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.3> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.5> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.4> ;")
e.rep("owl:imports <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:freight-kg:1.2.9> ;",
      "owl:imports <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:urban-kg:15.12.0> ;\n    owl:imports <urn:freight-kg:1.2.10> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.4"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.5"@en ;')
e.rep('rdfs:comment "Version 1.9.4 imports', 'rdfs:comment "Version 1.9.5 imports UKO v15.12.0, TKO v8.6.1 and FKO v1.2.10; no term changes. Version 1.9.4 imports')
e.rep("#    END OF MLO v1.9.4 ONTOLOGY", "#    END OF MLO v1.9.5 ONTOLOGY")
e.write("mlo_ontology_v1_9_5.ttl")

e = Edit("reo_ontology_v1_8_10.ttl")
e.rep("#    Version 1.8.10 - Neurosymbolic Urban Mobility System", "#    Version 1.8.11 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.11.0 ← (imported by) REO v1.8.10
#    TKO v8.6.0  ← (imported by) REO v1.8.10
#    MLO v1.9.4  ← (imported by) REO v1.8.10""", """#    UKO v15.12.0 ← (imported by) REO v1.8.11
#    TKO v8.6.1  ← (imported by) REO v1.8.11
#    MLO v1.9.5  ← (imported by) REO v1.8.11""")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.8.11: Coordinated release 2026-12-04e ({SET}), from the {AU}: (1) imports UKO v15.12.0, TKO v8.6.1 and
#              MLO v1.9.5; (2) O13: reo:ReportedTrafficIncident rdfs:subClassOf uko:SourcedRecord, so reported incidents
#              (NHTSA and DMV crash records) may carry uko:valueSource.
""", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.10> ;\n    owl:priorVersion <urn:route-event-kg:1.8.9> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.11> ;\n    owl:priorVersion <urn:route-event-kg:1.8.10> ;")
e.rep("owl:imports <urn:urban-kg:15.11.0> ;\n    owl:imports <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:mobility-label-kg:1.9.4> ;",
      "owl:imports <urn:urban-kg:15.12.0> ;\n    owl:imports <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:mobility-label-kg:1.9.5> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.10"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.11"@en ;')
e.rep('rdfs:comment "v1.8.10 adds', 'rdfs:comment "v1.8.11 makes reported incidents sourced records (uko:SourcedRecord). v1.8.10 adds')
e.before_end("#    END OF REO v1.8.10 ONTOLOGY", """
###############################################################################
#    REO 1.8.11 ADDITION (release 2026-12-04e; audit item O13)
###############################################################################

reo:ReportedTrafficIncident rdfs:subClassOf uko:SourcedRecord .
""")
e.rep("#    END OF REO v1.8.10 ONTOLOGY", "#    END OF REO v1.8.11 ONTOLOGY")
e.write("reo_ontology_v1_8_11.ttl")
