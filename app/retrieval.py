"""Document chunking and BM25 retrieval."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from .config import Settings


@dataclass
class Chunk:
    chunk_id: str
    title: str
    source: str
    text: str


@dataclass
class SearchHit:
    chunk_id: str
    title: str
    source: str
    text: str
    score: float


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def chunk_text(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks: list[str] = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + chunk_size])
        chunks.append(chunk)
        i += max(1, chunk_size - overlap)
    return chunks


def build_index(settings: Settings) -> int:
    settings.ensure_dirs()
    chunks: list[Chunk] = []
    for path in sorted(settings.docs_dir.glob("**/*")):
        if path.suffix.lower() not in {".md", ".txt"}:
            continue
        raw = path.read_text(encoding="utf-8")
        title = path.stem.replace("_", " ").title()
        for i, part in enumerate(
            chunk_text(raw, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
        ):
            cid = f"{path.stem}_{i}"
            chunks.append(
                Chunk(
                    chunk_id=cid,
                    title=title,
                    source=str(path.relative_to(settings.docs_dir)),
                    text=part,
                )
            )

    payload = [
        {
            "chunk_id": c.chunk_id,
            "title": c.title,
            "source": c.source,
            "text": c.text,
        }
        for c in chunks
    ]
    (settings.index_dir / "chunks.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return len(chunks)


def _load_chunks(settings: Settings) -> list[Chunk]:
    path = settings.index_dir / "chunks.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Chunk(**row) for row in data]


class DocRetriever:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._chunks = _load_chunks(settings)
        corpus = [_tokenize(c.text) for c in self._chunks]
        self._bm25 = BM25Okapi(corpus) if corpus else None

    def search(self, query: str, *, top_k: int | None = None) -> list[SearchHit]:
        k = top_k or self._settings.top_k
        if not self._chunks or self._bm25 is None:
            return []
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(enumerate(scores), key=lambda x: -x[1])[:k]
        hits: list[SearchHit] = []
        for idx, score in ranked:
            if score <= 0:
                continue
            c = self._chunks[idx]
            hits.append(
                SearchHit(
                    chunk_id=c.chunk_id,
                    title=c.title,
                    source=c.source,
                    text=c.text,
                    score=float(score),
                )
            )
        return hits
