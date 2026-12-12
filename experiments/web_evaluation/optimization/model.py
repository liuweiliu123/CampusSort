"""Frozen image encoders and exportable linear/RBF classification heads."""
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms as T

from src.core import DATA, LABELS, ROOT as EXPERIMENT, RUN as ORIGINAL_RUN, open_rgb
from src.models import backbone as original_backbone
from src.protocol import digest

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
ARTIFACTS = ROOT / 'artifacts'
CACHE = ROOT / 'cache'


def transform(name):
    cfg = CFG['preprocessing'][name]
    return T.Compose([T.Resize(cfg['resize'], interpolation=T.InterpolationMode.BILINEAR),
                      T.CenterCrop(cfg['crop']), T.ToTensor(), T.Normalize(cfg['mean'], cfg['std'])])


def encoder(name):
    torch.hub.set_dir(str(EXPERIMENT.parents[1] / 'artifacts/torch_hub'))
    if name == 'resnet18':
        net = original_backbone()
        net.fc = nn.Identity()
        path = ORIGINAL_RUN / 'resnet18-f37072fd.pth'
        if not path.exists():
            path = Path(torch.hub.get_dir()) / 'checkpoints/resnet18-f37072fd.pth'
    elif name == 'efficientnet_v2_s':
        weights = models.EfficientNet_V2_S_Weights.IMAGENET1K_V1
        if weights.url != CFG['pretrained_sources'][name]:
            raise ValueError('Unexpected pretrained weight version')
        net = models.efficientnet_v2_s(weights=weights, progress=False)
        net.classifier = nn.Identity()
        path = Path(torch.hub.get_dir()) / 'checkpoints/efficientnet_v2_s-dd5fe13b.pth'
    else:
        raise ValueError(name)
    checksum = digest(path)
    if checksum != CFG['pretrained_sha256'][name]:
        raise ValueError('Pretrained weights do not match the declared checksum')
    return net.requires_grad_(False).eval(), dict(url=CFG['pretrained_sources'][name], sha256=checksum)


class Photos(Dataset):
    def __init__(self, rows, name):
        self.rows, self.transform = rows, transform(name)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        return self.transform(open_rgb(DATA / self.rows[i]['path']))


@torch.inference_mode()
def features(net, rows, name, device):
    out = []
    batches = DataLoader(Photos(rows, name), batch_size=CFG['batch_size'])
    for i, x in enumerate(batches):
        out.append(nn.functional.normalize(net(x.to(device)), dim=1).cpu().numpy())
        if (i+1) % 40 == 0:
            print(f'{name}: encoded {min((i+1)*CFG["batch_size"], len(rows))}/{len(rows)}', flush=True)
    return np.concatenate(out)


class LinearHead(nn.Module):
    def __init__(self, weight, bias):
        super().__init__()
        self.register_buffer('weight', torch.as_tensor(weight, dtype=torch.float32))
        self.register_buffer('bias', torch.as_tensor(bias, dtype=torch.float32))

    def forward(self, x):
        return nn.functional.linear(x, self.weight, self.bias)


class RBFHead(nn.Module):
    def __init__(self, prototypes, weight, bias, gamma):
        super().__init__()
        self.register_buffer('prototypes', torch.as_tensor(prototypes, dtype=torch.float32))
        self.register_buffer('norms', (self.prototypes*self.prototypes).sum(1))
        self.register_buffer('weight', torch.as_tensor(weight, dtype=torch.float32))
        self.register_buffer('bias', torch.as_tensor(bias, dtype=torch.float32))
        self.gamma = float(gamma)

    def forward(self, x):
        distance = ((x*x).sum(1, keepdim=True) + self.norms - 2*x@self.prototypes.T).clamp_min(0)
        return nn.functional.linear(torch.exp(-self.gamma*distance), self.weight, self.bias)


class Classifier(nn.Module):
    def __init__(self, net, head):
        super().__init__()
        self.encoder, self.head = net, head

    def forward(self, x):
        return self.head(nn.functional.normalize(self.encoder(x), dim=1))


def head_arrays(estimator, kind, x, gamma=0):
    if kind == 'linear':
        return dict(weight=estimator.coef_.astype('float32'), bias=estimator.intercept_.astype('float32'))
    weight = np.zeros((len(LABELS), len(x)), dtype=np.float32)
    for i, model in enumerate(estimator.estimators_):
        weight[i, model.support_] = model.dual_coef_[0]
    used = np.any(weight != 0, axis=0)
    return dict(prototypes=x[used].astype('float32'), weight=weight[:, used],
                bias=np.array([m.intercept_[0] for m in estimator.estimators_], dtype=np.float32),
                gamma=np.array(gamma))


def head_from_arrays(kind, arrays):
    return LinearHead(arrays['weight'], arrays['bias']) if kind == 'linear' else RBFHead(**arrays)


@torch.inference_mode()
def scores(head, x):
    return head(torch.as_tensor(x, dtype=torch.float32)).numpy()


def load_selected(selection):
    if selection['selected']['kind'] == 'reference':
        from src.models import restore
        return restore('finetuned')[0], 'resnet18'
    chosen = selection['selected']
    net, provenance = encoder(chosen['backbone'])
    if provenance != selection['pretrained'][chosen['backbone']]:
        raise ValueError('Pretrained weights changed after selection')
    path = ARTIFACTS / 'selected_head.npz'
    if digest(path) != selection['head_sha256']:
        raise ValueError('Selected head changed after selection')
    with np.load(path, allow_pickle=False) as file:
        head = head_from_arrays(chosen['kind'], dict(file))
    return Classifier(net, head).eval(), chosen['backbone']


@torch.inference_mode()
def infer(net, rows, name, device):
    return np.concatenate([net(x.to(device)).cpu().numpy() for x in
                           DataLoader(Photos(rows, name), batch_size=CFG['batch_size'])])
