#!/usr/bin/env python
"""Append Seedance segment prompt records to Feishu."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lark_bitable import create_record, delete_record, field_names_by_id, find_record_ids_by_field, logical_fields, record_id as extract_record_id, upload_media
from _lark_config import DEFAULT_CONFIG, read_field_ids_json, resolve_table
from _prompt_files import discover_prompt_files, parse_frontmatter


def listify(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def is_remote_ref(value: str) -> bool:
    lowered = value.lower()
    return lowered.startswith(("http://", "https://", "data:", "asset://"))


def local_files(values: list[str]) -> list[str]:
    files: list[str] = []
    for value in values:
        if not value or is_remote_ref(value):
            continue
        path = Path(value)
        if not path.exists():
            raise FileNotFoundError(f"Attachment path does not exist: {value}")
        files.append(str(path))
    return files


def existing_local_files(values: list[str]) -> list[str]:
    files: list[str] = []
    for value in values:
        if not value or is_remote_ref(value):
            continue
        path = Path(value)
        if path.exists():
            files.append(str(path))
    return files


def text_or_none(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def field_name_for(
    field_ids: dict[str, str],
    names_by_id: dict[str, str],
    logical_keys: list[str],
    fallback_names: list[str],
) -> str:
    for key in logical_keys:
        field_id = field_ids.get(key)
        if field_id and field_id in names_by_id:
            return names_by_id[field_id]
    existing_names = set(names_by_id.values())
    for name in fallback_names:
        if name in existing_names:
            return name
    return ""


def numbered_attachments(
    field_ids: dict[str, str],
    names_by_id: dict[str, str],
    paths: list[str],
    *,
    max_slots: int,
    numbered_logical_keys: list[str],
    numbered_fallback_names: list[str],
    single_logical_keys: list[str],
    single_fallback_names: list[str],
) -> dict[str, list[str]]:
    """Map list of local paths to numbered attachment field names (参考图1..N
    or 音频1..N). Returns {field_name: [path]}."""
    if not paths:
        return {}
    numbered_fields: list[str] = []
    for index in range(1, max_slots + 1):
        logical_keys = [k.format(i=index) for k in numbered_logical_keys]
        fallback_names = [n.format(i=index) for n in numbered_fallback_names]
        field_name = field_name_for(field_ids, names_by_id, logical_keys, fallback_names)
        if field_name:
            numbered_fields.append(field_name)
    if numbered_fields:
        result: dict[str, list[str]] = {}
        for field_name, path in zip(numbered_fields, paths[: len(numbered_fields)]):
            result[field_name] = [path]
        return result
    single_field = field_name_for(field_ids, names_by_id, single_logical_keys, single_fallback_names)
    if single_field:
        return {single_field: list(paths)}
    raise RuntimeError("Attachments found but no Feishu attachment field is configured for them.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-slug", required=True)
    parser.add_argument("--prompts-dir", default="")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--base", dest="base_token", default="")
    parser.add_argument("--table-id", default="")
    parser.add_argument("--role", default="replication")
    parser.add_argument("--field-ids-json", default="")
    parser.add_argument("--as", dest="identity", default="user")
    parser.add_argument("--replace", action="store_true", help="Delete existing rows for task_slug before appending.")
    args = parser.parse_args()

    try:
        base_token, table_id, field_ids = resolve_table(
            role=args.role,
            config_path=args.config,
            base_token=args.base_token,
            table_id=args.table_id,
            field_ids=read_field_ids_json(args.field_ids_json),
        )
    except RuntimeError as exc:
        parser.error(str(exc))
    prompt_dir = Path(args.prompts_dir or Path("prompts") / args.task_slug / "seedance")
    files = discover_prompt_files([str(prompt_dir)], include_seedance=True)
    names = field_names_by_id(base_token, table_id, args.identity)
    deleted = []
    if args.replace:
        task_field_id = field_ids.get("task_slug")
        if not task_field_id or task_field_id not in names:
            parser.error("--replace requires configured field ID for logical key task_slug")
        for record_id in find_record_ids_by_field(
            base_token,
            table_id,
            field_name=names[task_field_id],
            value=args.task_slug,
            identity=args.identity,
        ):
            deleted.append(delete_record(base_token, table_id, record_id, args.identity))
    created = []
    for path in files:
        meta, body = parse_frontmatter(path)
        reference_paths = local_files(listify(meta.get("lark_refs") or meta.get("image_inputs")))
        audio_paths = local_files(listify(meta.get("audio_inputs") or meta.get("audio_input")))
        output_paths = existing_local_files(listify(meta.get("output")))
        values = {
            "task_slug": args.task_slug,
            "segment": meta.get("lark_row") or path.stem,
            "name": meta.get("name"),
            "time_range": meta.get("time_range"),
            "duration": text_or_none(meta.get("duration")),
            "full_prompt": body,
            "reference_images": " + ".join(Path(p).name for p in listify(meta.get("lark_refs") or meta.get("image_inputs"))),
            "caption_file": meta.get("caption_file"),
            "notes": meta.get("note") or meta.get("link_note"),
        }
        fields = logical_fields(field_ids, names, values)
        attachments: dict[str, list[str]] = {}
        attachments.update(
            numbered_attachments(
                field_ids, names, reference_paths,
                max_slots=5,
                numbered_logical_keys=["reference_image_{i}", "image_{i}", "picture_{i}", "ref_image_{i}"],
                numbered_fallback_names=["图片{i}", "参考图{i}", "参考图片{i}"],
                single_logical_keys=["reference_image", "reference_images", "lark_refs_attachment", "reference_attachment"],
                single_fallback_names=["参考图", "参考图片", "图片"],
            )
        )
        attachments.update(
            numbered_attachments(
                field_ids, names, audio_paths,
                max_slots=5,
                numbered_logical_keys=["audio_{i}", "audio_input_{i}", "voice_{i}", "voice_audio_{i}"],
                numbered_fallback_names=["音频{i}", "参考音频{i}", "音色{i}"],
                single_logical_keys=["audio", "audio_inputs", "voice_audio", "reference_audio"],
                single_fallback_names=["音频", "参考音频", "音色"],
            )
        )
        if output_paths:
            video_field = field_name_for(
                field_ids,
                names,
                ["output", "video_output", "output_video", "video"],
                ["视频", "生成视频", "输出视频", "output_video"],
            )
            if not video_field:
                raise RuntimeError("Output video was found, but no Feishu attachment field is configured/found for it.")
            attachments[video_field] = list(output_paths)
        # 一步法：upload_media 拿 file_token 直接塞 fields 一次 create_record，避免预览比例异常
        for field_name, paths in attachments.items():
            tokens = []
            for p in paths:
                info = upload_media(base_token, p, identity=args.identity)
                tokens.append({"file_token": info["file_token"]})
            fields[field_name] = tokens
        create_response = create_record(base_token, table_id, fields, args.identity)
        new_record_id = extract_record_id(create_response)
        created.append({"record_id": new_record_id, "attachments": list(attachments.keys())})
    print(json.dumps({"deleted": len(deleted), "created": len(created), "responses": created}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
