"""Explicit source identities and connected author/product clusters."""
import hashlib
import html
import re
import unicodedata


def canonical_author(value):
    value = unicodedata.normalize("NFKC", html.unescape(value or "")).casefold()
    value = re.sub(r"<[^>]+>", " ", value)
    value = " ".join(value.split())
    if not value or value.startswith(("unknown author", "no machine-readable author")):
        return ""
    compact = re.sub(r"[^\w]", "", value)
    if compact in {"selfscanned", "selfscnned", "selfscannedphoto"}:
        return ""
    # Commons attribution may append copyright, links, timestamps and signatures.
    if value.startswith("donald trung"):
        return "donald_trung"
    value = value.split(" from ", 1)[0]
    compact = re.sub(r"[^\w]", "", value)
    return {"sludgeg": "sludgegulper"}.get(compact, compact)


def record_id(row):
    return row.get("source_id") or row["item_id"]


def connected_groups(rows):
    """Keep legacy design clusters, then join canonical authors and product families.

    Clusters may contain several materials. No predicted labels or scores are used.
    """
    parent = list(range(len(rows)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for field in ["design_id", "author_id", "product_family"]:
            value = row.get(field, "").strip().casefold()
            if value:
                key = field, value
                if key in seen:
                    parent[root(i)] = root(seen[key])
                else:
                    seen[key] = i
    members = {}
    for i, row in enumerate(rows):
        members.setdefault(root(i), []).append(record_id(row))
    names = {key: "cluster_" + hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()[:16]
             for key, ids in members.items()}
    return [names[root(i)] for i in range(len(rows))]
