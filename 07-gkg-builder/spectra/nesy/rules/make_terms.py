"""Rewrites the rule individuals and the research terms at the end of proposed_terms.ttl from the three rules.json files. Run from the folder nesy."""
import json
from pathlib import Path
p = Path("rules/proposed_terms.ttl")
keep = [l for l in p.read_text().split("\n# RESEARCH RULES")[0].split("\n# RULES, written by")[0].splitlines() if not l.startswith(("mlo:RC-", "mlo:RE-"))]
q = lambda t: '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'
t = """
# RESEARCH RULES (docs/rule-set-research-2026-12-31.md). NOT YET ACCEPTED by Evangelos.
uko:speedLimitSource a owl:DatatypeProperty ; rdfs:domain uko:Road ; rdfs:range xsd:string ; rdfs:label "speed limit source"@en ;
    rdfs:comment "Where the speed limit value comes from: posted (a map tag), statutory (set by law for the road class), class_median (the median of the road class, used where no limit is known), or none."@en .
uko:residentsPerSquareMile a owl:DatatypeProperty ; rdfs:domain uko:CensusTract ; rdfs:range xsd:decimal ; rdfs:label "residents per square mile"@en ;
    rdfs:comment "Computed. The tract's population divided by its area, which may include water."@en .
mlo:baseCase a owl:DatatypeProperty ; rdfs:domain mlo:ReasoningRule ; rdfs:range xsd:string ; rdfs:label "base case"@en ;
    rdfs:comment "The condition against which the rule's value compares crashes or injured people. A value of 1.51 means 1.51 times as many as in the base case."@en .
mlo:claimedLighting a owl:ObjectProperty ; rdfs:domain mlo:ReasoningRule ; rdfs:range reo:LightingCondition ; rdfs:label "claimed lighting"@en ;
    rdfs:comment "The light in which the crashes that the rule speaks of happen. Two or more values mean any one of them. A rule without this property speaks of crashes in any light."@en .
"""
R = json.loads(Path("rules/research/rules.json").read_text()); seen = {}
for r in R: seen.setdefault(r["writes"].split("reo:RC_")[1].split(",")[0], r["condition_label"])
t += "".join(f'reo:RC_{c} a owl:NamedIndividual, reo:RiskCondition ; rdfs:label "{l}"@en .\n' for c, l in seen.items())
t += "\n# RULES, written by rules/make_terms.py from the three rules.json files.\n"
for src, cls in (("rules/rules.json", "CODIFIED"), ("rules/expert/rules.json", "EXPERT_DEFINED"), ("rules/research/rules.json", "CODIFIED")):
    for r in json.loads(Path(src).read_text()):
        i = r["id"]; d = r.get("claimed_direction") or r.get("direction"); risk = r.get("risk_type") or r.get("risk")
        miss = str(r.get("fires_on_missing_data") or r.get("fires_on_missing")).startswith("yes")
        t += f'mlo:{i} a owl:NamedIndividual, mlo:ReasoningRule ; rdfs:label {q(r["title"])}@en ; mlo:ruleSourceClass mlo:RULE_{cls} ; mlo:ruleVersion "1.0" ;\n    mlo:ruleSourceCitation {q(r["source"])} ;\n    mlo:firesOnMissingData {str(miss).lower()} ; mlo:claimedDirection "{d}"'
        if d != "none": t += " ; mlo:claimedCrashType reo:CTG_" + ("CYCLIST" if "cycl" in risk else "PEDESTRIAN")
        if r.get("base_case"): t += f' ; mlo:baseCase {q(r["base_case"])}'
        if "dark" in risk: t += " ; mlo:claimedLighting reo:LIGHTING_DARK_STREET_LIGHTS, reo:LIGHTING_DARK_NO_LIGHTS"
        t += " .\n"
p.write_text("\n".join(keep).rstrip() + "\n" + t)
