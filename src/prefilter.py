"""Optional zero-shot pre-filter for web candidates, run before the human review.

Openverse keyword search returns many off-topic photos (adverts, street scenes, people).
This script scores each unreviewed candidate with an open CLIP model (ViT-B/32 trained on
LAION-400M, weights from the open_clip GitHub release) against material prompts and
distractor prompts. Candidates whose best prompt is a distractor, or whose own class
gets little probability, are marked "drop" in data/candidates/review.csv with
sheet="prefilter". Everything that passes still goes through the human contact-sheet review.
CLIP never decides a label on its own and is not used for training or evaluation.

  python -m src.prefilter --weights path/to/vit_b_32-quickgelu-laion400m_e32-46683a32.pt
"""
import argparse
from collections import Counter

from .core import DATA, LABELS, open_rgb
from .webcollect import CAND, REVIEW_FIELDS, read_csv, write_csv

MATERIAL = {
    "paper": ["a photo of crumpled paper", "a photo of a newspaper", "a photo of paper sheets",
              "a photo of an envelope", "a photo of waste paper", "a photo of a paper bag"],
    "cardboard": ["a photo of a cardboard box", "a photo of corrugated cardboard", "a photo of flattened cardboard",
                  "a photo of a cardboard carton"],
    "plastic": ["a photo of a plastic bottle", "a photo of a plastic bag", "a photo of a plastic cup",
                "a photo of a plastic container", "a photo of plastic waste"],
    "metal": ["a photo of an aluminum can", "a photo of a tin can", "a photo of a metal lid",
              "a photo of aluminum foil", "a photo of a crushed soda can"],
    "glass": ["a photo of a glass bottle", "a photo of a glass jar", "a photo of broken glass",
              "a photo of a wine bottle", "a photo of a drinking glass"],
}
DISTRACTORS = ["a photo of people", "a portrait of a person", "a photo of a street", "a photo of a building",
               "a landscape photo", "a scanned newspaper advertisement", "a page of printed text",
               "a painting", "a cartoon or drawing", "a photo of a rock or mineral", "a photo of an animal",
               "a photo of food", "a photo of a room interior", "a photo of a vehicle", "a photo of a pile of mixed trash",
               "a photo of electronics", "a screenshot", "a photo of a sign", "a photo of a wooden object",
               "a photo of a ceramic object", "a photo of fabric or clothing"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--weights", required=True)
    p.add_argument("--min-prob", type=float, default=0.25, help="Least probability for the query's class")
    args = p.parse_args()
    import open_clip
    import torch
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32-quickgelu", pretrained=args.weights)
    tokenizer = open_clip.get_tokenizer("ViT-B-32-quickgelu")
    model.eval()
    prompts, owner = [], []
    for label in LABELS:
        prompts += MATERIAL[label]
        owner += [label] * len(MATERIAL[label])
    prompts += DISTRACTORS
    owner += ["other"] * len(DISTRACTORS)
    with torch.no_grad():
        text = model.encode_text(tokenizer(prompts))
        text /= text.norm(dim=-1, keepdim=True)
    cands = read_csv(CAND / "candidates.csv")
    review = {r["cid"]: r for r in read_csv(CAND / "review.csv")}
    scores = {r["cid"]: r for r in read_csv(CAND / "prefilter.csv")}
    todo = [r for r in cands if r["cid"] not in review and r["cid"] not in scores]
    print(f"Scoring {len(todo)} candidates", flush=True)
    for start in range(0, len(todo), 64):
        chunk = todo[start:start + 64]
        batch = torch.stack([preprocess(open_rgb(DATA / r["file"])) for r in chunk])
        with torch.no_grad():
            img = model.encode_image(batch)
            img /= img.norm(dim=-1, keepdim=True)
            probs = (100.0 * img @ text.T).softmax(dim=-1)
        for r, pr in zip(chunk, probs):
            per = {k: 0.0 for k in LABELS + ["other"]}
            for o, v in zip(owner, pr.tolist()):
                per[o] += v
            best = max(per, key=per.get)
            scores[r["cid"]] = dict(cid=r["cid"], label=r["label"], best=best, own=f"{per[r['label']]:.3f}",
                                    **{k: f"{per[k]:.3f}" for k in LABELS + ["other"]})
    write_csv(CAND / "prefilter.csv", list(scores.values()), ["cid", "label", "best", "own"] + LABELS + ["other"])
    dropped = Counter()
    for r in todo:
        s = scores[r["cid"]]
        # Keep when some material wins over every distractor group and is reasonably confident.
        # A different material than the query is kept too: the reviewer may relabel it.
        material_best = max(LABELS, key=lambda k: float(s[k]))
        keep = float(s[material_best]) >= args.min_prob and s["best"] != "other"
        if not keep:
            review[r["cid"]] = dict(cid=r["cid"], decision="drop", condition=r["auto_condition"], sheet="prefilter")
            dropped[r["label"]] += 1
    write_csv(CAND / "review.csv", list(review.values()), REVIEW_FIELDS)
    print("Dropped by prefilter:", dict(dropped))


if __name__ == "__main__":
    main()
