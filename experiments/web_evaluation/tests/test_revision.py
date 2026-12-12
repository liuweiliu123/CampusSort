import unittest

import numpy as np

from src.grouping import canonical_author
from src.metrics import paired_intervals, summary
from src.prepare import validate
from src.revise_data import revise


def record(uid, split, label='paper', **extra):
    return dict(path=f'{uid}.jpg', item_id=uid, source_id=uid, sha256=uid,
                source='curated_train' if split == 'train' else 'web',
                split=split, label=label, design_id=uid, creator='',
                source_url='https://example.test/image', license='CC0', **extra)


class Revision(unittest.TestCase):
    def test_author_attribution_suffixes(self):
        a = 'Donald Trung Quoc Don (Chữ Hán: 徵國單) - Wikimedia Commons - © CC BY-SA 4.0'
        b = 'Donald Trung Quoc Don (chữ Hán: 徵國單) - Wikimedia Commons'
        self.assertEqual(canonical_author(a), canonical_author(b))
        self.assertEqual(canonical_author('Name from City'), canonical_author('NAME'))
        self.assertEqual(canonical_author('self-scanned'), '')

    def test_protected_split_and_transitive_cross_material_groups(self):
        rows = [record('old', 'train', 'metal'), record('test', 'test', 'glass'),
                record('val', 'val', 'paper'), record('quality', 'test')]
        rows[1]['creator'] = rows[2]['creator'] = 'A photographer'
        decisions = dict(exclude={'quality': 'scene'}, relabel={'test': {'label': 'cardboard', 'reason': 'source'}},
                         product_families={'brand': {'records': ['old', 'test']}})
        kept, audit = revise(rows, decisions)
        self.assertEqual([(r['source_id'], r['split'], r['label']) for r in kept], [('test', 'test', 'cardboard')])
        self.assertEqual(sum(r['revised_split'] == 'excluded' for r in audit), 3)
        self.assertEqual(rows[1]['label'], 'glass')  # inputs remain immutable
        self.assertEqual(revise(list(reversed(rows)), decisions)[0][0]['design_id'], kept[0]['design_id'])

    def test_validator_catches_author_or_family_even_with_different_design_ids(self):
        for key, value in [('creator', 'Same Author'), ('product_family', 'same_brand')]:
            a, b = record('a', 'train'), record('b', 'test', 'glass')
            a[key] = b[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate([a, b])

    def test_mixed_class_cluster_is_legal_within_one_split(self):
        a, b = record('a', 'test'), record('b', 'test', 'glass')
        a['design_id'] = b['design_id'] = 'cluster'
        validate([a, b])

    def test_unknown_decision_id_fails(self):
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            revise([record('a', 'test')], dict(exclude={'typo': 'scene'}, relabel={}, product_families={}))

    def test_mixed_material_bootstrap_matches_explicit_cluster_resampling(self):
        y = np.tile(np.arange(5), 3)
        groups = np.repeat(np.arange(3), 5)
        predictions = {'A': (y+1) % 5, 'B': y, 'C': y.copy()}
        predictions['C'][0:5] = (y[0:5]+1) % 5
        actual = paired_intervals(y, predictions, groups, draws=50, seed=5)
        weights = np.random.default_rng(5).multinomial(3, [1/3]*3, size=50)
        differences = []
        for counts in weights:
            idx = np.concatenate([np.tile(np.flatnonzero(groups == group), count) for group, count in enumerate(counts)])
            differences.append(summary(y[idx], predictions['B'][idx])['macro_f1'] -
                               summary(y[idx], predictions['C'][idx])['macro_f1'])
        np.testing.assert_allclose(actual['B-C']['ci95'], np.quantile(differences, [.025, .975]))
        self.assertIsNone(actual['B-C']['stratified_by'])


if __name__ == '__main__':
    unittest.main()
