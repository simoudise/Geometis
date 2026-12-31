# Rule Set Freeze (December 31, 2026)

INTERNAL. Build chat. The build chat froze the rule set on December 31, 2026, before any experiment and before any crash label of Step 0 was read (register v86, AA; v87, DD and EE). **No file below changes after this date without a new decision by Evangelos.**

**rule_set_sha256: c4689372f6f887ac2d3d315e030660409cacece11171d301c06a9694818e37bd**

To recompute it, take the SHA-256 of each file below, write one line "path:SHA-256" for each file in path order, end each line with a newline, and take the SHA-256 of that text. The folder is 07-gkg-builder/spectra/nesy/rules on branch gkg-full.

- **26 rule texts:** five codified (RC), six expert (RE) and 15 research (RR). The SPARQL files are the rule text.
- **Three SQL files** with the same logic, three rules.json files with the headers, and the source file of the 71 released terms.

| File | SHA-256 |
|---|---|
| RC-01.rq | aa4951927e67a93cae1546f48bf2e228b79dd735919113eefdcc7b768b0a516e |
| RC-02.rq | 79cd83533dc7a554dc84a348fa77d5b655b48bae8317ffafac05d5ccc4fc8e44 |
| RC-03.rq | e5c5c66434942ea995529f060adafca815f6ca496398aae996eff6b7b51eb47b |
| RC-04.rq | 82c08837482ac159fefd9b5e9ce09edf16db77cc4095d1a0ad6e6ad3cf2a539d |
| RC-05.rq | 9ae206d4f9d2358cd6381fd6c21823cf36b733cdfb3959020e968e8cbaffa4d2 |
| expert/RE-01.rq | f3ef3701ea3e4623fc0880aea32b530f6116bf7b2f025c3ba3ace023600552f9 |
| expert/RE-02.rq | ad37745e0d4674952950583e69adeeaa985c55429d938a5265dfc08cf7d83449 |
| expert/RE-03.rq | a7d7486a84d6c4b812364d18017d34f3187022179d287257ad386ff52ec297ef |
| expert/RE-04.rq | 285eb00c0c3052ad6f8fd551091e3a6b9b55e6112f41c86e9ee02c32a9caf795 |
| expert/RE-05.rq | a96bdf4ad9b4b92307fd2894b20c81c7eeac6f5d0a85e4be88341360b060eee6 |
| expert/RE-07.rq | 409a49e701163b2c1909894afcafc603798e6303d1527cf0e1fd98ffd0d9636b |
| expert/rules.json | 7e3edc6eaa6bf2d61603d56fa62c8d093af9082a14cf6007f1ee23cd5fd7c937 |
| proposed_terms.ttl | f8cfe062d1bf0f6e05ed3ab17208f9fe95d536b8842f27990b0a140f7b020ece |
| research/RR-01.rq | ce867e656ebef975b581f4a8e4b74efefbd1f9ce308b378014ca77528402125a |
| research/RR-01m.rq | 7e3e64c48baa06bc8e17209911b1642bcead6a6ab94b15cd0738a7dbf845f6bb |
| research/RR-02.rq | 1fe0ded9db63664d5a7f60389c60132a680ee30f763e188e0302c0e49a5a68a0 |
| research/RR-03.rq | 4e83b7b2a01af7d4553d9ceb6a77c4089bd9e587d8cd82aea8b216bfd92d82cf |
| research/RR-04.rq | eeb3a4650a83350168ec452a2cd7441f5b141182c4858c2bc5814ef7f3f3afe5 |
| research/RR-05.rq | 20d8f04fad3dc6732191c11d0047698f5c14dcc5b867762d8c87ce1ec087438d |
| research/RR-06.rq | 69f64a0cce7e5e783bbcbad1717bdd83bccdca808150cc8014b9022ee1b3927a |
| research/RR-06m.rq | d0c57eb0166a5ece91123e4dde8fe0d7770653f2016119ae9d6b0b2b90d53eb1 |
| research/RR-07.rq | c94bace00e352279dc83f4fa5f767d8605abda9f844493f664eb6289fd1a3b06 |
| research/RR-08.rq | 493a18d5625497cf1669abeec464a8d73ce02a90a27efa143fdb5534e80cec48 |
| research/RR-09.rq | 6c0e377759913e5423fbda70f436748a3cb2dbf9dd46bd93bd1a7693b2a8c7bd |
| research/RR-10.rq | 8aad263aaaf4a56dcf77f7fd9907d020c0e61a887319cf9c65b81b00c7d45f18 |
| research/RR-10m.rq | aec7cceae61ea33cc86979e67f9398da71c8aba6dc04f034ccdc76204f267442 |
| research/RR-11.rq | ad11d15aac27a6b28f810a9c359f494a525cfa4a657811621865a190ee5401e2 |
| research/RR-13.rq | 50971daa10aa7d3fddfae0c810da1d2af7b54e8f301a2e60c48cd8dbcbf8d995 |
| research/rules.json | e14fc11b4d0d90bdf5a0067e3919fbe44b744484a21fba7708acc2a185584d67 |
| rules.json | 886ade8537cfdde83ed284ba3dc87db9d0f36d340f8c553acaa79afc52ca4c8d |
| sql/codified.sql | 5b1f04448aa8aacd9b71738d8e4dab15d4be954036d0ab476814b06fc507c78f |
| sql/expert.sql | 7fe54445870f8ddb2852a382fc6943131ea3cf258414bad24c63767de11386b8 |
| sql/research.sql | 96edbdc6c905c66fe0d293b8eaca33a038dfed15ad6687e0ee2481469f925ac5 |

**The ontology release of the same day** (folder 01-ontologies):

| File | SHA-256 |
|---|---|
| uko_ontology_v15_17_0.ttl | 577dd83f9af434a1a0f557115708d69eab8bd22da1f519f4239885a183fd7233 |
| tko_ontology_v8_7_4.ttl | 36a582f95f36c7153e5263e968ae45fbb2cffd2c3901a4ebd16a4015f0dce1c5 |
| mlo_ontology_v1_13_0.ttl | 7cc69ce79419592322344a719c230f989d2622878d5296e7dd1dc8470b7c4921 |
| reo_ontology_v1_9_0.ttl | fae0b51a218404b4a265233b39be0c4ff9086d3ac45e5dcb896caddcb98090a6 |
| fko_ontology_v1_2_17.ttl | 16e757cd16dfd8d99e1c3cad048730dd37c2a13096721c43ac81a3eb8fc6282d |

## The Reasoned Label R5

After Evangelos answered questions FF and GG (register v88), the build chat froze the formula and the scripts of the reasoned label R5 on December 31, 2026, before any of these scripts read a crash label. The formula stands in docs/step0-specification-2026-12-31.md, sections 3 to 5.

| File | SHA-256 |
|---|---|
| 07-gkg-builder/spectra/nesy/step0/labels_by_type.py | 5f14e9f2602388e9d49320b6a2327cfeb8acb33a712f35d74f39b8378c07e86e |
| 07-gkg-builder/spectra/nesy/step0/r5_score.py | bfe133279e53439e2651461a40d53a4a3ad64900b3d8316a6e5d6d5234d50088 |
| 07-gkg-builder/spectra/nesy/step0/r5_units.py | 979b5e1d0e3f64aacad5519f274f3836e0785330786ddd1f831f7474f3f6168c |
| 07-gkg-builder/spectra/nesy/step0/test_step0.py | aed7fc846bbda164fa93f470f63689ddd68052fc22a3d9899289012a4fcc6673 |
| 07-gkg-builder/spectra/nesy/step0/twins_check.py | ee4933a52ee5284e956e444abfedda026f96647765f71157c642729a41c28e30 |
| 07-gkg-builder/spectra/train/eval_t1.py | f3dd68749fba74064d06afb4d1558f9d9060a9d4524298aa52eccd86daff4be9 |

---
*Synapse Partners, LLC — Confidential and Proprietary*
