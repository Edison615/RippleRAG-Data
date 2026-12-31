# Locating the MetaQA cohort

Use the vanilla test split from the [MetaQA authors' release](https://github.com/yuyuz/MetaQA/tree/b1e69733b9ff5e274c8f83cd32e75f030a7a112d). For each row of [selected_ids.csv](selected_ids.csv), open the corresponding hop's file and read the one-based line number. The ID format is `{hop}-test-{line_1based}`. Use `sample_order` to restore the archived order. The checksums below identify the original test files.

| File | SHA-256 |
|---|---|
| 1-hop/qa_test.txt | `c57e9c2c4c05e5eec4503460042c09bfa3e80ea1a5ecaf361c92dd81d6c7bece` |
| 2-hop/qa_test.txt | `b1c4f1ad77f34a27e0e5a13c08b436c6f4c9a49dccd8d43639a569ee5cd906a1` |
| 3-hop/qa_test.txt | `f4c2a801f864e80e809655a20b4b8c9904f4a2885a7f23850b2fabd8d38a6540` |

## Archived selection procedure

1. Start with 39,093 public question rows. Normalize each question with Unicode NFKC, case folding, whitespace splitting and joining by a single space. This normalization applies only to question selection.
2. The protocol used five exclusion lists and reports 960 IDs and 960 normalized strings as exclusion inputs. The reported eligible pool contained 38,252 rows. These counts imply a net removal of 841 test rows. The lists were unavailable, so the number of distinct matching rows could not be reconciled independently. Exclude a row when its ID or normalized text matches a list entry.
3. In hop order 1, 2, 3, sort each eligible pool by the ascending hexadecimal SHA-256 of UTF-8 `seed|id|normalized_question`, using literal vertical bars. Skip normalized questions already selected at any depth. Take the first 200 remaining at each depth.
4. Sort the combined selection by the ascending hexadecimal SHA-256 of UTF-8 `seed|order|id`, where `order` is literal. The fixed ranking seed was `www2027-disjoint-comparator600-20261017-v1`. This literal string is part of the archived sorting calculation. It conveys no publication status.

The selection program and its design were checked against the freeze manifest. All selected IDs, original lines, normalized uniqueness, gold sets and final ordering were checked during preparation. The five complete exclusion lists were unavailable. Consequently the final sample can be reconstructed from the index, while a fresh, independent selection from the entire pool cannot be verified. No replacement sample was drawn. Equal quotas support depth-balanced comparisons. They do not estimate the population distribution.
