#!/usr/bin/env python
"""Generate a video with Dreamina CLI from a Seedance-style prompt file."""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _prompt_files import parse_frontmatter


VIDEO_SUFFIXES = {".mp4", ".mov", ".webm", ".m4v"}
MAX_SEGMENT_DURATION = 15


def normalize_duration(value: Any) -> int:
    raw = float(value or 5)
    whole = math.floor(raw)
    fraction = raw - whole
    duration = math.ceil(raw) if fraction > 0.3 else whole
    duration = max(1, duration)
    if duration > MAX_SEGMENT_DURATION:
        raise ValueError(
            f"取整后的时长是 {duration} 秒，超过单段 {MAX_SEGMENT_DURATION} 秒上限；"
            "请先回到分段步骤，把这一段拆短后再生成。"
        )
    return duration


def listify(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def resolve_cli(explicit: str = "") -> str:
    candidates = [
        explicit,
        shutil.which("dreamina"),
        shutil.which("dreamina.exe"),
        str(Path.home() / "bin" / "dreamina.exe"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(Path(candidate))
        if candidate and shutil.which(candidate):
            return str(candidate)
    raise RuntimeError("Dreamina CLI not found. Install it first, then retry.")


def run_command(args: list[str], *, timeout: int = 1800) -> dict[str, Any]:
    proc = subprocess.run(
        args,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        timeout=timeout,
    )
    return {
        "args": args,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def find_submit_id(text: str) -> str:
    patterns = [
        r'"submit_id"\s*:\s*"([^"]+)"',
        r"'submit_id'\s*:\s*'([^']+)'",
        r"submit_id\s*[:=]\s*([A-Za-z0-9_.:-]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return ""


def find_status(text: str) -> str:
    match = re.search(r'"gen_status"\s*:\s*"([^"]+)"', text)
    if match:
        return match.group(1)
    match = re.search(r"gen_status\s*[:=]\s*([A-Za-z0-9_-]+)", text)
    if match:
        return match.group(1)
    lowered = text.lower()
    for value in ["success", "fail", "querying", "running"]:
        if value in lowered:
            return value
    return ""


def newest_video(download_dir: Path, since: float) -> Path | None:
    candidates = [
        path
        for path in download_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in VIDEO_SUFFIXES and path.stat().st_mtime >= since
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--dreamina-bin", default="")
    parser.add_argument("--image-input", action="append", default=[])
    parser.add_argument("--video-input", action="append", default=[])
    parser.add_argument("--audio-input", action="append", default=[])
    parser.add_argument("--ratio", default="")
    parser.add_argument("--duration", type=float, default=0)
    parser.add_argument("--resolution", default="")
    parser.add_argument("--model-version", default="seedance2.0_vip")
    parser.add_argument("--output", default="")
    parser.add_argument("--download-dir", default="")
    parser.add_argument("--poll", type=int, default=600)
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--response-json", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    prompt_path = Path(args.prompt_file)
    meta, body = parse_frontmatter(prompt_path)
    dreamina = resolve_cli(args.dreamina_bin)
    images = args.image_input or listify(meta.get("image_inputs"))
    videos = args.video_input or listify(meta.get("video_inputs"))
    audios = args.audio_input or listify(meta.get("audio_inputs"))
    output = Path(args.output or meta.get("output") or prompt_path.with_suffix(".mp4"))
    download_dir = Path(args.download_dir or output.parent / "dreamina-downloads" / output.stem)
    ratio = args.ratio or str(meta.get("ratio") or "9:16")
    try:
        duration = normalize_duration(args.duration or meta.get("duration") or 5)
    except ValueError as exc:
        parser.error(str(exc))
    resolution = args.resolution or str(meta.get("dreamina_resolution") or meta.get("video_resolution") or "720p")
    model_version = args.model_version or str(meta.get("dreamina_model") or meta.get("model_version") or "seedance2.0_vip")

    if not images and not videos:
        parser.error("Dreamina multimodal2video requires at least one image or video input.")
    for value in images + videos + audios:
        if not Path(value).exists():
            parser.error(f"Input file does not exist: {value}")

    command = [
        dreamina,
        "multimodal2video",
        "--prompt",
        body,
        "--duration",
        str(duration),
        "--ratio",
        ratio,
        "--video_resolution",
        resolution,
        "--model_version",
        model_version,
        "--poll",
        str(min(args.poll, 60) if args.poll else 0),
    ]
    for image in images:
        command.extend(["--image", image])
    for video in videos:
        command.extend(["--video", video])
    for audio in audios:
        command.extend(["--audio", audio])

    result: dict[str, Any] = {
        "prompt_file": str(prompt_path),
        "output": str(output),
        "download_dir": str(download_dir),
        "submit_command": command,
        "dry_run": args.dry_run,
    }
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    started = time.time()
    submit = run_command(command)
    result["submit"] = submit
    combined = f"{submit.get('stdout','')}\n{submit.get('stderr','')}"
    submit_id = find_submit_id(combined)
    result["submit_id"] = submit_id
    if submit["returncode"] != 0:
        if args.response_json:
            Path(args.response_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(submit["returncode"])
    if not submit_id:
        raise RuntimeError("Dreamina submit returned success but no submit_id was found in output.")

    download_dir.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + max(args.poll, 0)
    queries: list[dict[str, Any]] = []
    final_status = ""
    while True:
        query = run_command(
            [
                dreamina,
                "query_result",
                "--submit_id",
                submit_id,
                "--download_dir",
                str(download_dir),
            ],
            timeout=600,
        )
        queries.append(query)
        final_status = find_status(f"{query.get('stdout','')}\n{query.get('stderr','')}")
        video = newest_video(download_dir, started)
        if video:
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video, output)
            result["downloaded_from"] = str(video)
            result["downloaded"] = str(output)
            break
        if final_status == "fail":
            break
        if args.poll <= 0 or time.time() >= deadline:
            break
        time.sleep(max(args.interval, 1))

    result["queries"] = queries
    result["final_status"] = final_status
    if args.response_json:
        Path(args.response_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.response_json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("downloaded") else 2


if __name__ == "__main__":
    raise SystemExit(main())
