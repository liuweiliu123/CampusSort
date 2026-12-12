"""Independently verify candidate selection, saved test metrics and file identities."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT.parent
sys.path.insert(0, str(EXPERIMENT))
from src.metrics import paired_intervals


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def main():
    run = read('run.json')
    assert run['status'] == 'completed'
    for name, expected in run['input_hashes'].items():
        assert sha(EXPERIMENT / name) == expected, name
    for name, expected in run['outputs'].items():
        assert sha(ROOT / name) == expected, name
    assert read('source_hashes.json') == run['input_hashes']
    with (EXPERIMENT / 'data/collection.csv').open(encoding='utf-8', newline='') as file:
        collection = list(csv.DictReader(file))
    report = read('results/metrics.json')
    labels = report['class_order']
    val = [r for r in collection if r['split'] == 'val']
    val_y = [labels.index(r['label']) for r in val]
    selection = read('artifacts/selection.json')
    assert selection == read('validation.json')
    assert len(selection['trials']) == read('config.json')['candidate_count']
    for trial in selection['trials']:
        np.testing.assert_allclose(accuracy_score(val_y, trial['predictions']), trial['accuracy'], atol=1e-14)
        np.testing.assert_allclose(f1_score(val_y, trial['predictions'], average='macro', labels=range(5)), trial['macro_f1'], atol=1e-14)
    assert max(selection['trials'], key=lambda t: (t['macro_f1'], t['accuracy'])) == selection['selected']
    test = {r['sha256']: r for r in collection if r['split'] == 'test'}
    with (ROOT / 'results/predictions.csv').open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len(test) == 257 and {r['sha256'] for r in rows} == set(test)
    assert all(r['truth'] == test[r['sha256']]['label'] for r in rows)
    with (EXPERIMENT / 'results/final/predictions.csv').open(encoding='utf-8', newline='') as file:
        old = {r['sha256']: r for r in csv.DictReader(file)}
    assert all(r[key] == old[r['sha256']][key] for r in rows for key in ['A','B','C'])
    y = np.array([labels.index(r['truth']) for r in rows])
    pred = {key: np.array([labels.index(r[key]) for r in rows]) for key in ['A','B','C','D']}
    for key, p in pred.items():
        expected = report['models'][key]
        np.testing.assert_allclose(accuracy_score(y, p), expected['accuracy'], atol=1e-14)
        np.testing.assert_allclose(f1_score(y, p, average='macro', labels=range(5)), expected['macro_f1'], atol=1e-14)
        assert confusion_matrix(y, p, labels=range(5)).tolist() == expected['confusion_matrix']
    groups = [test[r['sha256']]['design_id'] for r in rows]
    interval = paired_intervals(y, {'A':pred['B'], 'B':pred['D'], 'C':pred['A']}, groups)
    assert report['differences'] == {'D-B':interval['B-A'], 'D-A':interval['B-C']}
    assert sha(ROOT / 'docs/model.onnx') == read('docs/model.json')['sha256']
    print('Verified all 15 validation candidates, selection rule, 257 test predictions, A/B/C preservation, sklearn metrics, paired intervals and every recorded checksum.')


if __name__ == '__main__':
    main()
