"""Coordinated release 2026-12-08: UKO 15.16.0, TKO 8.7.2, FKO 1.2.15, MLO 1.11.2, REO 1.8.16.

Source: Evangelos's decisions of 2026-12-08 on docs/derived-attributes-design-2026-12-08.md: 07:59 (design approved),
08:27 ("Use the propensity form") and 08:30 ("Update/enhance the ontologies as appropriate; proceed with 3.4").
- UKO 15.16.0:
  (1) uko:levelOfTrafficStress, uko:levelOfTrafficStressLowerBound and uko:levelOfTrafficStressUpperBound on
      uko:RoadSegment. The GKG has carried these values since 2026-12-06 (relations/comfort.py step lts) and MLO
      1.10 cites uko:levelOfTrafficStress, but no UKO version declared the term.
  (2) uko:crossingTrafficStress with lower and upper bounds on uko:IntersectionNode (Mekuria, Furth and Nixon 2012,
      MTI Report 11-19, Table 7), for design 3.4.
  (3) Four place variables for design 3.4: bike-accessible jobs at level of traffic stress 2 (GC_2) and relative
      accessibility (GC_2 / GC_4) of Furth, Putta and Moser (2018), each computed with unknown inputs at their lowest
      and at their highest stress.
  (4) uko:PROC_LOW_STRESS_CONNECTIVITY.
- TKO 8.7.2, FKO 1.2.15, MLO 1.11.2, REO 1.8.16: import alignment only.
Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.16.0, TKO v8.7.2, MLO v1.11.2, REO v1.8.16, FKO v1.2.15"
NOTE = "Import alignment only; no term added or changed"
WHY = "Evangelos's decisions of 2026-12-08 on the derived-attributes design (07:59, 08:27, 08:30)"

LTS_RANGE = """[ rdf:type rdfs:Datatype ; owl:onDatatype xsd:integer ;
                 owl:withRestrictions ( [ xsd:minInclusive 1 ] [ xsd:maxInclusive 4 ] ) ]"""
MFN = "Mekuria, Furth and Nixon (2012), Low-Stress Bicycling and Network Connectivity, Mineta Transportation Institute Report 11-19"
FPM = "Furth, Putta and Moser (2018), Journal of Transport and Land Use 11(1), 815-831, doi:10.5198/jtlu.2018.1159"
LOW = ("Road segments and crossings whose stress is unknown count at their lowest possible level, and off-street paths "
       "whose bicycle access is unknown count as open to bicycles at level 1.")
HIGH = ("Road segments and crossings whose stress is unknown count at their highest possible level, and off-street paths "
        "whose bicycle access is unknown are left out.")
GC2 = ("Gross connectivity GC_2 (equation 4 of " + FPM + ") for the residents of the area: the number of jobs a resident "
       "can reach by bicycle on routes whose road segments and crossings are all at level of traffic stress 2 or lower, "
       "each job weighted by the propensity of equation 3, averaged over the area's residents. ")
RA = ("Relative accessibility (" + FPM + ", p. 829) for the residents of the area: bike-accessible jobs at level of "
      "traffic stress 2 divided by bike-accessible jobs when every road except freeways counts as low stress "
      "(GC_2 / GC_4), from 0 to 1. ")

BLOCK = f"""
# =============================================================================
#    LEVEL OF TRAFFIC STRESS AND LOW-STRESS CONNECTIVITY (v15.16.0, release 2026-12-08)
#    Segment stress has been stored since 2026-12-06 (relations/comfort.py step lts); crossing stress and the
#    connectivity variables serve design 3.4 of docs/derived-attributes-design-2026-12-08.md.
# =============================================================================

uko:levelOfTrafficStress rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:RoadSegment ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "level of traffic stress"@en ;
    rdfs:comment "Bicycling level of traffic stress of the road segment, from 1 (lowest) to 4 (highest), by the criteria of {MFN}, Tables 2 to 4. Stated only when the inputs fix one level; otherwise uko:levelOfTrafficStressLowerBound and uko:levelOfTrafficStressUpperBound bound it. Describes the street, never a traveler."@en .

uko:levelOfTrafficStressLowerBound rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:RoadSegment ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "level of traffic stress, lower bound"@en ;
    rdfs:comment "The lowest level of traffic stress that the segment's known inputs allow, when they do not fix one level."@en .

uko:levelOfTrafficStressUpperBound rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:RoadSegment ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "level of traffic stress, upper bound"@en ;
    rdfs:comment "The highest level of traffic stress that the segment's known inputs allow, when they do not fix one level."@en .

uko:crossingTrafficStress rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:IntersectionNode ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "crossing traffic stress"@en ;
    rdfs:comment "Level of traffic stress for a cyclist who crosses the streets that meet at this node, from 1 to 4. A node that a traffic signal controls is level 1, because {MFN} treats signalized crossings as no barrier. Any other node takes the highest level that the report's Table 7 (unsignalized crossings without a median refuge) gives for a road segment that meets at the node, from that segment's speed limit and lane count. Stated only when the inputs fix one level; otherwise the lower and upper bounds bound it."@en .

uko:crossingTrafficStressLowerBound rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:IntersectionNode ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "crossing traffic stress, lower bound"@en ;
    rdfs:comment "The lowest crossing traffic stress that the node's known inputs allow, when they do not fix one level."@en .

uko:crossingTrafficStressUpperBound rdf:type owl:DatatypeProperty, owl:FunctionalProperty ;
    rdfs:domain uko:IntersectionNode ;
    rdfs:range {LTS_RANGE} ;
    rdfs:label "crossing traffic stress, upper bound"@en ;
    rdfs:comment "The highest crossing traffic stress that the node's known inputs allow, when they do not fix one level."@en .

uko:VAR_BIKE_ACCESSIBLE_JOBS_LTS2_UNKNOWN_LOWEST rdf:type owl:NamedIndividual, uko:PlaceVariable ;
    rdfs:label "bike-accessible jobs at stress level 2 (unknown inputs at lowest stress)"@en ;
    rdfs:comment "{GC2}{LOW}"@en .

uko:VAR_BIKE_ACCESSIBLE_JOBS_LTS2_UNKNOWN_HIGHEST rdf:type owl:NamedIndividual, uko:PlaceVariable ;
    rdfs:label "bike-accessible jobs at stress level 2 (unknown inputs at highest stress)"@en ;
    rdfs:comment "{GC2}{HIGH}"@en .

uko:VAR_LOW_STRESS_RELATIVE_ACCESSIBILITY_UNKNOWN_LOWEST rdf:type owl:NamedIndividual, uko:PlaceVariable ;
    rdfs:label "low-stress relative accessibility (unknown inputs at lowest stress)"@en ;
    rdfs:comment "{RA}{LOW}"@en .

uko:VAR_LOW_STRESS_RELATIVE_ACCESSIBILITY_UNKNOWN_HIGHEST rdf:type owl:NamedIndividual, uko:PlaceVariable ;
    rdfs:label "low-stress relative accessibility (unknown inputs at highest stress)"@en ;
    rdfs:comment "{RA}{HIGH}"@en .

uko:PROC_LOW_STRESS_CONNECTIVITY rdf:type owl:NamedIndividual, uko:EstimationProcedure ;
    rdfs:label "propensity-weighted low-stress connectivity"@en ;
    rdfs:comment "Shortest bicycle routes between residents' and workers' census blocks on the GKG bicycle network, at level of traffic stress 2 and with every road except freeways allowed, weighted by the propensity function of {FPM} (equation 3), with segment and crossing stress from {MFN}. The place statistic's source table states the parameters and the network rules."@en .

"""

e = Edit("uko_ontology_v15_15_0.ttl")
e.rep("#    Version 15.15.0 - Neurosymbolic Urban Mobility System", "#    Version 15.16.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v15.16.0: Coordinated release 2026-12-08 ({SET}; Synapse Partners), from {WHY}.
#               (1) uko:levelOfTrafficStress and its lower and upper bounds on uko:RoadSegment (values stored since
#                   2026-12-06; MLO 1.10 already cited the term, which no UKO version declared).
#               (2) uko:crossingTrafficStress and its bounds on uko:IntersectionNode (MTI Report 11-19, Table 7).
#               (3) Four place variables for low-stress connectivity (Furth, Putta and Moser 2018) and
#                   uko:PROC_LOW_STRESS_CONNECTIVITY.
""", count=1)
e.rep("owl:versionIRI <urn:urban-kg:15.15.0> ;\n    owl:priorVersion <urn:urban-kg:15.14.0> ;",
      "owl:versionIRI <urn:urban-kg:15.16.0> ;\n    owl:priorVersion <urn:urban-kg:15.15.0> ;")
e.rep('dcterms:title "Urban Knowledge Ontology (UKO) v15.15.0"@en ;', 'dcterms:title "Urban Knowledge Ontology (UKO) v15.16.0"@en ;')
e.rep("Companion ontologies: TKO v8.7.1, MLO v1.11.1, REO v1.8.15, FKO v1.2.14 (coordinated release 2026-12-07c).",
      "Companion ontologies: TKO v8.7.2, MLO v1.11.2, REO v1.8.16, FKO v1.2.15 (coordinated release 2026-12-08).")
e.rep('rdfs:comment "Version 15.15.0 adds', 'rdfs:comment "Version 15.16.0 adds level of traffic stress for road segments and crossings and the low-stress connectivity variables. Version 15.15.0 adds')
e.before_end("#    END OF UKO v15.15.0 ONTOLOGY", BLOCK)
e.rep("#    END OF UKO v15.15.0 ONTOLOGY", "#    END OF UKO v15.16.0 ONTOLOGY")
e.write("uko_ontology_v15_16_0.ttl")

e = Edit("tko_ontology_v8_7_1.ttl")
e.rep("#    Version 8.7.1 - Neurosymbolic Urban Mobility System", "#    Version 8.7.2 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v8.7.2: Coordinated release 2026-12-08 ({SET}).\n#             (1) Imports UKO v15.16.0. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:trip-kg:8.7.1> ;\n    owl:priorVersion <urn:trip-kg:8.7.0> ;\n    owl:imports <urn:urban-kg:15.15.0> ;",
      "owl:versionIRI <urn:trip-kg:8.7.2> ;\n    owl:priorVersion <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:urban-kg:15.16.0> ;")
e.rep('dcterms:title "Trip Knowledge Ontology (TKO) v8.7.1 - Neurosymbolic Urban Mobility"@en ;',
      'dcterms:title "Trip Knowledge Ontology (TKO) v8.7.2 - Neurosymbolic Urban Mobility"@en ;')
e.rep('rdfs:comment "Version 8.7.1 imports', 'rdfs:comment "Version 8.7.2 imports UKO v15.16.0; no term changes. Version 8.7.1 imports')
e.rep("#    END OF TKO v8.7.1 ONTOLOGY", "#    END OF TKO v8.7.2 ONTOLOGY")
e.write("tko_ontology_v8_7_2.ttl")

e = Edit("fko_ontology_v1_2_14.ttl")
e.rep("#    Version 1.2.14 - GeoMetis Over-the-Horizon Risk Model", "#    Version 1.2.15 - GeoMetis Over-the-Horizon Risk Model")
e.rep("#    FKO imports TKO v8.7.1 because fko:hasFreightLoad has", "#    FKO imports TKO v8.7.2 because fko:hasFreightLoad has")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.2.15: Coordinated release 2026-12-08 ({SET}).\n#              (1) Imports TKO v8.7.2. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:freight-kg:1.2.14> ;\n    owl:priorVersion <urn:freight-kg:1.2.13> ;\n    owl:imports <urn:trip-kg:8.7.1> ;",
      "owl:versionIRI <urn:freight-kg:1.2.15> ;\n    owl:priorVersion <urn:freight-kg:1.2.14> ;\n    owl:imports <urn:trip-kg:8.7.2> ;")
e.rep('dcterms:title "Freight Knowledge Ontology (FKO) v1.2.14"@en ;', 'dcterms:title "Freight Knowledge Ontology (FKO) v1.2.15"@en ;')
e.rep("FKO imports TKO v8.7.1 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.7.2 because fko:hasFreightLoad has rdfs:domain")
e.rep('rdfs:comment "Version 1.2.14 —', 'rdfs:comment "Version 1.2.15 — coordinated-release import alignment (TKO v8.7.2, release set 2026-12-08); no term changes. Version 1.2.14 —')
e.rep("#    END OF FKO v1.2.14 ONTOLOGY", "#    END OF FKO v1.2.15 ONTOLOGY")
e.write("fko_ontology_v1_2_15.ttl")

e = Edit("mlo_ontology_v1_11_1.ttl")
e.rep("#    Version 1.11.1 - Neurosymbolic Urban Mobility System", "#    Version 1.11.2 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.11.2: Coordinated release 2026-12-08 ({SET}).
#              (1) Imports UKO v15.16.0, TKO v8.7.2 and FKO v1.2.15. {NOTE}. The uko:levelOfTrafficStress that MLO's
#                  bicycle-infrastructure label already names is now declared in UKO.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.11.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.11.0> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.11.2> ;\n    owl:priorVersion <urn:mobility-label-kg:1.11.1> ;")
e.rep("owl:imports <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:urban-kg:15.15.0> ;\n    owl:imports <urn:freight-kg:1.2.14> ;",
      "owl:imports <urn:trip-kg:8.7.2> ;\n    owl:imports <urn:urban-kg:15.16.0> ;\n    owl:imports <urn:freight-kg:1.2.15> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.11.1"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.11.2"@en ;')
e.rep('rdfs:comment "Version 1.11.1 names', 'rdfs:comment "Version 1.11.2 imports UKO v15.16.0; no term changes. Version 1.11.1 names')
e.rep("#    END OF MLO v1.11.1 ONTOLOGY", "#    END OF MLO v1.11.2 ONTOLOGY")
e.write("mlo_ontology_v1_11_2.ttl")

e = Edit("reo_ontology_v1_8_15.ttl")
e.rep("#    Version 1.8.15 - Neurosymbolic Urban Mobility System", "#    Version 1.8.16 - Neurosymbolic Urban Mobility System")
e.rep("""#    UKO v15.15.0 ← (imported by) REO v1.8.15
#    TKO v8.7.1  ← (imported by) REO v1.8.15
#    MLO v1.11.1 ← (imported by) REO v1.8.15""", """#    UKO v15.16.0 ← (imported by) REO v1.8.16
#    TKO v8.7.2  ← (imported by) REO v1.8.16
#    MLO v1.11.2 ← (imported by) REO v1.8.16""")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.16: Coordinated release 2026-12-08 ({SET}).\n#              (1) Imports UKO v15.16.0, TKO v8.7.2 and MLO v1.11.2. {NOTE}.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.15> ;\n    owl:priorVersion <urn:route-event-kg:1.8.14> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.16> ;\n    owl:priorVersion <urn:route-event-kg:1.8.15> ;")
e.rep("owl:imports <urn:urban-kg:15.15.0> ;\n    owl:imports <urn:trip-kg:8.7.1> ;\n    owl:imports <urn:mobility-label-kg:1.11.1> ;",
      "owl:imports <urn:urban-kg:15.16.0> ;\n    owl:imports <urn:trip-kg:8.7.2> ;\n    owl:imports <urn:mobility-label-kg:1.11.2> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.15"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.16"@en ;')
e.rep('rdfs:comment "v1.8.15 imports', 'rdfs:comment "v1.8.16 imports UKO v15.16.0, TKO v8.7.2 and MLO v1.11.2; no term changes. v1.8.15 imports')
e.rep("#    END OF REO v1.8.15 ONTOLOGY", "#    END OF REO v1.8.16 ONTOLOGY")
e.write("reo_ontology_v1_8_16.ttl")
