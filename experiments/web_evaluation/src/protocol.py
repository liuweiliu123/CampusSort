"""Check the identity of data, validation decisions and model files before testing."""
import hashlib
import json

from .core import CFG, DATA, RUN

FILES = ("knn.npz", "finetuned.pt", "public_only.pt")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_photos(rows):
    for row in rows:
        path = (DATA / row["path"]).resolve()
        if not path.is_relative_to(DATA.resolve()) or not path.is_file() or digest(path) != row["sha256"]:
            raise ValueError(f"Missing or changed photo: {row['path']}. Run python -m src.prepare again.")


def signature(rows):
    payload = json.dumps({"photos": rows, "config": CFG}, sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()


def model_hashes():
    return {name: digest(RUN / name) for name in FILES}


def check_lock(rows):
    lock = RUN / "selection.json"
    if not lock.exists():
        raise ValueError("No frozen model selection. Complete python -m src.train first.")
    info = json.loads(lock.read_text(encoding="utf-8"))
    if signature(rows) != info["all_data_signature"]:
        raise ValueError("Data membership or configuration changed after model selection.")
    if signature([r for r in rows if r["split"] != "test"]) != info["train_val_signature"]:
        raise ValueError("Training/validation data or config changed. Rerun model selection.")
    if model_hashes() != info["model_sha256"]:
        raise ValueError("A selected model file was replaced. Rebuild the frozen selection.")
    return info
