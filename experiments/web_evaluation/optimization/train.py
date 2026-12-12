"""Fit the declared candidates using train images; select using validation only."""
import json
import time

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.multiclass import OneVsRestClassifier
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from src.core import DATA, RESULTS as OLD_RESULTS, save_json, setup
from src.metrics import summary
from src.models import targets, restore, infer as old_infer
from src.prepare import read_rows, require_coverage
from src.protocol import check_lock, digest, signature, verify_photos
from .model import (ARTIFACTS, CACHE, CFG, ROOT, encoder, features, head_arrays,
                    head_from_arrays, scores)


def selection_data(rows):
    train, val = require_coverage(rows, 'train'), require_coverage(rows, 'val')
    assert all(r['split'] == 'train' for r in train)
    assert all(r['split'] == 'val' for r in val)
    return train, val


def fit_head(kind, x, y, c, gamma=None):
    if kind == 'linear':
        estimator = LogisticRegression(C=c, class_weight='balanced', max_iter=2000, random_state=CFG['seed'])
        estimator.fit(x, y)
    else:
        estimator = OneVsRestClassifier(SVC(kernel='precomputed', C=c, class_weight='balanced'))
        estimator.fit(rbf_kernel(x, gamma=gamma), y)
    return estimator, head_arrays(estimator, kind, x, gamma or 0)


def rank(trial):
    return trial['macro_f1'], trial['accuracy']


def main():
    device = setup(CFG['seed'])
    rows = read_rows()
    old_lock = check_lock(rows)
    if digest(DATA / 'collection.csv') != CFG['collection_sha256']:
        raise ValueError('The declared collection has changed')
    train, val = selection_data(rows)
    verify_photos(train + val)
    y, y_val = targets(train), targets(val)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    lock = ARTIFACTS / 'selection.json'
    lock.unlink(missing_ok=True)
    (ARTIFACTS / 'selected_head.npz').unlink(missing_ok=True)
    # Reference B participates in selection so a worse validation candidate is not promoted.
    reference, _ = restore('finetuned')
    reference_pred = old_infer(reference.to(device), val, device).argmax(1).numpy()
    ref = summary(y_val, reference_pred)
    trials = [dict(id='reference_B', backbone='resnet18', kind='reference',
                   accuracy=ref['accuracy'], macro_f1=ref['macro_f1'], predictions=reference_pred.tolist())]
    best = trials[0]
    del reference
    print('Reference B:', {k: v for k, v in best.items() if k != 'predictions'}, flush=True)
    provenance = {}
    for name in CFG['backbones']:
        started = time.perf_counter()
        net, provenance[name] = encoder(name)
        net = net.to(device)
        feature_key = dict(backbone=name, preprocessing=CFG['preprocessing'][name],
                           train_val_signature=signature(train+val), pretrained=provenance[name])
        cache = CACHE / f'{name}.npz'
        cache_meta = CACHE / f'{name}.json'
        if cache.exists() and cache_meta.exists() and json.loads(cache_meta.read_text()) == feature_key:
            with np.load(cache, allow_pickle=False) as file:
                x, xv = file['train'], file['val']
        else:
            x, xv = features(net, train, name, device), features(net, val, name, device)
            np.savez_compressed(cache, train=x, val=xv)
            save_json(cache_meta, feature_key)
        del net
        print(f'{name}: feature extraction completed in {time.perf_counter()-started:.1f}s', flush=True)
        grid = [('linear', c, None) for c in CFG['linear_C']]
        grid += [('rbf', c, gamma) for c in CFG['rbf_C'] for gamma in CFG['rbf_gamma']]
        with threadpool_limits(limits=6):
            for kind, c, gamma in grid:
                estimator, arrays = fit_head(kind, x, y, c, gamma)
                head = head_from_arrays(kind, arrays)
                logits = scores(head, xv)
                sklearn_scores = estimator.decision_function(xv if kind == 'linear' else rbf_kernel(xv, x, gamma=gamma))
                np.testing.assert_allclose(logits, sklearn_scores, atol=5e-4, rtol=1e-3)
                pred = logits.argmax(1)
                if not np.array_equal(pred, sklearn_scores.argmax(1)):
                    raise ValueError('Classifier conversion changed validation predictions')
                result = summary(y_val, pred)
                trial = dict(id=f'{name}_{kind}_C{c}_g{gamma}', backbone=name, kind=kind, C=c, gamma=gamma,
                             accuracy=result['accuracy'], macro_f1=result['macro_f1'], predictions=pred.tolist(),
                             conversion_max_error=float(np.abs(logits-sklearn_scores).max()))
                trials.append(trial)
                print({k: v for k, v in trial.items() if k != 'predictions'}, flush=True)
                if rank(trial) > rank(best):
                    best = trial
                    np.savez_compressed(ARTIFACTS / 'selected_head.npz', **arrays)
                save_json(ROOT / 'validation.json', dict(trials=trials, selected=best))
    assert len(trials) == CFG['candidate_count']
    if best['kind'] == 'reference':
        (ARTIFACTS / 'selected_head.npz').unlink(missing_ok=True)
    result = dict(selected=best, trials=trials, pretrained=provenance,
                  train_val_signature=signature(train+val), all_data_signature=signature(rows),
                  config_sha256=digest(ROOT / 'config.json'),
                  reference_model_sha256=old_lock['model_sha256']['finetuned.pt'],
                  head_sha256=digest(ARTIFACTS / 'selected_head.npz') if best['kind'] != 'reference' else None,
                  selection_metric='validation macro-F1, then accuracy; first candidate breaks exact ties',
                  test_accessed_for_selection=False)
    save_json(ROOT / 'validation.json', result)
    save_json(lock, result)
    print('SELECTION FROZEN:', {k: v for k, v in best.items() if k != 'predictions'}, flush=True)


if __name__ == '__main__':
    main()
