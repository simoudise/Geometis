"""Coordinated release 2026-12-07c: UKO 15.15.0, TKO 8.7.1, FKO 1.2.14, MLO 1.11.1, REO 1.8.15.

Source: Evangelos's decision of 2026-12-07 18:20 ("add the fingerprint factor and update the San Francisco
fingerprint"), on the internal walking-comfort factor proposal of 2026-12-07.
- UKO 15.15.0: fingerprint factor 18, walking comfort (uko:FACTOR_18). The ontology names the factor only; the
  scoring method stays in Synapse's internal proposal and in relations/city_fingerprint.py. uko:FingerprintFactor's
  comment now says factor 18 is a Synapse addition that the Fingerprint Factor Specification (draft v0.1) lacks.
- MLO 1.11.1: the weather label definitions name NOAA's Global Historical Climatology Network hourly (GHCNh), which
  replaced the Global Hourly (ISD) source in the GKG on 2026-12-07.
- TKO 8.7.1, FKO 1.2.14, REO 1.8.15: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.15.0, TKO v8.7.1, MLO v1.11.1, REO v1.8.15, FKO v1.2.14"
NOTE = "Import alignment only; no term added or changed"
WHY = "Evangelos's decision of 2026-12-07 18:20 to add the walking-comfort fingerprint factor"

e = Edit("uko_ontology_v15_14_0.ttl")
e.rep("#    Version 15.14.0 - Neurosymbolic Urban Mobility System", "#    Version 15.15.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.15.0: Coordinated release 2026-12-07c ({SET}; Synapse Partners), from {WHY}.
#               (1) uko:FACTOR_18, walking comfort (layer structural, smallest area segment). The scoring method is
#                   Synapse-internal and is not stated here.
#               (2) uko:FingerprintFactor's comment names factor 18 as a Synapse addition to the specification.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.14.0> ;\n    owl:priorVersion <urn:urban-kg:15.13.1> ;",
      "owl:versionIRI <urn:urban-kg:15.15.0> ;\n    owl:priorVersion <urn:urban-kg:15.14.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.14.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.15.0"@en ;')
e.rep("Companion ontologies: TKO v8.7.0, MLO v1.11.0, REO v1.8.14, FKO v1.2.13 (coordinated release 2026-12-07b).",
      "Companion ontologies: TKO v8.7.1, MLO v1.11.1, REO v1.8.15, FKO v1.2.14 (coordinated release 2026-12-07c).")
e.rep('rdfs:comment "Version 15.14.0 adds', 'rdfs:comment "Version 15.15.0 adds fingerprint factor 18, walking comfort. Version 15.14.0 adds')
e.rep('''rdfs:comment "A factor of the fingerprint: factors 1 to 17 of the Fingerprint Factor Specification (draft v0.1, November 3, 2026) and the six graded questions of the city evidence packs.''',
      '''rdfs:comment "A factor of the fingerprint: factors 1 to 17 of the Fingerprint Factor Specification (draft v0.1, November 3, 2026), factor 18 (walking comfort, added by Synapse Partners on 2026-12-07 and not yet in the specification) and the six graded questions of the city evidence packs.''')
e.rep('''uko:FACTOR_17 rdf:type owl:NamedIndividual, uko:FingerprintFactor ; rdfs:label "17 Labour cost and fares"@en ; uko:factorNumber "17" ; uko:factorLayer "governance and market" ; uko:factorSmallestArea "metro" .
''', '''uko:FACTOR_17 rdf:type owl:NamedIndividual, uko:FingerprintFactor ; rdfs:label "17 Labour cost and fares"@en ; uko:factorNumber "17" ; uko:factorLayer "governance and market" ; uko:factorSmallestArea "metro" .
uko:FACTOR_18 rdf:type owl:NamedIndividual, uko:FingerprintFactor ; rdfs:label "18 Walking comfort"@en ; uko:factorNumber "18" ; uko:factorLayer "structural" ; uko:factorSmallestArea "segment" ;
    rdfs:comment "How comfortable the walking network of an area is, from public data on its streets and paths. Describes places, never travelers. Added by Synapse Partners on 2026-12-07; not in the Fingerprint Factor Specification draft v0.1."@en .
''')
e.rep("#    END OF UKO v15.14.0 ONTOLOGY", "#    END OF UKO v15.15.0 ONTOLOGY")
e.write("uko_ontology_v15_15_0.ttl")

e = Edit("tko_ontology_v8_7_0.ttl")
e.rep("#    Version 8.7.0 - Neurosymbolic Urban Mobility System", "#    Version 8.7.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.7.1: Coordinated release 2026-12-07c ({SET}).\n#             (1) Imports UKO v15.15.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.7.0> ;\n    owl:priorVersion <urn:trip-kg:8.6.3> ;\n    owl:imports <urn:urban-kg:15.14.0> ;",
      "owl:versionIRI <urn:trip-kg:8.7.1> ;\n    owl:priorVersion <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:urban-kg:15.15.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.7.0 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.7.1 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.7.0 adds', 'rdfs:comment "Version 8.7.1 imports UKO v15.15.0; no term changes. Version 8.7.0 adds')
e.rep("#    END OF TKO v8.7.0 ONTOLOGY", "#    END OF TKO v8.7.1 ONTOLOGY")
e.write("tko_ontology_v8_7_1.ttl")

e = Edit("fko_ontology_v1_2_13.ttl")
e.rep("#    Version 1.2.13 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.14 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.7.0 because fko:hasFreightLoad has", "#    FKO imports TKO v8.7.1 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.14: Coordinated release 2026-12-07c ({SET}).\n#              (1) Imports TKO v8.7.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.13> ;\n    owl:priorVersion <urn:freight-kg:1.2.12> ;\n    owl:imports <urn:trip-kg:8.7.0> ;",
      "owl:versionIRI <urn:freight-kg:1.2.14> ;\n    owl:priorVersion <urn:freight-kg:1.2.13> ;\n    owl:imports <urn:trip-kg:8.7.1> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.13"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.14"@en ;')
e.rep("FKO imports TKO v8.7.0 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.7.1 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.13 —', 'rdfs:comment "Version 1.2.14 — coordinated-release import alignment (TKO v8.7.1, release set 2026-12-07c); no term changes. Version 1.2.13 —')
e.rep("#    END OF FKO v1.2.13 ONTOLOGY", "#    END OF FKO v1.2.14 ONTOLOGY")
e.write("fko_ontology_v1_2_14.ttl")

e = Edit("mlo_ontology_v1_11_0.ttl")
e.rep("#    Version 1.11.0 - Neurosymbolic Urban Mobility System", "#    Version 1.11.1 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.11.1: Coordinated release 2026-12-07c ({SET}).
#              (1) Imports UKO v15.15.0, TKO v8.7.1 and FKO v1.2.14.
#              (2) The weather label definitions name NOAA NCEI GHCNh, which replaced the Global Hourly (ISD)
#                  source in the GKG on 2026-12-07 because NCEI stopped updating ISD.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.11.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.10.1> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.11.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.11.0> ;")
e.rep("owl:imports <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:urban-kg:15.14.0> ;\n    owl:imports <urn:freight-kg:1.2.13> ;",
      "owl:imports <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:urban-kg:15.15.0> ;\n    owl:imports <urn:freight-kg:1.2.14> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.11.0"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.11.1"@en ;')
e.rep('rdfs:comment "Version 1.11.0 adds', 'rdfs:comment "Version 1.11.1 names NOAA GHCNh as the weather source. Version 1.11.0 adds')
e.rep('"NOAA NCEI Global Hourly station reports (loaded into the GKG)"',
      '"NOAA NCEI Global Historical Climatology Network hourly (GHCNh) station reports (loaded into the GKG)"', count=9)
e.rep("#    END OF MLO v1.11.0 ONTOLOGY", "#    END OF MLO v1.11.1 ONTOLOGY")
e.write("mlo_ontology_v1_11_1.ttl")

e = Edit("reo_ontology_v1_8_14.ttl")
e.rep("#    Version 1.8.14 - Neurosymbolic Urban Mobility System", "#    Version 1.8.15 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.14.0 ← (imported by) REO v1.8.14
#    TKO v8.7.0  ← (imported by) REO v1.8.14
#    MLO v1.11.0 ← (imported by) REO v1.8.14""", """#    UKO v15.15.0 ← (imported by) REO v1.8.15
#    TKO v8.7.1  ← (imported by) REO v1.8.15
#    MLO v1.11.1 ← (imported by) REO v1.8.15""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.15: Coordinated release 2026-12-07c ({SET}).\n#              (1) Imports UKO v15.15.0, TKO v8.7.1 and MLO v1.11.1. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.14> ;\n    owl:priorVersion <urn:route-event-kg:1.8.13> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.15> ;\n    owl:priorVersion <urn:route-event-kg:1.8.14> ;")
e.rep("owl:imports <urn:urban-kg:15.14.0> ;\n    owl:imports <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:mobility-label-kg:1.11.0> ;",
      "owl:imports <urn:urban-kg:15.15.0> ;\n    owl:imports <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:mobility-label-kg:1.11.1> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.14"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.15"@en ;')
e.rep('rdfs:comment "v1.8.14 imports', 'rdfs:comment "v1.8.15 imports UKO v15.15.0, TKO v8.7.1 and MLO v1.11.1; no term changes. v1.8.14 imports')
e.rep("#    END OF REO v1.8.14 ONTOLOGY", "#    END OF REO v1.8.15 ONTOLOGY")
e.write("reo_ontology_v1_8_15.ttl")
