# Five-city test of hypothesis 1: reading fixed in advance

Written December 31, 2026 (Pacific), before any crash model touched Sacramento, Fresno or Riverside. San Francisco and Oakland results were already known.
Code: 07-gkg-builder/transfer/units.py, transfer.py, transfer5.py, city_fp.py.

A devil's-advocate agent reviewed the first draft; the changes below were made before any crash model touched the three new cities.

## Question A: does a crash model carry over from one city to another?

- Five cities give 20 source-to-target pairs; 18 of them are new.
- A pair passes if the source city's model has a lower error than the source city's simple crash rates, in the target city, with a 95% interval above zero.
- A target city counts only if its own model beats its own simple rates (interval above zero).
- 18 pairs: **yes** at 14 or more, **no** at 9 or fewer, **mixed** between. With fewer pairs: yes at 7/9 of them rounded up, no at half rounded down. The code counts.
- "Yes" means: a model ranks another city's streets better than transferred simple rates do. It does not predict the number of crashes, because scores are scaled to the target's crash total. The pairs share cities, so 14 of 18 is a convention, not a significance test. The report also counts the pairs that beat the target's own simple rates.
- The model settings (24) do not change.

## Question B: does a model carry over better between cities with similar fingerprints?

- Transfer loss of a pair: by how many percent the source model's error in the target city exceeds the error of the target city's own model. A target that does not count in A does not count here either.
- Distance: each fingerprint value as a z-score over the five cities, root mean square difference within each factor, mean over the factors. Population, land, jobs within reach, income, lodging, bridges and airport passengers enter as logarithms. Values missing in any city, or equal in all, are left out for all; if a whole factor is lost, the run stops until the loss is accepted in writing.
- Deciding test: for each target city, distance and loss of its sources, each minus the target's mean (is the more similar source the better one?); Spearman correlation over the 20 directed pairs, against all 120 relabelings of the cities.
- **Support:** p at most 0.05. If geographic distance correlates as strongly, the report adds "not separable from geographic closeness".
- **No sign of a link in five cities:** correlation zero or negative. This does not disprove the hypothesis, because it happens by chance in half of all cases without a link.
- **Undecided:** anything else, or fewer than four cities that count.
- Beside it, not deciding: the mean of both directions per city pair; geographic distance; all values weighted equally; without metro-wide values; without values that depend on the map release; the four cities with the December release only; models that read only the street's own attributes; without each factor in turn; whether the source with the nearest fingerprint gave the best model.

## Limits known in advance

- Five cities are few. The test finds only a strong link; "undecided" is a likely outcome if the link is moderate.
- All five cities are in California, so the result says nothing about other states.
- San Francisco's graph uses the October release of Overture, the other four use December's. San Francisco's crash file was downloaded on November 10, the others on December 31.
- Riverside's OpenStreetMap extract is of November 1, 2026, the others' of October 21.
- The models read attributes computed from the graph, not the whole graph (approved as a first look, register v92).
