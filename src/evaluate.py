"""Score the three frozen methods once on the same self-collected web test set."""
import argparse
import csv
from collections import Counter
import sys

import numpy as np

from . import baseline
from .core import CFG, LABELS, RESULTS, save_json, setup
from .metrics import paired_intervals, summary
from .models import infer, restore, targets
from .prepare import read_rows, require_coverage
from .protocol import check_lock, signature, verify_photos


def plot_matrices(metrics, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(14, 5), layout="constrained")
    titles = {"A": "Frozen features + kNN", "B": "Fine-tuned ResNet-18", "C": "Plain-background only"}
    for ax, (key, values) in zip(axes, metrics.items()):
        cm = np.array(values["confusion_matrix"])
        share = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(share, cmap="Greens", vmin=0, vmax=1)
        for (r, c), value in np.ndenumerate(cm):
            ax.text(c, r, str(value), ha="center", va="center",
                    color="white" if share[r,c] > 0.55 else "#122521")
        ax.set_xticks(range(len(LABELS)), LABELS, rotation=35, ha="right")
        ax.set_yticks(range(len(LABELS)), LABELS)
        ax.set(xlabel="Predicted", ylabel="True material",
               title=f"{key}   {titles[key]}\nMacro-F1 = {values['macro_f1']:.3f}")
    fig.suptitle("Web test images   |   Counts by class, shaded by within-class fraction")
    fig.savefig(output, dpi=190)
    plt.close(fig)


def evaluate(rows):
    test = require_coverage(rows, "test")
    lock = check_lock(rows)
    verify_photos(rows)
    y = targets(test)
    groups = [r["design_id"] for r in test]
    count = Counter((r["label"], r["design_id"]) for r in test)
    if any(sum(label == name for label, _ in count) < 2 for name in LABELS):
        raise ValueError("Use at least two different source groups per class for the paired interval.")
    device = setup()
    out = RESULTS / "final"
    if out.exists():
        raise ValueError("results/final already exists. Archive it before a distinct evaluation.")
    predictions = {"A": baseline.predict(test, device)}
    for key, model_name in [("B", "finetuned"), ("C", "plain_only")]:
        model, _ = restore(model_name)
        predictions[key] = infer(model.to(device), test, device).argmax(dim=1).numpy()
    results = {k: summary(y, p) for k, p in predictions.items()}
    comparison = paired_intervals(y, predictions, groups)
    conditions = np.array([r["condition"] for r in test])
    by_condition = {}
    for cond in CFG["conditions"]:
        mask = conditions == cond
        if mask.any():
            by_condition[cond] = {k: dict(images=int(mask.sum()), **{m: v for m, v in summary(y[mask], p[mask]).items()
                                                                      if m in ("accuracy", "macro_f1")})
                                  for k, p in predictions.items()}
    report = dict(models=results, by_condition=by_condition, differences=comparison, class_order=LABELS,
                  test_images=len(test), distinct_test_groups=len(set(groups)), test_signature=signature(test),
                  train_val_signature=lock["train_val_signature"], model_sha256=lock["model_sha256"],
                  target=dict(macro_f1=0.80, minimum_recall=0.70),
                  proposed_meets_target=results["B"]["macro_f1"] >= 0.80 and
                  all(v["recall"] >= 0.70 for v in results["B"]["per_class"].values()),
                  seed=CFG["seed"])
    out.mkdir(parents=True)
    save_json(out / "metrics.json", report)
    with (out / "predictions.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["path", "design_id", "condition", "truth", *predictions])
        for i, row in enumerate(test):
            writer.writerow([row["path"], row["design_id"], row["condition"], row["label"],
                             *[LABELS[p[i]] for p in predictions.values()]])
    plot_matrices(results, out / "confusion.png")
    for key, values in results.items():
        print(f"{key} macro-F1={values['macro_f1']:.3f}  accuracy={values['accuracy']:.3f}")
    for cond, values in by_condition.items():
        print(cond, {k: round(v["macro_f1"], 3) for k, v in values.items()})
    print(comparison)
    print("Saved", out)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    evaluate(read_rows())


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
