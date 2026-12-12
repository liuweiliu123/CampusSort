"""Verify saved predictions independently with sklearn and check recorded hashes."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.metrics import paired_intervals


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def main():
    run = read_json('run.json')
    assert run['status'] == 'completed'
    for name, expected in {**run['input_hashes'], **run['outputs']}.items():
        assert digest(ROOT / name) == expected, name
    assert read_json('source_hashes.json') == run['input_hashes']
    report = read_json('results/final/metrics.json')
    labels = report['class_order']
    with (ROOT / 'data/collection.csv').open(encoding='utf-8', newline='') as file:
        test = {r['sha256']: r for r in csv.DictReader(file) if r['split'] == 'test'}
    with (ROOT / 'results/final/predictions.csv').open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len(test) == report['test_images']
    assert {r['sha256'] for r in rows} == set(test)
    assert all(r['truth'] == test[r['sha256']]['label'] for r in rows)
    y = np.array([labels.index(r['truth']) for r in rows])
    pred = {model: np.array([labels.index(r[model]) for r in rows]) for model in ['A', 'B', 'C']}
    for model, p in pred.items():
        expected = report['models'][model]
        np.testing.assert_allclose(accuracy_score(y, p), expected['accuracy'], rtol=0, atol=1e-14)
        np.testing.assert_allclose(f1_score(y, p, labels=range(5), average='macro', zero_division=0),
                                   expected['macro_f1'], rtol=0, atol=1e-14)
        assert confusion_matrix(y, p, labels=range(5)).tolist() == expected['confusion_matrix']
    groups = [test[r['sha256']]['design_id'] for r in rows]
    assert paired_intervals(y, pred, groups) == report['differences']
    assert len(set(groups)) == report['test_groups']
    assert digest(ROOT / 'docs/model.onnx') == read_json('docs/model.json')['sha256']
    selection = read_json('artifacts/selection.json')
    assert selection['model_sha256'] == report['model_sha256']
    for name, expected in selection['model_sha256'].items():
        assert digest(ROOT / 'artifacts' / name) == expected, name
    archive = ROOT / 'archive/initial_2026_12_11'
    for name, expected in read_json('archive/initial_2026_12_11/source_hashes.json').items():
        assert digest(archive / name) == expected, f'archive/{name}'
    print(f"Verified {len(rows)} prediction rows, A/B/C sklearn metrics, paired intervals, run hashes, ONNX checksum and archived source hashes.")


if __name__ == '__main__':
    main()
