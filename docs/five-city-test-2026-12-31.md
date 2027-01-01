# Five-city test of hypothesis 1: reading fixed in advance

Written December 31, 2026 (Pacific), before any crash model touched Sacramento, Fresno or Riverside. San Francisco and Oakland results were already known.
Code: 07-gkg-builder/transfer/units.py, transfer.py, transfer5.py, city_fp.py.

## Question A: does a crash model carry over from one city to another?

- Five cities give 20 source-to-target pairs; 18 of them are new.
- A pair passes if the source city's model has a lower error than the source city's simple crash rates, in the target city, with a 95% interval above zero.
- A target city counts only if its own model beats its own simple rates (interval above zero).
- **Yes** if at least 14 of the 18 new pairs pass. **No** if 9 or fewer pass. Anything between is **mixed**. If a target city does not count, the same shares apply to the pairs left (78% and 50%).
- The model settings (24) do not change.

## Question B: does a model carry over better between cities with similar fingerprints?

- Transfer loss of a pair: by how many percent the source model's error in the target city exceeds the error of the target city's own model. Each city pair gets the mean of its two directions, which gives 10 city pairs.
- Distance: each fingerprint value as a z-score over the five cities, root mean square difference within each factor, mean over the factors. Amounts with a long tail (population, land, jobs, income, lodging, bridges, tunnels, airport passengers) enter as logarithms. Values missing in any city, or equal in all, are left out for all.
- Test: Spearman correlation between distance and loss over the 10 pairs, against all 120 relabelings of the cities.
- **Support** if the correlation is positive with p at most 0.05. **Against** if the correlation is zero or negative. Otherwise **undecided: more cities needed**.
- Beside it, not deciding: the same test with geographic distance; without metro-wide values; without values that depend on the map release; with models that read only the street's own attributes; without each factor in turn; and, for each target, whether the source with the nearest fingerprint gave the best model.

## Limits known in advance

- Five cities are few. The test finds only a strong link; "undecided" is the likely outcome if the link is moderate.
- All five cities are in California, so the result says nothing about other states.
- San Francisco's graph uses the October release of Overture, the other four use December's. San Francisco's crash file was downloaded on November 10, the others on December 31.
- Riverside's OpenStreetMap extract is of November 1, 2026, the others' of October 21.
- The models read attributes computed from the graph, not the whole graph (approved as a first look, register v92).
