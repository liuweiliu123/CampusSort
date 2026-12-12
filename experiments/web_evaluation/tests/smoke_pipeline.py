"""Check A/B/C on disposable random images, without retaining scores."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]


def smoke():
    with tempfile.TemporaryDirectory(prefix='campussort-smoke-') as directory:
        root = Path(directory)
        shutil.copytree(REPO / 'src', root / 'src', ignore=shutil.ignore_patterns('__pycache__'))
        (root / 'configs').mkdir()
        cfg = json.loads((REPO / 'configs/default.json').read_text())
        cfg.update(epochs=1, learning_rates=[0.001], batch_size=10, bootstrap=50)
        (root / 'configs/default.json').write_text(json.dumps(cfg))
        sys.path.insert(0, str(root))
        from src import core
        from src.evaluate import evaluate
        from src.prepare import validate
        from src.train import fit_models
        from src.protocol import check_lock
        assert core.ROOT == root.resolve()
        core.RUN.mkdir()
        cached = REPO / 'artifacts/resnet18-f37072fd.pth'
        if cached.is_file():
            shutil.copy2(cached, core.RUN)
        rng = np.random.default_rng(441)
        rows = []
        for label in core.LABELS:
            for group in ['public', 'train', 'val', 'test', 'test2']:
                uid = f'{group}_{label}'
                split = 'train' if group == 'public' else 'test' if group == 'test2' else group
                source = 'trashnet' if group == 'public' else 'curated_train' if group == 'train' else 'web'
                path = core.DATA / f'{uid}.png'
                path.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(rng.integers(0, 255, (90, 120, 3), dtype=np.uint8)).save(path)
                rows.append(dict(path=path.relative_to(core.DATA).as_posix(), label=label, split=split,
                                 source=source, design_id=uid, item_id=uid, condition='synthetic_fixture',
                                 source_url='https://example.test/fixture', license='synthetic_fixture',
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        validate(rows)
        with contextlib.redirect_stdout(io.StringIO()):
            fit_models(rows)
            evaluate(rows)
        result = json.loads((core.RESULTS / 'final/metrics.json').read_text())
        assert result['test_images'] == 10 and result['test_groups'] == 10
        assert set(result['models']) == {'A', 'B', 'C'}
        assert (core.RESULTS / 'final/confusion.png').stat().st_size > 1000
        rows[-1]['sha256'] = 'changed'
        try:
            check_lock(rows)
        except ValueError as error:
            assert 'membership' in str(error)
        else:
            raise AssertionError('Changed test membership was accepted')
    print('A/B/C pipeline check passed. Synthetic scores discarded.')


if __name__ == '__main__':
    smoke()
