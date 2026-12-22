"""Views for SPECTRA training on the full GKG, ported from Test 2 (09-demo/test2/train_spectra.py; v19 patch M1).

Each training step makes one of two kinds of positive pair, chosen with probability p_two_view:
- Two-view pair: two random views of the same entities. Each view drops whole relation keys (p_drop_rel), drops
  single edges (p_drop_edge) and masks feature groups (p_mask_group, each group of each type masked independently;
  the shape block counts as a group).
- Form-versus-function pair: no edge drops. View A keeps the form groups and masks the function groups; view B keeps
  the function groups and masks the form groups and the shape block.

feature_roles.json assigns every feature group of every node type to "form", "function" or "both" ("both" groups
stay visible in both views of a form-versus-function pair). The assignment for the full GKG is a draft until the
verification chat checks it (run plan item). roles_for(G) refuses to run if any group has no role.
"""
import json
import os

import numpy as np
import torch

CONFIG = {"p_two_view": 0.5, "p_mask_group": 0.2, "p_drop_rel": 0.2, "p_drop_edge": 0.1,
          "dm_k": 16, "dm_band_m": (50.0, 1000.0), "dup_cos": 0.995}

ROLES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feature_roles.json")


def roles_for(G, path=ROLES_FILE):
    """Role of every (type, group) of the loaded graph. A type entry may give "*" as the role for groups it does not
    list; a type may also be matched by a prefix entry ending in "*" (for example "value/*")."""
    spec = json.load(open(path))["roles"]
    out, missing = {}, []
    for t, sl in G.group_slices.items():
        ent = spec.get(t)
        if ent is None:
            ent = next((v for k, v in spec.items() if k.endswith("*") and t.startswith(k[:-1])), None)
        out[t] = {}
        for g in sl:
            if g == "shape":
                continue
            r = None if ent is None else ent.get(g, ent.get("*"))
            if r not in ("form", "function", "both"):
                missing.append(f"{t}.{g}")
            out[t][g] = r
    if missing:
        raise ValueError("feature groups without a form/function role: " + ", ".join(missing))
    return out


def mask_vectors(G, masked, device, dtype=torch.float32):
    """masked: type -> set of group names to hide. Returns type -> 0/1 vector over the type's full input."""
    out = {}
    for t, groups in masked.items():
        if not groups:
            continue
        v = torch.ones(G.in_dims[t], dtype=dtype)
        for g in groups:
            a, b = G.group_slices[t][g]
            v[a:b] = 0
        out[t] = v.to(device)
    return out


def random_mask(G, rng, p):
    """Two-view masking: every group of every type (shape block included) hidden independently with probability p.
    Types are visited in G.type_names order so a seed always gives the same masks."""
    return {t: {g for g in G.group_slices[t] if rng.random() < p} for t in G.type_names if t in G.group_slices}


CURB_REGULATION_TYPES = ("aux/curb_zone", "aux/curb_policy", "aux/curb_rule",
                         "aux/dc_curb_zone", "aux/dc_curb_policy", "aux/dc_curb_rule")


def drop_curb_regulations(roles):
    """H1's second removal test (docs/spectra-novelty-and-design-2026-12-12.md, H1): the curb regulations (curb zones
    with their policies and rules) leave the function view. Their groups get the role "dropped", which both views
    of a form-versus-function pair hide. Two-view pairs are unchanged."""
    return {t: ({g: "dropped" for g in gs} if t in CURB_REGULATION_TYPES else dict(gs)) for t, gs in roles.items()}


def ff_masks(G, roles):
    """Form-versus-function masks: view A hides function groups; view B hides form groups and the shape block.
    Groups with the role "dropped" are hidden in both views."""
    A = {t: {g for g, r in roles[t].items() if r in ("function", "dropped")} for t in roles}
    B = {t: {g for g, r in roles[t].items() if r in ("form", "dropped")} | {"shape"} for t in roles}
    return A, B


def coverage_report(G, roles):
    """Per type: input columns in form, function and both groups (for the run plan and the verification chat)."""
    rep = {}
    for t, sl in G.group_slices.items():
        c = {"form": 0, "function": 0, "both": 0, "shape": sl["shape"][1] - sl["shape"][0]}
        for g, r in roles[t].items():
            a, b = sl[g]
            c[r] += b - a
        rep[t] = c
    return rep
