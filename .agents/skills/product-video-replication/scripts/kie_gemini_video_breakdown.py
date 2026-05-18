"""Analyze a local video with KIE Gemini 3.1 Pro.

The script uploads a local video through KIE File Upload, sends the returned
temporary URL to Gemini 3.1 Pro, and persists both raw and extracted outputs.

Example:
    python scripts/kie_gemini_video_breakdown.py "Download (5).mp4" \
        --output-dir output/video-replication-storyboard/download-5/kie-gemini31
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from integrations.common import compact_json, media_part, text_part, user_message
from integrations.kie import (
    KieFileUploadClient,
    KieGemini31ProClient,
    uploaded_media_url,
)

DEFAULT_PROMPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "hot-video-replication"
    / "kie-video-segmentation-v1.md"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Upload a local video to KIE and analyze it with Gemini 3.1 Pro."
    )
    parser.add_argument("video", help="Local video path.")
    parser.add_argument(
        "--output-dir",
        default="output/video-replication-storyboard/kie-gemini31",
        help="Directory for upload response, raw response, and extracted content.",
    )
    parser.add_argument(
        "--upload-path",
        default="codex-video-replication",
        help="KIE uploadPath value.",
    )
    parser.add_argument(
        "--file-name",
        default=None,
        help="Optional fileName value for KIE upload.",
    )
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
        "--include-thoughts",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Ask KIE to include model thoughts when supported.",
    )
    parser.add_argument(
        "--reasoning-effort",
        choices=["low", "high"],
        default="high",
    )
    parser.add_argument(
        "--response-json",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Request OpenAI-style JSON object response_format.",
    )
    return parser.parse_args()


def get_prompt(args: argparse.Namespace) -> str:
    if args.prompt:
        return args.prompt
    if args.prompt_file:
        return Path(args.prompt_file).read_text(encoding="utf-8")
    return DEFAULT_PROMPT_PATH.read_text(encoding="utf-8")


def assistant_text(data: dict[str, Any]) -> str:
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected KIE Gemini response: {data}") from exc


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args()
    video = Path(args.video).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    upload_client = KieFileUploadClient()
    upload_response = upload_client.upload_file(
        video,
        upload_path=args.upload_path,
        file_name=args.file_name,
    )
    media_url = uploaded_media_url(upload_response)
    write_json(output_dir / "kie_upload_response.json", upload_response)

    messages = [user_message(text_part(get_prompt(args)), media_part(media_url))]
    response_format = {"type": "json_object"} if args.response_json else None

    gemini_client = KieGemini31ProClient()
    raw_response = gemini_client.chat(
        messages,
        include_thoughts=args.include_thoughts,
        reasoning_effort=args.reasoning_effort,
        response_format=response_format,
    )
    write_json(output_dir / "kie_gemini31_raw_response.json", raw_response)

    content = assistant_text(raw_response)
    (output_dir / "kie_gemini31_content.txt").write_text(content, encoding="utf-8")

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        parsed = None
    if parsed is not None:
        write_json(output_dir / "kie_gemini31_breakdown.json", parsed)

    print(f"upload_response={output_dir / 'kie_upload_response.json'}")
    print(f"raw_response={output_dir / 'kie_gemini31_raw_response.json'}")
    print(f"content={output_dir / 'kie_gemini31_content.txt'}")
    if parsed is not None:
        print(f"breakdown={output_dir / 'kie_gemini31_breakdown.json'}")
    if "usage" in raw_response:
        print(f"usage={compact_json(raw_response['usage'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
