# 飞书归档工作流

Stage 6 归档 = 把每段的所有产物（视频解析、生图记录、Seedance prompt）写入飞书三张表，方便用户在网页上预览审核。

---

## 三张表

| Role | 表名（中文） | 一行 = | 字段数 | 主要附件列 |
|---|---|---|---|---|
| `breakdown` | 原视频拆解 | 一个 visual_shot | ~8 | （无附件，纯文本） |
| `gen_prompts` | 生图提示词 | 一张要生的图（场景/人物/段落宫格） | ~8 | 参考图1-4、生成图 |
| `replication` | Seedance 复刻包 | 一段视频 | ~10 | 参考图1-5、视频 |

**唯一标识**：每行用"任务"字段（中文 task_slug）+ 该表的"分镜编号"/"图片标题"/"段落编号"组合定位。

---

## 推荐中文字段命名（用户在飞书表建表时使用）

### 原视频拆解（breakdown）

| 字段名（中文） | 类型 | logical key | 来源 |
|---|---|---|---|
| 任务 | 文本 | task_slug | 命令行参数 |
| 分镜编号 | 文本 | shot_id | visual_shot.id |
| 时间区间 | 文本 | time_range | `start-end` |
| 画面内容 | 多行文本 | visual_content | first_frame_state |
| 动作 | 多行文本 | action | action |
| 景别 | 文本 | shot_composition | shot_size |
| 运镜 | 文本 | camera_motion | camera_motion |
| 产品出现方式 | 文本 | product_role | product_role |
| 口播旁白 | 多行文本 | dialogue_subtitle_voiceover | dialogue_or_subtitle |

### 生图提示词（gen_prompts）

| 字段名（中文） | 类型 | logical key | 说明 |
|---|---|---|---|
| 任务 | 文本 | task_slug |   |
| 图片标题 | 文本 | title | 如"part1-grid"/"scene-anchor" |
| 模型 | 文本 | model | 如 `gpt-image-2-all` |
| 宽高比 | 文本 | aspect_ratio | `9:16` 等 |
| 尺寸 | 文本 | size | `1024x1536` |
| 完整提示词 | 多行文本 | final_prompt | prompt 正文 |
| 备注 | 多行文本 | notes |   |
| 参考图1 | 附件 | reference_image_1 |   |
| 参考图2 | 附件 | reference_image_2 |   |
| 参考图3 | 附件 | reference_image_3 |   |
| 参考图4 | 附件 | reference_image_4 |   |
| 生成图 | 附件 | generated_image |   |

### Seedance 复刻包（replication）

| 字段名（中文） | 类型 | logical key | 说明 |
|---|---|---|---|
| 任务 | 文本 | task_slug |   |
| 段落编号 | 文本 | segment | `Part 1` 等 |
| 段落名称 | 文本 | name | 中文段落主题 |
| 时间区间 | 文本 | time_range |   |
| 时长 | 文本 | duration | 整数秒 |
| 完整提示词 | 多行文本 | full_prompt | partN.md 正文 |
| 备注 | 多行文本 | notes |   |
| 生成方式 | 文本 | generation_source | 固定"集梦 CLI" |
| 生成备注 | 多行文本 | generation_note | 模型参数 |
| 参考图1 | 附件 | reference_image_1 | 该段宫格 |
| 参考图2 | 附件 | reference_image_2 | scene.png（如有） |
| 参考图3 | 附件 | reference_image_3 | person.png（如有） |
| 参考图4 | 附件 | reference_image_4 |   |
| 参考图5 | 附件 | reference_image_5 |   |
| 视频 | 附件 | video | 集梦 CLI 输出的 mp4 |

---

## .lark-tables.json 结构

放在项目根：`<repo-root>/.lark-tables.json`

```json
{
  "default_base_token": "<新 base token>",
  "bases": {
    "<新 base token>": {
      "tables": {
        "breakdown": "tbl...",
        "gen_prompts": "tbl...",
        "replication": "tbl..."
      },
      "field_ids": {
        "breakdown": {
          "task_slug": "fld...",
          "shot_id": "fld...",
          "time_range": "fld...",
          "visual_content": "fld...",
          "action": "fld...",
          "shot_composition": "fld...",
          "camera_motion": "fld...",
          "product_role": "fld...",
          "dialogue_subtitle_voiceover": "fld..."
        },
        "gen_prompts": {
          "task_slug": "fld...",
          "title": "fld...",
          "model": "fld...",
          "aspect_ratio": "fld...",
          "size": "fld...",
          "final_prompt": "fld...",
          "notes": "fld...",
          "reference_image_1": "fld...",
          "reference_image_2": "fld...",
          "reference_image_3": "fld...",
          "reference_image_4": "fld...",
          "generated_image": "fld..."
        },
        "replication": {
          "task_slug": "fld...",
          "segment": "fld...",
          "name": "fld...",
          "time_range": "fld...",
          "duration": "fld...",
          "full_prompt": "fld...",
          "notes": "fld...",
          "generation_source": "fld...",
          "generation_note": "fld...",
          "reference_image_1": "fld...",
          "reference_image_2": "fld...",
          "reference_image_3": "fld...",
          "reference_image_4": "fld...",
          "reference_image_5": "fld...",
          "video": "fld..."
        }
      }
    }
  }
}
```

**字段 ID 获取方式**：飞书表建好后，用 `lark-cli` 或调 `bitable.fields.list` API 查每个字段的 field_id。

---

## 调用顺序

```bash
# 1) 写拆解表
python scripts/push_breakdown_to_lark.py --task-slug <slug> --replace

# 2) 写生图提示词表（必须在所有图都生成完后）
python scripts/push_genprompts_to_lark.py --task-slug <slug> --replace

# 3) 写复刻包表（必须在所有 seedance/partN.md 都写好后）
python scripts/push_replication_to_lark.py --task-slug <slug> --replace
```

`--replace`：删除该 task_slug 已有的所有行再重新插入。第一次跑/全量重跑时用。

---

## 审核闸门（Stage 7）

三个 push 全部 `created > 0` 后，向用户输出：

```
✅ 飞书归档完成。task_slug = <slug>
请到飞书 base [https://...] 检查三张表：
- 原视频拆解：N 行
- 生图提示词：M 行
- Seedance 复刻包：X 行

请逐行检查文本内容、参考图、宫格图。确认无误后回复"通过"，我再调用集梦 CLI 生视频。
```

**必须停下来等用户明确确认。**
