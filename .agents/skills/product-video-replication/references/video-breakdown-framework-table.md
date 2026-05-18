# Video Breakdown Framework Table

Use this reference when a video-understanding provider returns a first-draft replication framework for a source video.

## Purpose

The framework table is an audit artifact. It records what Gemini/KIE/Yunwu believed the source video contained before Codex rewrites, calibrates, or converts the result into final SeedDance prompts. By default, this means the original hot-video storyboard/script breakdown: each row is one source-video shot with time range, content, action, person/subject, dialogue, composition, camera, scene/style, and product role.

This lets reviewers diagnose whether a weak final prompt came from:

- incorrect provider video understanding,
- Codex changing the provider framework incorrectly,
- first-frame/reference-image mismatch,
- SeedDance prompt wording,
- or the video generation model itself.

## Table Creation Rule

- Create the framework table under the same Feishu Base token used for this workflow.
- Create one new table per new source-video replication task.
- If the current task manifest already records a framework table ID, append a new provider run/attempt to that table instead of creating another duplicate table.
- Do not write raw framework rows into the persistent SeedDance prompt review table.
- Do not replace the final `replication_master_table` with this table. The local calibrated master table remains the working source of truth.
- Do not mix `summary` rows or `seedance_segments` rows into the default storyboard/script breakdown table. If segment-level provider output must be audited, write it to an explicitly separate segment table or notes field.
- After a table is created, always lock it by `base_token + table_id`, not by table name. The user may rename the table for easier recognition.

## Existing Base

Use the same Base token as the current workflow unless the user gives a different one.

- Base token: `<your-base-token>`（你自己的飞书 Base token；与 `.lark-tables.json` 中 `default_base_token` 保持一致）
- Suggested table name: `<task-slug> video breakdown framework`
- Suggested identity: `--as user`

After creation, store the Base token, table ID, table URL, field IDs, and run ID in:

`output/video-replication-storyboard/<task-slug>/manifest.json`

Suggested manifest key:

```json
{
  "feishu_base": {
    "video_breakdown_framework_table": {
      "base_token": "...",
      "table_id": "...",
      "table_url": "...",
      "run_id": "...",
      "field_ids": {}
    }
  }
}
```

For all later reads and writes, use the saved `base_token + table_id`. The table name is only a display label and must not be used as the lookup key.

## Timing

Write this table immediately after the provider response is available and before major local correction.

Recommended sequence:

1. Run KIE/Gemini/Yunwu video breakdown.
2. Save raw provider JSON locally.
3. Create or locate the task framework table.
4. Write raw framework rows to Feishu.
5. Then inspect, cut frames if needed, and build the calibrated `replication_master_table`.
6. Later, write final SeedDance prompt rows to the persistent SeedDance prompt review table.

## Recommended Fields

Prefer ASCII field names if the local CLI environment has Chinese field-name encoding issues. Preserve Chinese content in field values.

- `RunID`: text. Timestamp or short unique ID for this provider attempt.
- `TaskSlug`: text.
- `SourceVideoPath`: text.
- `Provider`: text or single select. Examples: `KIE`, `Yunwu`, `Gemini`.
- `Model`: text.
- `RowType`: text. Examples: `summary`, `visual_shot`, `seedance_segment`.
- `ShotOrSegmentID`: text.
- `TimeRange`: text.
- `DurationSeconds`: number or text.
- `SourceVisualFacts`: long text.
- `SourceCopy`: long text.
- `CameraCompositionAction`: long text.
- `SceneLighting`: long text.
- `ProductRole`: long text.
- `ModelFrameworkNotes`: long text.
- `RawJSON`: long text.
- `LocalJSONPath`: text.
- `AuditStatus`: text. Examples: `raw_provider_output`, `needs_review`, `reviewed`.
- `ReviewerNotes`: long text.
- Optional attachment fields: `ContactSheet`, `SourceFrameRefs`, `ProviderFiles`.

Use field IDs for writes after the fields exist. This avoids problems when field names contain Chinese or spaces.

## Row Rules

- Default behavior: add one row per provider `visual_shots` item only.
- Each row should answer: which second-to-second time range, what is on screen, who/what appears, what action happens, what the shot size/composition is, how the camera moves, what the scene/style is, what dialogue/subtitle/voiceover says, and what role the product plays.
- Do not add separate `summary` rows to the storyboard/script breakdown table unless the user explicitly asks for an audit-summary row.
- Do not add `seedance_segments` rows to the storyboard/script breakdown table. Those are downstream generation segments, not the original hot-video shot script.
- Keep provider language as returned. Do not silently clean up provider mistakes in this table.
- If Codex later corrects a mistaken framework, write the correction in `ReviewerNotes` or the local calibrated master table, not by overwriting the raw provider facts.
- If a provider run failed or returned a partial result, still write a `summary` row with the failure/partial status when useful for audit.

## Relationship To SeedDance Prompt Table

The framework table and the SeedDance prompt table have different jobs:

- Framework table: per-task/per-video audit snapshot of the provider's first breakdown. Create a new table for a new source-video task unless the task manifest already has one.
- SeedDance prompt table: persistent reusable review table. Create only for a first-time user/workspace with no remembered table, then append future projects to it.

Never create a new SeedDance prompt table just because a new framework table is needed.

## Review Workflow

When a generated video or prompt feels off, inspect in this order:

1. The raw provider framework table.
2. The local calibrated `replication_master_table`.
3. The final SeedDance prompt rows.
4. The first-frame/reference images.
5. The generated video output.

This order helps locate whether the error entered during video understanding, local adaptation, reference-image generation, prompt writing, or video generation.
