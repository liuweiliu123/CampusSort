"""Compare browser WASM and Python ONNX outputs on identical browser inputs.

Run after npm run test:browser. Canvas and Pillow interpolation can differ;
this check isolates runtime equivalence, not image-resampling equivalence.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]


def main():
    capture = json.loads((ROOT / 'artifacts/browser-inference.json').read_text())
    model = json.loads((ROOT / 'docs/model.json').read_text())
    digest = hashlib.sha256((ROOT / 'docs/model.onnx').read_bytes()).hexdigest()
    assert digest == model['sha256'] == capture['model_sha256']
    assert model['model_id'] == 'D'
    session = ort.InferenceSession(str(ROOT / 'docs/model.onnx'), providers=['CPUExecutionProvider'])
    assert len(capture['captures']) == len(model['labels']) == 5
    checks = []
    for item in capture['captures']:
        data = (ROOT / 'artifacts' / item['tensor']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == item['tensor_sha256']
        assert item['shape'] == [1, 3, 384, 384]
        tensor = np.frombuffer(data, dtype='<f4').reshape(item['shape'])
        actual = session.run(['logits'], {'photo': tensor})[0].reshape(-1)
        by_label = {row['name']: row['score'] for row in item['scores']}
        expected = np.array([by_label[label] for label in model['labels']])
        np.testing.assert_allclose(actual, expected, atol=3e-4, rtol=1e-3)
        assert model['labels'][int(np.argmax(actual))] == item['scores'][0]['name']
        checks.append({'file': item['file'], 'label': item['scores'][0]['name'],
                       'max_score_error': float(np.max(np.abs(actual - expected)))})
    report = {'model_sha256': digest, 'checks': checks,
              'max_score_error': max(row['max_score_error'] for row in checks)}
    (ROOT / 'artifacts/browser-parity.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
