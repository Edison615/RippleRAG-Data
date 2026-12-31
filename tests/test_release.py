"""Published-precision targets are kept outside the calculation path."""
import unittest
from collections import Counter

import reproduce
from evaluation.tables import DIM, questions


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = reproduce.compute()
        cls.w = {(r["group"], r["metric"]): r for r in cls.out["witness"]}

    def test_integrity(self):
        reproduce.verify()

    def test_questions(self):
        self.assertEqual([r["n"] for r in self.out["table_1"]], [10, 15, 50, 45, 30, 30, 30, 40, 250])
        meta, _ = questions(reproduce.ROOT)
        self.assertEqual(sum(int(r["slot_count"]) for r in meta.values()), 709)
        self.assertEqual(Counter(r["max_path_edges"] for r in meta.values()), {"1": 164, "2": 41, "3": 45})
        self.assertEqual(Counter((q["depth"], q["reference_hops"]) for q in meta.values()
                                 if q["depth"] != q["reference_hops"]), {("3", "2"): 7, ("3", "4"): 8})

    def test_table_two(self):
        rows = self.out["table_2"]
        self.assertEqual([r["both"] for r in rows], [250, 250, 250, 243, 133, 244, 250])
        self.assertEqual(sum(r["full_only"] for r in rows), 130)
        self.assertEqual([[round(r[k], 1) for k in (*DIM, "ci_low", "ci_high", "both_overall_quality")]
                          for r in rows], [
            [94.2, 95, 98, 97.6, 95.8, 99, 97.6], [93.6, 93.2, 96.4, 96, 93.8, 97.8, 96],
            [93.6, 92.6, 98.6, 97.4, 95.6, 98.8, 97.4], [95.2, 95.6, 97.6, 97.4, 95.4, 99, 97.3],
            [86.4, 83.8, 95, 92.2, 89.4, 94.6, 85.3], [78.4, 78.2, 79.4, 79.4, 75.6, 83, 78.9],
            [92.8, 90.8, 98.2, 96.4, 94.8, 98, 96.4]])

    def test_table_three(self):
        rows = self.out["table_3"]
        self.assertEqual([r["exact"] for r in rows],
                         [174, 1, 4, 179, 150, 104, 28, 282, 174, 188, 123, 485, 186, 200, 199, 585])
        self.assertEqual([round(r["macro_f1"], 4) for r in rows],
                         [.9476, .0103, .0607, .3396, .8510, .7744, .4607, .6954,
                          .9507, .9853, .9276, .9545, .9781, 1, .995, .9910])

    def test_figure_three(self):
        self.assertEqual([[r[k] for k in DIM] for r in self.out["figure_3"]],
                         [[94.6, 91.2, 94, 94.2], [52.8, 52.8, 62.4, 60.4]])
        pc = self.out["figure_3"][1]
        self.assertEqual([pc["ci_low"], pc["ci_high"]], [58, 63])
        rows = [r for r in self.out["preference_details"]
                if r["dimension"] == "overall_quality" and r["subset"] == "all"]
        self.assertEqual([[r[k] for k in "WLTC"] for r in rows[-3:]],
                         [[232, 0, 3, 15], [224, 3, 14, 9], [52, 0, 177, 21]])

    def test_figure_four_and_regrouping(self):
        self.assertEqual([[round(r["edge_pct"], 2), round(r["path_pct"], 2), r["hits"]]
                          for r in self.out["coverage"][:2]], [[26.32, 17.85, 84], [71.23, 66.43, 196]])
        for name, ns, edges, paths in [
            ("figure_4", [25, 50, 105, 40, 30], [76, 84, 25, 84, 26.67, 72.46, 11.25, 40, 6, 76.67],
             [76, 84, 6, 78, 15.56, 63.89, 11.25, 40, 6, 76.67]),
            ("table_b4", [25, 57, 90, 48, 30], [76, 84, 27.19, 84.21, 26.67, 72.59, 11.46, 43.23, 6, 76.67],
             [76, 84, 10.53, 78.95, 13.70, 62.59, 11.46, 43.23, 6, 76.67])]:
            rows = self.out[name]
            self.assertEqual([r["edge_n"] for r in rows[::2]], ns)
            self.assertEqual([round(r["edge_pct"], 2) for r in rows], edges)
            self.assertEqual([round(r["path_pct"], 2) for r in rows], paths)

    def test_witness(self):
        r = self.w["all", "path"]
        self.assertEqual([r[k] for k in ("higher", "equal", "lower")], [22, 218, 10])
        self.assertEqual([round(r[k], 2) for k in ("B_pct", "A_pct", "delta_pp", "ci_low", "ci_high")],
                         [65.13, 66.43, 1.3, -.45, 3.1])
        self.assertEqual(self.w["multi_edge", "path"]["equal"], 86)
        for metric, n, b, a in [("plan", 250, 231, 250), ("strict", 235, 210, 222),
                                 ("answer_related", 235, 212, 230), ("all_edges", 250, 123, 128)]:
            row = self.w["all", metric]
            self.assertEqual([row["n"], row["B_count"], row["A_count"]], [n, b, a])
        x = self.out["witness_checks"]
        self.assertEqual([len(x["plan_gain"]), len(x["strict_gain"]), x["strict_in_plan"],
                          x["strict_dependent_unchanged"], x["gain_full_reported"]], [19, 12, 12, 11, 18])
        self.assertEqual(self.w["complex", "path"]["delta_pp"], 0)
        check = self.out["plan_interval_check"]
        self.assertEqual(check["sample_order_pp"], [4.4, 11.2])
        self.assertEqual(check["id_order_pp"], [4.4, 10.8])

    def test_graph(self):
        g = self.out["graph"]
        self.assertEqual([g[k] for k in ("catalog_entries", "entity_types", "directed_triples",
                                         "predicates", "schema_patterns")], [290739, 10, 2819976, 14, 19])
