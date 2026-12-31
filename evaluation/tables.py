"""Validate all joins and derive the tables independently of manuscript targets."""
import csv
import json
from collections import Counter
from statistics import mean

from .metrics import POINTS, intervals, macro, mcnemar, outcome, preference, require, set_scores

TYPES = ("direct_relation", "exact_set", "two_hop", "three_hop_chain",
         "multi_anchor_bridge", "conjunctive_branch", "dependent_multi_slot", "long_chain")
MAIN = ("NaiveRAG", "GraphRAG-local", "LightRAG", "ToG-2", "SimGRAG", "BYOKG-RAG", "Guiding Graph")
ABL = ("w/o EC", "w/o PC")
DIM = ("completeness", "faithfulness", "insightfulness", "overall_quality")
SOURCES = ("TCM-SD", "BATMAN-TCM 2.0")
METHODS = ("NaiveRAG", "SimGRAG", "BYOKG-RAG", "RippleRAG")
ARMS = ("w/o EC", "Full", "B", "A")


def index(root, name, *keys):
    rows = {}
    with (root / (name + ".csv")).open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            require(None not in r and None not in r.values(), name + " malformed row")
            key = tuple(r[k] for k in keys)
            require(all(key), name + " missing key")
            if len(key) == 1:
                key = key[0]
            require(key not in rows, name + " duplicate " + str(key))
            rows[key] = r
    return rows


def flag(v):
    require(v in ("0", "1"), "Expected 0 or 1")
    return int(v)


def questions(root):
    rows = index(root, "data/tcm/question_metadata", "question_id")
    require(len(rows) == 250, "TCM inventory")
    ids = sorted(rows, key=lambda i: int(rows[i]["sample_order"]))
    text = index(root, "data/tcm/questions", "question_id")
    require(set(text) == set(ids), "Question IDs differ from metadata")
    for qid, item in text.items():
        require(set(item) == {"question_id", "question"} and item["question"].strip(),
                "Invalid question fields for " + qid)
    groups = Counter()
    for rank, i in enumerate(ids, 1):
        q = rows[i]
        s, c = q["source"], q["category"]
        require(s in SOURCES and c in TYPES and int(q["sample_order"]) == rank, i)
        require(i.startswith("QA_TCM_" if s == SOURCES[0] else "QA_BATMAN_"), i)
        require(q["match_mode"] == ("exact_set" if c == "exact_set" else "required_subset"), i)
        require(all(1 <= int(q[k]) <= 5 for k in ("depth", "reference_hops")), i)
        require(int(q["slot_count"]) > 0 and 1 <= int(q["max_path_edges"]) <= int(q["reference_edges"])
                and int(q["reference_paths"]) > 0, i)
        groups[c, s] += 1
    table = []
    for c in (*TYPES, "Total"):
        counts = {s: sum(groups[k, s] for k in TYPES if c in (k, "Total")) for s in SOURCES}
        table.append(dict(category=c, **counts, n=sum(counts.values())))
    require(all(table[-1][s] == 125 for s in SOURCES), "Source strata")
    return {i: rows[i] for i in ids}, table


def comparisons(root, meta, names, filename, with_ci):
    rows = index(root, "results/" + filename, "question_id", "comparator", "dimension")
    require(len(rows) == len(meta)*len(names)*len(DIM), "Comparison coverage")
    result, details, vectors = [], [], {}
    for m in names:
        tally = Counter()
        for i, q in meta.items():
            states = set()
            for d in DIM:
                r = rows[i, m, d]
                f, b = flag(r["full_available"]), flag(r["other_available"])
                states.add((f, b))
                require(q["source"] == r["source"], i)
                require(r["decision"] == ("judge" if f and b else "rule"), i)
                z = outcome(f, b, r["full_first"], r["full_second"])
                require(z == r["outcome"] and flag(r["included"]) == int(z != "U"), i)
                require((float(r["score"]) if r["score"] else None) == POINTS[z], i)
                r["derived"] = z
            require(len(states) == 1, "Inconsistent availability " + i)
            tally[states.pop()] += 1
        summary = dict(comparator=m, both=tally[1, 1], full_only=tally[1, 0],
                       other_only=tally[0, 1], neither=tally[0, 0])
        for d in DIM:
            group = [rows[i, m, d] for i in meta]
            for label, part in [("all", group), ("both", [r for r in group if r["decision"] == "judge"])]:
                stats = preference([r["derived"] for r in part])
                details.append(dict(comparator=m, dimension=d, subset=label, **stats))
                summary[("" if label == "all" else "both_")+d] = stats["pct"]
            if d == DIM[-1]:
                vectors[m] = [POINTS[r["derived"]] for r in group]
        result.append(summary)
    if with_ci:
        for mode in ("randrange", "choices"):
            columns = {m: v for m, v in vectors.items() if (m == MAIN[-1]) == (mode == "choices")
                       and None not in v}
            if not columns:
                continue
            ci = intervals([q["source"] for q in meta.values()], columns, mode)
            for r in result:
                if r["comparator"] in ci:
                    r["ci_low"], r["ci_high"] = ci[r["comparator"]]
    return result, details


def metaqa(root):
    ids = index(root, "data/metaqa/selected_ids", "question_id")
    data = index(root, "results/metaqa_counts", "question_id", "method")
    require(len(ids) == 600 and len(data) == len(ids)*len(METHODS), "MetaQA inventory")
    require({int(q["sample_order"]) for q in ids.values()} == set(range(1, len(ids)+1)), "S6 order")
    for i, q in ids.items():
        h, line = int(q["hop"]), int(q["line_1based"])
        require(q["split"] == "test" and i == f"{h}-test-{line}" and line > 0, i)
        gold = set()
        for m in METHODS:
            r = data[i, m]
            require(r["hop"] == q["hop"], i)
            gold.add(int(r["gold_count"]))
            r["es"], r["f1"] = set_scores(r["status"], int(r["prediction_count"]),
                                          int(r["gold_count"]), int(r["intersection_count"]))
        require(len(gold) == 1, "Gold size mismatch " + i)
    out = []
    for m in METHODS:
        for h in ("1", "2", "3", "all"):
            group = [data[i, m] for i, q in ids.items() if h in ("all", q["hop"])]
            n = len(group)
            require(n == (600 if h == "all" else 200), "S6 hop count")
            exact = sum(r["es"] for r in group)
            out.append(dict(method=m, hop=h, n=n, exact=exact, es_pct=100*exact/n,
                            macro_f1=mean(r["f1"] for r in group),
                            valid_nonempty=sum(int(r["prediction_count"]) > 0 for r in group),
                            zero_due_to_status_or_empty=sum(int(r["prediction_count"]) == 0 for r in group)))
    return out


def coverage(root, meta):
    data = index(root, "results/evidence_coverage", "question_id", "variant")
    require(len(data) == len(meta)*len(ARMS), "Coverage inventory")
    for i, q in meta.items():
        for a in ARMS:
            r = data[i, a]
            e, ce, p, cp, total = [int(r[k]) for k in ("ref_edges", "covered_edges", "ref_paths",
                                                       "complete_paths", "total_edges")]
            require(e == int(q["reference_edges"]) and p == int(q["reference_paths"]), i)
            require(0 <= ce <= min(e, total) and total <= 180 and 0 <= cp <= p, i)
            require((ce == e) == (cp == p) and flag(r["any_path"]) == int(cp > 0), i)
            if int(q["max_path_edges"]) == 1:
                require(e == p and ce == cp, "Single-edge entries " + i)
            else:
                require(p == 1 and cp == int(ce == e), "Multi-edge path " + i)
            r.update(edge=ce/e, path=cp/p, hit=int(cp > 0), all_edges=int(ce == e))
    def row(a, group, depth):
        rs = [data[i, a] for i in group]
        ne, e = macro((int(r["covered_edges"]), int(r["ref_edges"])) for r in rs)
        np, p = macro((int(r["complete_paths"]), int(r["ref_paths"])) for r in rs)
        return dict(variant=a, level=depth, edge_n=ne, path_n=np, edge_pct=e, path_pct=p,
                    hits=sum(r["hit"] for r in rs), mean_edges=mean(int(r["total_edges"]) for r in rs))
    overall = [row(a, meta, "all") for a in ARMS]
    def levels(field):
        return [row(a, [i for i in meta if int(meta[i][field]) == k], k)
                for k in range(1, 6) for a in ARMS[:2]]
    return data, overall, levels("depth"), levels("reference_hops")


def witness(root, meta, evidence, with_ci):
    w = index(root, "results/witness_pairs", "question_id")
    require(w.keys() == meta.keys(), "Witness inventory")
    v = {}
    for i, q in meta.items():
        r = w[i]
        flag(r["full_reported_plan"])
        applicable = flag(r["reference_applicable"])
        require(applicable == (q["match_mode"] != "exact_set"), i)
        for a in ("B", "A"):
            e = evidence[i, a]
            x = lambda k: r[a+"_"+k]
            require(float(x("path")) == e["path"] and flag(x("all_edges")) == e["all_edges"], i)
            require(0 < int(x("nodes")) <= 80 and 0 <= int(x("visits")) <= 10000
                    and 0 < int(x("bytes")) <= 32768 and int(x("expansion_depth")) >= 0, i)
            require(not (flag(x("missing_local")) and flag(x("plan"))), i)
            t = {k: e[k] for k in ("path", "edge", "hit", "all_edges")}
            t["plan"] = flag(x("plan"))
            for k in ("strict", "answer_related"):
                require(bool(x(k)) == bool(applicable), "Inapplicable pattern " + i)
                t[k] = flag(x(k)) if applicable else None
            v[i, a] = t
    groups = dict(all=list(meta), multi_edge=[i for i in meta if int(meta[i]["max_path_edges"]) > 1],
                  complex=[i for i in meta if meta[i]["category"] in TYPES[4:7]])
    groups.update({t: [i for i in meta if meta[i]["category"] == t] for t in TYPES})
    gains = {k: [i for i in meta if v[i, "A"][k] == 1 and v[i, "B"][k] == 0]
             for k in ("plan", "strict", "answer_related")}
    groups["plan_gain"] = gains["plan"]
    groups["strict_gain"] = gains["strict"]
    summary = []
    for name, ids in groups.items():
        for k in ("path", "edge", "hit", "plan", "all_edges", "strict", "answer_related"):
            subset = [i for i in ids if v[i, "B"][k] is not None]
            if not subset:
                continue
            b, a = [[v[i, side][k] for i in subset] for side in ("B", "A")]
            diff = [x-y for x, y in zip(a, b)]
            up, down = sum(x > 0 for x in diff), sum(x < 0 for x in diff)
            binary = k not in ("path", "edge")
            lo = hi = ""
            if with_ci and ((name == "all" and k not in ("strict", "answer_related")) or
                            (name == "complex" and k in ("path", "plan"))):
                # All subsets preserve the frozen sample_order set in questions().
                # The ID-sorted sensitivity check is reported separately.
                order = subset
                lo, hi = intervals([meta[i]["source"] for i in order],
                                   {k: [v[i, "A"][k]-v[i, "B"][k] for i in order]}, "choices")[k]
            summary.append(dict(group=name, metric=k, n=len(a), B_pct=100*mean(b), A_pct=100*mean(a),
                                delta_pp=100*mean(diff), ci_low=lo, ci_high=hi,
                                higher=up, equal=len(a)-up-down, lower=down,
                                B_count=sum(b) if binary else "", A_count=sum(a) if binary else "",
                                both=(sum(a)-up) if binary else "",
                                neither=len(a)-sum(a)-down if binary else "",
                                exact_p=mcnemar(up, down) if binary else ""))
    extra = dict(plan_gain=gains["plan"], strict_gain=gains["strict"],
                 answer_related_gain=gains["answer_related"],
                 gain_no_local=sum(int(w[i]["B_missing_local"]) for i in gains["plan"]),
                 gain_full_reported=sum(flag(w[i]["full_reported_plan"]) for i in gains["plan"]),
                 gain_one=sum(w[i]["output_mode"] == "one" for i in gains["plan"]),
                 gain_stop=dict(Counter(w[i]["B_stop"] for i in gains["plan"])),
                 strict_in_plan=len(set(gains["strict"]) & set(gains["plan"])),
                 strict_dependent_unchanged=sum(meta[i]["category"] == TYPES[6] and
                    v[i, "A"]["path"] == v[i, "B"]["path"] for i in gains["strict"]),
                 complex_single=sum(meta[i]["max_path_edges"] == "1" for i in groups["complex"]),
                 B_level_two=sum(int(r["B_expansion_depth"]) >= 2 for r in w.values()))
    for side in "BA":
        extra[side] = {k: mean(int(r[side+"_"+k]) for r in w.values()) for k in ("nodes", "bytes", "visits")}
    return summary, extra


def graph(root):
    folder = "data/graph/"
    stats = json.loads((root / (folder+"statistics.json")).read_text(encoding="utf8"))
    nodes = index(root, folder+"entity_types", "entity_type")
    predicates = index(root, folder+"predicates", "predicate")
    patterns = index(root, folder+"schema_patterns", "source_type", "predicate", "target_type")
    counts = Counter()
    for (s, p, t), row in patterns.items():
        n = int(row["directed_triples"])
        require(s in nodes and t in nodes and p in predicates and n > 0, "Schema pattern")
        counts[p] += n
    require(dict(counts) == {p: int(r["directed_triples"]) for p, r in predicates.items()}, "Predicate totals")
    for r in nodes.values():
        require(0 <= int(r["participating_nodes"]) <= int(r["catalog_entries"]), "Catalog")
    computed = dict(entity_types=len(nodes), predicates=len(counts), schema_patterns=len(patterns),
                    directed_triples=sum(counts.values()),
                    catalog_entries=sum(int(r["catalog_entries"]) for r in nodes.values()),
                    participating_nodes=sum(int(r["participating_nodes"]) for r in nodes.values()))
    require(stats == computed, "Graph totals")
    return computed
