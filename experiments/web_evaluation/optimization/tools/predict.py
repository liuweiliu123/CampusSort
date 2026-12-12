"""Classify a local photo with the exported optimized ONNX model."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from optimization.model import transform
from src.core import open_rgb
from src.protocol import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('photo', type=Path)
    args = parser.parse_args()
    selection = json.loads((ROOT / 'artifacts/selection.json').read_text(encoding='utf-8'))
    metadata = json.loads((ROOT / 'docs/model.json').read_text(encoding='utf-8'))
    path = ROOT / 'docs/model.onnx'
    if digest(path) != metadata['sha256']:
        raise ValueError('ONNX file does not match the verified export')
    x = transform(selection['selected']['backbone'])(open_rgb(args.photo)).unsqueeze(0).numpy()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    session = ort.InferenceSession(str(path), sess_options=options, providers=['CPUExecutionProvider'])
    values = session.run(None, {'photo': x})[0][0]
    if not np.isfinite(values).all():
        raise ValueError('Non-finite model output')
    print(json.dumps(dict(label=metadata['labels'][int(values.argmax())],
                          scores=dict(zip(metadata['labels'], values.tolist())),
                          note=metadata['score_type']), indent=2))


if __name__ == '__main__':
    main()
