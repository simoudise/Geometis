"""Coordinated release 2026-11-29: MLO 1.9.0 and REO 1.8.4 (UKO 15.8.1, TKO 8.5.3, FKO 1.2.5 unchanged).

Source: Evangelos's approval on 2026-11-29 (09:56 Pacific) of the design proposed at 09:47: the ontology describes
embeddings (mlo:Embedding, mlo:EmbeddingModel, mlo:PoolingRule and their properties); the vector values stay in a
vector store keyed by each embedding's URN. REO changes only its MLO import. Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.8.1, TKO v8.5.3, MLO v1.9.0, REO v1.8.4, FKO v1.2.5"

e = Edit("mlo_ontology_v1_8_1.ttl")
e.rep("#    Version 1.8.1 - Neurosymbolic Urban Mobility System", "#    Version 1.9.0 - Neurosymbolic Urban Mobility System")
e.rep("#    Change Log:\n", f"""#    Change Log:
#    - v1.9.0: Coordinated release 2026-11-29 ({SET}). Approved by Evangelos on 2026-11-29:
#              mlo:EmbeddingModel (a subclass of mlo:AnalyticsModel), mlo:Embedding and mlo:PoolingRule with four
#              rules; properties mlo:embeddingOf, mlo:embeddingProducedBy, mlo:poolingRule, mlo:embeddingReferenceYear,
#              mlo:supportCount, mlo:noDataCount, mlo:coverageShare, mlo:vectorStoreKey, mlo:embeddingDimension,
#              mlo:unitLengthVectors, mlo:modelSourceCitation and mlo:modelDataLicense; architectures
#              mlo:EMBEDDING_FIELD_MODEL and mlo:GRAPH_NEURAL_NETWORK; model individuals for AlphaEarth
#              Foundations, the Population Dynamics Foundation Model and SPECTRA. Vector values are not graph data.
""", count=1)
e.rep("owl:versionIRI <urn:mobility-label-kg:1.8.1> ;\n    owl:priorVersion <urn:mobility-label-kg:1.8.0> ;",
      "owl:versionIRI <urn:mobility-label-kg:1.9.0> ;\n    owl:priorVersion <urn:mobility-label-kg:1.8.1> ;")
e.rep('dcterms:title "Mobility Label Ontology (MLO) v1.8.1"@en ;', 'dcterms:title "Mobility Label Ontology (MLO) v1.9.0"@en ;')
e.rep('rdfs:comment "Version 1.8.1 imports', 'rdfs:comment "Version 1.9.0 adds embeddings: mlo:Embedding, mlo:EmbeddingModel, mlo:PoolingRule and their properties; vector values stay in a vector store keyed by URN. Version 1.8.1 imports')
e.before_end("#    END OF MLO v1.8.1 ONTOLOGY", open("tools/mlo_1_9_0_additions.ttl", encoding="utf-8").read())
e.rep("#    END OF MLO v1.8.1 ONTOLOGY", "#    END OF MLO v1.9.0 ONTOLOGY")
e.write("mlo_ontology_v1_9_0.ttl")

e = Edit("reo_ontology_v1_8_3.ttl")
e.rep("#    Version 1.8.3 - Neurosymbolic Urban Mobility System", "#    Version 1.8.4 - Neurosymbolic Urban Mobility System")
e.rep("#    MLO v1.8.1  ← (imported by) REO v1.8.3", "#    MLO v1.9.0  ← (imported by) REO v1.8.4")
e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v1.8.4: Coordinated release 2026-11-29 ({SET}).\n#              (1) Imports MLO v1.9.0. Import alignment only; no term added or changed.\n", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.3> ;\n    owl:priorVersion <urn:route-event-kg:1.8.2> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.4> ;\n    owl:priorVersion <urn:route-event-kg:1.8.3> ;")
e.rep("owl:imports <urn:mobility-label-kg:1.8.1> ;", "owl:imports <urn:mobility-label-kg:1.9.0> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.3"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.4"@en ;')
e.rep('rdfs:comment "v1.8.3 imports', 'rdfs:comment "v1.8.4 imports MLO v1.9.0; no term changes. v1.8.3 imports')
e.rep("#    END OF REO v1.8.3 ONTOLOGY", "#    END OF REO v1.8.4 ONTOLOGY")
e.write("reo_ontology_v1_8_4.ttl")
print("wrote mlo_ontology_v1_9_0.ttl reo_ontology_v1_8_4.ttl")
