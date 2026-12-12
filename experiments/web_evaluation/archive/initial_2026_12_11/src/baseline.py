"""Experiment A: kNN on normalized, frozen ImageNet ResNet-18 features."""
import numpy as np
from sklearn.neighbors import KNeighborsClassifier

from .core import CFG, RUN
from .metrics import summary
from .models import backbone, frozen_features, targets


def select(train, val, device):
    model = backbone().to(device)
    features, y = frozen_features(model, train, device), targets(train)
    val_features = frozen_features(model, val, device)
    trials = []
    for k in CFG["knn_k"]:
        if k > len(y):
            continue
        estimator = KNeighborsClassifier(n_neighbors=k, metric="euclidean", algorithm="brute")
        pred = estimator.fit(features, y).predict(val_features)
        trials.append({"k": k, "macro_f1": summary(targets(val), pred)["macro_f1"]})
    chosen = max(trials, key=lambda r: (r["macro_f1"], -r["k"]))
    np.savez_compressed(RUN / "knn.npz", features=features, y=y, k=chosen["k"])
    return dict(selected=chosen, trials=trials)


def predict(test, device):
    with np.load(RUN / "knn.npz", allow_pickle=False) as ref:
        knn = KNeighborsClassifier(n_neighbors=int(ref["k"]), metric="euclidean", algorithm="brute")
        knn.fit(ref["features"], ref["y"])
    return knn.predict(frozen_features(backbone().to(device), test, device))
