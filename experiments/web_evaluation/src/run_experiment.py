"""Run the fixed A/B/C protocol, preserving an execution log and input hashes."""
from datetime import datetime, timezone
import importlib.metadata
import platform
import subprocess
import sys
import time

import torch

from .core import ROOT, RUN, save_json
from .protocol import digest


def main():
    if (ROOT / 'results/final').exists():
        raise ValueError('Archive the existing results/final before a new evaluation.')
    paths = [*sorted((ROOT / 'src').glob('*.py')), ROOT / 'configs/default.json',
             ROOT / 'data/review_decisions.json', ROOT / 'data/collection.csv', ROOT / 'data/protocol.json']
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}
    save_json(ROOT / 'source_hashes.json', hashes)
    RUN.mkdir(exist_ok=True)
    started = time.perf_counter()
    info = dict(status='running', started_at_utc=datetime.now(timezone.utc).isoformat(),
                platform=platform.platform(), python=sys.version, device='cuda' if torch.cuda.is_available() else 'cpu',
                gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                packages={p: importlib.metadata.version(p) for p in
                          ['torch', 'torchvision', 'numpy', 'scikit-learn', 'Pillow', 'onnx', 'onnxruntime']},
                original_pr_head='dfe48b5c58e1cbfbd34d43a48ca81644f4592595',
                input_hashes=hashes, steps=[],
                evaluation_status='post-review re-evaluation of an already-inspected test set')
    save_json(ROOT / 'run.json', info)
    try:
        with (RUN / 'run.log').open('w', encoding='utf-8') as log:
            for module, args in [('prepare', []), ('train', []), ('evaluate', []),
                                 ('export_onnx', ['--model', 'finetuned'])]:
                command = [sys.executable, '-u', '-m', f'src.{module}', *args]
                print('Running', module, flush=True)
                log.write(f'\n$ python -m src.{module} {" ".join(args)}\n')
                log.flush()
                before = time.perf_counter()
                result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                info['steps'].append(dict(module=module, exit_code=result.returncode,
                                          seconds=time.perf_counter()-before))
                save_json(ROOT / 'run.json', info)
                result.check_returncode()
        if any(digest(ROOT / name) != value for name, value in hashes.items()):
            raise ValueError('An experiment input changed during execution.')
        info['status'] = 'completed'
        info['outputs'] = {name: digest(ROOT / name) for name in
                           ['artifacts/selection.json', 'artifacts/export_checks.json',
                            'artifacts/run.log', 'results/validation.json', 'results/final/metrics.json',
                            'results/final/predictions.csv', 'results/final/confusion.png',
                            'docs/model.json', 'docs/model.onnx']}
    except Exception as error:
        info.update(status='failed', error=str(error))
        raise
    finally:
        info['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
        info['elapsed_seconds'] = time.perf_counter()-started
        save_json(ROOT / 'run.json', info)
    print('Completed A/B/C training, evaluation and ONNX export.', flush=True)


if __name__ == '__main__':
    main()
