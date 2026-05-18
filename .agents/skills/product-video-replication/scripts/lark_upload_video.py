#!/usr/bin/env python
"""Upload a generated video and attach it to a Feishu Bitable record."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lark_bitable import field_names_by_id, find_record_id_by_field, logical_fields, run_json, lark_cli, update_record, upload_media
from _lark_config import DEFAULT_CONFIG, read_field_ids_json, resolve_table


def find_record_id_by_fields(
    base_token: str,
    table_id: str,
    *,
    conditions: list[tuple[str, str]],
    identity: str = "user",
) -> str:
    result = run_json(
        [
            lark_cli(),
            "api",
            "POST",
            f"/open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records/search",
            "--data",
            "-",
            "--as",
            identity,
        ],
        input_text=json.dumps(
            {
                "filter": {
                    "conjunction": "and",
                    "conditions": [
                        {"field_name": field_name, "operator": "is", "value": [value]}
                        for field_name, value in conditions
                    ],
                },
                "page_size": 2,
            },
            ensure_ascii=False,
        ),
    )
    items = result.get("data", {}).get("items") or []
    if len(items) != 1:
        label = ", ".join(f"{name}={value!r}" for name, value in conditions)
        raise RuntimeError(f"Expected exactly one record for {label}, found {len(items)}")
    rid = items[0].get("record_id") or items[0].get("id")
    if not rid:
        raise RuntimeError(f"Matched record has no record_id: {json.dumps(items[0], ensure_ascii=False)}")
    return str(rid)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--base", dest="base_token", default="")
    parser.add_argument("--table", dest="table_id", default="")
    parser.add_argument("--role", default="replication")
    parser.add_argument("--field-ids-json", default="")
    parser.add_argument("--task-slug", default="", help="Task slug for safe row lookup.")
    parser.add_argument("--record-id", default="", help="Feishu record_id to update.")
    parser.add_argument("--row", default="", help="Segment row label to find when record_id is unknown.")
    parser.add_argument("--row-field", default="segment", help="Logical field key used to match --row.")
    parser.add_argument("--video", required=True)
    parser.add_argument("--source", default="")
    parser.add_argument("--source-file", default="", help="UTF-8 text file containing generation source.")
    parser.add_argument("--note", default="")
    parser.add_argument("--note-file", default="", help="UTF-8 text file containing generation note.")
    parser.add_argument("--as", dest="identity", default="user")
    args = parser.parse_args()
    source = Path(args.source_file).read_text(encoding="utf-8").strip() if args.source_file else args.source
    note = Path(args.note_file).read_text(encoding="utf-8").strip() if args.note_file else args.note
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
    names = field_names_by_id(base_token, table_id, args.identity)
    record_id = args.record_id
    if not record_id:
        if not args.row:
            parser.error("Either --record-id or --row is required.")
        row_field_id = field_ids.get(args.row_field)
        if not row_field_id:
            parser.error(f"Missing field ID for row lookup logical key: {args.row_field}")
        row_field_name = names.get(row_field_id)
        if not row_field_name:
            parser.error(f"Configured row lookup field ID does not exist: {row_field_id}")
        if args.task_slug:
            task_field_id = field_ids.get("task_slug")
            if not task_field_id:
                parser.error("Missing field ID for task_slug lookup logical key.")
            task_field_name = names.get(task_field_id)
            if not task_field_name:
                parser.error(f"Configured task_slug field ID does not exist: {task_field_id}")
            record_id = find_record_id_by_fields(
                base_token,
                table_id,
                conditions=[(task_field_name, args.task_slug), (row_field_name, args.row)],
                identity=args.identity,
            )
        else:
            record_id = find_record_id_by_field(
                base_token,
                table_id,
                field_name=row_field_name,
                value=args.row,
                identity=args.identity,
            )
    upload = upload_media(base_token, args.video, args.identity)
    fields = logical_fields(
        field_ids,
        names,
        {
            "video": [{"file_token": upload["file_token"]}],
            "generation_source": source,
            "generation_note": note,
        },
    )
    response = update_record(base_token, table_id, record_id, fields, args.identity)
    print(json.dumps({"upload": upload, "update_response": response}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
