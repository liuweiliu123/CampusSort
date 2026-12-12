"""Collect CC-licensed web images through the Openverse search engine, review them, then split them.

Openverse (openverse.org) is a search engine for openly licensed media, not an ML dataset.
Every image keeps its page URL, creator and license so the report can attribute it.

  python -m src.webcollect search            # query Openverse and download candidates
  python -m src.webcollect sheets            # numbered contact sheets for human review
  python -m src.webcollect review --label glass --sheet 0 --drop 3,9 --relabel 5:plastic --plain 1,2
  python -m src.webcollect status            # how many reviewed images each class has
  python -m src.webcollect assign --scale 0.2   # pilot split (40/8/12 per class)
  python -m src.webcollect assign            # full split (200/40/60 per class), keeps earlier placements
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import io
import json
import os
import random
import re
import shutil
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image, ImageDraw

from .core import CFG, DATA, LABELS, open_rgb
from .dedup import dhash, near_duplicates
from .prepare import WEB, read_sources, write_sources

API = "https://api.openverse.org/v1/images/"
CAND = DATA / "candidates"
FIELDS = ["cid", "label", "query", "provider", "page_url", "image_url", "creator", "creator_url",
          "license", "license_version", "license_url", "title", "file", "sha256", "dhash", "auto_condition"]
REVIEW_FIELDS = ["cid", "decision", "condition", "sheet"]
UA = "CampusSort-course-project/1.0 (educational image collection)"

# Short, concrete object phrases. Openverse relevance drops quickly after the first pages,
# so many specific queries with two pages each beat a few broad ones.
QUERIES = {
    "paper": ["crumpled paper", "paper ball", "scrap paper", "waste paper basket", "torn paper",
              "stack of newspapers", "newspaper recycling", "old newspapers", "pile of paper", "paper recycling",
              "shredded paper", "envelopes", "paper bag", "printer paper", "sheet of paper", "folded paper",
              "paper napkin", "magazines pile", "receipt", "wrapping paper", "paper airplane", "junk mail",
              "flyers", "paper waste", "crumpled newspaper"],
    "cardboard": ["cardboard box", "cardboard boxes", "corrugated cardboard", "flattened cardboard",
                  "cardboard recycling", "cardboard waste", "carton box", "shipping box", "moving boxes",
                  "pizza box", "cereal box", "cardboard tube", "egg carton", "shoebox", "empty box",
                  "amazon box", "cardboard bale", "cardboard pile", "torn cardboard", "brown box", "parcel box",
                  "delivery box", "cardboard packaging", "tissue box", "crushed cardboard box", "cardboard boxes street",
                  "discarded cardboard", "cardboard on sidewalk", "stack of cardboard", "box recycling",
                  "empty cardboard box", "brown cardboard", "folded cardboard", "cardboard carton", "boxes pile"],
    "plastic": ["plastic bottle", "plastic bottles", "empty plastic bottle", "crushed plastic bottle",
                "plastic water bottle", "PET bottle", "plastic bag", "plastic bags", "plastic cup",
                "disposable plastic cup", "yogurt cup", "plastic container", "takeout container", "plastic tub",
                "plastic packaging", "plastic wrap", "plastic lid", "plastic straw", "detergent bottle",
                "shampoo bottle", "milk jug", "plastic litter", "plastic waste", "plastic crate",
                "plastic cutlery"],
    "metal": ["soda can", "aluminum can", "aluminium can", "beer can", "crushed can", "empty can", "tin can",
              "food can", "soup can", "canned food", "drink can", "cans recycling", "crushed cans", "rusty can",
              "can litter", "metal lid", "bottle cap", "aluminum foil", "tin foil", "cookie tin", "steel can",
              "paint can", "energy drink can", "beer cans", "coke can", "discarded can", "can on ground",
              "littered can", "soda cans", "beverage can", "empty soda can", "metal can", "pop can", "tuna can",
              "can recycling bin", "squashed can", "old tin can", "aerosol can", "sardine tin", "tin lid"],
    "glass": ["glass bottle", "glass bottles", "empty glass bottle", "beer bottle", "wine bottle",
              "empty wine bottles", "glass jar", "mason jar", "jam jar", "empty jar", "glass recycling",
              "bottle bank", "broken glass", "green bottle", "brown bottle", "clear glass bottle",
              "glass milk bottle", "sauce jar", "perfume bottle", "glass vase", "drinking glass",
              "bottles on shelf", "glass container", "pickle jar", "liquor bottle"],
}

# Round 3 queries (2026-12-11): earlier lists were nearly used up.
EXTRA_QUERIES = {
    "paper": ["newspaper pile", "old newspapers", "stack of paper", "paper recycling", "office paper",
              "paper sheets", "notebook paper", "brown paper bag", "paper bag", "envelopes",
              "printer paper", "shredded paper", "paper scraps", "magazines pile", "paper waste",
              "folded paper", "wrapping paper", "paper napkin", "used paper", "paper litter"],
    "cardboard": ["egg carton", "cereal box", "shipping box", "moving boxes", "corrugated cardboard",
                  "cardboard tube", "pizza box", "cardboard packaging", "flattened boxes",
                  "cardboard recycling", "parcel", "package delivery", "box", "cardboard", "carton"],
    "plastic": ["plastic bottle", "water bottle", "plastic container", "yogurt cup", "plastic packaging",
                "plastic tray", "plastic lid", "plastic straw", "PET bottle", "detergent bottle",
                "plastic jug", "plastic crate", "takeout container", "plastic cutlery", "bubble wrap",
                "plastic wrap", "plastic bucket", "shampoo bottle", "plastic cup", "plastic bag"],
    "metal": ["aluminum foil", "tin cans", "food can", "metal lid", "bottle caps", "scrap metal",
              "aluminium", "metal container", "beer can", "empty can", "can recycling", "cans",
              "soup can", "foil tray", "crushed aluminum", "drink can", "tin", "aluminum can"],
    "glass": [],
}
EXTRA_QUERIES["metal"] += ["tin box", "tin canister", "metal canister", "pewter", "brass object", "metal tray",
                           "metal cup", "steel cup", "tin toy", "metal spoon", "aluminum pot", "tin plate",
                           "copper pot", "metal bowl", "tea tin", "biscuit tin", "metal bucket", "cookie tin"]
EXTRA_QUERIES["plastic"] += ["plastic toy", "plastic box", "plastic container museum", "plastic bottle white background",
                             "tupperware", "plastic basket", "plastic comb", "plastic packaging white background"]
EXTRA_QUERIES["cardboard"] += ["cardboard box museum", "paperboard box", "carton box", "gift box", "shoe box",
                               "cardboard model", "cardboard sheet"]
EXTRA_QUERIES["paper"] += ["paper museum", "paper sheet white background", "envelope white background",
                           "paper fan", "paper lantern", "tissue paper", "paper ticket"]
EXTRA_QUERIES["cardboard"] += ["amazon box", "moving box", "empty boxes", "cardboard waste", "corrugated box",
                               "shipping boxes", "stacked boxes", "kraft box", "milk carton", "juice carton",
                               "egg box", "toilet paper roll", "paper towel tube", "cardboard on street",
                               "box on doorstep", "cardboard bin", "broken down boxes", "cardboard craft"]
EXTRA_QUERIES["plastic"] += ["plastic waste", "plastic toys", "plastic bin", "plastic bowl", "plastic spoon",
                             "plastic chair", "plastic bags trash", "soda bottle", "milk jug", "ketchup bottle",
                             "plastic food container", "clamshell packaging", "blister pack", "plastic tub"]
for _label, _extra in EXTRA_QUERIES.items():
    QUERIES[_label] += [q for q in _extra if q not in QUERIES[_label]]


# Product-style shots for the plain-background condition (needed in training for experiment C).
PLAIN_QUERIES = {
    "paper": ["paper isolated white background", "crumpled paper white background", "newspaper isolated",
              "envelope white background", "paper bag white background"],
    "cardboard": ["cardboard box white background", "cardboard box isolated", "carton isolated",
                  "cardboard packaging white background", "open cardboard box isolated"],
    "plastic": ["plastic bottle white background", "plastic bottle isolated", "plastic cup isolated",
                "plastic container white background", "plastic bag isolated"],
    "metal": ["can white background", "soda can isolated", "tin can isolated", "aluminum can white background",
              "beer can studio"],
    "glass": ["glass bottle white background", "glass bottle isolated", "glass jar white background",
              "wine bottle isolated", "glass jar isolated"],
}


def read_csv(path, fields=None):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


_TOKEN = {}


def openverse_token():
    """Bearer token from OPENVERSE_TOKEN, or from OPENVERSE_CLIENT_ID/OPENVERSE_CLIENT_SECRET (registered key)."""
    if os.environ.get("OPENVERSE_TOKEN"):
        return os.environ["OPENVERSE_TOKEN"]
    cid, secret = os.environ.get("OPENVERSE_CLIENT_ID"), os.environ.get("OPENVERSE_CLIENT_SECRET")
    if not (cid and secret):
        return None
    if _TOKEN.get("expires", 0) < time.time() + 60:
        body = urlencode(dict(grant_type="client_credentials", client_id=cid, client_secret=secret)).encode()
        req = Request(API.replace("images/", "auth_tokens/token/"), data=body, headers={"User-Agent": UA})
        with urlopen(req, timeout=40) as r:
            data = json.loads(r.read())
        _TOKEN.update(token=data["access_token"], expires=time.time() + int(data.get("expires_in", 3600)))
    return _TOKEN["token"]


def fetch(url, accept_json=False, tries=8, patient=False):
    """patient=True waits out long Openverse quota windows (anonymous: about 1,000 searches a day)."""
    headers = {"User-Agent": UA}
    token = openverse_token() if url.startswith(API) else None
    if token:
        headers["Authorization"] = "Bearer " + token
    for attempt in range(tries):
        try:
            with urlopen(Request(url, headers=headers), timeout=40) as r:
                data = r.read()
            return json.loads(data) if accept_json else data
        except HTTPError as e:
            if e.code == 429 or e.code >= 500:
                try:
                    wait = int(e.headers.get("Retry-After") or 0) or 5 * (attempt + 1)
                except ValueError:
                    wait = 5 * (attempt + 1)
                print(f"  HTTP {e.code}, waiting {wait}s", flush=True)
                time.sleep(min(wait, 1800 if patient else 120))
                continue
            raise
        except (URLError, TimeoutError):
            time.sleep(3 * (attempt + 1))
    raise URLError(f"Gave up on {url}")


def auto_condition(img):
    """Guess 'plain' when the image border is nearly uniform (product shot), else 'scene'."""
    g = np.asarray(img.convert("L").resize((128, 128)), dtype=np.float32)
    b = 8
    border = np.concatenate([g[:b].ravel(), g[-b:].ravel(), g[:, :b].ravel(), g[:, -b:].ravel()])
    return "plain" if border.std() < 14 else "scene"


def save_candidates(rows):
    """Write candidates.csv, keeping rows another search process added meanwhile."""
    path = CAND / "candidates.csv"
    mine = {r["cid"] for r in rows}
    extra = [r for r in read_csv(path) if r["cid"] not in mine]
    rows.extend(extra)
    write_csv(path, rows, FIELDS)


def search(per_query, labels, pages=2, start_page=1, jobs_override=None):
    rows = read_csv(CAND / "candidates.csv")
    known = {r["cid"] for r in rows}
    hashes = {r["sha256"] for r in rows}
    licenses = ",".join(CFG["licenses"])
    # Round-robin over classes so every class grows at the same pace (a pilot is possible early).
    jobs = []
    for table in (PLAIN_QUERIES, QUERIES):
        width = max(len(table[label]) for label in labels)
        jobs += [(label, table[label][i]) for i in range(width) for label in labels if i < len(table[label])]
    # A query that already produced candidates was run before; skip it to save the search quota.
    done = {(r["label"], r["query"]) for r in rows}
    if jobs_override:
        # Deeper pages of queries that already ran (e.g. the ones with the best keep rate).
        jobs, done = jobs_override, set()
    need = int(sum(CFG["targets"].values()) * 1.1)
    for label, query in jobs:
        if (label, query) in done:
            continue
        # Stop searching for a class once the reviewed images already cover its target with margin.
        if sum(r["label"] == label for r in kept()[0]) >= need:
            continue
        if True:
            got, page = 0, start_page
            while got < per_query and page < start_page + pages:
                params = dict(q=query, license=licenses, page_size=20, page=page, mature="false",
                              category="photograph")
                try:
                    data = fetch(API + "?" + urlencode(params), accept_json=True, tries=40, patient=True)
                except (HTTPError, URLError) as e:
                    print(f"  stop {query!r} page {page}: {e}", flush=True)
                    break
                results = data.get("results", [])
                if not results:
                    break
                for item in results:
                    cid = "ov_" + item["id"].replace("-", "")[:16]
                    if cid in known or got >= per_query:
                        continue
                    known.add(cid)
                    blob = None
                    for url in [item.get("thumbnail"), item.get("url")]:
                        if not url:
                            continue
                        try:
                            blob = fetch(url, tries=2)
                            Image.open(io.BytesIO(blob)).verify()
                            break
                        except Exception:
                            blob = None
                    if blob is None:
                        continue
                    img = Image.open(io.BytesIO(blob)).convert("RGB")
                    if min(img.size) < 128:
                        continue
                    digest = sha256(blob).hexdigest()
                    if digest in hashes:
                        continue
                    hashes.add(digest)
                    dest = CAND / "images" / label / f"{cid}.jpg"
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    img.save(dest, quality=92)
                    rows.append(dict(cid=cid, label=label, query=query, provider=item.get("provider", ""),
                                     page_url=item.get("foreign_landing_url", ""), image_url=item.get("url", ""),
                                     creator=item.get("creator") or "", creator_url=item.get("creator_url") or "",
                                     license=item.get("license", ""), license_version=item.get("license_version") or "",
                                     license_url=item.get("license_url") or "", title=(item.get("title") or "")[:200],
                                     file=dest.relative_to(DATA).as_posix(), sha256=digest,
                                     dhash=f"{dhash(img):016x}", auto_condition=auto_condition(img)))
                    got += 1
                page += 1
                time.sleep(1.0)
            print(f"{label:9s} {query!r}: {got} new", flush=True)
            save_candidates(rows)
    print("Candidates:", Counter(r["label"] for r in rows))


COMMONS = "https://commons.wikimedia.org/w/api.php"


def commons_license(meta):
    """Map Commons extmetadata to (license, version, url) or None when it is not an accepted license."""
    code = (meta.get("License", {}).get("value") or "").casefold()
    url = meta.get("LicenseUrl", {}).get("value") or ""
    if code.startswith("cc0"):
        return "cc0", "1.0", url or "https://creativecommons.org/publicdomain/zero/1.0/"
    if code in {"pd", "public domain"} or code.startswith("pd-"):
        return "pdm", "1.0", url or "https://creativecommons.org/publicdomain/mark/1.0/"
    m = re.fullmatch(r"cc-(by(?:-nc)?(?:-sa)?)-(\d\.\d)(?:-.*)?", code)
    if m and m.group(1) in CFG["licenses"]:
        return m.group(1), m.group(2), url
    return None


def strip_html(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def save_candidate(rows, hashes, label, query, cid, blob, meta):
    try:
        Image.open(io.BytesIO(blob)).verify()
        img = Image.open(io.BytesIO(blob)).convert("RGB")
    except Exception:
        return False
    if min(img.size) < 128:
        return False
    digest = sha256(blob).hexdigest()
    if digest in hashes:
        return False
    hashes.add(digest)
    dest = CAND / "images" / label / f"{cid}.jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, quality=92)
    rows.append(dict(meta, cid=cid, label=label, query=query, file=dest.relative_to(DATA).as_posix(),
                     sha256=digest, dhash=f"{dhash(img):016x}", auto_condition=auto_condition(img)))
    return True


def commons_search(per_query, labels, queries=None):
    """Search Wikimedia Commons files directly (used when the Openverse quota is exhausted)."""
    rows = read_csv(CAND / "candidates.csv")
    known = {r["cid"] for r in rows}
    hashes = {r["sha256"] for r in rows}
    for label in labels:
        for query in (queries or QUERIES[label]):
            got, offset, calls = 0, 0, 0
            while got < per_query and offset is not None and calls < 8:
                params = dict(action="query", format="json", generator="search", gsrnamespace=6,
                              gsrsearch=f"{query} filetype:bitmap", gsrlimit=50, gsroffset=offset,
                              prop="imageinfo", iiprop="url|mime|size|extmetadata", iiurlwidth=500,
                              iiextmetadatafilter="License|LicenseShortName|LicenseUrl|Artist|ObjectName")
                data = fetch(COMMONS + "?" + urlencode(params), accept_json=True)
                calls += 1
                offset = data.get("continue", {}).get("gsroffset")
                pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
                for page in pages:
                    if got >= per_query:
                        break
                    cid = f"wc_{page['pageid']:x}"
                    info = (page.get("imageinfo") or [{}])[0]
                    if cid in known or info.get("mime") not in {"image/jpeg", "image/png"}:
                        continue
                    if min(info.get("width", 0), info.get("height", 0)) < 300:
                        continue
                    meta = info.get("extmetadata", {})
                    lic = commons_license(meta)
                    if lic is None:
                        continue
                    known.add(cid)
                    try:
                        # upload.wikimedia.org serves the same standard-size thumbnails as thumb.wikimedia.org.
                        thumb = (info.get("thumburl") or info["url"]).split("?")[0]
                        blob = fetch(thumb.replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/"), tries=4)
                    except Exception:
                        continue
                    creator = strip_html(meta.get("Artist", {}).get("value"))[:120]
                    ok = save_candidate(rows, hashes, label, query, cid, blob, dict(
                        provider="wikimedia", page_url=info.get("descriptionurl", ""), image_url=info.get("url", ""),
                        creator=creator, creator_url="", license=lic[0], license_version=lic[1], license_url=lic[2],
                        title=page.get("title", "")[:200]))
                    got += ok
                    time.sleep(0.4)
                time.sleep(1.0)
            print(f"{label:9s} {query!r}: {got} new (commons)", flush=True)
            save_candidates(rows)
    print("Candidates:", Counter(r["label"] for r in rows))


def sheets(cols=8, rows_per=6, tile=200):
    cands = read_csv(CAND / "candidates.csv")
    reviewed = {r["cid"] for r in read_csv(CAND / "review.csv")}
    out = CAND / "sheets"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    per = cols * rows_per
    index = []
    for label in LABELS:
        todo = [r for r in cands if r["label"] == label and r["cid"] not in reviewed]
        for s in range(0, len(todo), per):
            chunk = todo[s:s + per]
            sheet_no = s // per
            canvas = Image.new("RGB", (cols * tile, rows_per * (tile + 18)), "white")
            draw = ImageDraw.Draw(canvas)
            for i, r in enumerate(chunk):
                img = open_rgb(DATA / r["file"])
                img.thumbnail((tile - 6, tile - 6))
                x, y = (i % cols) * tile, (i // cols) * (tile + 18)
                canvas.paste(img, (x + 3, y + 18))
                draw.rectangle([x, y, x + 60, y + 16], fill="black")
                draw.text((x + 3, y + 2), f"{i} {r['auto_condition'][0]}", fill="yellow")
                index.append(dict(label=label, sheet=sheet_no, pos=i, cid=r["cid"]))
            canvas.save(out / f"{label}_{sheet_no:02d}.jpg", quality=85)
    write_csv(out / "index.csv", index, ["label", "sheet", "pos", "cid"])
    print(f"Wrote {len({(i['label'], i['sheet']) for i in index})} sheets to {out}")


def parse_list(text):
    return {int(x) for x in text.split(",") if x.strip()} if text else set()


def review(label, sheet, drop, relabel, plain, scene, keep=""):
    index = [r for r in read_csv(CAND / "sheets" / "index.csv") if r["label"] == label and int(r["sheet"]) == sheet]
    if not index:
        raise ValueError("No such sheet. Run python -m src.webcollect sheets first.")
    cands = {r["cid"]: r for r in read_csv(CAND / "candidates.csv")}
    moves = {}
    for part in relabel.split(",") if relabel else []:
        pos, new = part.split(":")
        if new not in LABELS:
            raise ValueError(f"Unknown label {new}")
        moves[int(pos)] = new
    drops, plains, scenes = parse_list(drop), parse_list(plain), parse_list(scene)
    if keep:
        # --keep lists the positions to keep as the sheet's label; everything else not relabelled is dropped.
        keeps = parse_list(keep)
        drops |= {int(r["pos"]) for r in index} - keeps - set(moves)
    existing = {r["cid"]: r for r in read_csv(CAND / "review.csv")}
    for r in index:
        pos, cid = int(r["pos"]), r["cid"]
        decision = "drop" if pos in drops else moves.get(pos, label)
        cond = "plain" if pos in plains else "scene" if pos in scenes else cands[cid]["auto_condition"]
        existing[cid] = dict(cid=cid, decision=decision, condition=cond, sheet=f"{label}_{sheet:02d}")
    write_csv(CAND / "review.csv", list(existing.values()), REVIEW_FIELDS)
    print(f"Reviewed {len(index)} images on {label}_{sheet:02d}: {len(drops)} dropped, {len(moves)} relabelled")


def kept():
    cands = {r["cid"]: r for r in read_csv(CAND / "candidates.csv")}
    out = []
    for r in read_csv(CAND / "review.csv"):
        if r["decision"] == "drop" or r["cid"] not in cands:
            continue
        out.append(dict(cands[r["cid"]], label=r["decision"], condition=r["condition"]))
    # Drop exact and near duplicates, keeping the first reviewed copy.
    unique, seen = [], set()
    for r in out:
        if r["sha256"] not in seen:
            seen.add(r["sha256"])
            unique.append(r)
    dup = set()
    for a, b, _ in near_duplicates(unique, CFG["near_duplicate_bits"]):
        if a["cid"] not in dup:
            dup.add(b["cid"])
    return [r for r in unique if r["cid"] not in dup], len(out) - len(unique) + len(dup)


def status():
    rows, removed = kept()
    c = Counter((r["label"], r["condition"]) for r in rows)
    total = sum(CFG["targets"].values())
    for label in LABELS:
        n = c[label, "plain"] + c[label, "scene"]
        print(f"{label:9s} kept {n:4d} (plain {c[label, 'plain']}, scene {c[label, 'scene']}) / need {total}")
    print("Removed as duplicates:", removed)


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")
    return s[:40] or "unknown"


def assign(scale, cap):
    rows, _ = kept()
    targets = {k: int(round(v * scale)) for k, v in CFG["targets"].items()}
    sources = read_sources()
    placed = {}
    for rel, rec in sources.items():
        m = re.search(r"((?:ov|wc)_[0-9a-f]+)", rel)
        if m:
            placed[m.group(1)] = rec
    rng = random.Random(CFG["seed"])
    new_sources = dict(sources)
    for label in LABELS:
        mine = [r for r in rows if r["label"] == label]
        for r in mine:
            creator = r["creator"].strip()
            r["design"] = f"{label}-{slug(r['provider'] + '-' + creator)}" if creator else f"{label}-{r['cid']}"
        # Respect earlier placements (the frozen test set never changes).
        fill = Counter()
        group_split = {}
        for r in mine:
            if r["cid"] in placed:
                rec = placed[r["cid"]]
                fill[rec["split"]] += 1
                group_split[r["design"]] = rec["split"]
        groups = defaultdict(list)
        for r in mine:
            if r["cid"] not in placed:
                groups[r["design"]].append(r)
        order = list(groups)
        rng.shuffle(order)
        choice = {}
        for split in ["test", "val", "train"]:
            want = targets[split]
            conds = Counter(r["condition"] for r in mine if r["cid"] in placed and placed[r["cid"]]["split"] == split)
            for strict in (True, False):
                for g in order:
                    if g in choice:
                        continue
                    members = groups[g]
                    fixed = group_split.get(g)
                    if fixed and fixed != split:
                        continue
                    if split != "train" and len(members) > cap and not fixed:
                        continue
                    if fill[split] + len(members) > want:
                        continue
                    major = Counter(r["condition"] for r in members).most_common(1)[0][0]
                    if strict and split != "train" and conds[major] >= want / 2:
                        continue
                    choice[g] = split
                    fill[split] += len(members)
                    conds.update(r["condition"] for r in members)
        for g, split in choice.items():
            for r in groups[g]:
                dest = DATA / WEB / split / label / r["design"] / r["cid"] / f"{r['condition']}_{r['cid']}.jpg"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(DATA / r["file"], dest)
                rel = dest.relative_to(DATA).as_posix()
                new_sources[rel] = dict(r, path=rel, split=split, design_id=r["design"], item_id=r["cid"],
                                        collected_on=date.today().isoformat(), collector="CampusSort team",
                                        notes="Openverse thumbnail" if r["cid"].startswith("ov_") else "Wikimedia Commons 500px thumbnail")
        print(f"{label:9s}", {s: f"{fill[s]}/{targets[s]}" for s in ["train", "val", "test"]})
    write_sources(new_sources.values())
    print("Now run python -m src.prepare")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--per-query", type=int, default=40)
    s.add_argument("--pages", type=int, default=2, help="Openverse result pages per query (20 results each)")
    s.add_argument("--labels", nargs="+", choices=LABELS, default=LABELS)
    s.add_argument("--source", choices=["openverse", "commons"], default="openverse",
                   help="commons queries Wikimedia Commons directly (no Openverse quota)")
    s.add_argument("--queries", nargs="+", help="Override the built-in queries (use with one label)")
    s.add_argument("--start-page", type=int, default=1, help="First Openverse page (deeper pages of earlier queries)")
    sub.add_parser("sheets")
    r = sub.add_parser("review")
    r.add_argument("--label", choices=LABELS, required=True)
    r.add_argument("--sheet", type=int, required=True)
    for name in ["drop", "keep", "relabel", "plain", "scene"]:
        r.add_argument(f"--{name}", default="")
    sub.add_parser("status")
    a = sub.add_parser("assign")
    a.add_argument("--scale", type=float, default=1.0)
    a.add_argument("--cap", type=int, default=3, help="Largest source group allowed in val/test")
    args = vars(p.parse_args())
    cmd = args.pop("cmd")
    if cmd == "search":
        source, queries = args.pop("source"), args.pop("queries")
        if source == "commons":
            args.pop("pages"); args.pop("start_page")
            return commons_search(queries=queries, **args)
        if queries:
            if len(args["labels"]) != 1:
                raise ValueError("--queries needs exactly one --labels value")
            args["jobs_override"] = [(args["labels"][0], q) for q in queries]
    {"search": search, "sheets": sheets, "review": review, "status": status, "assign": assign}[cmd](**args)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
