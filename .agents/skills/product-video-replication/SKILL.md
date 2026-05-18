---
name: product-video-replication
description: 把一条参考视频 1:1 复刻成一条同款产品的带货视频。流程：用云雾 Gemini 解析视频 → 按分段（4-15s/段，≤16s 压成 1 段 ≤15s）生成六宫格故事板（多段时共享场景+人物锚点图保段间一致）→ 写每段 Seedance Prompt（**严格遵守 references/seedance-prompt-guide.md 极简方法论**：参考图已锁的不重复、1:1 复刻原口播只换品牌词、固定收尾不改写、时间轴只含机位+动作+口播+音效）→ 落飞书三表归档 → 用户审核闸门 → 集梦 CLI 生视频（seedance2.0_vip，720p / 9:16，不支持 480p）→ 视频回写飞书。触发场景：用户给一条参考视频 + 产品图，要求"复刻这条视频"、"按这个视频做"、"video replication"、"做一条和这条一样的"、"参考这条视频生成"。**与 product-video-storyboard 的区别**：那个是凭空创作分镜，这个是从参考视频反推。
---

# Product Video Replication（产品视频复刻）

## 核心目标

把一条参考视频和一个产品 1:1 复刻成新的多段视频。

```
参考 mp4 + 用户产品图
   ↓ Stage 1：Gemini 视频解析
breakdown.json（visual_shots + seedance_segments）
   ↓ Stage 2：分段路由
segmentation.json（routing: single_segment | multi_segment）
   ↓ Stage 3（仅多段）：场景图 + 人物锚点图
anchors/scene.png + anchors/person.png
   ↓ Stage 4：每段六宫格故事板
grids/partN.png
   ↓ Stage 5：每段 Seedance Prompt
seedance/partN.md
   ↓ Stage 6：飞书三表归档
原视频拆解 + 生图提示词 + Seedance 复刻包
   ↓ Stage 7：审核闸门 🛑（必须停下等用户回复"通过"）
   ↓ Stage 8：集梦 CLI 生视频
seedance/partN.mp4
   ↓ Stage 9：视频回写飞书
飞书复刻包表"视频"附件列已填
```

## 默认硬规则

- 视频比例：9:16
- 分辨率：**720p**（`seedance2.0_vip` 唯一支持 720p / 1080p，**不支持 480p**；默认 720p，user 明确要求才升 1080p）
- 模型：`seedance2.0_vip`（集梦 CLI）
- 每段时长：4–15 秒，整数（取整规则：frac>0.3 进 1，≤0.3 去尾，最终 clamp 到 [4,15]）
- ≤16s 视频压缩为 1 段 ≤15s 单段（`SINGLE_SEGMENT_TOLERANCE_SECONDS=16`），不为多 1 秒单独分段
- `generate_audio`：true（自动配音）
- `watermark`：false
- 字幕：全片字幕透明度为 0，不要标签或标注
- 产品一致性图：**用户提供**（本 skill 不自动生成）
- 视频生成方式：**仅集梦 CLI**（不支持 Seedance API）

## Seedance Prompt 方法论（写 prompt 前必读）

**核心规范文件**：`references/seedance-prompt-guide.md`（从 video_4 全文移植，是 Seedance prompt **唯一权威指南**）。任何其它文档（包括本 SKILL.md、prompts/ 下的模板、记忆里的旧版示例）如果与 guide 冲突，**永远以 guide 为准**。写 prompt body 时直接复制 guide 的 `## 单段模板` 或 `## 多段模板` 原文再填空，不要自创结构。

**5 条硬性铁律**（违反任何一条都会让 prompt 被反复返工）：

1. **极简**：参考图已锁定的信息（外观、颜色、比例、场景、服装、灯光）**不要**在 prompt 文本里再"必须保持..."重复一遍。重复约束不会更稳，反而稀释指令。
2. **1:1 文案复刻**：默认保留**原视频原口播**的句式、节奏、语气，**只替换品牌名 / 产品名 / 规格 / 关键功效词**。不要为了"更顺"重写整段文案。
3. **参考图说明只写一句**：`@图片N 锁定 <主体>。`，例如 `@图片1 锁定整体分镜构图与节奏。`、`@图片2 锁定产品外观。`。不展开描述图片里已经可见的内容。
4. **固定收尾不改写**：每段 prompt 末尾必须**原样**写下面这段（不要加自定义"不要 X / 不要 Y"后缀）：
   ```
   不生成任何字幕，保留自然环境音，无背景音乐。画面无抖动、无模糊、无重影。 运镜，动作流畅。避免人物油腻高光，避免过度锐化。
   ```
5. **时间轴只含 4 类信息**：机位 / 运镜、人物动作、口播原文（引号包）、真实动作音效。**不写**：人声属性（自然口语 / 男声中音）、背景音乐、跨段引用（"同 Part 1 的女主"）、流程说明（"本段对应原视频 X-Y"）、防守型禁止句（"不要复制原视频人物"）。

**正反例**：详见 `references/seedance-prompt-guide.md` 的"不要写的 9 类内容"和"持有连续性审核"章节。

**多段任务**还必须做**持有连续性审核**（每段写完后过一道关）：列资源清单（左手/右手/视线/姿态/独占道具）→ 逐动作核对是否与上段持续占用冲突 → 改动作 / 改占用 / 显式合并。详见 `seedance-prompt-guide.md`。

## 输入清单

调用 skill 时用户必须提供：

| 输入 | 类型 | 必备 |
|---|---|---|
| 本地 mp4 路径 | 文件路径 | ✓ |
| 产品名 | 中文字符串 | ✓ |
| 产品一致性图路径 | 文件路径 | ✓ |
| task_slug | 字符串（建议中文，会作为飞书"任务"字段值） | ✓ |
| 额外说明 | 文本 | 可选 |

## 环境依赖

`.env` 在项目根：

```
YUNWU_API_KEY=...                # 必备，视频解析 + 生图
KIE_API_KEY=...                  # 可选，解析降级
LARK_APP_ID=cli_...              # 飞书必备
LARK_APP_SECRET=...              # 飞书必备
```

`.lark-tables.json` 在项目根：详见 `references/lark-archive-workflow.md`。

集梦 CLI：本地装好 `dreamina` 并登录。

## 工作流（10 阶段）

阶段闸门、必备产物、暂停条件详见 `references/workflow-gates.md`。

---

### Stage 0 — 输入校验

检查上面"输入清单"和"环境依赖"全部就位。任一缺失立即中止并明确报告。

### Stage 1 — 视频解析

```bash
python scripts/run_video_breakdown.py <video.mp4> <task-slug>
```

详见 `references/api-prompts.md`。产出 `output/<task-slug>/breakdown.{json,md}`。

**人工检查点**：提示用户打开 breakdown.md，确认分镜识别正确。

### Stage 2 — 分段路由

```bash
python scripts/segment_router.py <task-slug>
```

产出 `output/<task-slug>/segmentation.{json,md}`，决定 `single_segment` 或 `multi_segment`。

详见 `references/segmentation-rules.md`。

### Stage 3 — 场景图 + 人物锚点图（仅多段路径）

`single_segment` 模式跳过本阶段。

`multi_segment` 模式分两步走：

**3.1 场景锚点图**：从原视频抽一张代表性空场景帧，用 `prompts/hot-video-replication/scene-anchor-v1.md` 生成 `anchors/scene.png`。

**3.2 人物锚点变体判断 + 生成**：读 `breakdown.json` 的 visual_shots（重点看 first_frame_state + action），按下表判断人物状态变化等级，再决定生几张人物锚点图。

| 变化等级 | 触发条件（看 visual_shots） | 锚点策略 | 文件命名 |
|---|---|---|---|
| L0 同造型 | 整段服装、发型、体型、姿态都基本一致 | 1 张 | `anchors/person.png` |
| L1 仅外观换 | 服装 / 发型 / 配饰换，但身材、姿态、神情不变 | 1 张 + 各段 grids prompt 描述换装 | `anchors/person.png` |
| L2 体型 / 神情 / 状态明显变（before-after 类）| 至少有一段身材 / 腰腹 / 神情 / 灯光氛围与其他段明显不同（典型：减脂前后、痘前痘后、孕前孕后、疲惫 vs 神采）| **每个状态 1 张** | `anchors/person-<state>.png`（如 `person-before.png` / `person-after.png`） |
| L3 多角色 | 视频含多个独立角色 | 每角色 1 张 | `anchors/<role>.png`（如 `anchors/heroine.png`） |

**所有人物锚点统一采用 `references/person-anchor-board-prompt.md` 规范**：16:9 横版，左侧正脸特写 + 右侧全身三视图（正/侧/背），白底，"气质相似 / 五官不同"。**不再使用旧版 `person-anchor-v1.md`**（已移除）。

```bash
# 3.1 场景图
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/anchors/scene-prompt.md \
  --image-input <空场景抽帧.png> \
  --output output/<slug>/anchors/scene.png

# 3.2 人物图（L0 / L1：1 张）
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/anchors/person-prompt.md \
  --image-input <人物抽帧.png> \
  --output output/<slug>/anchors/person.png

# 3.2 人物图（L2：链式编辑，after 在 before 结果上 i2i）
# 第一步 — 独立合成 before
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/anchors/person-before-prompt.md \
  --image-input <Part 1 代表帧.png> \
  --output output/<slug>/anchors/person-before.png

# 第二步 — 在 before 结果图上 i2i 编辑出 after
# image_inputs 顺序：图1=person-before.png（编辑底），图2=Part 2 代表帧（状态指示）
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/anchors/person-after-prompt.md \
  --image-input output/<slug>/anchors/person-before.png \
  --image-input <Part 2 代表帧.png> \
  --output output/<slug>/anchors/person-after.png

# 3.2 人物图（L3：每角色独立，不链式）
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/anchors/<role>-prompt.md \
  --image-input <角色代表帧.png> \
  --output output/<slug>/anchors/<role>.png
```

L2 链式编辑细则（包括"改什么"维度判定、标准 prompt 句式、自检）详见 `references/consistency-anchors.md` 的"L2 必走：链式编辑"章节。

详见 `references/consistency-anchors.md`。

### Stage 4 — 每段六宫格故事板

每段用 `prompts/hot-video-replication/storyboard-grid-v1.md` 模板填充段内 visual_shots 内容，写到 `prompts/<slug>/grids/partN-prompt.md`，调用生图：

```bash
# 单段路径
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/grids/part1-prompt.md \
  --image-input <用户产品图> \
  --output output/<slug>/grids/part1.png

# 多段路径（每段都跑一次；image_inputs 顺序固定：产品 / 场景 / 人物状态）
# L0 / L1：所有段都引用同一张 person.png
# L2：本段对应状态的 person-<state>.png（before 段引 person-before.png，after 段引 person-after.png）
# L3：本段出场的对应角色 anchors/<role>.png
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<slug>/grids/partN-prompt.md \
  --image-input <用户产品图> \
  --image-input output/<slug>/anchors/scene.png \
  --image-input output/<slug>/anchors/person[-state].png \
  --output output/<slug>/grids/partN.png
```

详见 `references/storyboard-grid-guide.md`。

### Stage 4.5 — Grid ↔ Breakdown 对账闸门

每段 grid 生成完**立即**做一道对账：把 `output/<slug>/grids/partN.png` 6 格与 `breakdown.json` 对应 shot 的 `shot_size` / `camera_motion` / `first_frame_state` / `action` / `dialogue_or_subtitle` / `product_role` 逐项核对，产物写 `output/<slug>/self-check.md`。**任一项不通过禁止进 Stage 5**——回到 Stage 4 改 grid prompt 重生。

对账只看 `breakdown.json` 文字版，不必抽帧。详见 `prompts/hot-video-replication/storyboard-grid-v1.md` §7。

### Stage 5 — 每段 Seedance Prompt

**正文写法只看一份文档**：`references/seedance-prompt-guide.md`（5 条硬性铁律 + 不要写的 9 类内容 + 持有连续性审核流程）。

写法步骤（严格按顺序）：

1. 打开 guide，定位 `## 单段模板`（≤15s）或 `## 多段模板`（>15s）
2. **原样复制**该模板代码块到 `prompts/<slug>/seedance/partN.md` 的 frontmatter 之后
3. 按模板里的占位符填空（画幅/时长/参考图锁定句/每镜头时间段/口播或旁白/音效）
4. 收尾句**原样保留**，不改字、不前后加防御后缀
5. 写完跑一遍 guide 末尾的自检 checklist

不要自创 markdown 标题（`## 全局设定` / `## 镜头时间轴` / `## 收尾要求`），不要把镜头拆成多行（`画面：xx 旁白：xx`），不要写 `旁白 / 口播：` 斜杠并列。这些都是 guide 明令禁止的写法。

frontmatter 关键字段（本节是 frontmatter 唯一权威，guide 不覆盖 frontmatter）：

```yaml
lark_row: "Part N"
name: <段落主题>
time_range: <时间区间>
ratio: "9:16"
dreamina_resolution: "720p"               # seedance2.0_vip 不支持 480p，固定 720p
dreamina_model: "seedance2.0_vip"
duration: <4-15 整数>
image_inputs:
  - output/<slug>/grids/partN.png           # 图片1：该段六宫格
  - output/<slug>/product-reference.jpg     # 图片2：产品一致性图（本段无产品则删掉）
output: output/<slug>/seedance/partN.mp4
```

### Stage 6 — 飞书三表归档

```bash
python scripts/push_breakdown_to_lark.py --task-slug <slug> --replace
python scripts/push_genprompts_to_lark.py --task-slug <slug> --replace
python scripts/push_replication_to_lark.py --task-slug <slug> --replace
```

详见 `references/lark-archive-workflow.md`（含字段映射、中文字段命名、`.lark-tables.json` 模板）。

### Stage 7 — 审核闸门 🛑

输出："飞书 base [链接] 任务 `<slug>` 三表已归档。请审核三表内容、参考图、宫格。**确认后回复"通过"**，我再调集梦 CLI 生视频。"

**必须停下来等用户明确确认。不要在"通过"之外的任何回复后推进 Stage 8。**

### Stage 8 — 集梦 CLI 生视频

用户回复"通过"后，按 partN 顺序逐段生成：

```bash
# 先 dry-run
python scripts/dreamina_generate.py --prompt-file prompts/<slug>/seedance/part1.md --dry-run

# 正式提交
python scripts/dreamina_generate.py \
  --prompt-file prompts/<slug>/seedance/part1.md \
  --poll 1200 --interval 15
```

详见 `references/dreamina-cli-workflow.md`。

### Stage 9 — 视频回写飞书 + 交付

每段生成完后：

```bash
python scripts/lark_upload_video.py \
  --task-slug <slug> --row "Part N" \
  --video output/<slug>/seedance/partN.mp4 \
  --source "集梦 CLI" \
  --note "model=seedance2.0_vip; ratio=9:16; duration=N; resolution=720p"
```

最终交付：本地多段 mp4 路径列表 + 飞书复刻包表链接。

---

## 不要做的事

- 不要自动生成产品一致性图（用户必须提供）
- 不要走 video_4 的复杂链式参考图（线稿、融合关键帧）—— 六宫格直接当 Seedance image_inputs
- 不要用 Seedance API（本期仅集梦 CLI）
- 不要凭空发明原视频没有的产品状态或镜头
- 不要在 Stage 6 完成后跳过审核直接生视频
- 不要拼接多段视频（拼接交给用户或后续 skill）

## 失败处理常识

| 失败 | 处理 |
|---|---|
| Stage 1 两个引擎都失败 | 等几分钟重试；检查 YUNWU_API_KEY 是否有效 |
| Stage 4 宫格里产品变样 | **不要反复重生**，检查产品一致性图是否合适，必要时分段重做 |
| Stage 6 字段 ID 缺失 | 去 `.lark-tables.json` 补 field_id |
| Stage 8 集梦 CLI 未登录 | 提示用户跑 `dreamina login` |
| Stage 8 poll 超时 | 加大 `--poll`；或事后用 `dreamina query <submit_id>` 查 |

## 与其他 skill 的关系

- `product-video-storyboard`（同项目）：**凭空创作**分镜，输入产品图 → 输出宫格 + Seedance 文案。**不解析视频，不写飞书，不调集梦**。
- `product-video-replication`（本 skill）：**从参考视频反推**分镜，再 1:1 复刻。**端到端含飞书 + 集梦**。

两者**互斥**：用户给参考视频就用本 skill；只给产品图就用 `product-video-storyboard`。
