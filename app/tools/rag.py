"""Document search tool."""

from __future__ import annotations

from ..config import Settings
from ..retrieval import DocRetriever
from .registry import register_tool


def _rag_search(settings: Settings, query: str, *, top_k: int = 5) -> dict:
    retriever = DocRetriever(settings)
    hits = retriever.search(query, top_k=top_k)
    if not hits and "policy" in query.lower():
        hits = retriever.search("force majeure approval tour leg HITL", top_k=top_k)
    citations = []
    context_parts = []
    for i, h in enumerate(hits, start=1):
        marker = f"[{i}]"
        citations.append(
            {
                "marker": marker,
                "title": h.title,
                "source": h.source,
                "score": round(h.score, 3),
            }
        )
        context_parts.append(f"{marker} ({h.title}) {h.text}")
    return {
        "citations": citations,
        "context": "\n\n".join(context_parts),
        "hit_count": len(hits),
    }


def init_rag_tool(settings: Settings) -> None:
    @register_tool("rag", description="Search tour-ops documents", cost_tier="low", risk_tier="low")
    def rag(question: str) -> dict:
        return _rag_search(settings, question)
