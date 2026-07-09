"""Tool registry — skill-based architecture."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class ToolSpec:
    name: str
    description: str
    cost_tier: str  # low | medium | high
    risk_tier: str  # low | medium | high
    fn: Callable[..., dict]


_REGISTRY: dict[str, ToolSpec] = {}


def register_tool(
    name: str,
    *,
    description: str,
    cost_tier: str = "low",
    risk_tier: str = "low",
) -> Callable[[Callable[..., dict]], Callable[..., dict]]:
    def decorator(fn: Callable[..., dict]) -> Callable[..., dict]:
        _REGISTRY[name] = ToolSpec(
            name=name,
            description=description,
            cost_tier=cost_tier,
            risk_tier=risk_tier,
            fn=fn,
        )
        return fn

    return decorator


def list_tools() -> list[ToolSpec]:
    return list(_REGISTRY.values())


def get_tool(name: str) -> ToolSpec | None:
    return _REGISTRY.get(name)


def run_tool(name: str, **kwargs) -> dict:
    spec = get_tool(name)
    if not spec:
        return {"ok": False, "error": f"Unknown tool: {name}"}
    try:
        result = spec.fn(**kwargs)
        result.setdefault("ok", True)
        result["tool"] = name
        return result
    except Exception as exc:
        return {"ok": False, "tool": name, "error": str(exc)}
