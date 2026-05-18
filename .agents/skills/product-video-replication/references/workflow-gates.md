# 工作流闸门 — 阶段推进协议

本 skill 共 10 个阶段（Stage 0–9）。每个阶段必须满足下面的"进入条件"才能开始，满足"完成条件"才能推进。

---

## Stage 0 — 输入校验

**进入条件**：用户调用 skill。

**必须就位**：
- 本地 mp4 文件（路径存在、可读、时长在 4–120s）
- 用户产品名（中文，简短）
- 用户提供的产品一致性图（路径存在、png/jpg）
- `.env` 含 `YUNWU_API_KEY`（必备，用于解析视频 + 生图）+ `LARK_APP_ID` + `LARK_APP_SECRET`（用于飞书）；`KIE_API_KEY` 可选（降级）
- `.lark-tables.json` 在项目根，含 `default_base_token` 与三张表的 `tables` 和 `field_ids`

**完成条件**：缺任何一项立刻中止，明确告诉用户缺什么；不要尝试用默认值兜底。

---

## Stage 1 — 视频解析

**完成条件**：
- `output/<task-slug>/breakdown.json` 存在且 `visual_shots` 非空
- `output/<task-slug>/breakdown.md` 可读
- `output/<task-slug>/breakdown_run_manifest.json` 记录了哪个引擎成功

**人工检查点**：提示用户打开 `breakdown.md` 自检，确认分镜数和时间区间符合预期。

---

## Stage 2 — 分段路由

**完成条件**：`segmentation.json` 写出，含 `routing` 字段（`single_segment` 或 `multi_segment`）和每段的 `duration_seconds`（已取整到 4–15）。

**分支**：
- `single_segment` → 跳过 Stage 3，直接进 Stage 4
- `multi_segment` → 进 Stage 3

---

## Stage 3 — 一致性锚点图（仅多段路径）

**完成条件**：
- `output/<task-slug>/anchors/scene.png` 存在
- `output/<task-slug>/anchors/person.png` 存在

**人工检查点**：用户检查两张锚点图是否合理（场景空旷无人无产品、人物气质相符）。

---

## Stage 4 — 每段六宫格故事板

**完成条件**：每段对应一张 `output/<task-slug>/grids/partN.png` 存在且产品一致性通过。

**硬性暂停**：如果某段宫格里产品变样（结构/颜色/logo 错），**不要反复重生**该段，直接中止并询问用户是否调整产品参考图或分段重做。

---

## Stage 5 — 每段 Seedance Prompt

**完成条件**：每段对应一个 `prompts/<task-slug>/seedance/partN.md`，frontmatter 完整、时长在 4–15s。

---

## Stage 6 — 飞书归档

**完成条件**：三个 push 脚本都返回 `created > 0`，三张表的对应行都创建成功，附件可在飞书预览。

---

## Stage 7 — 审核闸门 🛑（硬性暂停）

**触发条件**：Stage 6 完成。

**必须输出**："请到飞书 base [链接] 检查任务 `<task-slug>` 的三张表。确认无误后回复'通过'，我再调用集梦 CLI 生视频。"

**禁止**：
- 不要在用户明确说"通过"之前进入 Stage 8
- "继续处理" / "嗯" / "好的" 不算"通过"，需要用户明确给出确认词

---

## Stage 8 — 集梦 CLI 生视频

**进入条件**：用户明确回复"通过"。

**操作**：
1. 先 `--dry-run` 检查每段 prompt 解析正确（model/duration/image_inputs 都对）
2. 正式提交，按 partN 顺序循环
3. 每段最长 poll 1200 秒（20 分钟）

**完成条件**：每段 `output/<task-slug>/seedance/partN.mp4` 落地。

---

## Stage 9 — 视频回写飞书 + 交付

**完成条件**：复刻包表每段对应行的"视频"附件列已上传。

**交付**：列出所有 mp4 本地路径 + 飞书表链接，结束。

---

## 通用暂停条件（任何阶段都适用）

- API 重复 maintenance / 5xx → 暂停，告诉用户错误码
- 飞书字段 ID 缺失 → 暂停，告诉用户去 `.lark-tables.json` 补
- 用户中途修改原视频 → 当前 task_slug 作废，提示用户换 slug 重跑
