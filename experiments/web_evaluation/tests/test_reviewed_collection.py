"""Regressions for the three concrete PR findings against the stored collection."""
import json
import unittest

from src.core import DATA, ROOT
from src.grouping import canonical_author
from src.prepare import validate
from src.revise_data import read_csv, revise


class ReviewedCollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_csv(DATA / 'collection.csv')
        cls.by_id = {r['source_id'] or r['item_id']: r for r in cls.rows}

    def test_reported_label_group_and_quality_failures_are_corrected(self):
        self.assertEqual(self.by_id['web:362']['label'], 'cardboard')
        self.assertEqual(self.by_id['web:362']['split'], 'test')
        self.assertIn('web:989', self.by_id)
        self.assertNotIn('old:6007', self.by_id)
        self.assertIn('web:410', self.by_id)
        self.assertNotIn('web:493', self.by_id)
        for uid in ['web:1300', 'web:1248', 'web:1350']:
            self.assertNotIn(uid, self.by_id)

    def test_no_retained_author_family_or_cluster_crosses_splits(self):
        validate(self.rows)
        for key in ['author_id', 'product_family', 'design_id']:
            splits = {}
            for row in self.rows:
                if row.get(key):
                    splits.setdefault(row[key], set()).add(row['split'])
            self.assertTrue(all(len(values) == 1 for values in splits.values()), key)
        for row in self.rows:
            self.assertEqual(row['author_id'], canonical_author(row['creator']))

    def test_original_test_never_reused_for_training_or_selection(self):
        original = read_csv(ROOT / 'archive/initial_2026_12_11/data/collection.csv')
        old_test = {r['sha256'] for r in original if r['split'] == 'test'}
        self.assertTrue(all(r['split'] == 'test' for r in self.rows if r['sha256'] in old_test))
        decisions = json.loads((DATA / 'review_decisions.json').read_text(encoding='utf-8'))
        generated, _ = revise(original, decisions)
        self.assertEqual(generated, self.rows)


if __name__ == '__main__':
    unittest.main()
