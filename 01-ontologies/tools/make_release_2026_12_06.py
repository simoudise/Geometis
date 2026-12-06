"""Coordinated release 2026-12-06: UKO 15.13.0, TKO 8.6.2, FKO 1.2.11, MLO 1.10.0, REO 1.8.12.

Source: Evangelos's brief of 2026-12-06 on walking and cycling comfort attributes for the San Francisco GKG.
- UKO 15.13.0 (tools/uko_15_13_0_additions.ttl): uko:ComfortObservation (a uko:MeasuredValue) with uko:comfortValueOf,
  uko:ComfortVariable and eight variables (signed and maximum grade, sidewalk width, surface, lit, shade fraction,
  Level of traffic stress is left out pending a decision: v20 Appendix A.3 keeps uko:levelOfTrafficStress as a contracted
  Stage 6 analytics property.
  transportation noise, curb-ramp condition), uko:atLocalHour, uko:onReferenceDate,
  uko:streetSide, uko:categoryValue; uko:ValueDerivation (observed, computed) and uko:valueDerivation on every
  uko:MeasuredValue; uko:sourceDate, uko:retrievedOn, uko:sourceLicense, uko:spatialResolutionM on uko:DataSource;
  uko:StreetFurniture, uko:Seating, uko:seatingNear; uko:curbRampAt; uko:BuildingEntrance, uko:entranceOf,
  uko:stepFreeAccess; uko:WeatherStation and uko:WeatherVariable; four procedures.
- MLO 1.10.0 (tools/mlo_1_10_0_additions.ttl): mlo:ComfortTradeOffFamily, mlo:ComfortTradeOffLabelDefinition (an axiom
  restricts its granularity to trips and temporal aggregates), six label definitions, and owl:AllDifferent over the
  attachment granularities.
- TKO 8.6.2, FKO 1.2.11, REO 1.8.12: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.13.0, TKO v8.6.2, MLO v1.10.0, REO v1.8.12, FKO v1.2.11"
NOTE = "Import alignment only; no term added or changed"
BR = "Evangelos's brief of 2026-12-06 on walking and cycling comfort attributes"

e = Edit("uko_ontology_v15_12_0.ttl")
e.rep("#    Version 15.12.0 - Neurosymbolic Urban Mobility System", "#    Version 15.13.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.13.0: Coordinated release 2026-12-06 ({SET}; Synapse Partners), from {BR}.
#               (1) uko:ComfortObservation (a uko:MeasuredValue), uko:comfortValueOf, uko:ComfortVariable with eight
#                   variables, uko:atLocalHour, uko:onReferenceDate, uko:streetSide, uko:categoryValue.
#               (2) uko:ValueDerivation (observed, computed) and uko:valueDerivation on uko:MeasuredValue; uko:sourceDate,
#                   uko:retrievedOn, uko:sourceLicense and uko:spatialResolutionM on uko:DataSource.
#               (3) uko:StreetFurniture, uko:Seating, uko:seatingNear; uko:curbRampAt; uko:BuildingEntrance,
#                   uko:entranceOf, uko:stepFreeAccess; uko:WeatherStation, uko:WeatherVariable; four procedures.
#               Existing terms (uko:maxGradePercent, uko:sidewalkWidth, uko:surfaceType, uko:streetlightCoverage,
#               uko:CurbRamp, uko:wheelchairAccessible) are unchanged.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.12.0> ;\n    owl:priorVersion <urn:urban-kg:15.11.0> ;",
      "owl:versionIRI <urn:urban-kg:15.13.0> ;\n    owl:priorVersion <urn:urban-kg:15.12.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.12.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.13.0"@en ;')
e.rep("Companion ontologies: TKO v8.6.1, MLO v1.9.5, REO v1.8.11, FKO v1.2.10 (coordinated release 2026-12-04e).",
      "Companion ontologies: TKO v8.6.2, MLO v1.10.0, REO v1.8.12, FKO v1.2.11 (coordinated release 2026-12-06).")
e.rep('rdfs:comment "Version 15.12.0 adds', 'rdfs:comment "Version 15.13.0 adds walking and cycling comfort observations, seating, entrances with step-free access, weather stations and value provenance. Version 15.12.0 adds')
e.before_end("#    END OF UKO v15.12.0 ONTOLOGY", open("tools/uko_15_13_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF UKO v15.12.0 ONTOLOGY", "#    END OF UKO v15.13.0 ONTOLOGY")
e.write("uko_ontology_v15_13_0.ttl")

e = Edit("tko_ontology_v8_6_1.ttl")
e.rep("#    Version 8.6.1 - Neurosymbolic Urban Mobility System", "#    Version 8.6.2 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.6.2: Coordinated release 2026-12-06 ({SET}).\n#             (1) Imports UKO v15.13.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.6.1> ;\n    owl:priorVersion <urn:trip-kg:8.6.0> ;\n    owl:imports <urn:urban-kg:15.12.0> ;",
      "owl:versionIRI <urn:trip-kg:8.6.2> ;\n    owl:priorVersion <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:urban-kg:15.13.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.6.1 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.6.2 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.6.1 imports', 'rdfs:comment "Version 8.6.2 imports UKO v15.13.0; no term changes. Version 8.6.1 imports')
e.rep("#    END OF TKO v8.6.1 ONTOLOGY", "#    END OF TKO v8.6.2 ONTOLOGY")
e.write("tko_ontology_v8_6_2.ttl")

e = Edit("fko_ontology_v1_2_10.ttl")
e.rep("#    Version 1.2.10 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.11 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.6.1 because fko:hasFreightLoad has", "#    FKO imports TKO v8.6.2 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.11: Coordinated release 2026-12-06 ({SET}).\n#              (1) Imports TKO v8.6.2. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.10> ;\n    owl:priorVersion <urn:freight-kg:1.2.9> ;\n    owl:imports <urn:trip-kg:8.6.1> ;",
      "owl:versionIRI <urn:freight-kg:1.2.11> ;\n    owl:priorVersion <urn:freight-kg:1.2.10> ;\n    owl:imports <urn:trip-kg:8.6.2> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.10"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.11"@en ;')
e.rep("FKO imports TKO v8.6.1 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.6.2 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.10 —', 'rdfs:comment "Version 1.2.11 — coordinated-release import alignment (TKO v8.6.2, release set 2026-12-06); no term changes. Version 1.2.10 —')
e.rep("#    END OF FKO v1.2.10 ONTOLOGY", "#    END OF FKO v1.2.11 ONTOLOGY")
e.write("fko_ontology_v1_2_11.ttl")

e = Edit("mlo_ontology_v1_9_5.ttl")
e.rep("#    Version 1.9.5 - Neurosymbolic Urban Mobility System", "#    Version 1.10.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.10.0: Coordinated release 2026-12-06 ({SET}), from {BR}.
#              (1) Imports UKO v15.13.0, TKO v8.6.2 and FKO v1.2.11.
#              (2) mlo:ComfortTradeOffFamily and mlo:ComfortTradeOffLabelDefinition, whose axiom allows only trip and
#                  temporal-aggregate granularity; six label definitions (walk_detour_ratio, walk_climb_avoided_m,
#                  walk_shade_gain, walk_steps_avoided, walk_noise_avoided_db, area_comfort_tradeoff_share).
#              (3) owl:AllDifferent over the eleven attachment granularities.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.9.5> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.4> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.10.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.9.5> ;")
e.rep("owl:imports <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:urban-kg:15.12.0> ;\n    owl:imports <urn:freight-kg:1.2.10> ;",
      "owl:imports <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:urban-kg:15.13.0> ;\n    owl:imports <urn:freight-kg:1.2.11> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.9.5"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.10.0"@en ;')
e.rep('rdfs:comment "Version 1.9.5 imports', 'rdfs:comment "Version 1.10.0 adds comfort trade-off labels for trips and aggregates of trips. Version 1.9.5 imports')
e.before_end("#    END OF MLO v1.9.5 ONTOLOGY", open("tools/mlo_1_10_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF MLO v1.9.5 ONTOLOGY", "#    END OF MLO v1.10.0 ONTOLOGY")
e.write("mlo_ontology_v1_10_0.ttl")

e = Edit("reo_ontology_v1_8_11.ttl")
e.rep("#    Version 1.8.11 - Neurosymbolic Urban Mobility System", "#    Version 1.8.12 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.12.0 ← (imported by) REO v1.8.11
#    TKO v8.6.1  ← (imported by) REO v1.8.11
#    MLO v1.9.5  ← (imported by) REO v1.8.11""", """#    UKO v15.13.0 ← (imported by) REO v1.8.12
#    TKO v8.6.2  ← (imported by) REO v1.8.12
#    MLO v1.10.0 ← (imported by) REO v1.8.12""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.12: Coordinated release 2026-12-06 ({SET}).\n#              (1) Imports UKO v15.13.0, TKO v8.6.2 and MLO v1.10.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.11> ;\n    owl:priorVersion <urn:route-event-kg:1.8.10> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.12> ;\n    owl:priorVersion <urn:route-event-kg:1.8.11> ;")
e.rep("owl:imports <urn:urban-kg:15.12.0> ;\n    owl:imports <urn:trip-kg:8.6.1> ;\n    owl:imports <urn:mobility-label-kg:1.9.5> ;",
      "owl:imports <urn:urban-kg:15.13.0> ;\n    owl:imports <urn:trip-kg:8.6.2> ;\n    owl:imports <urn:mobility-label-kg:1.10.0> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.11"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.12"@en ;')
e.rep('rdfs:comment "v1.8.11 makes', 'rdfs:comment "v1.8.12 imports UKO v15.13.0, TKO v8.6.2 and MLO v1.10.0; no term changes. v1.8.11 makes')
e.rep("#    END OF REO v1.8.11 ONTOLOGY", "#    END OF REO v1.8.12 ONTOLOGY")
e.write("reo_ontology_v1_8_12.ttl")
