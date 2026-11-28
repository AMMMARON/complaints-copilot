"""Hybrid retrieval over regulation chunks: BM25 + multilingual-e5 embeddings, fused with RRF.

Chunks are article paragraphs (AR and EN both indexed). Results are aggregated per article.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

import numpy as np

from app.config import path, settings
from app.pipeline.normalize import normalize_ar

_TOKEN = re.compile(r"[؀-ۿ]+|[a-zA-Z]+|\d+")
_STOP = set("في من على الى الي عن ان او مع هذا هذه التي الذي ما لا و the of and to a in for or is be by on with shall that any as an".split())


def tokenize(text: str) -> list[str]:
    toks = [t.lower() for t in _TOKEN.findall(normalize_ar(text))]
    out = []
    for t in toks:
        if t in _STOP or len(t) < 2:
            continue
        # light Arabic prefix stripping: ال / وال / بال / لل / فال
        t = re.sub(r"^(وال|بال|فال|كال|ال|لل)(?=..)", "", t)
        out.append(t)
    return out


def _chunks_from_articles(articles: list[dict]) -> list[dict]:
    from scripts.ingest_regulations import chunk_article  # local import keeps runtime light

    chunks = []
    for a in articles:
        for lang in ("ar", "en"):
            text = a.get(f"text_{lang}") or ""
            for i, c in enumerate(chunk_article(text)):
                chunks.append({"article_id": a["id"], "number": a["number"], "lang": lang, "i": i,
                               "title": a.get(f"title_{lang}", ""), "text": c})
    return chunks


@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings()["retrieval"]["embedding_model"], device="cpu")


def build_index(articles: list[dict]) -> int:
    idx = path("index_dir")
    idx.mkdir(parents=True, exist_ok=True)
    chunks = _chunks_from_articles(articles)
    texts = [f"passage: {c['title']}. {c['text']}" for c in chunks]
    emb = embedder().encode(texts, batch_size=16, normalize_embeddings=True, show_progress_bar=True)
    np.save(idx / "embeddings.npy", emb.astype(np.float32))
    (idx / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    load_index.cache_clear()
    return len(chunks)


@lru_cache(maxsize=1)
def load_index():
    from rank_bm25 import BM25Okapi

    idx = path("index_dir")
    chunks = json.loads((idx / "chunks.json").read_text(encoding="utf-8"))
    emb = np.load(idx / "embeddings.npy")
    bm25 = BM25Okapi([tokenize(c["title"] + " " + c["text"]) for c in chunks])
    return chunks, emb, bm25


@lru_cache(maxsize=1)
def articles_by_id() -> dict[str, dict]:
    arts = json.loads(path("articles_json").read_text(encoding="utf-8"))
    return {a["id"]: a for a in arts}


def search(query: str, top_k: int | None = None) -> list[dict]:
    """Top-k ARTICLES: [{article_id, number, score, best_chunk, title_ar, title_en}]."""
    s = settings()["retrieval"]
    top_k = top_k or s["top_k"]
    rrf_k = s["rrf_k"]
    chunks, emb, bm25 = load_index()

    bm = bm25.get_scores(tokenize(query))
    q = embedder().encode([f"query: {query}"], normalize_embeddings=True)[0]
    dense = emb @ q

    fused = np.zeros(len(chunks))
    for scores in (bm, dense):
        order = np.argsort(-scores)
        ranks = np.empty(len(chunks), dtype=int)
        ranks[order] = np.arange(len(chunks))
        fused += 1.0 / (rrf_k + ranks + 1)

    best: dict[str, tuple[float, int]] = {}
    for i in np.argsort(-fused):
        aid = chunks[i]["article_id"]
        if aid not in best:
            best[aid] = (float(fused[i]), int(i))
        if len(best) >= top_k:
            break
    arts = articles_by_id()
    out = []
    for aid, (score, ci) in best.items():
        a = arts.get(aid, {})
        out.append({"article_id": aid, "number": a.get("number"), "score": round(score, 5),
                    "best_chunk": chunks[ci]["text"], "chunk_lang": chunks[ci]["lang"],
                    "title_ar": a.get("title_ar", ""), "title_en": a.get("title_en", "")})
    return out
