import csv
import hashlib
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile

from evaluation.status import OUTCOMES, status_breakdown
from evaluation.tables import metaqa
from reproduce import ROOT


class MetaQAOutcomes(unittest.TestCase):
    def test_approved_question_bytes_and_counts(self):
        for name, expected in [
            ("data/tcm/questions.csv", "b760bf1bd38ea2d27d93c163fff4747c9c33c4f2fbb693f6ba01237c332b43c3"),
            ("results/metaqa_counts.csv", "516151dd24d8a29a9261cb8a534d103349e20fdd8d3c66d08708582fc084f36b"),
            ("results/metaqa_outcomes.csv", "1d058272152d170b5af845afa68c6b1d76a4e6804652332e964134211db0d6bb")
        ]:
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_disjoint_status_groups(self):
        data = status_breakdown(ROOT)
        self.assertEqual(len(data), 16)
        get = {(r["method"], r["hop"]): r for r in data}
        expected = {"NaiveRAG": (264, 336, 0, 0, 0, 0, 0), "SimGRAG": (583, 9, 5, 3, 0, 0, 0),
                    "BYOKG-RAG": (597, 0, 0, 0, 1, 2, 0), "RippleRAG": (598, 0, 0, 0, 0, 0, 2)}
        for m, values in expected.items():
            self.assertEqual(tuple(get[m, "all"][f] for f in OUTCOMES), values)
        for r in metaqa(ROOT):
            current = get[r["method"], r["hop"]]
            self.assertEqual(current["n"], sum(current[f] for f in OUTCOMES))
            self.assertEqual(current["valid_nonempty"], r["valid_nonempty"])
            self.assertEqual(current["zero_due_to_status_or_empty"], r["zero_due_to_status_or_empty"])
            self.assertEqual(current["not_executed"], 0)

    def test_calls_and_archived_labels(self):
        data = status_breakdown(ROOT)
        naive = [r for r in data if r["method"] == "NaiveRAG"]
        self.assertEqual([r["empty_after_generation"] for r in naive], [0, 190, 146, 336])
        self.assertEqual([r["archived_pending"] for r in naive], [0, 190, 146, 336])
        self.assertEqual([r["generation_completed"] for r in naive], [200, 200, 200, 600])
        sim = next(r for r in data if r["method"] == "SimGRAG" and r["hop"] == "all")
        self.assertEqual((sim["empty_after_generation"], sim["archived_pending"]), (9, 8))
        self.assertTrue(all(r["generation_completed"] == "" for r in data if r["method"] != "NaiveRAG"))

    def reject_change(self, filename, mutate):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("data/metaqa/selected_ids.csv", "results/metaqa_counts.csv", "results/metaqa_outcomes.csv"):
                (root/name).parent.mkdir(parents=True, exist_ok=True)
                copyfile(ROOT/name, root/name)
            file = root / "results" / filename
            with file.open(encoding="utf8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            mutate(rows)
            with file.open("w", encoding="utf8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                status_breakdown(root)

    def test_reject_inconsistent_status(self):
        def invalid(rows):
            next(r for r in rows if r["status"] == "pending")["prediction_count"] = "1"
        self.reject_change("metaqa_counts.csv", invalid)

    def test_reject_missing_or_duplicate_outcomes(self):
        self.reject_change("metaqa_outcomes.csv", lambda rows: rows.pop())
        self.reject_change("metaqa_outcomes.csv", lambda rows: rows.append(rows[0]))

    def test_reject_wrong_cause(self):
        def invalid(rows):
            next(r for r in rows if r["method"] == "NaiveRAG" and
                 r["outcome"] == "empty_after_generation")["outcome"] = "query_error"
        self.reject_change("metaqa_outcomes.csv", invalid)

    def test_attempt_and_generation_flags(self):
        self.reject_change("metaqa_outcomes.csv", lambda rows: rows[0].update(attempted="0"))
        self.reject_change("metaqa_outcomes.csv", lambda rows: rows[0].update(generation_completed="0"))
