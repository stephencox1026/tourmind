"""LLM providers."""

from __future__ import annotations

from typing import Protocol

from .config import Settings


class LLM(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class OpenAILLM:
    def __init__(self, api_key: str, model: str) -> None:
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)
        self._model = model

    def complete(self, system: str, user: str) -> str:
        resp = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.1,
        )
        return (resp.choices[0].message.content or "").strip()


class OllamaLLM:
    def __init__(self, model: str, base_url: str = "http://127.0.0.1:11434") -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")

    def complete(self, system: str, user: str) -> str:
        import requests

        resp = requests.post(
            f"{self._base_url}/api/chat",
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "options": {"temperature": 0.1},
            },
            timeout=180,
        )
        resp.raise_for_status()
        payload = resp.json()
        return ((payload.get("message") or {}).get("content") or "").strip()


class OfflineLLM:
    def complete(self, system: str, user: str) -> str:
        return ""


def get_llm(settings: Settings, *, role: str = "chat") -> LLM:
    if settings.is_offline:
        return OfflineLLM()
    if settings.uses_ollama:
        model = settings.planner_model if role == "planner" else (
            settings.analyst_model if role == "analyst" else settings.chat_model
        )
        return OllamaLLM(model=model, base_url=settings.ollama_base_url)
    if not (settings.openai_api_key or "").strip():
        return OfflineLLM()
    model = settings.chat_model
    return OpenAILLM(api_key=settings.openai_api_key, model=model)
