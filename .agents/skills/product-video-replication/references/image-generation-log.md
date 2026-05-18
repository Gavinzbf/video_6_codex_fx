# Image Generation Log

Use this reference whenever `video-replication-storyboard` generates images or image grids.

## Target Base

> ⚠️ 占位符示例。**首次使用前**：在飞书新建一个 Base + 生图记录表，把以下值替换成你自己的 token / ID。也可以把这些值统一管理在仓库根 `.lark-tables.json`（推荐做法）。

- URL: `https://my.feishu.cn/base/<your-base-token>?table=<your-table-id>&view=<your-view-id>`
- Base token: `<your-base-token>`
- Table ID: `<your-table-id>`
- View ID: `<your-view-id>`
- Identity: prefer `--as user`

## API Method

Do not use `lark-cli base +record-upload-attachment` for generated/reference images. That shortcut can write attachments through a deprecated compatibility path and may cause wrong image preview aspect ratios in Base.

Use native OpenAPI through `lark-cli api`:

1. Upload each local image with `POST /open-apis/drive/v1/medias/upload_all`.
2. Extract `data.file_token`.
3. Create or update the Base record with:
   - `POST /open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records`
   - `PUT /open-apis/bitable/v1/apps/{base_token}/tables/{table_id}/records/{record_id}`
4. Write attachment fields directly as `[{"file_token":"..."}]`.

This follows the same tested pattern as `push_to_lark.py` and avoids the thumbnail-cropping problem caused by the shortcut path.

## Chinese And UTF-8 Safety

Chinese prompts and Chinese user requirements are supported and expected. Do not remove Chinese to avoid encoding bugs.

When PowerShell carries Chinese text into Python, `lark-cli`, JSON stdin, or here-strings, set UTF-8 first:

```powershell
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new()
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$OutputEncoding = [System.Text.UTF8Encoding]::new()
```

For batch automation, prefer one of these stable input paths:

- Pass a UTF-8 JSON spec to `scripts/log_image_generation_to_lark.py --input-json ...`.
- Pass long Chinese fields through `--title-file`, `--user-request-file`, `--prompt-zh-file`, or `--notes-file`.
- Use raw OpenAPI calls with `--data -` and UTF-8 JSON stdin.

Direct Chinese command-line arguments are allowed when the shell has been switched to UTF-8. The file/JSON paths are preferred for repeatable jobs because they avoid shell-specific argument conversion.

After writing records with Chinese fields, spot-check the response or one Base record for:

- real Chinese field names and values,
- no question-mark replacement,
- no known mojibake fragments from UTF-8/GBK mis-decoding.

## Required Fields

Always inspect fields before writing:

```bash
lark-cli base +field-list --base-token <your-base-token> --table-id <your-table-id> --as user
```

Current expected mapping:

- `主题`: short run title, for example `Download 5 Part 1 first-frame grid`.
- `用户要求`: original or summarized Chinese request.
- `最终提示词`: exact final prompt sent to the image model.
- `提示词(中文)`: Chinese prompt or Chinese summary when the final prompt is English.
- `模型`: model/provider select value when the option exists.
- `画幅`: requested aspect ratio select value when available.
- `尺寸`: requested size/quality select value when available.
- `状态`: use `完成`, `生成中`, or `失败`.
- `备注`: include provider/model full name, actual pixel dimensions, quality, task ID, output URL, local output path, and any uncertainty.
- `参考图`: upload all local input/reference images.
- `生成图`: upload generated output images or grids.

If a select option does not exist, do not invent a nearby value. Put the full value in `备注`, then either update the select field deliberately or leave the select blank.

## Helper

Preferred helper:

```bash
python .agents/skills/video-replication-storyboard/scripts/log_image_generation_to_lark.py \
  --title "Download 5 Part 1 first-frame grid" \
  --user-request-file output/video-replication-storyboard/download-5/user_request.txt \
  --prompt-file output/video-replication-storyboard/download-5/kie-nano-banana2/nano_banana2_prompts.json \
  --prompt-key part1 \
  --model "nano-banana-2" \
  --aspect-ratio 16:9 \
  --size 1K \
  --dimensions "2752x1536" \
  --generated-image output/video-replication-storyboard/download-5/kie-nano-banana2/part1-first-frame-grid-nano-banana2.png \
  --reference-image output/video-replication-storyboard/download-5/product-sku/product-sku-ai-reference-board-v2.png \
  --notes "KIE task id: xxx"
```

For Chinese-heavy batch logging, prefer a UTF-8 JSON spec:

```bash
python .agents/skills/video-replication-storyboard/scripts/log_image_generation_to_lark.py \
  --input-json output/video-replication-storyboard/download-5/kie-nano-banana2/shot-01-lark-log.json
```

To repair an existing record's attachments through the raw OpenAPI path, pass `--record-id rec_xxx`.
