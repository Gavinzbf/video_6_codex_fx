#!/usr/bin/env python
"""Append provider visual_shots to the Feishu breakdown table."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lark_bitable import create_record, delete_record, field_names_by_id, find_record_ids_by_field, logical_fields
from _lark_config import DEFAULT_CONFIG, read_field_ids_json, resolve_table


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-slug", required=True)
    parser.add_argument("--breakdown-json", default="")
    parser.add_argument("--output-root", default="output/product-video-replication")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--base", dest="base_token", default="")
    parser.add_argument("--table-id", default="")
    parser.add_argument("--role", default="breakdown")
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
    path = Path(args.breakdown_json or Path(args.output_root) / args.task_slug / "breakdown.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    shots = data.get("visual_shots") or []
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
    for shot in shots:
        if not isinstance(shot, dict):
            continue
        values: dict[str, Any] = {
            "task_slug": args.task_slug,
            "row_type": "visual_shot",
            "shot_id": str(shot.get("id", "")),
            "time_range": f"{shot.get('start', '')}-{shot.get('end', '')}",
            "visual_content": shot.get("first_frame_state") or shot.get("content"),
            "action": shot.get("action"),
            "shot_composition": shot.get("shot_size"),
            "camera_motion": shot.get("camera_motion"),
            "product_role": shot.get("product_role"),
            "dialogue_subtitle_voiceover": shot.get("dialogue_or_subtitle"),
            "raw_json_path": str(path),
        }
        fields = logical_fields(field_ids, names, values)
        created.append(create_record(base_token, table_id, fields, args.identity))
    print(json.dumps({"deleted": len(deleted), "created": len(created), "responses": created}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
