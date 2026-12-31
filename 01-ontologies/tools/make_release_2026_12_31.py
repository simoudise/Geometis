"""Coordinated release 2026-12-31: UKO 15.17.0, TKO 8.7.4, FKO 1.2.17, MLO 1.13.0, REO 1.9.0.

Source: docs/ontology-release-proposal-2026-12-31.md, approved by Evangelos on 2026-12-31 (register v87, DD and EE).
The release adds the 71 terms of 07-gkg-builder/spectra/nesy/rules/proposed_terms.ttl and changes no released term.
TKO and FKO only change their imports. The statements of each rule about crash type and lighting go into REO, because
REO imports MLO and MLO must not point back. Every edit is a checked replacement. Run from 01-ontologies/.
"""
import pathlib, re
src = open(pathlib.Path(__file__).with_name("make_release_2026_11_22b.py"), encoding="utf-8").read()
ns = {}
exec(src.split("\n# ---------------- UKO")[0], ns)
Edit = ns["Edit"]
SET = "release set: UKO v15.17.0, TKO v8.7.4, MLO v1.13.0, REO v1.9.0, FKO v1.2.17"
WHY = "docs/ontology-release-proposal-2026-12-31.md, approved by Evangelos on 2026-12-31 (register v87)"
NOTE = "Import alignment only; no term added or changed"

# The draft file, one statement per block.
text = pathlib.Path("../07-gkg-builder/spectra/nesy/rules/proposed_terms.ttl").read_text()
blocks, cur = [], []
for line in text.splitlines():
    if not cur and (not line.strip() or line.startswith(("#", "@prefix"))):
        continue
    cur.append(line)
    if line.endswith(" ."):
        blocks.append("\n".join(cur)); cur = []
assert not cur
new = {"uko": [], "reo": [], "mlo": []}
for b in blocks:
    p = b[:3]
    m = re.search(r" ; (reo:claimedCrashType .*?) \.$", b, re.S) if p == "mlo" else None
    if m:
        claims = m[1]                                    # crash type, then base case and lighting where they exist
        base = re.search(r' ; (mlo:baseCase "[^"]*")', claims)
        keep = claims.replace(base[0], "") if base else claims
        b = b[:m.start()] + (f" ; {base[1]}" if base else "") + " ."
        new["reo"].append(f"{b.split(' ')[0]} {keep} .")
    assert p != "mlo" or "reo:" not in b, b
    new[p].append(b)
count = lambda p: sum(b.startswith(p + ":") for b in new[p])
assert (count("uko"), count("reo"), count("mlo")) == (6, 27, 38), [(p, count(p)) for p in new]
LINE = "#" * 79


def release(old, out, name, o, n, imports, change, title, pre, prior, iri, terms=(), more=()):
    e = Edit(old)
    for a, b in more:
        e.rep(a, b)
    e.rep(f"#    Version {o} - ", f"#    Version {n} - ")
    e.rep("#    Change Log:\n", f"#    Change Log:\n#    - v{n}: Coordinated release 2026-12-31 ({SET}).\n#              {change}\n", count=1)
    e.rep(f"owl:versionIRI <{iri}:{o}> ;\n    owl:priorVersion <{iri}:{prior}> ;", f"owl:versionIRI <{iri}:{n}> ;\n    owl:priorVersion <{iri}:{o}> ;")
    for a, b in imports:
        e.rep(f"owl:imports <{a}> ;", f"owl:imports <{b}> ;")
    e.rep(title.format(o), title.format(n))
    e.rep(*pre)
    end = f"{LINE}\n#    END OF {name} v{o} ONTOLOGY"
    body = f"{LINE}\n#    REASONING RULES (release 2026-12-31)\n#    Source: {WHY}\n{LINE}\n" + "\n".join(terms) + "\n" if terms else ""
    if end not in e.s:                                   # some files frame the last line differently
        end = f"#    END OF {name} v{o} ONTOLOGY"
        assert not terms, name
    e.rep(end, body + end.replace(f"v{o}", f"v{n}"))
    e.write(out)


U, K, L, R, F = "urn:urban-kg", "urn:trip-kg", "urn:mobility-label-kg", "urn:route-event-kg", "urn:freight-kg"
uko, tko, fko, mlo = (f"{U}:15.16.1", f"{U}:15.17.0"), (f"{K}:8.7.3", f"{K}:8.7.4"), (f"{F}:1.2.16", f"{F}:1.2.17"), (f"{L}:1.12.0", f"{L}:1.13.0")
release("uko_ontology_v15_16_1.ttl", "uko_ontology_v15_17_0.ttl", "UKO", "15.16.1", "15.17.0", (),
        "Adds six attributes and relations that the reasoning rules read. No released term changes.", 'dcterms:title "Urban Knowledge Ontology (UKO) v{}"@en ;',
        ('rdfs:comment "Version 15.16.1 widens', 'rdfs:comment "Version 15.17.0 adds six terms that the reasoning rules read. Version 15.16.1 widens'), "15.16.0", U, new["uko"],
        (("Companion ontologies: TKO v8.7.3, MLO v1.12.0, REO v1.8.17, FKO v1.2.16 (coordinated release 2026-12-09).",
          "Companion ontologies: TKO v8.7.4, MLO v1.13.0, REO v1.9.0, FKO v1.2.17 (coordinated release 2026-12-31)."),))
release("tko_ontology_v8_7_3.ttl", "tko_ontology_v8_7_4.ttl", "TKO", "8.7.3", "8.7.4", (uko,), f"(1) Imports UKO v15.17.0. {NOTE}.",
        'dcterms:title "Trip Knowledge Ontology (TKO) v{} - Neurosymbolic Urban Mobility"@en ;',
        ('rdfs:comment "Version 8.7.3 imports', 'rdfs:comment "Version 8.7.4 imports UKO v15.17.0; no term changes. Version 8.7.3 imports'), "8.7.2", K)
release("fko_ontology_v1_2_16.ttl", "fko_ontology_v1_2_17.ttl", "FKO", "1.2.16", "1.2.17", (tko,), f"(1) Imports TKO v8.7.4. {NOTE}.",
        'dcterms:title "Freight Knowledge Ontology (FKO) v{}"@en ;',
        ('rdfs:comment "Version 1.2.16 —', 'rdfs:comment "Version 1.2.17 — coordinated-release import alignment (TKO v8.7.4, release set 2026-12-31); no term changes. Version 1.2.16 —'), "1.2.15", F, (),
        (("#    FKO imports TKO v8.7.3 because fko:hasFreightLoad has", "#    FKO imports TKO v8.7.4 because fko:hasFreightLoad has"),
         ("FKO imports TKO v8.7.3 because fko:hasFreightLoad has rdfs:domain", "FKO imports TKO v8.7.4 because fko:hasFreightLoad has rdfs:domain")))
release("mlo_ontology_v1_12_0.ttl", "mlo_ontology_v1_13_0.ttl", "MLO", "1.12.0", "1.13.0", (tko, uko, fko),
        "Adds the reasoning rules: the class of rules, its source classes, its attributes, and 26 rules. No released term changes. Imports UKO v15.17.0, TKO v8.7.4 and FKO v1.2.17.",
        'dcterms:title "Mobility Label Ontology (MLO) v{}"@en ;',
        ('rdfs:comment "Version 1.12.0 revises', 'rdfs:comment "Version 1.13.0 adds the reasoning rules, their source classes and their attributes. Version 1.12.0 revises'), "1.11.2", L, new["mlo"])
release("reo_ontology_v1_8_17.ttl", "reo_ontology_v1_9_0.ttl", "REO", "1.8.17", "1.9.0", (uko, tko, mlo),
        "Adds risk conditions, functional roles and the crash type and lighting that each reasoning rule claims. No released term changes. Imports UKO v15.17.0, TKO v8.7.4 and MLO v1.13.0.",
        'dcterms:title "Route Event Ontology (REO) v{}"@en ;',
        ('rdfs:comment "v1.8.17 imports', 'rdfs:comment "v1.9.0 adds the risk conditions, functional roles and claims of the reasoning rules. v1.8.17 imports'), "1.8.16", R, new["reo"],
        (("#    UKO v15.16.1 ← (imported by) REO v1.8.17\n#    TKO v8.7.3  ← (imported by) REO v1.8.17\n#    MLO v1.12.0 ← (imported by) REO v1.8.17",
          "#    UKO v15.17.0 ← (imported by) REO v1.9.0\n#    TKO v8.7.4  ← (imported by) REO v1.9.0\n#    MLO v1.13.0 ← (imported by) REO v1.9.0"),))
