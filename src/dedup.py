"""Perceptual difference hashes for finding re-encoded or resized copies of the same picture."""
import numpy as np
from PIL import Image


def dhash(img, size=8):
    """64-bit difference hash of a PIL image."""
    small = np.asarray(img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS), dtype=np.int16)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def near_duplicates(rows, max_bits):
    """Yield (row_a, row_b, distance) for every pair whose dhash differs in at most max_bits bits."""
    if len(rows) < 2:
        return
    values = np.array([int(r["dhash"], 16) for r in rows], dtype=np.uint64)
    bytes_ = values.view(np.uint8).reshape(-1, 8)
    bits = np.unpackbits(bytes_, axis=1).astype(np.uint8)
    for i in range(len(rows) - 1):
        dist = (bits[i + 1:] != bits[i]).sum(axis=1)
        for j in np.nonzero(dist <= max_bits)[0]:
            yield rows[i], rows[i + 1 + j], int(dist[j])
