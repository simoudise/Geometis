"""Release 2026-12-31: the new files hold the old statements plus the 71 approved terms, and nothing else changed. Run from 01-ontologies/."""
import rdflib
from rdflib.compare import graph_diff, to_isomorphic
from rdflib.namespace import OWL, RDF
P = lambda f: rdflib.Graph().parse(f)
draft = P("../07-gkg-builder/spectra/nesy/rules/proposed_terms.ttl")
added = rdflib.Graph()
for o, n in (("uko_ontology_v15_16_1", "uko_ontology_v15_17_0"), ("tko_ontology_v8_7_3", "tko_ontology_v8_7_4"), ("mlo_ontology_v1_12_0", "mlo_ontology_v1_13_0"),
             ("reo_ontology_v1_8_17", "reo_ontology_v1_9_0"), ("fko_ontology_v1_2_16", "fko_ontology_v1_2_17")):
    a, b = P(o + ".ttl"), P(n + ".ttl")
    head = next(b.subjects(RDF.type, OWL.Ontology))
    _, gone, new = graph_diff(to_isomorphic(a), to_isomorphic(b))
    gone, new = [t for t in gone if t[0] != head], [t for t in new if t[0] != head]
    print(n, "statements removed", len(gone), "added", len(new), "imports", sorted(str(x) for x in b.objects(head, OWL.imports)))
    assert not gone
    for t in new: added.add(t)
    if n.startswith("mlo"):                          # MLO must not need REO
        bad = [t for t in new if any(str(x).startswith("urn:route-event-kg:") for x in t)]
        assert not bad, bad[:3]
print("added equals the draft:", to_isomorphic(added) == to_isomorphic(draft), "terms", len({s for s in added.subjects() if isinstance(s, rdflib.URIRef)}))
