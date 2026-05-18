#!/usr/bin/env python
"""Run video breakdown with Yunwu first and KIE fallback.

This is the stable Stage 1 entrypoint promised by SKILL.md. It wraps the
provider-specific low-level scripts, normalizes the output location, and writes
a small manifest for downstream Feishu/framework-table steps.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[2]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="Local source video.")
    parser.add_argument("task_slug", help="Stable task slug under output/product-video-replication/.")
    parser.add_argument("--engine", choices=["auto", "kie", "yunwu"], default="auto")
    parser.add_argument("--output-root", default="output/product-video-replication")
    parser.add_argument("--prompt-file", default="")
    parser.add_argument("--response-json", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_provider(engine: str, video: Path, output_dir: Path, prompt_file: str, response_json: bool) -> subprocess.CompletedProcess[str]:
    script = ROOT / "scripts" / (
        "kie_gemini_video_breakdown.py" if engine == "kie" else "yunwu_gemini_video_breakdown.py"
    )
    command = [
        sys.executable,
        str(script),
        str(video),
        "--output-dir",
        str(output_dir),
    ]
    if prompt_file:
        command.extend(["--prompt-file", prompt_file])
    if not response_json:
        command.append("--no-response-json")
    return subprocess.run(command, text=True, encoding="utf-8", errors="replace", capture_output=True)


def is_maintenance_failure(proc: subprocess.CompletedProcess[str]) -> bool:
    text = f"{proc.stdout}\n{proc.stderr}".lower()
    return any(marker in text for marker in ["maintenance", "try again later", "code': 500", '"code": 500', " 502", " 503"])


def provider_breakdown_path(engine: str, output_dir: Path) -> Path:
    return output_dir / ("kie_gemini31_breakdown.json" if engine == "kie" else "yunwu_video_breakdown.json")


def provider_raw_path(engine: str, output_dir: Path) -> Path:
    return output_dir / ("kie_gemini31_raw_response.json" if engine == "kie" else "yunwu_raw_response.json")


def load_json_or_empty(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {"value": data}


def render_markdown(data: dict[str, Any], engine: str) -> str:
    lines = [f"# Video Breakdown", "", f"- Provider: `{engine}`"]
    for key in ["duration", "aspect_ratio", "segmentation_rationale"]:
        if data.get(key):
            lines.append(f"- {key}: {data[key]}")
    lines.append("")
    shots = data.get("visual_shots") or []
    if isinstance(shots, list) and shots:
        lines.append("## Visual Shots")
        lines.append("")
        lines.append("| ID | Time | Shot Size | Action | Camera | Product | Dialogue/Subtitles |")
        lines.append("|---|---|---|---|---|---|---|")
        for shot in shots:
            if not isinstance(shot, dict):
                continue
            time_range = f"{shot.get('start', '')}-{shot.get('end', '')}"
            row = [
                shot.get("id", ""),
                time_range,
                shot.get("shot_size", ""),
                shot.get("action", ""),
                shot.get("camera_motion", ""),
                shot.get("product_role", ""),
                shot.get("dialogue_or_subtitle", ""),
            ]
            lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in row) + " |")
        lines.append("")
    segments = data.get("seedance_segments") or []
    if isinstance(segments, list) and segments:
        lines.append("## Seedance Segments")
        lines.append("")
        lines.append("| Part | Time | Shot IDs | Theme | Reason |")
        lines.append("|---|---|---|---|---|")
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            time_range = f"{seg.get('start', '')}-{seg.get('end', '')}"
            row = [
                seg.get("part", ""),
                time_range,
                ", ".join(str(x) for x in seg.get("shot_ids", [])),
                seg.get("theme", ""),
                seg.get("reason", ""),
            ]
            lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in row) + " |")
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    args = parse_args()
    video = Path(args.video).resolve()
    task_dir = (Path(args.output_root) / args.task_slug).resolve()
    analysis_dir = task_dir / "video-analysis"
    task_dir.mkdir(parents=True, exist_ok=True)

    attempts: list[dict[str, Any]] = []
    engines = ["yunwu", "kie"] if args.engine == "auto" else [args.engine]
    selected_engine = ""
    selected_dir = Path()

    for engine in engines:
        provider_dir = analysis_dir / engine
        proc = run_provider(engine, video, provider_dir, args.prompt_file, args.response_json)
        attempts.append(
            {
                "engine": engine,
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "output_dir": str(provider_dir),
            }
        )
        if proc.returncode == 0 and provider_breakdown_path(engine, provider_dir).exists():
            selected_engine = engine
            selected_dir = provider_dir
            break
        if args.engine == "auto" and engine == "yunwu":
            continue
        if args.engine != "auto" or engine == engines[-1]:
            write_json(task_dir / "breakdown_run_manifest.json", {"attempts": attempts})
            sys.stderr.write(proc.stderr)
            return proc.returncode or 1

    breakdown_path = provider_breakdown_path(selected_engine, selected_dir)
    raw_path = provider_raw_path(selected_engine, selected_dir)
    breakdown = load_json_or_empty(breakdown_path)
    shutil.copy2(breakdown_path, task_dir / "breakdown.json")
    if raw_path.exists():
        shutil.copy2(raw_path, task_dir / f"{selected_engine}_raw_response.json")
    (task_dir / "breakdown.md").write_text(render_markdown(breakdown, selected_engine), encoding="utf-8")
    write_json(
        task_dir / "breakdown_run_manifest.json",
        {
            "task_slug": args.task_slug,
            "video": str(video),
            "selected_engine": selected_engine,
            "selected_breakdown": str(task_dir / "breakdown.json"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "attempts": attempts,
        },
    )
    print(task_dir / "breakdown.json")
    print(task_dir / "breakdown.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
