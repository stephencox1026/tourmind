"""Seed demo warehouse and document index."""

from __future__ import annotations

from app.config import get_settings
from app.retrieval import build_index
from app.warehouse import seed_from_cache


def main() -> None:
    settings = get_settings()
    settings.ensure_dirs()
    counts = seed_from_cache(settings)
    n_chunks = build_index(settings)
    print("Seeded warehouse:", counts)
    print(f"Indexed {n_chunks} document chunks")


if __name__ == "__main__":
    main()
