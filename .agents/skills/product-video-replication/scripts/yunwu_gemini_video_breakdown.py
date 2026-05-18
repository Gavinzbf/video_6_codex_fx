#!/usr/bin/env python
"""Analyze a local video with Yunwu native Gemini generateContent.

Example:
    python scripts/yunwu_gemini_video_breakdown.py "reference.mp4" \
        --output-dir output/video-replication-storyboard/example/yunwu-gemini31
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrations.common import compact_json, text_part
from integrations.yunwu import YunwuGeminiNativeClient, inline_file_part, text_from_generate_content


DEFAULT_PROMPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "hot-video-replication"
    / "kie-video-segmentation-v1.md"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze a local video with Yunwu native Gemini generateContent."
    )
    parser.add_argument("video", help="Local video path.")
    parser.add_argument(
        "--output-dir",
        default="output/video-replication-storyboard/yunwu-gemini31",
        help="Directory for raw response, extracted content, and parsed JSON.",
    )
    parser.add_argument("--model", default="gemini-3.1-pro-preview")
    parser.add_argument("--base-url", default="https://yunwu.ai")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--retry-delay", type=float, default=8)
    parser.add_argument("--mime-type", default="video/mp4")
    parser.add_argument(
        "--prompt-file",
        default=None,
        help="Optional UTF-8 prompt file. Overrides the built-in prompt.",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Optional prompt string. Overrides the built-in prompt and prompt file.",
    )
    parser.add_argument(
        "--response-json",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Request JSON output with generationConfig.response_mime_type.",
    )
    return parser.parse_args()


def get_prompt(args: argparse.Namespace) -> str:
    if args.prompt:
        return args.prompt
    if args.prompt_file:
        return Path(args.prompt_file).read_text(encoding="utf-8")
    return DEFAULT_PROMPT_PATH.read_text(encoding="utf-8")


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args()
    video = Path(args.video).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    request_meta = {
        "provider": "yunwu",
        "model": args.model,
        "base_url": args.base_url,
        "video": str(video),
        "prompt_file": args.prompt_file or str(DEFAULT_PROMPT_PATH),
        "response_json": args.response_json,
    }
    write_json(output_dir / "yunwu_request_meta.json", request_meta)

    parts = [
        inline_file_part(video, mime_type=args.mime_type),
        text_part(get_prompt(args)),
    ]

    client = YunwuGeminiNativeClient(
        base_url=args.base_url,
        model=args.model,
        timeout=args.timeout,
        max_retries=args.max_retries,
        retry_delay=args.retry_delay,
    )
    raw_response = client.generate_content(parts, response_json=args.response_json)
    write_json(output_dir / "yunwu_raw_response.json", raw_response)

    content = text_from_generate_content(raw_response)
    (output_dir / "yunwu_content.txt").write_text(content, encoding="utf-8")

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        parsed = None
    if parsed is not None:
        write_json(output_dir / "yunwu_video_breakdown.json", parsed)

    print(f"raw_response={output_dir / 'yunwu_raw_response.json'}")
    print(f"content={output_dir / 'yunwu_content.txt'}")
    if parsed is not None:
        print(f"breakdown={output_dir / 'yunwu_video_breakdown.json'}")
    usage = raw_response.get("usageMetadata") or raw_response.get("usage")
    if usage:
        print(f"usage={compact_json(usage)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
