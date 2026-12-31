import unittest
from evaluation.checks import bootstrap_counts, metaqa_audit
from reproduce import ROOT


class AdditionalChecks(unittest.TestCase):
    def test_discrete_limits(self):
        self.assertEqual(bootstrap_counts({"A":[0,0],"B":[1,1]})["gain_count_limits"],[2,2])
        with self.assertRaises(ValueError):
            bootstrap_counts({"A":[-1,0]})

    def test_intervals(self):
        import csv
        with (ROOT/"results"/"witness_pairs.csv").open(encoding="utf-8") as f:
            paired = {r["question_id"]:int(r["A_plan"])-int(r["B_plan"]) for r in csv.DictReader(f)}
        groups = {}
        with (ROOT/"data"/"tcm"/"question_metadata.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                groups.setdefault(r["source"],[]).append(paired[r["question_id"]])
        self.assertEqual(bootstrap_counts(groups)["percentile_limits_pp"],[4.4,11.2])

    def test_metaqa_subsets(self):
        rows = metaqa_audit(ROOT)
        self.assertEqual([r["archived_pending"] for r in rows[::2]],[336,8,0,2])
        self.assertEqual([r["exact"] for r in rows[1::2]],[174,157,193,239])
        self.assertEqual({(r["n"],r["one_hop"],r["two_hop"],r["three_hop"]) for r in rows[1::2]},
                         {(251,190,10,51)})
