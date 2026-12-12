"""Select the kNN and fine-tuned models on web validation data, then fit the plain-background control."""
import argparse
import sys

from . import baseline
from .core import CFG, LABELS, RESULTS, RUN, save_json, setup
from .metrics import summary
from .models import backbone, fit_epoch, infer, loader, save, targets, trainable
from .prepare import read_rows, require_coverage
from .protocol import model_hashes, signature, verify_photos


def fit_models(rows):
    train = require_coverage(rows, "train")
    val = require_coverage(rows, "val")
    # Experiment C: the same recipe trained only on plain-background (product-style) images.
    plain = [row for row in train if row["condition"] == "plain"]
    missing = set(LABELS) - {row["label"] for row in plain}
    if missing:
        raise ValueError(f"No plain-background training images for {', '.join(sorted(missing))}.")
    verify_photos(train + val)
    device = setup()
    print(f"Training on {device}. Training images: {len(train)}. Validation images: {len(val)}.")
    lock = RUN / "selection.json"
    # A failed rerun must never leave the previous lock pointing at partial artifacts.
    lock.unlink(missing_ok=True)
    print("A: selecting k for frozen ResNet-18 + kNN", flush=True)
    knn = baseline.select(train, val, device)
    print("Selected", knn["selected"], flush=True)
    trials, best = [], None
    y_val = targets(val)
    for scope in CFG["unfreeze"]:
        for lr in CFG["learning_rates"]:
            setup()
            model = backbone().to(device)
            optimizer = trainable(model, scope, lr)
            batches = loader(train, augment=True)
            for epoch in range(1, CFG["epochs"] + 1):
                loss = fit_epoch(model, batches, optimizer, device, scope)
                pred = infer(model, val, device).argmax(dim=1).numpy()
                score = summary(y_val, pred)["macro_f1"]
                trial = dict(scope=scope, head_lr=lr, epochs=epoch, macro_f1=score, training_loss=loss)
                trials.append(trial)
                print("B:", trial, flush=True)
                if best is None or score > best["macro_f1"]:
                    best = trial
                    save(model, "finetuned", dict(stage="web", source="self-collected web images",
                                                 images=len(train), selection=best))
    # C reuses exactly B's configuration; it makes no new decisions on validation or test data.
    setup()
    model = backbone().to(device)
    optimizer = trainable(model, best["scope"], best["head_lr"])
    batches = loader(plain, augment=True)
    losses = []
    for epoch in range(best["epochs"]):
        losses.append(fit_epoch(model, batches, optimizer, device, best["scope"]))
        print(f"C: epoch {epoch + 1} loss {losses[-1]:.4f}", flush=True)
    control = {key: best[key] for key in ["scope", "head_lr", "epochs"]}
    save(model, "plain_only", dict(stage="control", source="plain-background web training images", images=len(plain),
                                   config=control, training_loss=losses))
    record = dict(A=knn, B={"selected": best, "trials": trials}, C=control,
                  train_val_signature=signature([r for r in rows if r["split"] != "test"]),
                  model_sha256=model_hashes(), seed=CFG["seed"])
    save_json(RESULTS / "validation.json", record)
    save_json(lock, record)
    print("Selection frozen. View results/validation.json before running the final evaluation.")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    fit_models(read_rows())


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
