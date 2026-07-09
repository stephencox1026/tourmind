"""Entity knowledge graph for multi-hop tour queries."""

from __future__ import annotations

import json

import networkx as nx

from ..config import Settings
from ..warehouse import run_sql
from .registry import register_tool


def _build_graph(settings: Settings) -> nx.Graph:
    g = nx.Graph()
    sql = """
    SELECT a.artist_id, a.name AS artist, v.venue_id, v.name AS venue, v.city, ts.show_date
    FROM tour_shows ts
    JOIN artists a ON ts.artist_id = a.artist_id
    JOIN venues v ON ts.venue_id = v.venue_id
    """
    rows = run_sql(settings, sql, max_rows=500)
    for r in rows:
        g.add_node(r["artist_id"], kind="artist", label=r["artist"])
        g.add_node(r["venue_id"], kind="venue", label=r["venue"], city=r["city"])
        g.add_edge(r["artist_id"], r["venue_id"], show_date=r["show_date"])
    return g


def init_graph_tool(settings: Settings) -> None:
    cache_path = settings.models_dir / "entity_graph.json"

    @register_tool(
        "graph",
        description="Multi-hop artist-venue graph queries",
        cost_tier="medium",
        risk_tier="low",
    )
    def graph(question: str) -> dict:
        g = _build_graph(settings)
        stats = {
            "nodes": g.number_of_nodes(),
            "edges": g.number_of_edges(),
        }
        # Find artists sharing venues
        venue_artists: dict[str, set[str]] = {}
        for u, v, data in g.edges(data=True):
            nodes = [(u, g.nodes[u]), (v, g.nodes[v])]
            artists = [n for n, d in nodes if d.get("kind") == "artist"]
            venues = [n for n, d in nodes if d.get("kind") == "venue"]
            if len(artists) == 1 and len(venues) == 1:
                venue_artists.setdefault(venues[0], set()).add(g.nodes[artists[0]]["label"])

        shared = []
        for vid, names in venue_artists.items():
            if len(names) >= 2:
                shared.append(
                    {
                        "venue": g.nodes[vid]["label"],
                        "city": g.nodes[vid].get("city"),
                        "artists": sorted(names),
                    }
                )

        cache_path.write_text(json.dumps({"stats": stats, "shared_venues": shared[:10]}, indent=2))
        return {"stats": stats, "shared_venues": shared[:10], "shared_count": len(shared)}
