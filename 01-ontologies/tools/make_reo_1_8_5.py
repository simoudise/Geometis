"""REO 1.8.5 (2026-11-30): ten non-collision categories for the San Francisco incident mapping.

Source: the ontology audit chat's relay (docs/relay-reo-incident-categories.md and docs/incident-category-mapping-sf.md
on branch ontology-audit, commit 2986ce6), approved by Evangelos on November 30, 2026. Labels and comments are copied
from the relay as written. The existing eleven curb and dangerous-driving categories keep their IRIs and labels;
reo:NC_LOADING_ZONE_MISUSE gains a comment naming the zones it covers. Imports unchanged (UKO 15.8.1, TKO 8.5.3,
MLO 1.9.0). Run from 01-ontologies/.
"""
import pathlib
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]

CURB = [
    ("NC_TRANSIT_LANE_BLOCKING", "blocking a transit-only lane", "A vehicle stops or parks in a lane reserved for buses or other transit."),
    ("NC_INTERSECTION_BLOCKING", "blocking an intersection", "A vehicle stops or parks inside an intersection or enters one without room to clear it."),
    ("NC_OBSTRUCTING_TRAFFIC", "obstructing traffic", "A stopped or parked vehicle blocks a travel lane or railroad tracks."),
    ("NC_SIDEWALK_PARKING", "parking on a sidewalk", "A vehicle parks on a sidewalk and blocks the pedestrian path."),
    ("NC_CROSSWALK_BLOCKING", "blocking a crosswalk", "A vehicle parks on a crosswalk or within the legal clearance distance of one (20 feet in California)."),
    ("NC_ACCESSIBILITY_BLOCKING", "blocking accessible access", "A vehicle blocks a wheelchair ramp or uses a disabled-parking space or placard without entitlement."),
    ("NC_DRIVEWAY_BLOCKING", "blocking a driveway", "A vehicle parks across a driveway."),
    ("NC_FIRE_ACCESS_BLOCKING", "blocking fire access", "A vehicle parks at a fire hydrant, in a fire lane or at a fire station entrance."),
    ("NC_POSTED_NO_PARKING", "parking where signs prohibit it", "A vehicle parks where posted signs prohibit parking, including peak-hour tow-away lanes."),
]
DANGER = [("NC_EVADING_POLICE", "evading police", "A driver flees or fails to yield to a police vehicle, including a vehicle pursuit.")]


def line(name, cls, label, comment):
    return f'reo:{name} rdf:type owl:NamedIndividual, reo:{cls} ; rdfs:label "{label}"@en ;\n    rdfs:comment "{comment}"@en .'


e = Edit("reo_ontology_v1_8_4.ttl")
e.rep("#    Version 1.8.4 - Neurosymbolic Urban Mobility System", "#    Version 1.8.5 - Neurosymbolic Urban Mobility System")
e.rep("#    MLO v1.9.0  ← (imported by) REO v1.8.4", "#    MLO v1.9.0  ← (imported by) REO v1.8.5")
e.rep("#    Change Log:\n", """#    Change Log:
#    - v1.8.5: 2026-11-30 (release set: UKO v15.8.1, TKO v8.5.3, MLO v1.9.0, REO v1.8.5, FKO v1.2.5). Approved by
#              Evangelos on 2026-11-30 (ontology audit relay, San Francisco incident mapping): nine curb and
#              right-of-way categories (NC_TRANSIT_LANE_BLOCKING, NC_INTERSECTION_BLOCKING, NC_OBSTRUCTING_TRAFFIC,
#              NC_SIDEWALK_PARKING, NC_CROSSWALK_BLOCKING, NC_ACCESSIBILITY_BLOCKING, NC_DRIVEWAY_BLOCKING,
#              NC_FIRE_ACCESS_BLOCKING, NC_POSTED_NO_PARKING) and one dangerous-driving category (NC_EVADING_POLICE);
#              NC_LOADING_ZONE_MISUSE gains a comment naming the zones it covers. Imports unchanged.
""", count=1)
e.rep("owl:versionIRI <urn:route-event-kg:1.8.4> ;\n    owl:priorVersion <urn:route-event-kg:1.8.3> ;",
      "owl:versionIRI <urn:route-event-kg:1.8.5> ;\n    owl:priorVersion <urn:route-event-kg:1.8.4> ;")
e.rep('dcterms:title "Route Event Ontology (REO) v1.8.4"@en ;', 'dcterms:title "Route Event Ontology (REO) v1.8.5"@en ;')
e.rep('rdfs:comment "v1.8.4 imports', 'rdfs:comment "v1.8.5 adds ten non-collision categories for the San Francisco incident counts. v1.8.4 imports')
old = 'reo:NC_LOADING_ZONE_MISUSE rdf:type owl:NamedIndividual, reo:CurbRightOfWayViolation ; rdfs:label "misuse of a loading zone"@en .'
e.rep(old, 'reo:NC_LOADING_ZONE_MISUSE rdf:type owl:NamedIndividual, reo:CurbRightOfWayViolation ; rdfs:label "misuse of a loading zone"@en ;\n'
      '    rdfs:comment "Covers commercial (yellow), passenger (white), truck, taxi-stand and short-term (green) zones."@en .\n'
      + "\n".join(line(n, "CurbRightOfWayViolation", l, c) for n, l, c in CURB))
old = 'reo:NC_SIDESHOW rdf:type owl:NamedIndividual, reo:DangerousDrivingCategory ; rdfs:label "sideshow or street takeover"@en .'
e.rep(old, old + "\n" + "\n".join(line(n, "DangerousDrivingCategory", l, c) for n, l, c in DANGER))
e.rep("#    END OF REO v1.8.4 ONTOLOGY", "#    END OF REO v1.8.5 ONTOLOGY")
e.write("reo_ontology_v1_8_5.ttl")
print("wrote reo_ontology_v1_8_5.ttl")
