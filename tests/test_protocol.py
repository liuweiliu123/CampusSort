import unittest

import numpy as np

from src.metrics import paired_intervals, summary
from src.prepare import validate, require_coverage


def photo(item, design, split, sha):
    return dict(path=sha, source="campus", label="paper", item_id=item, design_id=design,
                split=split, sha256=sha)


class DataPolicy(unittest.TestCase):
    def test_multiple_views_grouped_within_split(self):
        rows = [photo("p1","d1","train","first"), photo("p1","d1","train","second")]
        self.assertEqual(validate(rows)["campus", "train", "paper"], 2)

    def test_reject_item_design_and_photo_leaks(self):
        old = photo("p1","d1","train","first")
        for new in [photo("p1","d2","val","second"), photo("p2","d1","test","second"),
                    photo("p2","d2","test","first")]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                validate([old, new])

    def test_public_data_cannot_fill_test(self):
        row = dict(photo("x","x","test","one"), source="trashnet")
        with self.assertRaises(ValueError):
            validate([row])
        with self.assertRaises(ValueError):
            require_coverage([row], "test")


class Evaluation(unittest.TestCase):
    def test_accuracy_is_not_macro_f1(self):
        y = np.array([0, 0, 0, 1, 2, 3, 4])
        result = summary(y, [0, 0, 0, 0, 0, 0, 0])
        self.assertAlmostEqual(result["accuracy"], 3/7)
        self.assertAlmostEqual(result["macro_f1"], 0.12)
        self.assertEqual(result["per_class"]["glass"]["recall"], 0)

    def test_paired_bootstrap_preserves_identical_methods(self):
        y = np.repeat(np.arange(5), 4)
        ids = np.repeat(np.arange(10), 2)
        a = y.copy()
        a[0:2] = 1
        result = paired_intervals(y, {"A":a, "B":a, "C":(y + 1) % 5}, ids, draws=100)
        self.assertEqual(result["B-A"]["ci95"], [0.0,0.0])
        self.assertGreater(result["B-C"]["ci95"][0], 0.0)

    def test_two_views_are_not_two_items(self):
        y = np.repeat(np.arange(5), 2)
        with self.assertRaises(ValueError):
            paired_intervals(y, {"A":y, "B":y, "C":y}, y, draws=10)
