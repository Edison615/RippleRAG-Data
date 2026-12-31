"""Supplementary checks, computed entirely from the released observations."""
import math
from collections import Counter
from statistics import mean

from .metrics import intervals, require, set_scores
from .tables import METHODS, index


def bootstrap_counts(groups):
    """Exact conditional bootstrap for paired differences in {0, 1}.

    Within each stratum the number of gains after resampling is binomial.
    Integer convolution avoids rounding at the 0.025 and 0.975 cutoffs.
    """
    mass = [1]
    for label in sorted(groups):
        vals = groups[label]
        require(vals and set(vals) <= {0, 1}, "This check requires no negative changes")
        n, g = len(vals), sum(vals)
        weights = [math.comb(n, k)*g**k*(n-g)**(n-k) for k in range(n+1)]
        nxt = [0]*(len(mass)+n)
        for i, a in enumerate(mass):
            for j, b in enumerate(weights):
                nxt[i+j] += a*b
        mass = nxt
    total = sum(mass)
    def inverse(per_mille):
        cum = 0
        for k, v in enumerate(mass):
            cum += v
            if 1000*cum >= total*per_mille:
                return k
        raise ValueError("CDF unavailable")
    limits = [inverse(q) for q in (25, 975)]
    return dict(gain_count_limits=limits,
                percentile_limits_pp=[100*k/(len(mass)-1) for k in limits],
                cdf_one_below_upper=sum(mass[:limits[-1]])/total,
                cdf_at_upper=sum(mass[:limits[-1]+1])/total)


def plan_check(root, meta, witness_table):
    data = index(root, "results/witness_pairs", "question_id")
    diff = {i: int(r["A_plan"])-int(r["B_plan"]) for i,r in data.items()}
    groups = {}
    for i,q in meta.items():
        groups.setdefault(q["source"], []).append(diff[i])
    row = next(r for r in witness_table if r["group"] == "all" and r["metric"] == "plan")
    ids = sorted(meta)
    ci = intervals([meta[i]["source"] for i in ids],
                   {"gain": [diff[i] for i in ids]}, "choices")["gain"]
    return dict(strata={s:dict(n=len(v),gains=sum(v)) for s,v in groups.items()},
                delta_pp=100*mean(diff.values()), seed=2026, draws=10000,
                sample_order_pp=[row["ci_low"],row["ci_high"]], id_order_pp=ci,
                exact_conditional_bootstrap=bootstrap_counts(groups))


def metaqa_audit(root):
    data = index(root, "results/metaqa_counts", "question_id", "method")
    records = {}
    for (i,m),r in data.items():
        counts = [int(r[k]) for k in ("prediction_count","gold_count","intersection_count")]
        es, f1 = set_scores(r["status"], *counts)
        records[i,m] = (r["status"] in ("answered","complete") and counts[0]>0, es, f1)
    ids = list(index(root, "data/metaqa/selected_ids", "question_id"))
    common = [i for i in ids if all(records[i,m][0] for m in METHODS)]
    out = []
    for m in METHODS:
        for subset, items in [("all",ids),("all_four_valid_nonempty",common)]:
            require(items, "No common sample")
            n = len(items)
            status = Counter(data[i,m]["status"] for i in items)
            hops = Counter(data[i,m]["hop"] for i in items)
            correct = sum(records[i,m][1] for i in items)
            out.append(dict(method=m, subset=subset, n=n,
                            one_hop=hops["1"], two_hop=hops["2"], three_hop=hops["3"],
                            archived_pending=status["pending"],
                            valid_nonempty=sum(records[i,m][0] for i in items), exact=correct,
                            es_pct=100*correct/n, macro_f1=mean(records[i,m][2] for i in items)))
    return out
