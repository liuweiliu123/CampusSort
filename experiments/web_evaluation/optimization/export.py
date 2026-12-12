"""Export the selected model and check numerical equivalence on validation probes."""
import json

import numpy as np
import onnx
import onnxruntime as ort
import torch

from src.core import DATA, DOCS as OLD_DOCS, LABELS, open_rgb, save_json, setup
from src.prepare import read_rows, require_coverage
from src.protocol import digest
from .evaluate import checked_selection
from .model import ARTIFACTS, CFG, ROOT, load_selected, transform


def main():
    setup(CFG['seed'])
    rows = read_rows()
    selection = checked_selection(rows)
    net, name = load_selected(selection)
    cfg = CFG['preprocessing'][name]
    destination = ROOT / 'docs'
    destination.mkdir(exist_ok=True)
    pending = destination / 'model.onnx.tmp'
    example = torch.zeros(1, 3, cfg['crop'], cfg['crop'])
    torch.onnx.export(net, example, str(pending), input_names=['photo'], output_names=['logits'],
                      opset_version=17, dynamo=False, external_data=False)
    onnx.checker.check_model(str(pending))
    if pending.stat().st_size >= 100*1024*1024:
        raise ValueError('Selected export exceeds GitHub single-file limit')
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    runtime = ort.InferenceSession(str(pending), sess_options=options, providers=['CPUExecutionProvider'])
    val = require_coverage(rows, 'val')
    probes = [(f"val:{r['item_id']}", DATA / r['path']) for label in LABELS
              for r in [r for r in val if r['label'] == label][:2]]
    probes += [(f'public:{p.name}', p) for p in sorted((OLD_DOCS / 'samples').glob('*.jpg'))]
    checks = {}
    for uid, path in probes:
        x = transform(name)(open_rgb(path)).unsqueeze(0)
        with torch.inference_mode():
            expected = net(x).numpy()
        actual = runtime.run(None, {'photo': x.numpy()})[0]
        np.testing.assert_allclose(actual, expected, atol=3e-4, rtol=1e-3)
        if int(expected.argmax()) != int(actual.argmax()):
            raise ValueError(f'Export changed a prediction: {uid}')
        checks[uid] = dict(label=LABELS[int(actual.argmax())], max_score_error=float(np.abs(actual-expected).max()))
    final = destination / 'model.onnx'
    pending.replace(final)
    save_json(ARTIFACTS / 'export_checks.json', checks)
    save_json(destination / 'model.json', dict(version=1, stage='exploratory_validation_selected',
              labels=LABELS, image=cfg, name=selection['selected']['id'], source='Unchanged reviewed training split',
              images=sum(r['split'] == 'train' for r in rows), sha256=digest(final), bytes=final.stat().st_size,
              score_type='uncalibrated class scores; softmax scores are not calibrated confidence',
              evaluation_status='Exploratory result on previously inspected web images'))
    print(f'Export verified on {len(checks)} probes; max score error {max(c["max_score_error"] for c in checks.values()):.6g}', flush=True)
    print('ONNX SHA-256:', digest(final), flush=True)


if __name__ == '__main__':
    main()
