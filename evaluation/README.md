# Offline calculations

Run `python -B reproduce.py` at repository root. The script writes unrounded numeric values where possible. For the manuscript presentation use one decimal for preference percentages, two for recall and exact-set percentages, and four for macro F1. The long-chain comparison in B.8 uses three decimal places. Calculate differences before rounding.

## Answer quality

Availability decides a pair with fewer than two answers. A sole available answer wins and two unavailable answers tie. With both available, map each display order to Full's perspective and retain a common decision or record a conflict. Unresolved comparisons have no score. For resolved comparisons the percentage is

```text
100 * (W + 0.5*T + 0.5*C) / (W + L + T + C)
```

In `preference_details.csv`, `low_pct` assigns every conflict to L and `high_pct` assigns every conflict to W. These are sensitivity bounds. The `both` subset excludes rule decisions and differs by comparator. No full-sample interval is applied to this subset.

## Set scoring and recall

Exact-set credit requires an eligible run and identical, nonempty sets. Per-question F1 is twice the intersection size divided by the sum of the set sizes. Failed, unparseable and empty outputs earn zero. Average over questions with equal weight. Use the separate outcome table to distinguish empty sets from other failures.

Coverage divides hits by the corresponding reference count for each question before averaging. Only nonempty reference sets contribute. All supplied reference denominators are positive. A path with one missing edge receives zero. Figure 4 groups by predefined depth. Table B.4 groups by reference structure. Seven questions move from three to two hops and eight move from three to four.

## Paired sampling

Each estimate uses a fresh Python `random.Random(2026)` stream or equivalent shared draws across columns. For each of 10,000 replicates sample with replacement within each source, in lexicographic source order. Preserve the observed stratum sizes (125 per source on the full sample). Resample a paired difference as one value. Interpolate linearly at positions `(N-1)*p` for p equal to 0.025 and 0.975.

| Statistic | Within-source order | Draw method |
|---|---|---|
| First six main comparisons and both ablations, overall quality | sample_order | repeated randrange |
| Guiding Graph, overall quality | sample_order | choices |
| Matched path, edge and any-hit differences | sample_order | choices |
| Post hoc plan and all-edge differences, complex subset intervals | sample_order within each subset | choices, reconstructed |
| Sensitivity check for all-question plan gains | lexicographic question ID | choices, reconstructed |

## Interpreting the intervals

The original post hoc program was unavailable. The paired data determine the point estimate. The finite simulation also depends on which rows occupy each position in a stratum. All matched-retrieval rows in `witness.csv` now preserve the same frozen order as the primary endpoint. The supplemental file `plan_interval_check.json` reports two row orders for this verification, the original release's ID order and the primary analysis's frozen order. The seed and number of draws are unchanged.

For plan feasibility, 11 of 125 BATMAN-TCM questions and 8 of 125 TCM-SD questions gained a binding. None lost one. Under source-stratified paired resampling, the total gain count therefore has the distribution of the sum of two independent binomial variables with parameters (125, 11/125) and (125, 8/125). Multiplying the count by 100/250 gives the difference in percentage points. The script convolves the two count distributions using integer weights, then takes the smallest count whose cumulative probability reaches each target percentile.

The exact conditional bootstrap percentiles are 4.40 and 11.20 percentage points. The frozen-order simulation gives the same limits. Sorting by ID gives 4.40 and 10.80. The probability of at most 27 gains is close to 0.975, so finite simulation can shift the endpoint by one question. These are checks of the empirical bootstrap distribution. They do not recover the original random draws or establish exact population coverage.

In `witness.csv`, `higher` counts A gains, `lower` counts B gains and `equal` counts unchanged questions. Binary metrics include counts and a descriptive two-sided exact McNemar p-value from discordant pairs. Rows defined by an observed gain are descriptive only. Do not use a test within such a subset to infer the presence of that gain. Blank interval cells indicate that no interval was computed for the row. The complex subset combines three query types. It differs from the 90 questions at reference hop count three. Gain sets in `witness_checks.json` overlap.

## MetaQA sensitivity analysis

The main calculation includes all 600 questions per method, with 200 at each depth. Scoring uses [set counts and original status labels](../results/metaqa_counts.csv). The evaluator joins [execution outcomes](../results/metaqa_outcomes.csv) by question ID and method for a separate breakdown. The archived label `pending` conveys different outcomes for different methods. It does not count unattempted questions.

The audit of the archived execution records identified the following outcomes.

| Method | Recorded outcomes that received zero for missing or empty predictions |
|---|---|
| NaiveRAG | 336 structured empty sets after one generation each. All retained the label `pending`. |
| SimGRAG | Five retrievals without a subgraph and three method errors after empty query graphs. Nine further records were complete with empty sets. |
| BYOKG-RAG | One output-format failure and two errors during crash recovery. |
| RippleRAG | Two incompatible anchors after planning. |

The evaluator checks each outcome against the method, archived label and prediction size before writing `metaqa_status.csv`. The seven outcomes are mutually exclusive. An empty prediction after generation counts once, even if its original status was `pending`. The diagnostic labels do not change any prediction, score or denominator.

The sensitivity analysis uses the intersection of valid nonempty outputs from all four methods. It contains 190 one-hop, 10 two-hop and 51 three-hop questions. Selection by answer availability favors one-hop questions, so this subset cannot replace the balanced comparison in Table III.
