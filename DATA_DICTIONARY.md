# Data dictionary

All CSV files use UTF-8, comma separation and a header. IDs are strings. A binary indicator is 1 for true and 0 for false. Empty cells denote inapplicability or an unavailable statistic as specified below. Percentages use the 0–100 scale. Ratios, scores and F1 use the 0–1 scale.

## Question metadata

### [`data/tcm/questions.csv`](data/tcm/questions.csv)

One record per question. `question_id` is the join key. `question` is the verbatim Chinese text used in evaluation, including technical names, spelling and punctuation. Each of the two source groups contributes 125 questions. Source labels identify the basis for topic selection. The wording describes knowledge graph queries and does not provide medical advice. The file contains no separate answer or evidence fields.

### `data/tcm/question_metadata.csv`

One row per `question_id`. Join all TCM tables on this ID. Never join by row position.

| Column | Meaning |
|---|---|
| `source` | TCM-SD or BATMAN-TCM 2.0. The latter normalizes the historical label BATMAN2.0. |
| `category` | One of the eight structural categories below. |
| `depth` | Predefined reasoning depth used in Figure 4. |
| `reference_hops` | Hop count recorded for the reference derivation, used in Table B.4. Neither depth field measures actual exploration. |
| `match_mode` | `exact_set` calls for all members. `required_subset` specifies required content. |
| `slot_count` | Number of reference slots. A single slot may contain several entities. |
| `reference_edges`, `reference_paths` | Distinct directed edges and designated path entries, respectively. |
| `max_path_edges` | Maximum edge count within one path entry. A complex question may have only single-edge entries. |
| `sample_order` | One-based order shared by the frozen comparisons and the primary retrieval analysis. |

| Category | Paper label |
|---|---|
| direct_relation | Direct relation |
| exact_set | Exact set |
| two_hop | Two-hop relation |
| three_hop_chain | Three-hop chain |
| multi_anchor_bridge | Multi-anchor join |
| conjunctive_branch | Conjunctive branches |
| dependent_multi_slot | Dependent multi-slot |
| long_chain | Long chain |

### `data/metaqa/selected_ids.csv` and `results/metaqa_counts.csv`

The index has one row per `question_id`. The original vanilla `split`, integer `hop` and `line_1based` identify a source row. `sample_order` gives the one-based final shuffled position. The results key is (`question_id`, `method`). The repeated `hop` must match the index.

`prediction_count` and `gold_count` are set cardinalities. `intersection_count` is the number of identical entity names in both. Original case, spelling and identity by name are preserved. A missing prediction has zero count. `status` retains the historical label. Only `complete` and `answered` with nonempty predictions can earn credit. `pending`, `invalid_answer_format` and `case_error` remain in all denominators. A completed run can return the empty set.

### [`results/metaqa_outcomes.csv`](results/metaqa_outcomes.csv)

One row per (`question_id`, `method`), joined to the counts by both fields. `attempted` records whether processing began. All 2,400 records show an attempt. An attempt can end before an answer is generated. `generation_completed` records the completion of the single NaiveRAG generation call. It is 1 for all 600 NaiveRAG questions, including empty sets. This field is blank for the other methods because their stages differ. A blank never denotes a failed call.

Each row has one `outcome` derived from execution records.

| Outcome | Interpretation |
|---|---|
| `valid_nonempty` | A nonempty, scorable prediction. It may be incorrect. |
| `empty_after_generation` | Generation returned an empty set. NaiveRAG stored `pending` for these rows and SimGRAG stored `complete`. |
| `no_retrieved_subgraph` | SimGRAG found no candidate subgraph. |
| `query_error` | SimGRAG encountered a query-processing error following an empty rewrite graph. |
| `invalid_answer_format` | The BYOKG-RAG response could not be parsed. |
| `recovery_error` | BYOKG-RAG encountered an execution error during recovery. |
| `incompatible_anchor` | The first planned relation was incompatible with the anchor entity in RippleRAG. |

## Preference judgments

The key is (`question_id`, `comparator`, `dimension`). Each pair appears four times, once per independent dimension. `source` is the stratum. The comparator is an external baseline or an ablated system. `full_available` and `other_available` follow the archived success and nonempty-answer flags. An explicit insufficient-evidence answer may qualify.

| Column | Meaning |
|---|---|
| `decision` | `judge` for a two-order comparison or `rule` for an availability decision. |
| `full_first`, `full_second` | Anonymous positions A/B or a tie (Tie or T). In the first column A denotes Full. In the second B denotes Full. Both cells are blank for rule decisions. |
| `dimension` | completeness, faithfulness, insightfulness or overall_quality. The last is directly judged. |
| `outcome` | W, L, T, C or U from Full's perspective. C means disagreement after mapping. U means unresolved after retries. |
| `score`, `included` | W earns 1, L earns 0, T and C earn 0.5. U has no score and is excluded. |

## Evidence and matched retrieval

### `results/evidence_coverage.csv`

The key is (`question_id`, `variant`). `total_edges` counts unique directed evidence triples. `covered_edges` of `ref_edges` are present. `complete_paths` of `ref_paths` have all edges present. `any_path` marks at least one complete entry. Counts use native (source ID, predicate, target ID) triples.

| Variant | Configuration |
|---|---|
| Full | Actual full input, including conditional chain supplementation where applicable |
| w/o EC | One-hop replacement under the same node and edge budgets |
| B | Ordinary multi-hop expansion without the witness mechanism |
| A | Multi-hop expansion with preliminary witness search, joint admission and edge protection |

The w/o PC comparison returns the initial draft shared with Full. It has no distinct evidence row. A and B both disable conditional chain supplementation and skip answer generation and PC.

### `results/witness_pairs.csv`

One row per `question_id`. `output_mode` is the plan request (one tuple or enumeration). `reference_applicable` is zero for the 15 exact-set questions. `full_reported_plan` records feasibility on the evidence actually reported by Full. All fields below have separate `B_` and `A_` prefixes.

| Suffix | Meaning |
|---|---|
| plan | A single binding satisfies every mandatory plan constraint, with types, candidate domains and explicit inequalities. |
| strict | The independent reference pattern admits a binding. Nonanswer IDs remain fixed. Answer entities may vary within type. Distinct reference nodes stay distinct. |
| answer_related | The reference check keeps only relations incident to an answer variable. This can omit a known premise. Like strict, it is blank when inapplicable. |
| all_edges | Every designated directed edge is present exactly. |
| missing_local | At least one individual plan constraint has no eligible edge before enforcing shared bindings. |
| path | Per-question complete-path recall. Cross-checked against the integer counts. |
| nodes, visits, bytes | Final node count, full-graph edge visits and serialized preparation-message bytes. |
| stop, expansion_depth | Recorded stopping reason and ordinary expansion depth. |

## Graph statistics

`data/graph/entity_types.csv` is keyed by `entity_type`. `catalog_entries` counts distinct catalog IDs and `participating_nodes` counts those occurring at either endpoint. `predicates.csv` groups by native `predicate`. `schema_patterns.csv` groups by (`source_type`, `predicate`, `target_type`). Each `directed_triples` count uses triples deduplicated by the full directed key. `statistics.json` supplies totals for consistency checks.

## Additional output fields

`table_3.csv` provides exact matches, ES, macro F1, and counts of valid nonempty predictions and cases scored zero because of an empty or unavailable answer. Both metrics use the full group size `n`.

`metaqa_status.csv` aggregates the seven outcome categories by method and hop, with an overall row for each method. Those seven columns sum to `n`. The remaining columns are overlapping summaries. `not_executed` equals `n` minus `attempted`. `archived_pending` counts the original label regardless of the outcome. `zero_due_to_status_or_empty` is `n` minus `valid_nonempty`. It excludes valid predictions that scored zero because they were wrong.

`metaqa_sensitivity.csv` compares all 600 questions with the subset for which all four methods returned valid nonempty predictions. `archived_pending` retains the same meaning as in the status table.

`plan_interval_check.json` reports the simulated 95% interval under each order, the source-specific gain counts and the exact conditional bootstrap percentiles. The suffix `_pp` denotes percentage points. CDF entries are probabilities on the 0–1 scale.
