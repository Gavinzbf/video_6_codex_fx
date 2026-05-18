# SeedDance Prompt Review Table

Use this reference whenever `video-replication-storyboard` writes final SeedDance prompts to Feishu Base.

## Table Reuse Rule

- For a new user or workspace with no reusable SeedDance prompt review table, create one table first.
- After the table exists, persist its Base token, table ID, table name, and field mapping here or in the user's equivalent local skill configuration.
- For later video-replication tasks, append rows to the persisted table by `base_token + table_id`. Do not create per-project prompt tables.
- Never locate this table by table name after it has been created. The user may rename the table for their own workflow, so the name is not stable.
- Before appending, inspect the current table fields with `lark-cli base +field-list` and update this mapping if the user has changed the table schema.
- Preserve the user's existing field schema. Do not replace a Chinese/attachment-rich table with a simplified English table.
- If Windows/PowerShell corrupts Chinese field names in CLI arguments, write by field ID while preserving Chinese prompt text in values.

## Current Reusable Table

> ⚠️ 占位符示例。**首次使用前**：在飞书新建一个 Base + Seedance 提示词审核表，把以下值替换成你自己的 token / ID。也可以把这些值统一管理在仓库根 `.lark-tables.json`（推荐做法）。

- Base URL: `https://my.feishu.cn/base/<your-base-token>?table=<your-table-id>`
- Base token: `<your-base-token>`
- Table name: `<your seedance prompt review table>`
- Table ID: `<your-table-id>`
- Identity: prefer `--as user`

Use `Base token + Table ID` as the lock:

```powershell
lark-cli base +field-list --base-token <your-base-token> --table-id <your-table-id> --as user
```

Do not search by table name, because the user can rename the table.

## Field Mapping

Use these field IDs for writes when Chinese field names are unstable:

| Logical role | Field name | Field ID | Type |
|---|---|---|---|
| segment | 段落 | `<fld-segment-id>` | text |
| duration | 时长 | `<fld-duration-id>` | text |
| shot_range | 对应分镜 | `<fld-shot-range-id>` | text |
| content_structure | 内容结构 | `<fld-content-structure-id>` | text |
| full_prompt | SeedDance视频提示词 | `<fld-full-prompt-id>` | text |
| notes | 备注 | `<fld-notes-id>` | text |
| reference_image_1 | 参考图1 | `<fld-ref-image-1-id>` | attachment |
| reference_image_2 | 参考图2 | `<fld-ref-image-2-id>` | attachment |
| reference_image_3 | 参考图3 | `<fld-ref-image-3-id>` | attachment |
| person_reference | 人物参考图 | `<fld-person-reference-id>` | attachment |
| product_reference | 产品参考图 | `<fld-product-reference-id>` | attachment |

> 💡 上表字段 ID 为占位符，首次使用时跑 `lark-cli base +field-list` 拿到你自己 base 的真实 field_id，回填到此处或统一管理在 `.lark-tables.json`。

## Append Workflow

1. Read this reference before writing SeedDance prompt rows.
2. Confirm the table still exists by table ID:
   ```powershell
   lark-cli base +field-list --base-token <your-base-token> --table-id <your-table-id> --as user
   ```
3. Create one record per SeedDance segment using the existing text fields. Prefer `--json @relative/path.json` and field IDs to avoid Chinese argument encoding issues. Use the persisted `table_id`, not the table name.
4. Upload reference images into the existing attachment fields:
   - `参考图1`: the segment first frame or primary shot reference.
   - `参考图2`: continuity master, scene anchor, or secondary reference when needed.
   - `参考图3`: extra shot reference when needed.
   - `人物参考图`: person anchor when the person appears.
   - `产品参考图`: product source/reference when the product appears.
5. Spot-check at least one written record with `lark-cli base +record-get` and verify:
   - the Chinese prompt text is readable,
   - attachment fields contain the expected files,
   - the row was appended to the reusable table, not a new per-project table.

## First-Time Table Creation

Only if no reusable prompt review table exists:

1. Create a table with the columns listed in Field Mapping.
2. Include attachment fields for at least `参考图1`, `参考图2`, `参考图3`, `人物参考图`, and `产品参考图`.
3. After creation, immediately write the new Base token, table ID, table name, and field IDs into this reference or the user's equivalent persistent config.
4. Use the new table for all later SeedDance prompt rows.
