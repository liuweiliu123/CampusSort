"""ResNet-18 feature extraction, head fitting and partial fine-tuning."""
from hashlib import sha256
import os

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset, TensorDataset
from torchvision.models import ResNet18_Weights, resnet18

from .core import CFG, DATA, LABELS, RUN, open_rgb, transforms


class Photos(Dataset):
    def __init__(self, rows, augment=False):
        self.rows, self.transform = rows, transforms(augment)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        return self.transform(open_rgb(DATA / row["path"])), LABELS.index(row["label"])


def loader(rows, augment=False):
    workers = 2 if torch.cuda.is_available() else 0
    return DataLoader(Photos(rows, augment), batch_size=CFG["batch_size"], shuffle=augment,
                      num_workers=workers, pin_memory=workers > 0)


def backbone():
    if os.environ.get("CAMPUSSORT_RANDOM_INIT") == "1":
        # Software tests only: avoids downloading ImageNet weights. Never use for reported results.
        torch.manual_seed(0)
        return resnet18(weights=None)
    custom = os.environ.get("CAMPUSSORT_WEIGHTS")
    if custom:
        # Pilot runs where download.pytorch.org is unreachable, e.g. timm's ImageNet-1k ResNet-18
        # (resnet18_a1_0-d63eafa0.pth from the pytorch-image-models GitHub release). Report final
        # numbers with the torchvision IMAGENET1K_V1 weights.
        print(f"Using ImageNet weights from {custom}", flush=True)
        model = resnet18(weights=None)
        model.load_state_dict(torch.load(custom, map_location="cpu", weights_only=True))
        return model
    cached = RUN / "resnet18-f37072fd.pth"
    if cached.exists():
        if sha256(cached.read_bytes()).hexdigest() != "f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec":
            raise ValueError("Unrecognized ImageNet weight file.")
        model = resnet18(weights=None)
        model.load_state_dict(torch.load(cached, map_location="cpu", weights_only=True))
        return model
    return resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)


def restore(name):
    checkpoint = torch.load(RUN / f"{name}.pt", map_location="cpu", weights_only=True)
    if checkpoint["labels"] != LABELS or checkpoint["image"] != CFG["image"]:
        raise ValueError("Checkpoint does not match the current label order or image settings.")
    model = resnet18(weights=None, num_classes=len(LABELS))
    model.load_state_dict(checkpoint["state"])
    return model.eval(), checkpoint["info"]


def save(model, name, info):
    torch.save(dict(state=model.state_dict(), labels=LABELS, image=CFG["image"], info=info),
               RUN / f"{name}.pt")


@torch.no_grad()
def infer(model, rows, device):
    model.eval()
    return torch.cat([model(x.to(device)).cpu() for x, _ in loader(rows)])


def frozen_features(model, rows, device):
    encoder = nn.Sequential(*list(model.children())[:-1], nn.Flatten()).to(device)
    return nn.functional.normalize(infer(encoder, rows, device), dim=1).numpy()


@torch.no_grad()
def cache_prefix(model, rows, device, augment):
    # Only the final residual block and head can change. Keep earlier blocks in eval mode.
    prefix = nn.Sequential(*list(model.children())[:-3]).eval()
    chunks, labels = [], []
    for i, (x, y) in enumerate(loader(rows, augment)):
        chunks.append(prefix(x.to(device)).cpu())
        labels.append(y)
        if (i + 1) % 15 == 0:
            print(f"  encoded {sum(len(a) for a in labels)}/{len(rows)}", flush=True)
    return TensorDataset(torch.cat(chunks), torch.cat(labels))


def trainable(model, scope, lr):
    model.requires_grad_(False).eval()
    model.fc = nn.Linear(model.fc.in_features, len(LABELS)).to(next(model.parameters()).device)
    if scope == "layer4":
        model.layer4.requires_grad_(True)
    groups = [{"params": model.fc.parameters(), "lr": lr}]
    if scope == "layer4":
        groups.append({"params": model.layer4.parameters(), "lr": lr * 0.1})
    return torch.optim.AdamW(groups, weight_decay=1e-4)


def fit_epoch(model, batches, optimizer, device, scope, cached=False):
    model.eval()
    model.fc.train()
    if scope == "layer4":
        model.layer4.train()
    head = nn.Sequential(model.layer4, model.avgpool, nn.Flatten(), model.fc) if cached else model
    total, count = 0.0, 0
    for x, y in batches:
        x, y = x.to(device), y.to(device)
        optimizer.zero_grad(set_to_none=True)
        loss = nn.functional.cross_entropy(head(x), y)
        loss.backward()
        optimizer.step()
        total += float(loss.detach()) * len(y)
        count += len(y)
    return total / count


def targets(rows):
    return np.array([LABELS.index(r["label"]) for r in rows])
