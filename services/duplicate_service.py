"""Likely-duplicate detection. Suggests only; never merges or deletes."""
import math

import config
from services import embedding_service as emb

MAX_DISTANCE_M = 1000


def distance_m(a: dict, b: dict):
    coords = (a.get("latitude"), a.get("longitude"), b.get("latitude"), b.get("longitude"))
    if any(v is None for v in coords):
        return None
    la1, lo1, la2, lo2 = map(math.radians, coords)
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(h))


def combined_score(text_score: float, a: dict, b: dict):
    same_cat = 1.0 if a["category"] == b["category"] else 0.0
    dist = distance_m(a, b)
    if dist is not None:
        if dist > MAX_DISTANCE_M:
            return 0.0, dist
        geo = max(0.0, 1 - dist / MAX_DISTANCE_M)
    else:
        same_place = a["location"].strip().lower() == b["location"].strip().lower()
        geo = 0.8 if same_place else 0.0
    return 0.65 * text_score + 0.15 * same_cat + 0.20 * geo, dist


def _text(issue: dict) -> str:
    return f"{issue['title']}. {issue['description']}"


def find_matches(db, issue: dict, limit: int = 5):
    """Compare an issue (saved or draft) with existing reports."""
    method = emb.method()
    others = [o for o in db.list_issues() if o["id"] != issue.get("id")]
    stored = db.embeddings(method)
    vector = emb.embed(_text(issue))
    threshold = config.similarity_threshold(method)
    found = []
    for other in others:
        other_vec = stored.get(other["id"])
        if other_vec is None:
            other_vec = emb.embed(_text(other))
            db.save_embedding(other["id"], method, other_vec)
        text_score = emb.cosine(vector, other_vec)
        score, dist = combined_score(text_score, issue, other)
        floor = 0.2 if method == emb.KEYWORD else 0.45
        if score >= threshold and text_score >= floor:
            found.append({"id": other["id"], "score": round(score, 3),
                          "text_score": round(text_score, 3), "distance_m": dist,
                          "method": method, "title": other["title"],
                          "category": other["category"], "location": other["location"],
                          "status": other["status"]})
    found.sort(key=lambda m: m["score"], reverse=True)
    return found[:limit], vector, method


def clusters(matches: list[dict]) -> list[list[str]]:
    """Connected groups of related reports, ignoring rejected matches."""
    parent: dict[str, str] = {}

    def root(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for m in matches:
        if m["review_status"] != "Rejected":
            parent[root(m["source_id"])] = root(m["matched_id"])
    groups: dict[str, list[str]] = {}
    for node in parent:
        groups.setdefault(root(node), []).append(node)
    return sorted((sorted(g) for g in groups.values() if len(g) > 1), key=len, reverse=True)
