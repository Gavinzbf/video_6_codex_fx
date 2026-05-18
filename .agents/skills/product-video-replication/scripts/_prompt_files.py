"""Prompt markdown frontmatter helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def parse_scalar(value: str) -> Any:
    value = value.strip()
    if not value:
        return ""
    if value in {"true", "false"}:
        return value == "true"
    if value.startswith(('"', "'")) and value.endswith(('"', "'")):
        return value[1:-1]
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def parse_frontmatter(path: str | Path) -> tuple[dict[str, Any], str]:
    text = Path(path).read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    raw = text[4:end].strip("\n")
    body = text[text.find("\n", end + 1) + 1 :]
    data: dict[str, Any] = {}
    current_key = ""
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(("  - ", "- ")) and current_key:
            data.setdefault(current_key, []).append(parse_scalar(line.split("-", 1)[1].strip()))
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        current_key = key.strip()
        value = value.strip()
        data[current_key] = [] if value == "" else parse_scalar(value)
    return data, body.strip()


def discover_prompt_files(paths: list[str], *, include_seedance: bool = True) -> list[Path]:
    result: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*.md")):
                if include_seedance or "seedance" not in child.parts:
                    result.append(child)
        elif path.is_file():
            result.append(path)
        else:
            raise FileNotFoundError(path)
    return result

