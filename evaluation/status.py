"""Join archived labels to the audited outcome of each MetaQA attempt."""
from collections import Counter
from .metrics import require, set_scores
from .tables import METHODS, index

OUTCOMES = ("valid_nonempty", "empty_after_generation", "no_retrieved_subgraph",
            "query_error", "invalid_answer_format", "recovery_error", "incompatible_anchor")

# The archive used the same label for different outcomes across methods.
# Never infer the outcome from a zero prediction count alone.
STATUS_MAP = {
    "NaiveRAG": {"valid_nonempty": "complete", "empty_after_generation": "pending"},
    "SimGRAG": {"valid_nonempty": "complete", "empty_after_generation": "complete",
                "no_retrieved_subgraph": "pending", "query_error": "pending"},
    "BYOKG-RAG": {"valid_nonempty": "answered", "invalid_answer_format": "invalid_answer_format",
                  "recovery_error": "case_error"},
    "RippleRAG": {"valid_nonempty": "complete", "incompatible_anchor": "pending"},
}


def status_breakdown(root):
    ids = index(root, "data/metaqa/selected_ids", "question_id")
    data = index(root, "results/metaqa_counts", "question_id", "method")
    outcomes = index(root, "results/metaqa_outcomes", "question_id", "method")
    expected = {(i, m) for i in ids for m in METHODS}
    require(len(ids) == 600 and set(data) == set(outcomes) == expected, "MetaQA status inventory")
    counts = Counter()
    for key, row in data.items():
        qid, method = key
        hop = row["hop"]
        require(hop == ids[qid]["hop"] and hop in {"1", "2", "3"}, "MetaQA hop mismatch")
        require(set(outcomes[key]) == {"question_id", "method", "outcome", "attempted",
                                      "generation_completed"}, "Unexpected outcome fields")
        label, category = row["status"], outcomes[key]["outcome"]
        require(STATUS_MAP[method].get(category) == label, "Status/outcome mismatch for " + qid)
        p = int(row["prediction_count"])
        set_scores(label, p, int(row["gold_count"]), int(row["intersection_count"]))
        require((category == "valid_nonempty") == (p > 0), "Prediction/outcome mismatch for " + qid)
        attempted = outcomes[key]["attempted"]
        generated = outcomes[key]["generation_completed"]
        require(attempted == "1", "A recorded outcome requires an attempt for " + qid)
        require(generated == ("1" if method == "NaiveRAG" else ""),
                "Unexpected generation flag for " + qid)
        for depth in (hop, "all"):
            counts[method, depth, "attempted"] += int(attempted)
            if generated:
                counts[method, depth, "generation_completed"] += int(generated)
            counts[method, depth, category] += 1
            counts[method, depth, "archived_pending"] += int(label == "pending")

    results = []
    for method in METHODS:
        for hop in ("1", "2", "3", "all"):
            group = {k: counts[method, hop, k] for k in OUTCOMES}
            n = sum(group.values())
            require(n == (600 if hop == "all" else 200), "MetaQA denominator")
            attempted = counts[method, hop, "attempted"]
            # Generation completion is reported for the one-call baseline only.
            generated = counts[method, hop, "generation_completed"] if method == "NaiveRAG" else ""
            results.append(dict(method=method, hop=hop, n=n, attempted=attempted, not_executed=n-attempted,
                                generation_completed=generated, **group,
                                archived_pending=counts[method, hop, "archived_pending"],
                                zero_due_to_status_or_empty=n-group["valid_nonempty"]))
    return results
