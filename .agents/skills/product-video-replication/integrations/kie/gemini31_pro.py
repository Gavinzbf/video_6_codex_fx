"""KIE Gemini 3.1 Pro OpenAI-compatible chat client.

Environment:
    KIE_API_KEY or KIE_GEMINI_API_KEY

Endpoint:
    POST https://api.kie.ai/gemini-3.1-pro/v1/chat/completions
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from integrations.common import (
    ProviderError,
    assistant_text_from_response,
    bearer_headers,
    iter_sse_data_lines,
    post_json,
    require_env,
)


def google_search_tool() -> dict[str, Any]:
    """Return the KIE Google Search grounding tool definition."""

    return {"type": "function", "function": {"name": "googleSearch"}}


class KieGemini31ProClient:
    """Minimal client for KIE's Gemini 3.1 Pro chat-completions endpoint."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = "https://api.kie.ai",
        timeout: float | tuple[float, float] = 180,
    ) -> None:
        self.api_key = api_key or require_env("KIE_API_KEY", "KIE_GEMINI_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @property
    def chat_completions_url(self) -> str:
        return f"{self.base_url}/gemini-3.1-pro/v1/chat/completions"

    def build_payload(
        self,
        messages: list[dict[str, Any]],
        *,
        stream: bool = False,
        tools: list[dict[str, Any]] | None = None,
        include_thoughts: bool = True,
        reasoning_effort: str = "high",
        response_format: dict[str, Any] | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        if reasoning_effort not in {"low", "high"}:
            raise ValueError("reasoning_effort must be 'low' or 'high'")
        payload: dict[str, Any] = {
            "messages": messages,
            "stream": stream,
            "include_thoughts": include_thoughts,
            "reasoning_effort": reasoning_effort,
        }
        if tools:
            payload["tools"] = tools
        if response_format:
            payload["response_format"] = response_format
        payload.update(extra)
        return payload

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        include_thoughts: bool = True,
        reasoning_effort: str = "high",
        response_format: dict[str, Any] | None = None,
        **extra: Any,
    ) -> dict[str, Any]:
        payload = self.build_payload(
            messages,
            stream=False,
            tools=tools,
            include_thoughts=include_thoughts,
            reasoning_effort=reasoning_effort,
            response_format=response_format,
            **extra,
        )
        response = post_json(
            self.chat_completions_url,
            payload,
            headers=bearer_headers(self.api_key),
            timeout=self.timeout,
        )
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError("KIE response was not JSON") from exc

    def complete_text(self, messages: list[dict[str, Any]], **kwargs: Any) -> str:
        """Return only ``choices[0].message.content`` for simple callers."""

        return assistant_text_from_response(self.chat(messages, **kwargs))

    def stream(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        include_thoughts: bool = True,
        reasoning_effort: str = "high",
        response_format: dict[str, Any] | None = None,
        **extra: Any,
    ) -> Iterator[dict[str, Any]]:
        payload = self.build_payload(
            messages,
            stream=True,
            tools=tools,
            include_thoughts=include_thoughts,
            reasoning_effort=reasoning_effort,
            response_format=response_format,
            **extra,
        )
        response = post_json(
            self.chat_completions_url,
            payload,
            headers=bearer_headers(self.api_key),
            timeout=self.timeout,
            stream=True,
        )
        yield from iter_sse_data_lines(response)

    def stream_text(self, messages: list[dict[str, Any]], **kwargs: Any) -> Iterator[str]:
        """Yield text deltas from a streaming response."""

        for event in self.stream(messages, **kwargs):
            for choice in event.get("choices", []):
                delta = choice.get("delta") or {}
                content = delta.get("content")
                if content:
                    yield content
