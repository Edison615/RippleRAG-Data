"""Statistics on positions, directed evidence and entity counts. No I/O."""
import math
import random
from collections import Counter
from statistics import mean


def require(ok, message):
    if not ok:
        raise ValueError(message)


def outcome(full, other, first, second):
    """A and B denote display positions. Full is A first and B second."""
    if not (full and other):
        require(not first and not second, "A rule pair cannot carry model verdicts")
        return "W" if full else ("L" if other else "T")
    labels = {"A": "W", "B": "L", "Tie": "T", "T": "T", "U": "U"}
    require(first in labels and second in labels, "Bad verdict")
    x = labels[first]
    y = {"W": "L", "L": "W", "T": "T", "U": "U"}[labels[second]]
    if "U" in (x, y):
        return "U"
    return x if x == y else "C"


POINTS = {"W": 1.0, "L": 0.0, "T": 0.5, "C": 0.5, "U": None}


def preference(values):
    counts = Counter(values)
    require(set(counts) <= set(POINTS), "Unexpected outcome")
    n = len(values) - counts["U"]
    result = {v: counts[v] for v in POINTS}
    result["n"] = n
    for name, weight in (("pct", .5), ("low_pct", 0), ("high_pct", 1)):
        result[name] = (100 * (counts["W"] + .5*counts["T"] +
                               weight*counts["C"]) / n if n else None)
    return result


def set_scores(status, p, g, k):
    require(status in {"answered", "complete", "pending", "case_error", "invalid_answer_format"},
            "Unknown completion status")
    require(g > 0 and p >= 0 and 0 <= k <= min(g, p), "Invalid set counts")
    if status not in {"answered", "complete"} or not p:
        return 0, 0.0
    return int(k == g == p), 2*k/(p+g)


def path_counts(paths, observed):
    """Utility for callers with native triples. Each path is a separate entry."""
    evidence = set(map(tuple, observed))
    entries = [set(map(tuple, path)) for path in paths]
    require(all(entries), "Empty reference entry")
    edges = set().union(*entries)
    return len(edges), len(edges & evidence), len(entries), sum(p <= evidence for p in entries)


def macro(pairs):
    scores = []
    for hit, total in pairs:
        require(0 <= hit <= total, "Invalid coverage")
        if total:
            scores.append(hit/total)
    return len(scores), 100*mean(scores) if scores else None


def percentile(ordered, p):
    at = (len(ordered)-1)*p
    i = int(at)
    return ordered[i] + (at-i)*(ordered[math.ceil(at)]-ordered[i])


def intervals(sources, columns, mode, repeats=10000):
    """Each column holds per-question values or paired differences in unit scale."""
    require(mode in {"choices", "randrange"} and sources and repeats > 0, "Bootstrap input")
    require(all(len(v) == len(sources) for v in columns.values()), "Column length")
    rng = random.Random(2026)
    strata = [[i for i, label in enumerate(sources) if label == s] for s in sorted(set(sources))]
    samples = {k: [] for k in columns}
    for _ in range(repeats):
        draw = []
        for group in strata:
            if mode == "choices":
                draw.extend(rng.choices(group, k=len(group)))
            else:
                draw.extend(group[rng.randrange(len(group))] for _ in group)
        for k, values in columns.items():
            samples[k].append(100*math.fsum(map(values.__getitem__, draw))/len(draw))
    for v in samples.values():
        v.sort()
    return {k: [percentile(v, p) for p in (.025, .975)] for k, v in samples.items()}


def mcnemar(x, y):
    """Two-sided exact test on discordant pairs."""
    n = x+y
    return min(1.0, 2*sum(math.comb(n, i) for i in range(min(x, y)+1))/2**n)
