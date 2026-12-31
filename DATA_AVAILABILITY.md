# Data availability and scope of verification

This repository contains per-question observations and offline scoring code for RippleRAG. The records allow readers to recompute the reported preferences, set metrics, evidence coverage and paired counts. The code starts from recorded judgments, counts and indicators. It cannot regenerate answers, reconstruct the full graph or independently repeat the matching process.

## Experimental setup

The paper specifies `deepseek-v4-pro` for all LLM calls. As described in Section V-A4, RippleRAG used the same reasoning procedure and resource budgets for the TCM task and MetaQA.

The authors selected topics and wrote the TCM questions independently of MMTCM, drawing on TCM-SD and BATMAN-TCM 2.0. They mapped the designated reference evidence to MMTCM for evaluation. All methods in each comparison used the same task-specific graph. The authors kept the test sets separate from system development.

## What the files establish

- The [question file](data/tcm/questions.csv) contains all 250 original Chinese question texts. The metadata distinguish two measures of depth. The archived Full and ablation contexts match the frozen questions. A designated solution need not be the only valid answer.
- The main comparison uses the final Chinese adaptation of Guiding Graph and the original evidence display. The 96.4% overall preference belongs to Table II. The 97.0% figure in Table B.11 uses expanded citations and is outside this release.
- Standard expansion (B) and witness-enabled expansion (A) both omit generation. A and Full have equal per-question reference coverage, although their evidence sets differ on five questions. Their records remain separate.
- The MMTCM catalog contains 290,739 entries. Of those, 206,228 occur in at least one of the 2,819,976 retained directed triples. The tables reconcile type counts with graph totals.

## Provenance and limits

The 2,400 MetaQA observations contain set counts and archived status labels. The [outcomes](results/metaqa_outcomes.csv) summarize the execution records and distinguish empty answers from retrieval, planning and other errors. The [evaluation notes](evaluation/README.md#metaqa-sensitivity-analysis) explain how to interpret the counts. The release excludes the underlying answers, provider records and execution logs.

The [sampling record](data/metaqa/sampling.md) identifies the 600 selected rows. The historical exclusion inputs are unavailable. Incomplete or invalid runs and empty predictions receive zero on the full test set. The supplementary status analysis reports the effect of restricting the comparison to questions with valid, nonempty predictions from all four methods.

The original post hoc resampling program was unavailable. This release applies the primary analysis's frozen order consistently to all matched-retrieval statistics. For plan feasibility, it also supplies an ID-order sensitivity check and the exact percentiles of the conditional bootstrap distribution. The [calculation notes](evaluation/README.md) explain the difference between these checks.

## Coverage and exclusions

| Material | Public coverage |
|---|---|
| TCM questions and reference annotations | All 250 question IDs and texts are included, together with metadata and counts for 709 slots. Reference values, entity mappings, individual paths and independent constraints are excluded. |
| MetaQA source text, reference sets, model answers and movie facts | Test indices, statuses and set counts are available. Consult the original source for the benchmark. |
| MMTCM and evidence packages | Aggregate graph tables and question-level coverage counts are included. No entity table, raw relations or per-question subgraphs are distributed. |
| Query plans, prompts, engine and model traces | Offline verification starts with the recorded observations. It does not execute the inference pipeline or judge. |
| Binding verification | Readers can aggregate the flags and compare paired results. Independent constraint solving requires the underlying graph packages and plans. |

This material is intended for computational evaluation. It gives no clinical recommendations.
