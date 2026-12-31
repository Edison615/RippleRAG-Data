# RippleRAG | Offline result verification

Companion data and offline evaluation scripts for *RippleRAG: Evidence-Constrained Retrieval and Provenance-Controlled Reasoning for Complex Question Answering in Modern TCM Research*.

This repository lets readers trace reported statistics to individual questions. It includes the [250 original Chinese questions](data/tcm/questions.csv), comparison labels, counts, indicators and a Python evaluator. All calculations run locally. No model account, network access, original project or graph database is required.

The [data availability statement](DATA_AVAILABILITY.md) describes the experimental setup, the data included in this release and the results readers can recompute. See the [calculation notes](evaluation/README.md) for the MetaQA completion analysis and the plan-feasibility interval.

## Run

Use Python 3.11 or later with the standard library. Run these commands in the directory containing this file.

```sh
python -B -m unittest discover -s tests
python -B reproduce.py
```

The evaluator checks the SHA-256 manifest, validates the joins, recomputes the statistics and writes UTF-8 files under `reproduced/`. To choose a separate directory, run `python -B reproduce.py --output my_results`. Reusing an output directory replaces the generated files of the same names. The tests include manuscript targets. The evaluator reads its observations from `data/` and `results/` and never imports the tests.

| Paper location | Released observations | Generated files |
|---|---|---|
| Table I | 250 TCM questions and IDs, sources, types, slot counts and two depth measures | `table_1.csv` |
| Table II and B.1 | 1,750 Full–baseline pairs in four dimensions, including availability rules | `table_2.csv`, `preference_details.csv` |
| Table III | 600 MetaQA test IDs and 2,400 method-level set counts | `table_3.csv` |
| Figure 3 and B.2 | 500 Full–ablation pairs in four dimensions | `figure_3.csv`, `preference_details.csv` |
| Figure 4 and B.3–B.4 | 1,000 question–configuration coverage records | `figure_4.csv`, `coverage.csv`, `table_b4.csv` |
| Matched retrieval, B.8–B.9 | 250 paired observations with reference applicability and feasibility flags | `witness.csv`, `witness_checks.json` |
| Additional checks | MetaQA status by depth, common-subset analysis and plan-feasibility intervals | `metaqa_status.csv`, `metaqa_sensitivity.csv`, `plan_interval_check.json` |
| MMTCM scale | Catalog, incident nodes, predicate and typed edge counts | `graph.json` |

## Reading the results

Table III scores all 600 MetaQA questions for each method, including 200 at each depth. NaiveRAG completed one generation call for every question. It returned 264 nonempty answer sets and 336 empty sets (0 one-hop, 190 two-hop and 146 three-hop). Empty sets receive zero for both metrics.

The [archived counts](results/metaqa_counts.csv) retain the original status labels. The [outcome file](results/metaqa_outcomes.csv) records what happened for each method and question. In particular, all 336 NaiveRAG rows labeled `pending` have the outcome `empty_after_generation`. No questions were skipped. The evaluator joins the two files by `question_id` and `method`.

The four methods returned valid nonempty sets on 251 common questions, including 190 one-hop questions. This selected subset is reported separately as a sensitivity check. See the [status definitions](evaluation/README.md).

A TCM preference of 50% is neutral. Each pair contributes at most one point per dimension after combining both presentations. Overall quality is a separate judgment. A preference score is not an accuracy estimate. For example, the SimGRAG comparison has 250 pairs, of which 133 have two available answers. The two denominators answer different questions.

For the evidence comparison, read the columns from B (ordinary multi-hop expansion) to A (witness-enabled expansion). The difference is A minus B. Both omit answer generation. A gain in feasible bindings therefore describes the evidence packages alone.

See the [data dictionary](DATA_DICTIONARY.md), [sampling record](data/metaqa/sampling.md), [evaluation notes](evaluation/README.md) and [upstream resources](THIRD_PARTY_NOTICES.md). Join the Chinese questions to the metadata and results by `question_id`. The release excludes reference answer values, individual reference paths, graph instances and the inference engine.
