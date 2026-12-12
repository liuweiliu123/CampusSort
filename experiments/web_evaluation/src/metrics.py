"""Five-class metrics and paired bootstrap intervals over complete clusters."""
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
    """Resample whole source/product clusters, including mixed-material clusters.

    Class stratification would split authors/products spanning materials and
    incorrectly treat their correlated images as independent observations.
    """
    y, groups = np.asarray(y), np.asarray(groups)
    draws = CFG["bootstrap"] if draws is None else draws
    rng = np.random.default_rng(CFG["seed"] if seed is None else seed)
    models = list(predictions)
    idx = {name: models.index(name) for name in models}
    for label in range(N):
        ids = np.unique(groups[y == label])
        if len(ids) < 2:
            raise ValueError(f"Need at least two test groups for {LABELS[label]} to estimate an interval.")
    ids = np.unique(groups)
    votes = np.array([[confusion(y[groups == group], np.asarray(p)[groups == group])
                       for p in predictions.values()] for group in ids])
    # The same cluster multiplicities are used for all three models.
    weights = rng.multinomial(len(ids), np.full(len(ids), 1/len(ids)), size=draws)
    cms = (weights @ votes.reshape(len(ids), -1)).reshape(draws, len(models), N, N)
    f1 = f1s(cms).mean(-1)
    observed = {k: summary(y, v)["macro_f1"] for k, v in predictions.items()}
    output = {}
    for a, b in [("B", "A"), ("B", "C")]:
        delta = f1[:, idx[a]] - f1[:, idx[b]]
        lo, hi = np.quantile(delta, [0.025, 0.975])
        output[f"{a}-{b}"] = dict(macro_f1_difference=observed[a]-observed[b],
                                   ci95=[float(lo), float(hi)], draws=draws,
                                   unit="complete author/product cluster", stratified_by=None,
                                   clusters=len(ids))
    return output
