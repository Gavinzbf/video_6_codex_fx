"""Small shared helpers for provider integrations.

The modules in :mod:`integrations` intentionally avoid provider SDKs unless a
provider requires one. Plain HTTP keeps the clients portable across skills.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from typing import Any, Iterable, Iterator

import requests


class ProviderError(RuntimeError):
    """Raised when a provider returns an error response or malformed data."""


def require_env(*names: str) -> str:
    """Return the first non-empty environment variable from ``names``.

    Raises:
        ProviderError: if none of the variables are set.
    """

    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                for name in names:
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                    except FileNotFoundError:
                        continue
                    if value:
                        return str(value)
        except OSError:
            pass
    joined = ", ".join(names)
    raise ProviderError(f"Missing required environment variable: {joined}")


def bearer_headers(api_key: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if extra:
        headers.update(extra)
    return headers


def post_json(
    url: str,
    payload: dict[str, Any],
    *,
    headers: dict[str, str],
    timeout: float | tuple[float, float] = 120,
    stream: bool = False,
) -> requests.Response:
    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=timeout,
        stream=stream,
    )
    if response.status_code >= 400:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise ProviderError(f"POST {url} failed with HTTP {response.status_code}: {detail}")
    return response


def get_json(
    url: str,
    *,
    headers: dict[str, str],
    timeout: float | tuple[float, float] = 60,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = requests.get(url, headers=headers, params=params, timeout=timeout)
    if response.status_code >= 400:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise ProviderError(f"GET {url} failed with HTTP {response.status_code}: {detail}")
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError(f"GET {url} did not return JSON") from exc


def iter_sse_data_lines(response: requests.Response) -> Iterator[dict[str, Any]]:
    """Yield JSON objects from an SSE response.

    Lines with ``data: [DONE]`` stop iteration. Non-JSON data lines are ignored
    because several OpenAI-compatible providers send keepalive text.
    """

    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line:
            continue
        line = raw_line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            yield json.loads(data)
        except json.JSONDecodeError:
            continue


def text_part(text: str) -> dict[str, str]:
    return {"type": "text", "text": text}


def media_part(url: str) -> dict[str, dict[str, str] | str]:
    """Build KIE/OpenAI-style media content.

    KIE uses ``type: image_url`` and the ``image_url`` key for images, videos,
    audio, and documents; only the URL changes.
    """

    return {"type": "image_url", "image_url": {"url": url}}


def user_message(*parts: dict[str, Any]) -> dict[str, Any]:
    return {"role": "user", "content": list(parts)}


def assistant_text_from_response(data: dict[str, Any]) -> str:
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError(f"Unexpected chat completion response: {data}") from exc


@dataclass(frozen=True)
class TaskStatus:
    """Normalized task status for async generation providers."""

    id: str
    status: str
    raw: dict[str, Any]

    @property
    def done(self) -> bool:
        return self.status.lower() in {"succeeded", "success", "completed", "done", "finished"}

    @property
    def failed(self) -> bool:
        return self.status.lower() in {"failed", "error", "cancelled", "canceled"}


def compact_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))
