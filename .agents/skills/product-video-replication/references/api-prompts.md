# Gemini 视频解析双引擎调用

Stage 1 用 Google Gemini 3.1 Pro 解析视频。当前 skill 通过云雾代理或 KIE 代理调用，二选一（auto 模式优先云雾，失败降级 KIE）。

---

## 引擎选择

| 引擎 | 调用方式 | 需要环境变量 | 备注 |
|---|---|---|---|
| **yunwu** | Google 原生 `generateContent`，视频 base64 inline_data 上传 | `YUNWU_API_KEY` 或 `YUNWU_GEMINI_API_KEY` | 默认首选 |
| **kie** | OpenAI 兼容 chat completions + 文件上传拿 URL 再传 `image_url` 引用 | `KIE_API_KEY` | 降级备用 |

---

## 入口命令

```bash
python scripts/run_video_breakdown.py <video.mp4> <task-slug>
# 默认 --engine auto（云雾优先 + KIE 降级）
# 也可强制：--engine yunwu / --engine kie
```

**输出**：
- `output/<task-slug>/breakdown.json`（主产物）
- `output/<task-slug>/breakdown.md`（人看预览）
- `output/<task-slug>/breakdown_run_manifest.json`（哪个引擎成功、失败原因）
- `output/<task-slug>/<engine>_raw_response.json`（原始响应，排错用）

---

## 共用 Prompt

两个引擎共用同一个 prompt，定义在 `prompts/hot-video-replication/kie-video-segmentation-v1.md`。

要求 Gemini 输出 JSON，包含：
- `duration`：视频总时长（字符串，如 `"24.5"`）
- `aspect_ratio`：如 `"9:16"`
- `visual_shots`：visual shot 列表，每个含 id/start/end/first_frame_state/visual_change_reason/action/shot_size/camera_motion/product_role/dialogue_or_subtitle
- `seedance_segments`：分段建议列表，每段含 part/shot_ids/start/end/duration/theme/reference_grid/reason
- `segmentation_rationale`：分段理由说明

**约束**：
- 每段 ≤ 4 个 visual_shots
- 每段时长 ≤ 15s
- 语义连续优先
- 产品细节镜头不被过度压缩

---

## 自动降级逻辑

`run_video_breakdown.py` 的降级规则（`is_maintenance_failure`）：
- stdout/stderr 含 `maintenance` / `try again later` / 5xx 状态码 → 视为引擎失败
- auto 模式下 yunwu 失败 → 自动跑 kie
- 非 auto 模式：直接报错

manifest 记录所有 attempts，方便排错。

---

## 失败处理

| 失败 | 处理 |
|---|---|
| 两个引擎都 maintenance | 等 10 分钟重试；或换引擎手工跑 |
| Quota exceeded | 看响应里的 code，换 key 或等额度恢复 |
| 视频 > 100MB | 当前 skill 不做切片，提示用户压缩到 100MB 内 |
| breakdown.json 里 visual_shots 为空 | Gemini 没识别出分镜，可能是视频太短或画面太单调；人工补 visual_shots 或换样片 |

---

## 视频时长约束

- 下限：约 4s（Seedance 单段最小，太短没意义）
- 上限：约 120s（更长会让分段过多，超出 Seedance 单 task 处理能力，且飞书一行行检查很累）

如果用户视频 > 120s，建议先剪到 120s 内再喂入。

---

## 调试技巧

1. 看 `<engine>_raw_response.json` 的原始 JSON，确认 Gemini 是不是真的返回了 visual_shots
2. 看 `breakdown.md` 的表格，肉眼判断分镜数量和时间区间是否合理
3. 如果 Gemini 给出的 `seedance_segments` 不合适（如某段超 15s），可以手工编辑 `breakdown.json` 后重跑 `segment_router.py`
