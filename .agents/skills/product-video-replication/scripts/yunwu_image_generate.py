"""Generate or edit images through YunWu's OpenAI-compatible image API.

Supports prompt markdown files with the following frontmatter shape:

    model: gpt-image-2-all          # 统一用 gpt-image-2-all
    aspect_ratio: "9:16"            # 仅给人看；比例**靠 prompt body 写"X:Y 画幅"和参考图引导**
    image_input:
      - output/.../ref.png
    output: output/.../result.png
    # size: auto                    # 默认 auto；少数需要锁死预设时才显式写 1024x1024 / 1024x1536 / 1536x1024
    quality: low | medium | high | auto
    format: png | jpeg | webp

gpt-image-2-all 接口 size 字段语义（实测）：
- 显式 1024x1024 / 1024x1536 / 1536x1024：**锁死**该像素，即使 prompt 写"严格 9:16"也被覆盖
- auto + prompt body 仅泛说"X:Y 画幅"：会落到最近预设（如 9:16 → 1024×1536 / 2:3）
- auto + prompt body **强调"严格 X:Y 真 W×H 像素 / aspect ratio exactly X:Y"**：能输出**非预设的真比例**（实测 9:16 出过 941×1672 ≈ 0.5628）

**推荐做法**：frontmatter 不写 size（脚本默认 auto）；prompt body 第一句写
`生成一张**严格 X:Y 真 W×H 像素 / aspect ratio exactly X:Y** 的 ...`，不要只写"X:Y 画幅"。

Env:
    YUNWU_API_KEY or YUNWU_GEMINI_API_KEY
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import sys
from pathlib import Path
from typing import Any

import requests
import yaml

SKILL_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = Path.cwd().resolve()
sys.path.insert(0, str(SKILL_ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from integrations.common import require_env


BASE_URL = "https://yunwu.ai"
DEFAULT_MODEL = "gpt-image-2-all"


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.lstrip().startswith("---"):
        return {}, text.strip()
    parts = text.lstrip().split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].lstrip("\n").strip()
    return (meta if isinstance(meta, dict) else {}), body


def normalize_model(model: str | None) -> str:
    if not model:
        return DEFAULT_MODEL
    if model in {"gpt-image-2-i2i", "gpt-image-2-image-to-image"}:
        return "gpt-image-2-all"
    if model in {"gpt-image-2-t2i", "gpt-image-2-text-to-image"}:
        return "gpt-image-2-all"
    return model


def image_inputs(meta: dict[str, Any]) -> list[str]:
    value = meta.get("image_input") or meta.get("input_urls") or []
    if isinstance(value, str):
        return [value]
    return list(value)


def resolve_local(path_str: str) -> Path:
    path = Path(path_str)
    if not path.is_absolute():
        path = WORKSPACE / path
    return path


def output_path(meta: dict[str, Any], prompt_file: Path | None, output: str | None) -> Path:
    out = output or meta.get("output")
    if not out:
        stem = prompt_file.stem if prompt_file else "yunwu-image"
        out = f"output/yunwu-image/{stem}.png"
    path = Path(out)
    if not path.is_absolute():
        path = WORKSPACE / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def extract_image_payload(data: dict[str, Any]) -> tuple[str, str]:
    # YunWu docs show data as an object; OpenAI-style APIs often return a list.
    payload = data.get("data")
    if isinstance(payload, dict):
        b64 = payload.get("b64_json")
        if b64:
            return "b64", str(b64)
        for key in ("url", "image_url"):
            if payload.get(key):
                return "url", str(payload[key])
    if isinstance(payload, list) and payload:
        for item in payload:
            if not isinstance(item, dict):
                continue
            if item.get("b64_json"):
                return "b64", str(item["b64_json"])
            for key in ("url", "image_url"):
                if item.get(key):
                    return "url", str(item[key])
    # Some proxies wrap image output under choices/message content.
    choices = data.get("choices") or []
    if choices:
        content = ((choices[0].get("message") or {}).get("content") or "")
        try:
            parsed = json.loads(content)
        except Exception:
            parsed = {}
        if isinstance(parsed, dict):
            return extract_image_payload(parsed)
    raise RuntimeError(f"Response did not contain b64_json. Keys: {list(data)}")


def write_image_from_response(data: dict[str, Any], dest: Path) -> None:
    kind, value = extract_image_payload(data)
    if kind == "b64":
        dest.write_bytes(base64.b64decode(value))
        return
    response = requests.get(value, timeout=300)
    if response.status_code >= 400:
        raise RuntimeError(f"GET image URL HTTP {response.status_code}: {response.text}")
    dest.write_bytes(response.content)


def call_generation(
    *,
    api_key: str,
    model: str,
    prompt: str,
    size: str,
    quality: str,
    fmt: str,
    n: int,
    timeout: int,
) -> dict[str, Any]:
    url = f"{BASE_URL}/v1/images/generations"
    payload = {
        "model": model,
        "prompt": prompt,
        "n": n,
        "size": size,
        "quality": quality,
        "format": fmt,
    }
    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        json=payload,
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise RuntimeError(f"POST {url} HTTP {response.status_code}: {response.text}")
    return response.json()


def call_edit(
    *,
    api_key: str,
    model: str,
    prompt: str,
    image_paths: list[Path],
    size: str,
    quality: str,
    n: int,
    timeout: int,
) -> dict[str, Any]:
    url = f"{BASE_URL}/v1/images/edits"
    handles = []
    files = []
    try:
        for image_path in image_paths:
            mime = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
            handle = image_path.open("rb")
            handles.append(handle)
            files.append(("image", (image_path.name, handle, mime)))
        data = {
            "model": model,
            "prompt": prompt,
            "n": str(n),
            "size": size,
            "quality": quality,
        }
        response = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            data=data,
            files=files,
            timeout=timeout,
        )
    finally:
        for handle in handles:
            handle.close()
    if response.status_code >= 400:
        raise RuntimeError(f"POST {url} HTTP {response.status_code}: {response.text}")
    return response.json()


def run_one(prompt_file: Path | None, args: argparse.Namespace) -> Path:
    meta: dict[str, Any] = {}
    body = args.prompt or ""
    if prompt_file:
        meta, body = parse_frontmatter(prompt_file.read_text(encoding="utf-8"))
    prompt = body.strip()
    if not prompt:
        raise RuntimeError("Prompt is empty")

    model = normalize_model(args.model or meta.get("model"))
    # 默认 size=auto：让 gpt-image 自己从 1024x1024 / 1024x1536 / 1536x1024 里挑
    # 实际比例靠 prompt 文字里的"X:Y 画幅"和参考图比例引导，不用在 frontmatter 写死 size
    # 显式写 size 时尊重显式值（少数需要锁定时用）
    size = args.size or meta.get("size") or "auto"
    quality = args.quality or meta.get("quality") or "low"
    fmt = args.format or meta.get("format") or "png"
    dest = output_path(meta, prompt_file, args.output)
    api_key = require_env("YUNWU_API_KEY", "YUNWU_GEMINI_API_KEY")

    refs = [resolve_local(p) for p in image_inputs(meta)]
    if args.image:
        refs.extend(resolve_local(p) for p in args.image)
    for ref in refs:
        if not ref.exists():
            raise RuntimeError(f"image_input not found: {ref}")

    print(f"[*] model={model} size={size} quality={quality} refs={len(refs)} → {dest}")
    if args.dry_run:
        return dest
    if refs:
        raw = call_edit(
            api_key=api_key,
            model=model,
            prompt=prompt,
            image_paths=refs,
            size=size,
            quality=quality,
            n=args.n,
            timeout=args.timeout,
        )
    else:
        raw = call_generation(
            api_key=api_key,
            model=model,
            prompt=prompt,
            size=size,
            quality=quality,
            fmt=fmt,
            n=args.n,
            timeout=args.timeout,
        )
    raw_path = dest.with_suffix(dest.suffix + ".json")
    raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    write_image_from_response(raw, dest)
    print(f"[*] wrote {dest}")
    return dest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate/edit image via YunWu gpt-image-2.")
    parser.add_argument("prompt_files", nargs="*", help="Prompt markdown files.")
    parser.add_argument("--prompt", help="Direct prompt text for a one-off smoke test.")
    parser.add_argument("--image", action="append", help="Additional image input path; repeatable.")
    parser.add_argument("--model", default=None)
    parser.add_argument("--size", default=None)
    parser.add_argument("--quality", default=None)
    parser.add_argument("--format", default=None)
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--output", default=None)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.prompt_files and not args.prompt:
        print("ERROR: provide prompt file(s) or --prompt", file=sys.stderr)
        return 2
    if args.prompt and args.prompt_files:
        print("ERROR: use either prompt file(s) or --prompt, not both", file=sys.stderr)
        return 2
    if args.prompt:
        run_one(None, args)
    else:
        for item in args.prompt_files:
            run_one(Path(item), args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
