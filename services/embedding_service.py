"""Sentence Transformers embeddings with a keyword-vector fallback."""
import logging
import math
import re
from collections import Counter
from functools import lru_cache

import config

log = logging.getLogger("civiq.embed")
KEYWORD = "keyword"
STOP = set("a an the is are was were be been of on in at to for and or with near this that it its "
           "there here has have had not no very from by my our we they since but so as after "
           "before into over also more some one two please".split())
SYNONYMS = {"potholes": "pothole", "crater": "pothole", "roads": "road", "street": "road",
            "trash": "garbage", "rubbish": "garbage", "waste": "garbage", "lamp": "light",
            "streetlight": "light", "streetlights": "light", "lights": "light",
            "flooding": "flood", "flooded": "flood", "waterlogging": "flood",
            "waterlogged": "flood", "vehicles": "vehicle", "bikes": "vehicle",
            "scooters": "vehicle", "riders": "vehicle"}


@lru_cache(maxsize=1)
def _model():
    """Loaded once per process. Returns None when unavailable."""
    if config.get("CIVIQ_DISABLE_EMBEDDINGS"):
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(config.embedding_model())
    except Exception as exc:
        log.warning("Embedding model unavailable (%s); using keyword fallback.",
                    type(exc).__name__)
        return None


def method() -> str:
    return config.embedding_model() if _model() is not None else KEYWORD


def _tokens(text: str):
    out = []
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in STOP or len(word) < 3:
            continue
        word = SYNONYMS.get(word, word)
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        out.append(word)
    return out


def embed(text: str):
    model = _model()
    if model is None:
        counts = Counter(_tokens(text))
        return {w: 1 + math.log(n) for w, n in counts.items()}
    return [float(x) for x in model.encode(text, normalize_embeddings=True)]


def cosine(a, b) -> float:
    if isinstance(a, dict):
        dot = sum(v * b.get(k, 0) for k, v in a.items())
        va, vb = a.values(), b.values()
    else:
        dot = sum(x * y for x, y in zip(a, b))
        va, vb = a, b
    norm = math.sqrt(sum(x * x for x in va)) * math.sqrt(sum(x * x for x in vb))
    return max(0.0, min(1.0, dot / norm)) if norm else 0.0
