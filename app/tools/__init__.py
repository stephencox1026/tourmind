"""Register all tools for a settings instance."""

from __future__ import annotations

from ..config import Settings
from .anomaly import init_anomaly_tool
from .charts import init_charts_tool
from .graph import init_graph_tool
from .rag import init_rag_tool
from .sql import init_sql_tool

_initialized = False


def init_tools(settings: Settings) -> None:
    global _initialized
    if _initialized:
        return
    init_rag_tool(settings)
    init_sql_tool(settings)
    init_charts_tool(settings)
    init_anomaly_tool(settings)
    init_graph_tool(settings)
    _initialized = True
