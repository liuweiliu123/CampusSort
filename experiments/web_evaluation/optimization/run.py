"""Run the predeclared optimization, then evaluate/export the frozen selection."""
from datetime import datetime, timezone
import importlib.metadata
import platform
import subprocess
import sys
import time

import torch

from src.core import ROOT as EXPERIMENT, save_json
from src.protocol import digest
from .model import ARTIFACTS, ROOT


def main():
    if (ROOT / 'results').exists():
        raise ValueError('Existing optimization results must not be overwritten')
    paths = [*sorted(ROOT.glob('*.py')), ROOT / 'config.json',
             *sorted((EXPERIMENT / 'src').glob('*.py')), EXPERIMENT / 'data/collection.csv',
             EXPERIMENT / 'data/protocol.json', EXPERIMENT / 'configs/default.json']
    hashes = {p.relative_to(EXPERIMENT).as_posix(): digest(p) for p in paths}
    save_json(ROOT / 'source_hashes.json', hashes)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    run = dict(status='running', started_at_utc=datetime.now(timezone.utc).isoformat(),
               platform=platform.platform(), python=sys.version, gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
               packages={p: importlib.metadata.version(p) for p in ['torch','torchvision','numpy','scikit-learn','onnx','onnxruntime']},
               input_hashes=hashes, steps=[],
               evaluation_status='exploratory optimization; prior validation/test outcomes were already inspected')
    save_json(ROOT / 'run.json', run)
    try:
        with (ARTIFACTS / 'run.log').open('w', encoding='utf-8', newline='\n') as log:
            for module in ['train','evaluate','export']:
                command = [sys.executable, '-u', '-m', f'optimization.{module}']
                print('Running', module, flush=True)
                log.write(f'\n$ python -m optimization.{module}\n')
                log.flush()
                before = time.perf_counter()
                result = subprocess.run(command, cwd=EXPERIMENT, stdout=log, stderr=subprocess.STDOUT)
                run['steps'].append(dict(module=module, exit_code=result.returncode, seconds=time.perf_counter()-before))
                save_json(ROOT / 'run.json', run)
                result.check_returncode()
        if any(digest(EXPERIMENT / name) != value for name, value in hashes.items()):
            raise ValueError('An optimization input changed during execution')
        outputs = ['validation.json','artifacts/selection.json','artifacts/run.log','artifacts/export_checks.json',
                   'results/metrics.json','results/predictions.csv','results/confusion.png','docs/model.onnx','docs/model.json']
        if (ARTIFACTS / 'selected_head.npz').exists():
            outputs += ['artifacts/selected_head.npz']
        run.update(status='completed', outputs={name: digest(ROOT / name) for name in outputs})
    except Exception as error:
        run.update(status='failed', error=str(error))
        raise
    finally:
        run.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.perf_counter()-started)
        save_json(ROOT / 'run.json', run)
    print('Optimization, frozen evaluation and ONNX export completed.', flush=True)


if __name__ == '__main__':
    main()
