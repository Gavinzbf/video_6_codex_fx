"""Small lark-cli based Feishu Bitable helper."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any


def lark_cli() -> str:
    executable = shutil.which("lark-cli") or shutil.which("lark-cli.cmd")
    if not executable:
        raise RuntimeError("Could not find lark-cli on PATH.")
    return executable


def utf8_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUTF8", "1")
    return env


def run_json(command: list[str], input_text: str | None = None) -> dict[str, Any]:
    proc = subprocess.run(
        command,
        input=input_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
        env=utf8_env(),
    )
    if proc.returncode != 0:
        raise RuntimeError("Command failed: " + " ".join(command) + "\n" + proc.stderr + "\n" + proc.stdout)
    return json.loads(proc.stdout or "{}")


def field_names_by_id(base_token: str, table_id: str, identity: str = "user") -> dict[str, str]:
    result = run_json(
        [
            lark_cli(),
            "base",
            "+field-list",
            "--base-token",
            base_token,
            "--table-id",
            table_id,
            "--limit",
            "200",
            "--as",
            identity,
        ]
    )
    fields = result.get("data", {}).get("fields", [])
    return {str(field["id"]): str(field["name"]) for field in fields}


def create_record(base_token: str, table_id: str, fields: dict[str, Any], identity: str = "user") -> dict[str, Any]:
    return run_json(
        [
            lark_cli(),
            "api",
            "POST",
            f"/open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records",
            "--data",
            "-",
            "--as",
            identity,
        ],
        input_text=json.dumps({"fields": fields}, ensure_ascii=False),
    )


def update_record(base_token: str, table_id: str, record_id: str, fields: dict[str, Any], identity: str = "user") -> dict[str, Any]:
    return run_json(
        [
            lark_cli(),
            "api",
            "PUT",
            f"/open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records/{record_id}",
            "--data",
            "-",
            "--as",
            identity,
        ],
        input_text=json.dumps({"fields": fields}, ensure_ascii=False),
    )


def find_record_id_by_field(
    base_token: str,
    table_id: str,
    *,
    field_name: str,
    value: str,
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
                        {
                            "field_name": field_name,
                            "operator": "is",
                            "value": [value],
                        }
                    ],
                },
                "page_size": 2,
            },
            ensure_ascii=False,
        ),
    )
    items = result.get("data", {}).get("items") or []
    if len(items) != 1:
        raise RuntimeError(f"Expected exactly one record for {field_name}={value!r}, found {len(items)}")
    rid = items[0].get("record_id") or items[0].get("id")
    if not rid:
        raise RuntimeError(f"Matched record has no record_id: {json.dumps(items[0], ensure_ascii=False)}")
    return str(rid)


def find_record_ids_by_field(
    base_token: str,
    table_id: str,
    *,
    field_name: str,
    value: str,
    identity: str = "user",
    page_size: int = 500,
) -> list[str]:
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
                        {
                            "field_name": field_name,
                            "operator": "is",
                            "value": [value],
                        }
                    ],
                },
                "page_size": page_size,
            },
            ensure_ascii=False,
        ),
    )
    items = result.get("data", {}).get("items") or []
    return [str(item.get("record_id") or item.get("id")) for item in items if item.get("record_id") or item.get("id")]


def delete_record(base_token: str, table_id: str, record_id: str, identity: str = "user") -> dict[str, Any]:
    return run_json(
        [
            lark_cli(),
            "api",
            "DELETE",
            f"/open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records/{record_id}",
            "--as",
            identity,
        ]
    )


def record_id(result: dict[str, Any]) -> str:
    data = result.get("data") or {}
    record = data.get("record") or result.get("record") or {}
    rid = record.get("record_id") or record.get("id") or data.get("record_id")
    if not rid:
        ids = data.get("record_id_list") or result.get("record_id_list")
        if ids:
            rid = ids[0]
    if not rid:
        raise RuntimeError(f"No record_id in response: {json.dumps(result, ensure_ascii=False)}")
    return str(rid)


def upload_media(base_token: str, file_path: str | Path, identity: str = "user") -> dict[str, Any]:
    path = Path(file_path)
    parent_type = "bitable_image" if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif"} else "bitable_file"
    payload = {
        "file_name": path.name,
        "parent_type": parent_type,
        "parent_node": base_token,
        "size": str(path.stat().st_size),
    }
    command = [
        lark_cli(),
        "api",
        "POST",
        "/open-apis/drive/v1/medias/upload_all",
        "--data",
        "-",
        "--file",
        f"file={path}",
        "--as",
        identity,
    ]
    last_error: RuntimeError | None = None
    for attempt in range(1, 4):
        try:
            result = run_json(command, input_text=json.dumps(payload, ensure_ascii=False))
            break
        except RuntimeError as exc:
            last_error = exc
            if attempt == 3:
                raise
            time.sleep(2 * attempt)
    else:
        raise last_error or RuntimeError("Media upload failed.")
    token = result.get("data", {}).get("file_token")
    if not token:
        raise RuntimeError(f"No file_token in response: {json.dumps(result, ensure_ascii=False)}")
    return {"file_token": str(token), "name": path.name}


def upload_attachment_to_record(
    base_token: str,
    table_id: str,
    record_id: str,
    field_id_or_name: str,
    file_path: str | Path,
    *,
    name: str = "",
    identity: str = "user",
) -> dict[str, Any]:
    """Upload a local file to a record's attachment field via the
    bitable-native +record-upload-attachment command."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Attachment path does not exist: {file_path}")
    command = [
        lark_cli(),
        "base",
        "+record-upload-attachment",
        "--base-token", base_token,
        "--table-id", table_id,
        "--record-id", record_id,
        "--field-id", field_id_or_name,
        "--file", str(path),
        "--as", identity,
    ]
    if name:
        command.extend(["--name", name])
    return run_json(command)


def attach_files_to_record(
    base_token: str,
    table_id: str,
    record_id: str,
    attachments: dict[str, list[str]],
    *,
    identity: str = "user",
) -> list[dict[str, Any]]:
    """Upload multiple files to a record. attachments is
    {field_id_or_name: [local_path1, local_path2, ...]}."""
    responses: list[dict[str, Any]] = []
    for field_id_or_name, paths in attachments.items():
        for path in paths:
            responses.append(
                upload_attachment_to_record(
                    base_token, table_id, record_id, field_id_or_name, path, identity=identity
                )
            )
    return responses


def logical_fields(field_ids: dict[str, str], names_by_id: dict[str, str], values: dict[str, Any]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for key, value in values.items():
        if value in (None, ""):
            continue
        field_id = field_ids.get(key)
        if not field_id:
            continue
        name = names_by_id.get(field_id)
        if not name:
            raise RuntimeError(f"Configured field ID for {key} does not exist: {field_id}")
        fields[name] = value
    return fields
