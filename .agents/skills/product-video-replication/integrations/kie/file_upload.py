"""KIE File Upload API helpers."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

import requests

from integrations.common import ProviderError, require_env


class KieFileUploadClient:
    """Minimal client for KIE's file upload service."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str = "https://kieai.redpandaai.co",
        timeout: float | tuple[float, float] = 180,
    ) -> None:
        self.api_key = api_key or require_env("KIE_API_KEY", "KIE_GEMINI_API_KEY")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @property
    def file_stream_upload_url(self) -> str:
        return f"{self.base_url}/api/file-stream-upload"

    def upload_file(
        self,
        file_path: str | Path,
        *,
        upload_path: str = "codex-video-replication",
        file_name: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        if not path.is_file():
            raise ProviderError(f"File does not exist: {path}")

        data: dict[str, str] = {}
        if upload_path:
            data["uploadPath"] = upload_path
        if file_name:
            try:
                file_name.encode("ascii")
            except UnicodeEncodeError as exc:
                raise ProviderError("KIE file_name must be ASCII-only; omit it to use a safe transport name") from exc
            data["fileName"] = file_name
            multipart_name = file_name
        else:
            multipart_name = ascii_upload_name(path)

        with path.open("rb") as handle:
            response = requests.post(
                self.file_stream_upload_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                data=data,
                files={"file": (multipart_name, handle)},
                timeout=self.timeout,
            )

        if response.status_code >= 400:
            try:
                detail: Any = response.json()
            except ValueError:
                detail = response.text
            raise ProviderError(
                f"POST {self.file_stream_upload_url} failed with HTTP "
                f"{response.status_code}: {detail}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError("KIE upload response was not JSON") from exc

        if not payload.get("success"):
            raise ProviderError(f"KIE upload failed: {payload}")
        return payload


def uploaded_media_url(upload_response: dict[str, Any]) -> str:
    """Return the best URL to pass into Gemini media inputs."""

    data = upload_response.get("data") or {}
    url = data.get("downloadUrl") or data.get("fileUrl")
    if not url:
        raise ProviderError(f"KIE upload response has no media URL: {upload_response}")
    return str(url)


def ascii_upload_name(path: Path) -> str:
    """Return an ASCII-only multipart filename for KIE uploads.

    KIE can return unusable download URLs when the multipart filename contains
    raw non-ASCII characters. Keep the user-visible file untouched locally, but
    send a short ASCII transport name to the provider.
    """

    suffix = path.suffix.lower()
    if suffix and not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
        suffix = ""
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", path.stem).strip("-").lower()
    if not stem:
        stem = "upload"
    return f"{stem}-{uuid.uuid4().hex[:10]}{suffix}"
