"""Check text coverage and reject unexpected annotations in the question file."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.tables import questions
from reproduce import ROOT


class QuestionTests(unittest.TestCase):
    def test_frozen_questions(self):
        meta, _ = questions(ROOT)
        with (ROOT / "data/tcm/questions.csv").open(encoding="utf8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, ["question_id", "question"])
            rows = list(reader)
        self.assertEqual([r["question_id"] for r in rows], list(meta))
        self.assertEqual(len({r["question"] for r in rows}), 250)
        for r in rows:
            self.assertTrue(r["question"].strip())

    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            folder = root / "data/tcm"
            folder.mkdir(parents=True)
            shutil.copyfile(ROOT / "data/tcm/question_metadata.csv", folder / "question_metadata.csv")
            with (ROOT / "data/tcm/questions.csv").open(encoding="utf8", newline="") as f:
                data = list(csv.reader(f))
            for case in (data[:-1], data + [data[1]], [row + ["extra"] for row in data],
                         [data[0], [data[1][0], "  "]] + data[2:]):
                with (folder / "questions.csv").open("w", encoding="utf8", newline="") as f:
                    csv.writer(f).writerows(case)
                with self.assertRaises(ValueError):
                    questions(root)
