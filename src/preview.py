"""Fit a quick demo model on the web training split only. No validation or test data is used."""
from collections import Counter
from torch.utils.data import DataLoader

from .core import CFG, LABELS, RESULTS, save_json, setup
from .models import backbone, cache_prefix, fit_epoch, save, trainable
from .prepare import read_rows


def main():
    device = setup()
    rows = [r for r in read_rows() if r["split"] == "train"]
    print(f"Preview: {len(rows)} web training images, device={device}", flush=True)
    model = backbone().to(device)
    optimizer = trainable(model, "layer4", 0.001)
    views = [cache_prefix(model, rows, device, aug) for aug in [False, True]]
    losses = []
    for epoch in range(4):
        batches = DataLoader(views[epoch % 2], batch_size=CFG["batch_size"], shuffle=True)
        loss = fit_epoch(model, batches, optimizer, device, "layer4", cached=True)
        losses.append(round(loss, 6))
        print(f"Epoch {epoch + 1}/4 training loss {loss:.4f}", flush=True)
    counts = Counter(r["label"] for r in rows)
    info = dict(stage="preview", source="self-collected web images (train split)", images=len(rows),
                counts={s: counts[s] for s in LABELS}, seed=CFG["seed"], scope="layer4",
                head_lr=0.001, layer4_lr=0.0001, epochs=4, training_loss=losses,
                test_evaluation=False)
    save(model, "preview", info)
    save_json(RESULTS / "preview.json", info)
    print("Saved artifacts/preview.pt. No test evaluation was performed.")


if __name__ == "__main__":
    main()
