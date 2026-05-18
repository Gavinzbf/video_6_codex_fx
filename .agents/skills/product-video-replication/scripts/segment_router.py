#!/usr/bin/env python
"""Stage 2 — Decide single-segment vs multi-segment routing for a replication task.

Reads breakdown.json produced by run_video_breakdown.py and:
  * Normalizes each Gemini-proposed seedance_segment's duration to an integer
    in [4, 15] using the rounding rule:
      - fractional > 0.3 → ceil
      - fractional <= 0.3 → floor
  * Decides routing:
      - total duration <= 15s AND seedance_segments yields a single eligible
        chunk → single_segment mode (skip scene/person anchor stage)
      - otherwise → multi_segment mode (anchor stage required)
  * Writes segmentation.json and a human-readable segmentation.md alongside
    breakdown.json so the downstream Feishu/storyboard steps can consume it.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SEEDANCE_MIN_SECONDS = 4
SEEDANCE_MAX_SECONDS = 15
SINGLE_SEGMENT_TOLERANCE_SECONDS = 16


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_slug", help="Task slug under output-root.")
    parser.add_argument("--output-root", default="output/product-video-replication")
    return parser.parse_args()


def parse_timecode(value: Any) -> float:
    """Parse "mm:ss.s" / "ss.s" / numeric into seconds."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return 0.0
    if ":" in text:
        parts = text.split(":")
        seconds = 0.0
        for part in parts:
            seconds = seconds * 60 + float(part)
        return seconds
    return float(text)


def parse_duration(value: Any, fallback_start: Any = None, fallback_end: Any = None) -> float:
    if value is None or value == "":
        if fallback_start is not None and fallback_end is not None:
            return max(parse_timecode(fallback_end) - parse_timecode(fallback_start), 0.0)
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().lower().replace("seconds", "").rstrip("s")
    if ":" in text:
        try:
            return parse_timecode(text)
        except ValueError:
            pass
    digit_match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not digit_match:
        if fallback_start is not None and fallback_end is not None:
            return max(parse_timecode(fallback_end) - parse_timecode(fallback_start), 0.0)
        return 0.0
    return float(digit_match.group(0))


def round_duration(seconds: float) -> int:
    """Apply Seedance rounding: frac>0.3 → ceil, otherwise → floor."""
    if seconds <= 0:
        return SEEDANCE_MIN_SECONDS
    floor_value = math.floor(seconds)
    fraction = seconds - floor_value
    rounded = floor_value + 1 if fraction > 0.3 else floor_value
    rounded = max(SEEDANCE_MIN_SECONDS, min(SEEDANCE_MAX_SECONDS, rounded))
    return rounded


def normalize_segments(raw_segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, seg in enumerate(raw_segments, start=1):
        if not isinstance(seg, dict):
            continue
        start = seg.get("start", "")
        end = seg.get("end", "")
        raw_duration = parse_duration(seg.get("duration"), start, end)
        normalized.append(
            {
                "part": seg.get("part") or index,
                "shot_ids": seg.get("shot_ids") or [],
                "start": str(start),
                "end": str(end),
                "raw_duration_seconds": round(raw_duration, 3),
                "duration_seconds": round_duration(raw_duration),
                "theme": seg.get("theme", ""),
                "reason": seg.get("reason", ""),
                "reference_grid": seg.get("reference_grid", ""),
            }
        )
    return normalized


def decide_routing(total_seconds: float, segments: list[dict[str, Any]]) -> str:
    if not segments:
        return "single_segment"
    if total_seconds <= SINGLE_SEGMENT_TOLERANCE_SECONDS:
        return "single_segment"
    return "multi_segment"


def collapse_to_single_segment(total_seconds: float, segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """When routing == single_segment, merge all proposed segments into one
    capped at SEEDANCE_MAX_SECONDS (15s). 15.1–16s videos compress to 15s."""
    if not segments:
        return segments
    all_shot_ids: list[Any] = []
    starts: list[str] = []
    ends: list[str] = []
    themes: list[str] = []
    for seg in segments:
        all_shot_ids.extend(seg.get("shot_ids") or [])
        if seg.get("start"):
            starts.append(seg["start"])
        if seg.get("end"):
            ends.append(seg["end"])
        if seg.get("theme"):
            themes.append(seg["theme"])
    rounded = round_duration(total_seconds)
    rounded = min(rounded, SEEDANCE_MAX_SECONDS)
    return [
        {
            "part": 1,
            "shot_ids": all_shot_ids,
            "start": starts[0] if starts else "",
            "end": ends[-1] if ends else "",
            "raw_duration_seconds": round(total_seconds, 3),
            "duration_seconds": rounded,
            "theme": " / ".join(themes) if themes else "",
            "reason": "single_segment 模式：原视频 ≤16s，压缩为 1 段，时长上限 15s",
            "reference_grid": "",
        }
    ]


def render_markdown(routing: str, total_seconds: float, segments: list[dict[str, Any]]) -> str:
    lines = [
        "# Segmentation",
        "",
        f"- Routing: **{routing}**",
        f"- Total duration: {total_seconds:.2f}s",
        f"- Segments: {len(segments)}",
        "",
        "## Segments",
        "",
        "| Part | Time | Raw (s) | Rounded (s) | Theme | Shots | Reason |",
        "|---|---|---|---|---|---|---|",
    ]
    for seg in segments:
        time_range = f"{seg['start']}–{seg['end']}"
        shots = ", ".join(str(x) for x in seg["shot_ids"])
        row = [
            seg["part"],
            time_range,
            f"{seg['raw_duration_seconds']:.2f}",
            seg["duration_seconds"],
            seg["theme"],
            shots,
            seg["reason"],
        ]
        lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in row) + " |")
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    args = parse_args()
    task_dir = (Path(args.output_root) / args.task_slug).resolve()
    breakdown_path = task_dir / "breakdown.json"
    if not breakdown_path.exists():
        sys.stderr.write(f"breakdown.json not found at {breakdown_path}\n")
        return 1
    breakdown = json.loads(breakdown_path.read_text(encoding="utf-8"))
    raw_segments = breakdown.get("seedance_segments") or []
    if not isinstance(raw_segments, list):
        raw_segments = []
    total_seconds = parse_duration(breakdown.get("duration"))
    if total_seconds == 0 and raw_segments:
        total_seconds = sum(parse_duration(seg.get("duration"), seg.get("start"), seg.get("end")) for seg in raw_segments if isinstance(seg, dict))
    segments = normalize_segments(raw_segments)
    routing = decide_routing(total_seconds, segments)
    if routing == "single_segment":
        segments = collapse_to_single_segment(total_seconds, segments)

    payload = {
        "task_slug": args.task_slug,
        "routing": routing,
        "total_duration_seconds": round(total_seconds, 3),
        "segment_count": len(segments),
        "segments": segments,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (task_dir / "segmentation.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (task_dir / "segmentation.md").write_text(
        render_markdown(routing, total_seconds, segments), encoding="utf-8"
    )
    print(task_dir / "segmentation.json")
    print(task_dir / "segmentation.md")
    print(f"routing={routing} total={total_seconds:.2f}s segments={len(segments)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
