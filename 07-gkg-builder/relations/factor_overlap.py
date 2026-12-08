"""Overlap among fingerprint components across San Francisco tracts (an analysis; nothing is stored in the graph).

python -m relations.factor_overlap      (from 07-gkg-builder/, on the Mac mini, through the job runner)

Source: docs/derived-attributes-design-2026-12-08.md, section 3.2, approved by Evangelos on December 8, 2026.
Inputs: the components of tract fingerprint sf-tract-v2 (the nine sf-tract-v1 components plus the factor 18
components that passed the coverage guard), and, for comparison only, the tract place statistics for jobs reachable
by car and by transit within 30 minutes (src stat:reach_city), which are not fingerprint components.
Method, fixed before any result was seen:
- Spearman rank correlations for all pairs, over tracts with complete values of the fingerprint components.
- Principal components of the rank-transformed fingerprint components (ranks standardized to mean 0, sd 1); the
  number of components needed to explain 90% of the variance.
- A pair with |rho| >= 0.8 is reported as overlapping; a component whose |rho| with every other fingerprint
  component is below 0.3 is reported as carrying independent information.
Limit: one city shows within-city variation only; whether a factor separates cities cannot be tested here.
Output: work/gkg-full/factor-overlap-<date>.json (aggregates over tracts only).
"""
import json, time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from relations.build import Q, log

TODAY = date.today().isoformat()
OUT = Path.home() / "Geometis-mini" / "work" / "gkg-full" / f"factor-overlap-{TODAY}.json"
HI, LO = 0.8, 0.3


def main():
    t0 = time.time()
    v = pd.DataFrame(Q("""select a.props->>'tract', v.variable, split_part(v.component, ' [', 1), v.value
                          from gkg.measured_value v join gkg.entity e on e.eid=v.eid and e.src='fp:factor_value_v2'
                          join gkg.entity f on f.eid=v.fingerprint_eid join gkg.aux_entity a on a.geofence_id=f.geofence_id and a.urn=f.urn"""),
                     columns=["geoid", "factor", "component", "value"])
    v["name"] = v.factor.str.replace("FACTOR_", "F") + " " + v.component
    wide = v.pivot_table(index="geoid", columns="name", values="value", aggfunc="first").astype(float)
    cmp_ = pd.DataFrame(Q("""select c.geoid, v.travel_mode, v.value from gkg.measured_value v join gkg.entity e on e.eid=v.eid and e.src='stat:reach_city'
                             join gkg.census_tract c on c.geofence_id='us-ca-san-francisco'
                             join gkg.entity t on t.geofence_id=c.geofence_id and t.urn=c.urn and t.eid=v.feature_eid"""),
                        columns=["geoid", "mode", "value"])
    cmp_w = cmp_.pivot_table(index="geoid", columns="mode", values="value", aggfunc="first").astype(float)
    cmp_w.columns = [f"comparison: jobs reachable in 30 min by {m.replace('MODE_', '').lower()}" for m in cmp_w.columns]
    comps = list(wide.columns)
    complete = wide.dropna()
    rho = complete.corr("spearman")
    allv = complete.join(cmp_w, how="left")
    rho_all = allv.corr("spearman")
    pairs = []
    for i, a in enumerate(comps):
        for b in comps[i + 1:]:
            r = float(rho.loc[a, b])
            if abs(r) >= HI:
                pairs.append(dict(a=a, b=b, rho=round(r, 3)))
    indep = [c for c in comps if (rho[c].drop(c).abs() < LO).all()]
    R = complete.rank()
    Z = ((R - R.mean()) / R.std(ddof=1)).values
    ev = np.sort(np.linalg.eigvalsh(np.cov(Z, rowvar=False)))[::-1]
    share = np.cumsum(ev) / ev.sum()
    n90 = int(np.searchsorted(share, 0.90) + 1)
    _, vecs = np.linalg.eigh(np.cov(Z, rowvar=False))
    vecs = vecs[:, ::-1]
    loadings = {f"PC{k + 1}": {c: round(float(vecs[j, k]), 3) for j, c in enumerate(comps) if abs(vecs[j, k]) >= 0.3} for k in range(min(n90, 6))}
    res = dict(tracts_with_fingerprint=len(wide), tracts_complete=len(complete), components=comps,
               missing_by_component={c: int(wide[c].isna().sum()) for c in comps},
               overlapping_pairs=pairs, independent_components=indep,
               max_abs_rho_per_component={c: round(float(rho[c].drop(c).abs().max()), 3) for c in comps},
               pca=dict(eigenvalue_share=[round(float(x), 3) for x in ev / ev.sum()], cumulative=[round(float(x), 3) for x in share],
                        components_for_90pct=n90, loadings_abs_ge_0_3=loadings),
               spearman=rho.round(3).to_dict(),
               comparison_vs_components={c: rho_all[c].drop(cmp_w.columns, errors="ignore").round(3).to_dict() for c in cmp_w.columns},
               seconds=round(time.time() - t0, 1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    log(step="factor_overlap", tracts_complete=len(complete), pairs=pairs, independent=indep, components_for_90pct=n90, out=str(OUT))


if __name__ == "__main__":
    main()
