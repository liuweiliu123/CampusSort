import unittest

import numpy as np
from sklearn.metrics.pairwise import rbf_kernel

from optimization.model import CFG, head_from_arrays, scores
from optimization.train import fit_head, selection_data


class ClassificationHeads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(441)
        centers = rng.normal(size=(5, 12))
        cls.y = np.repeat(np.arange(5), 10)
        cls.x = (centers[cls.y] + rng.normal(scale=.5, size=(50,12))).astype('float32')
        cls.x /= np.linalg.norm(cls.x, axis=1, keepdims=True)
        cls.val = (centers + rng.normal(scale=.5, size=(5,12))).astype('float32')
        cls.val /= np.linalg.norm(cls.val, axis=1, keepdims=True)

    def test_linear_and_rbf_conversion_match_sklearn(self):
        for kind, gamma in [('linear', None), ('rbf', 1.0), ('rbf', 5.0)]:
            with self.subTest(kind=kind, gamma=gamma):
                estimator, arrays = fit_head(kind, self.x, self.y, 10, gamma)
                head = head_from_arrays(kind, arrays)
                actual = scores(head, self.val)
                expected = estimator.decision_function(self.val if kind == 'linear' else rbf_kernel(self.val, self.x, gamma=gamma))
                np.testing.assert_allclose(actual, expected, atol=1e-5, rtol=1e-4)
                np.testing.assert_array_equal(actual.argmax(1), expected.argmax(1))

    def test_selection_data_excludes_every_test_record(self):
        rows = [dict(split=split, label=label, source='curated_train' if split == 'train' else 'web')
                for split in ['train','val','test'] for label in ['paper','cardboard','plastic','metal','glass']]
        train, val = selection_data(rows)
        self.assertEqual(len(train), 5)
        self.assertEqual(len(val), 5)
        self.assertTrue(all(r['split'] == 'train' for r in train))
        self.assertTrue(all(r['split'] == 'val' for r in val))

    def test_declared_candidate_count_matches_grid(self):
        self.assertEqual(CFG['candidate_count'], 1 + len(CFG['backbones']) *
                         (len(CFG['linear_C']) + len(CFG['rbf_C'])*len(CFG['rbf_gamma'])))


if __name__ == '__main__':
    unittest.main()
