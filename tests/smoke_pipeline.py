"""Exercise the complete experiment on temporary random pixels; produce no project metrics."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]


def smoke():
    os.environ["CAMPUSSORT_RANDOM_INIT"] = "1"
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
        from src.prepare import validate, web_rows
        from src.train import fit_models
        from src.protocol import check_lock
        assert core.ROOT == root.resolve()
        core.RUN.mkdir()
        rng = np.random.default_rng(441)
        meta = dict(page_url="https://example.org/photo", creator="tester", license="cc0")
        for label in core.LABELS:
            for group in ["train", "train2", "val", "test", "test2"]:
                uid = f"{group}_{label}"
                split = group.rstrip("2")
                condition = "plain" if group == "train" else "scene"
                path = root / "incoming" / uid / "img_1.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                pixels = rng.integers(0, 255, size=(90,120,3), dtype=np.uint8)
                Image.fromarray(pixels).save(path)
                with contextlib.redirect_stdout(io.StringIO()):
                    collect(split, label, uid, uid, condition, [path], meta)
                assert path.exists()
        rows = list(web_rows())
        validate(rows)
        assert len(rows) == 25
        with contextlib.redirect_stdout(io.StringIO()):
            fit_models(rows)
            evaluate(rows)
        report = json.loads((core.RESULTS / "final/metrics.json").read_text())
        assert report["test_images"] == 10 and report["distinct_test_groups"] == 10
        assert set(report["models"]) == {"A","B","C"}
        assert set(report["by_condition"]) == {"scene"}
        assert (core.RESULTS / "final/confusion.png").stat().st_size > 1000
        assert len((core.RESULTS / "final/predictions.csv").read_text().splitlines()) == 11
        assert len(report["differences"]) == 2
        next(r for r in rows if r["split"] == "train")["sha256"] = "changed"
        try:
            check_lock(rows)
        except ValueError as error:
            assert "config changed" in str(error)
        else:
            raise AssertionError("The validation lock accepted a modified manifest")
    print("Pipeline smoke check passed with temporary random images. No scores retained.")


if __name__ == "__main__":
    smoke()
