#!/usr/bin/env python
"""Append image-generation prompt records to Feishu."""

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


def numbered_reference_attachments(
    field_ids: dict[str, str],
    names_by_id: dict[str, str],
    paths: list[str],
    max_slots: int = 5,
) -> dict[str, list[str]]:
    """Map a list of local file paths to numbered attachment field names
    (参考图1..N). Returns {field_name: [path]}."""
    if not paths:
        return {}
    numbered_fields: list[str] = []
    for index in range(1, max_slots + 1):
        field_name = field_name_for(
            field_ids,
            names_by_id,
            [f"reference_image_{index}", f"image_input_{index}", f"image_{index}", f"picture_{index}"],
            [f"图片{index}", f"参考图{index}", f"参考图片{index}"],
        )
        if field_name:
            numbered_fields.append(field_name)
    if numbered_fields:
        result: dict[str, list[str]] = {}
        for field_name, path in zip(numbered_fields, paths[: len(numbered_fields)]):
            result[field_name] = [path]
        return result
    single_field = field_name_for(
        field_ids,
        names_by_id,
        ["reference_image", "reference_images", "image_input_attachment", "reference_attachment"],
        ["参考图", "参考图片", "输入图", "输入图片"],
    )
    if single_field:
        return {single_field: list(paths)}
    raise RuntimeError("Reference images were found, but no Feishu attachment field is configured/found for them.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-slug", required=True)
    parser.add_argument("--prompts-dir", default="")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--base", dest="base_token", default="")
    parser.add_argument("--table-id", default="")
    parser.add_argument("--role", default="gen_prompts")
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
    prompt_dir = Path(args.prompts_dir or Path("prompts") / args.task_slug)
    files = discover_prompt_files([str(prompt_dir)], include_seedance=False)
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
        reference_paths = local_files(
            listify(meta.get("image_input"))
            + listify(meta.get("reference_image"))
            + listify(meta.get("reference_images"))
            + listify(meta.get("lark_refs"))
        )
        generated_paths = local_files(
            listify(meta.get("output"))
            + listify(meta.get("generated_image"))
            + listify(meta.get("generated_images"))
        )
        values = {
            "task_slug": args.task_slug,
            "title": meta.get("title") or meta.get("alias") or path.stem,
            "model": meta.get("model", "nano-banana-2"),
            "aspect_ratio": meta.get("aspect_ratio", "9:16"),
            "size": meta.get("resolution", "1K"),
            "final_prompt": body,
            "image_input": " + ".join(Path(p).name for p in listify(meta.get("image_input"))),
            "notes": meta.get("note") or meta.get("notes"),
        }
        fields = logical_fields(field_ids, names, values)
        # 一步法：先 upload_media 拿 file_token，再把 file_token 数组塞进 fields，一次 create_record
        # 避免 +record-upload-attachment shortcut 路径导致飞书把图片存成"文件附件"而非"图片附件"，预览比例异常
        attachments_path_map = numbered_reference_attachments(field_ids, names, reference_paths)
        if generated_paths:
            field_name = field_name_for(
                field_ids,
                names,
                ["generated_image", "generated_images", "result_image", "output_image", "generated_attachment"],
                ["生成结果", "生成图", "结果图", "输出图", "输出图片"],
            )
            if not field_name:
                raise RuntimeError("Generated images were found, but no Feishu attachment field is configured/found for them.")
            attachments_path_map[field_name] = list(generated_paths)
        for field_name, paths in attachments_path_map.items():
            tokens = []
            for p in paths:
                info = upload_media(base_token, p, identity=args.identity)
                tokens.append({"file_token": info["file_token"]})
            fields[field_name] = tokens
        create_response = create_record(base_token, table_id, fields, args.identity)
        new_record_id = extract_record_id(create_response)
        created.append({"record_id": new_record_id, "attachments": list(attachments_path_map.keys())})
    print(json.dumps({"deleted": len(deleted), "created": len(created), "responses": created}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
