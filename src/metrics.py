"""Five-class metrics and paired, stratified cluster bootstrap intervals."""
import numpy as np

from .core import CFG, LABELS

N = len(LABELS)


def confusion(y, pred):
    out = np.zeros((N, N), dtype=np.int64)
    np.add.at(out, (np.asarray(y, dtype=int), np.asarray(pred, dtype=int)), 1)
    return out


def _divide(a, b):
    return np.divide(a, b, out=np.zeros_like(a, dtype=float), where=b != 0)


def f1s(cm):
    return _divide(2 * np.diagonal(cm, axis1=-2, axis2=-1), cm.sum(-1) + cm.sum(-2))


def summary(y, pred):
    cm = confusion(y, pred)
    if not cm.sum():
        raise ValueError("No predictions to evaluate")
    tp = cm.diagonal()
    precision, recall = _divide(tp, cm.sum(0)), _divide(tp, cm.sum(1))
    f1 = f1s(cm)
    per_class = {name: dict(precision=float(precision[i]), recall=float(recall[i]),
                           f1=float(f1[i]), support=int(cm[i].sum()))
                 for i, name in enumerate(LABELS)}
    return dict(accuracy=float(tp.sum() / cm.sum()), macro_f1=float(f1.mean()),
                per_class=per_class, confusion_matrix=cm.tolist())


def paired_intervals(y, predictions, groups, draws=None, seed=None):
    """Resample source groups within each true class. Use the same draw for all models."""
    y, groups = np.asarray(y), np.asarray(groups)
    draws = CFG["bootstrap"] if draws is None else draws
    rng = np.random.default_rng(CFG["seed"] if seed is None else seed)
    models = list(predictions)
    idx = {name: models.index(name) for name in models}
    cms = np.zeros((draws, len(models), N, N), dtype=np.int64)
    if any(len(set(y[groups == g])) != 1 for g in np.unique(groups)):
        raise ValueError("Each bootstrap group must have one true class.")
    for label in range(N):
        ids = np.unique(groups[y == label])
        if len(ids) < 2:
            raise ValueError(f"Need at least two distinct test source groups for {LABELS[label]} to estimate an interval.")
        votes = np.array([[np.bincount(np.asarray(p)[groups == group], minlength=N)
                           for p in predictions.values()] for group in ids])
        # Multinomial weights implement a cluster bootstrap without copying the photos.
        weights = rng.multinomial(len(ids), np.full(len(ids), 1/len(ids)), size=draws)
        cms[:, :, label, :] = (weights @ votes.reshape(len(ids), -1)).reshape(draws, len(models), N)
    f1 = f1s(cms).mean(-1)
    observed = {k: summary(y, v)["macro_f1"] for k, v in predictions.items()}
    output = {}
    for a, b in [("B", "A"), ("B", "C")]:
        delta = f1[:, idx[a]] - f1[:, idx[b]]
        lo, hi = np.quantile(delta, [0.025, 0.975])
        output[f"{a}-{b}"] = dict(macro_f1_difference=observed[a]-observed[b],
                                   ci95=[float(lo), float(hi)], draws=draws,
                                   unit="source group (design_id)", stratified_by="material")
    return output
