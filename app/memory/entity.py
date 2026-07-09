"""Thread and entity memory (LangGraph checkpointer handles thread state)."""

from __future__ import annotations



class EntityMemory:
    def __init__(self) -> None:
        self._entities: dict[str, dict[str, str]] = {}

    def update(self, thread_id: str, entities: dict[str, str]) -> None:
        self._entities.setdefault(thread_id, {}).update(entities)

    def get(self, thread_id: str) -> dict[str, str]:
        return self._entities.get(thread_id, {})
