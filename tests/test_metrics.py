import tempfile
import unittest
from pathlib import Path

from evaluation.metrics import (
    intervals, macro, mcnemar, outcome, path_counts, percentile, preference, set_scores,
)
from evaluation.tables import index


class MetricTests(unittest.TestCase):
    def test_display_positions(self):
        self.assertEqual(outcome(True, True, "A", "B"), "W")
        self.assertEqual(outcome(True, True, "B", "A"), "L")
        self.assertEqual(outcome(True, True, "Tie", "T"), "T")
        self.assertEqual(outcome(True, True, "A", "A"), "C")
        self.assertEqual(outcome(True, True, "B", "Tie"), "C")
        with self.assertRaises(ValueError):
            outcome(True, True, "W", "L")

    def test_availability(self):
        for f, b, expected in [(1, 0, "W"), (0, 1, "L"), (0, 0, "T")]:
            self.assertEqual(outcome(f, b, "", ""), expected)
        with self.assertRaises(ValueError):
            outcome(True, False, "A", "B")

    def test_unresolved_and_sensitivity(self):
        self.assertEqual(outcome(1, 1, "A", "U"), "U")
        p = preference("WLTCU")
        self.assertEqual((p["n"], p["pct"], p["low_pct"], p["high_pct"]), (4, 50, 37.5, 62.5))
        self.assertIsNone(preference("U")["pct"])

    def test_set_metrics(self):
        for s in ("pending", "case_error", "invalid_answer_format"):
            self.assertEqual(set_scores(s, 1, 1, 1), (0, 0))
        self.assertEqual(set_scores("complete", 0, 3, 0), (0, 0))
        self.assertEqual(set_scores("answered", 2, 2, 2), (1, 1))
        self.assertEqual(set_scores("complete", 2, 2, 1), (0, .5))
        for counts in [(1, 0, 0), (2, 3, 3), (1, 1, -1)]:
            with self.assertRaises(ValueError):
                set_scores("complete", *counts)

    def test_direction_and_path_boundaries(self):
        a = ("x", "r", "y")
        b = ("y", "s", "z")
        self.assertEqual(path_counts([[a, b], [a]], [a, a]), (2, 1, 2, 1))
        self.assertEqual(path_counts([[a]], [a[::-1]]), (1, 0, 1, 0))
        self.assertEqual(path_counts([[a, b]], [a, b]), (2, 2, 1, 1))
        with self.assertRaises(ValueError):
            path_counts([[]], [])

    def test_macro(self):
        self.assertEqual(macro([(1, 1), (0, 9), (0, 0)]), (2, 50))
        self.assertEqual(macro([]), (0, None))
        with self.assertRaises(ValueError):
            macro([(1, 0)])

    def test_strata_and_percentiles(self):
        for mode in ("choices", "randrange"):
            self.assertEqual(intervals(["x", "x", "y", "y"], {"a": [0, 0, 1, 1]}, mode, 20)["a"],
                             [50, 50])
        self.assertAlmostEqual(percentile([1, 3], .025), 1.05)
        self.assertEqual(mcnemar(5, 0), .0625)

    def test_duplicate_and_missing_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            for content in ("id,a\n1,2\n1,3\n", "id,a\n,2\n", "id,a\n1\n"):
                (Path(tmp)/"sample.csv").write_text(content, encoding="utf8")
                with self.assertRaises(ValueError):
                    index(Path(tmp), "sample", "id")
