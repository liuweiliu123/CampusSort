"""Evaluate the frozen selected candidate once, retaining all previous results."""
import csv
import json

import numpy as np

from src.core import LABELS, RESULTS as OLD_RESULTS, save_json, setup
from src.metrics import paired_intervals, summary
from src.models import targets
from src.prepare import read_rows, require_coverage
from src.protocol import check_lock, digest, signature, verify_photos
from .model import ARTIFACTS, CFG, ROOT, infer, load_selected


def checked_selection(rows):
    original = check_lock(rows)
    selection = json.loads((ARTIFACTS / 'selection.json').read_text(encoding='utf-8'))
    if (selection['all_data_signature'] != signature(rows) or
            selection['config_sha256'] != digest(ROOT / 'config.json') or
            selection['reference_model_sha256'] != original['model_sha256']['finetuned.pt']):
        raise ValueError('Data, config or reference model changed after selection')
    return selection


def plot(metrics, dest):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(metrics), figsize=(18, 5), layout='constrained')
    for ax, (key, result) in zip(axes, metrics.items()):
        cm = np.array(result['confusion_matrix'])
        fraction = cm / cm.sum(1, keepdims=True)
        ax.imshow(fraction, cmap='Blues', vmin=0, vmax=1)
        for (r, c), value in np.ndenumerate(cm):
            ax.text(c, r, str(value), ha='center', va='center', color='white' if fraction[r,c] > .55 else '#16212d')
        ax.set_xticks(range(5), LABELS, rotation=35, ha='right')
        ax.set_yticks(range(5), LABELS)
        ax.set(title=f"{key} | accuracy {result['accuracy']:.1%}\nMacro-F1 {result['macro_f1']:.3f}", xlabel='Predicted', ylabel='True material')
    fig.suptitle('Exploratory optimization | unchanged, previously inspected web test set')
    fig.savefig(dest, dpi=160)
    plt.close(fig)


def main():
    device = setup(CFG['seed'])
    rows = read_rows()
    selection = checked_selection(rows)
    test = require_coverage(rows, 'test')
    verify_photos(test)
    output = ROOT / 'results'
    if output.exists():
        raise ValueError('Optimization results already exist; do not overwrite the exploratory evaluation')
    model, name = load_selected(selection)
    logits = infer(model.to(device), test, name, device)
    pred = logits.argmax(1)
    y = targets(test)
    with (OLD_RESULTS / 'final/predictions.csv').open(encoding='utf-8', newline='') as file:
        old = {r['sha256']: r for r in csv.DictReader(file)}
    assert len(old) == len(test) and all(r['label'] == old[r['sha256']]['truth'] for r in test)
    predictions = {key: np.array([LABELS.index(old[r['sha256']][key]) for r in test]) for key in ['A','B','C']}
    predictions['D'] = pred
    metrics = {key: summary(y, values) for key, values in predictions.items()}
    groups = [r['design_id'] for r in test]
    # Reuse the verified paired-cluster implementation with explicit comparison aliases.
    comparison = paired_intervals(y, {'A': predictions['B'], 'B': pred, 'C': predictions['A']}, groups)
    differences = {'D-B': comparison['B-A'], 'D-A': comparison['B-C']}
    output.mkdir()
    save_json(output / 'metrics.json', dict(models=metrics, differences=differences, class_order=LABELS,
              test_images=len(test), test_groups=len(set(groups)), test_signature=signature(test),
              evaluation_status='Exploratory optimization on a previously inspected test set; not a new blind test',
              selected=selection['selected'], head_sha256=selection['head_sha256'],
              accuracy_gain_over_B=metrics['D']['accuracy']-metrics['B']['accuracy'],
              macro_f1_gain_over_B=metrics['D']['macro_f1']-metrics['B']['macro_f1']))
    with (output / 'predictions.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['sha256','item_id','truth','A','B','C','D'])
        for i, row in enumerate(test):
            writer.writerow([row['sha256'], row['item_id'], row['label'], *[LABELS[p[i]] for p in predictions.values()]])
    plot(metrics, output / 'confusion.png')
    for key, values in metrics.items():
        print(f"{key}: accuracy={values['accuracy']:.4f}, macro-F1={values['macro_f1']:.4f}", flush=True)
    print('Paired intervals:', differences, flush=True)


if __name__ == '__main__':
    main()
