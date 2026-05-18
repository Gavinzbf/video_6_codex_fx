"""Yunwu native Gemini generateContent helpers."""

from __future__ import annotations

import base64
import mimetypes
import time
from pathlib import Path
from typing import Any

import requests

from integrations.common import ProviderError, require_env


def inline_file_part(file_path: str | Path, *, mime_type: str | None = None) -> dict[str, Any]:
    """Build a Gemini native inline_data part from a local file."""

    path = Path(file_path)
    if not path.is_file():
        raise ProviderError(f"File does not exist: {path}")
    resolved_mime = mime_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"inline_data": {"mime_type": resolved_mime, "data": encoded}}


def text_from_generate_content(data: dict[str, Any]) -> str:
    """Extract concatenated text parts from a Gemini generateContent response."""

    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError(f"Unexpected Yunwu Gemini response: {data}") from exc
    texts = [part.get("text", "") for part in parts if isinstance(part, dict)]
    return "".join(texts)


class YunwuGeminiNativeClient:
    """Minimal client for Yunwu's native Gemini API."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = "https://yunwu.ai",
        model: str = "gemini-3.1-pro-preview",
        timeout: float | tuple[float, float] = 300,
        max_retries: int = 2,
        retry_delay: float = 8,
    ) -> None:
        self.api_key = api_key or require_env("YUNWU_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_retries = max(0, max_retries)
        self.retry_delay = max(0, retry_delay)

    @property
    def generate_content_url(self) -> str:
        return f"{self.base_url}/v1beta/models/{self.model}:generateContent"

    def generate_content(
        self,
        parts: list[dict[str, Any]],
        *,
        response_json: bool = True,
        generation_config: dict[str, Any] | None = None,
        role: str = "user",
    ) -> dict[str, Any]:
        config = dict(generation_config or {})
        if response_json:
            config.setdefault("response_mime_type", "application/json")

        payload: dict[str, Any] = {
            "contents": [
                {
                    "role": role,
                    "parts": parts,
                }
            ]
        }
        if config:
            payload["generationConfig"] = config

        last_detail: Any = None
        for attempt in range(self.max_retries + 1):
            response = requests.post(
                self.generate_content_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=self.timeout,
                params={"key": self.api_key},
            )
            if response.status_code < 400:
                break
            try:
                last_detail = response.json()
            except ValueError:
                last_detail = response.text
            retryable = response.status_code == 429 or response.status_code >= 500
            if not retryable or attempt >= self.max_retries:
                raise ProviderError(
                    f"POST {self.generate_content_url} failed with HTTP "
                    f"{response.status_code}: {last_detail}"
                )
            time.sleep(self.retry_delay * (attempt + 1))
        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError("Yunwu Gemini response was not JSON") from exc
