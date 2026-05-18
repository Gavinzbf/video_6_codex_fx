"""Shared video-breakdown prompt used by KIE and Yunwu runners."""

from __future__ import annotations

from pathlib import Path


PROMPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "hot-video-replication"
    / "kie-video-segmentation-v1.md"
)

BREAKDOWN_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

