"""Exercise the complete experiment on temporary random pixels; produce no project metrics."""
import hashlib
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]


def smoke():
    with tempfile.TemporaryDirectory(prefix="campussort-check-") as directory:
        root = Path(directory)
        shutil.copytree(REPO / "src", root / "src", ignore=shutil.ignore_patterns("__pycache__"))
        (root / "configs").mkdir()
        cfg = json.loads((REPO / "configs/default.json").read_text())
        cfg.update(epochs=1, learning_rates=[0.001], batch_size=10, bootstrap=50)
        (root / "configs/default.json").write_text(json.dumps(cfg))
        sys.path.insert(0, str(root))
        from src import core
        from src.collect import collect
        from src.evaluate import evaluate
        from src.prepare import campus_rows, validate
        from src.train import fit_models
        from src.protocol import check_lock
        assert core.ROOT == root.resolve()
        core.RUN.mkdir()
        filename = "resnet18-f37072fd.pth"
        if (REPO / "artifacts" / filename).exists():
            shutil.copy(REPO / "artifacts" / filename, core.RUN / filename)
        rng = np.random.default_rng(441)
        rows = []
        for label in core.LABELS:
            for group in ["public", "train", "val", "test", "test2"]:
                uid = f"{group}_{label}"
                split = "test" if group == "test2" else group
                path = root / "incoming" / uid / "desk_1.png"
                if group == "public":
                    path = core.DATA / "raw" / f"{uid}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                pixels = rng.integers(0, 255, size=(90,120,3), dtype=np.uint8)
                Image.fromarray(pixels).save(path)
                if group == "public":
                    rows.append(dict(path=path.relative_to(core.DATA).as_posix(), split="train",
                                     source="trashnet", label=label, item_id=uid, design_id=uid,
                                     condition="fixture", sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                else:
                    with contextlib.redirect_stdout(io.StringIO()):
                        collect(split, label, uid, uid, [path])
                    assert path.exists()
        rows += list(campus_rows())
        validate(rows)
        with contextlib.redirect_stdout(io.StringIO()):
            fit_models(rows)
            evaluate(rows)
        report = json.loads((core.RESULTS / "final/metrics.json").read_text())
        assert report["test_images"] == 10 and report["distinct_test_items"] == 10
        assert set(report["models"]) == {"A","B","C"}
        assert (core.RESULTS / "final/confusion.png").stat().st_size > 1000
        assert len((core.RESULTS / "final/predictions.csv").read_text().splitlines()) == 11
        assert len(report["differences"]) == 2
        rows[0]["sha256"] = "changed"
        try:
            check_lock(rows)
        except ValueError as error:
            assert "config changed" in str(error)
        else:
            raise AssertionError("The validation lock accepted a modified manifest")
    print("Pipeline smoke check passed with temporary random images. No scores retained.")


if __name__ == "__main__":
    smoke()
