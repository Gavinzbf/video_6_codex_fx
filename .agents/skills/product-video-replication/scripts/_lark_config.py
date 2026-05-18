"""Local Feishu Base table configuration helpers.

The config file is intentionally workspace-local and gitignored. Supported
shape:

{
  "default_base_token": "bascn...",
  "bases": {
    "bascn...": {
      "tables": {"gen_prompts": "tbl..."},
      "field_ids": {"gen_prompts": {"title": "fld..."}}
    }
  }
}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_CONFIG = ".lark-tables.json"


def read_config(path: str | Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        return {}
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"Lark config must be a JSON object: {config_path}")
    return data


def resolve_table(
    *,
    role: str,
    config_path: str | Path = DEFAULT_CONFIG,
    base_token: str = "",
    table_id: str = "",
    field_ids: dict[str, str] | None = None,
) -> tuple[str, str, dict[str, str]]:
    config = read_config(config_path)
    resolved_base = base_token or str(config.get("default_base_token") or "")
    bases = config.get("bases") or {}
    if not resolved_base and isinstance(bases, dict) and len(bases) == 1:
        resolved_base = next(iter(bases))
    base_entry = bases.get(resolved_base, {}) if isinstance(bases, dict) else {}
    tables = base_entry.get("tables") or {}
    resolved_table = table_id or str(tables.get(role) or "")

    configured_field_ids: dict[str, str] = {}
    all_field_ids = base_entry.get("field_ids") or {}
    role_field_ids = all_field_ids.get(role) if isinstance(all_field_ids, dict) else None
    if isinstance(role_field_ids, dict):
        configured_field_ids.update({str(k): str(v) for k, v in role_field_ids.items()})
    if field_ids:
        configured_field_ids.update(field_ids)

    missing = []
    if not resolved_base:
        missing.append("base_token")
    if not resolved_table:
        missing.append(f"table_id for role '{role}'")
    if missing:
        raise RuntimeError(
            "Missing Lark table configuration: "
            + ", ".join(missing)
            + f". Pass CLI args or add them to {config_path}."
        )
    return resolved_base, resolved_table, configured_field_ids


def read_field_ids_json(path: str) -> dict[str, str]:
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError("--field-ids-json must contain a JSON object")
    return {str(k): str(v) for k, v in data.items()}

