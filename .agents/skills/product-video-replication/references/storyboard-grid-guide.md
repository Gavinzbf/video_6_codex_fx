# 六宫格故事板生成细则

每段视频 → 一张六宫格 PNG，作为 Seedance 的核心参考图（整张图作为 image_inputs 喂进去）。

---

## 输入

| 来源 | 内容 |
|---|---|
| `breakdown.json` | 该段对应的 visual_shots（按 shot_ids 顺序） |
| `segmentation.json` | 该段的 theme（中文段落名）、时长、shot_ids |
| 用户提供 | 产品一致性图（必备） |
| `anchors/scene.png` | 仅多段路径 |
| `anchors/person.png` | 仅多段路径 |

---

## 输出

```
output/<task-slug>/grids/partN.png
```

尺寸：1024×1536（2 列 × 3 行宫格，9:16 整图）。

---

## 关键约束（参考自 product-video-storyboard/quality-checklist.md）

### 产品一致性（最高优先级）
- 6 个格子里产品必须是同一款，**严格匹配产品一致性图**
- 不要改颜色、形状、结构、材质、logo、按钮、接口、使用方式
- 不要凭空发明原视频中没有的产品状态

### 物理合理性
- 桌面摆放 → 底部完整接触桌面，**不要悬空**
- 挂式 → 挂绳/挂钩受力合理
- 手持 → 手指自然抓握，不穿模
- 风扇出风、香薰悬挂、空气炸锅抽屉等专项约束见下方

### 段间一致性（多段路径）
- 6 个格子里背景与 `anchors/scene.png` 一致（家具、灯光、空间）
- 6 个格子里人物与 `anchors/person.png` 一致（发型、服装、肤色）
- **第 1 格**画面要与上一段第 6 格自然衔接（如果不是第 1 段）
- **第 6 格**画面要为下一段第 1 格留出衔接空间（如果不是最后一段）

### 版式硬约束
- 2 列 × 3 行
- 宫格之间只保留极细分隔
- 每格左上角小编号 `01`–`06`
- 不要标题、副标题、脚本文字、字幕、水印、表格、装饰

---

## 分镜内容填充

按 `segment.shot_ids` 从 `breakdown.json` 的 `visual_shots` 取，每个 shot 拼接：

```
first_frame_state | 动作：action | 景别：shot_size | 运镜：camera_motion | 产品出现方式：product_role
```

数量调整规则：
- shot 不足 6 个 → 把最后一个 shot 拆成 2-3 个时刻
- shot 多于 6 个 → 合并语义连续的相邻 shot

---

## 专项约束（按品类追加到 prompt）

| 品类 | 关键约束 |
|---|---|
| 折叠风扇 | 对脸吹风时出风口朝脸、背面朝镜头；不要出现风线；桌面模式底部完整接触桌面 |
| 车载香薰 | 挂绳真实合理；圆形木质滑扣位置清楚；不要两根绳子错误下垂；不要出现可视化香味烟雾 |
| 空气炸锅 | 抽屉/把手/可视窗/顶部面板位置不变；食物放入和抽屉拉出动作真实 |
| 床品 | 颜色、厚薄、面料、包边一致；前后对比时第一镜头用普通被子 |
| 美妆 | 包装一致；打开状态、粉扑/气垫/膏体结构不变；上脸效果自然不夸张 |

---

## 调用流程

```bash
# 写 prompt 文件到 prompts/<task-slug>/grids/partN-prompt.md
# （手动填充模板 prompts/hot-video-replication/storyboard-grid-v1.md 或脚本生成）

# 单段路径
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<task-slug>/grids/part1-prompt.md \
  --image-input <用户产品图.png> \
  --output output/<task-slug>/grids/part1.png

# 多段路径
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<task-slug>/grids/partN-prompt.md \
  --image-input <用户产品图.png> \
  --image-input output/<task-slug>/anchors/scene.png \
  --image-input output/<task-slug>/anchors/person.png \
  --output output/<task-slug>/grids/partN.png
```

---

## 常见错误（与对应修正）

| 错误 | 修正 |
|---|---|
| 第 3 格产品颜色变浅 | 重生该段宫格，prompt 里加粗"颜色严格匹配图片1" |
| 6 个格子全是相同动作 | breakdown 里 visual_shots 数量不够，回 Stage 1 重新解析或人工拆 shot |
| 多段拼接背景跳变 | scene.png 锚点不够强，重生 scene.png 用更代表性的空场景帧 |
| 产品悬空 | prompt 里加"产品底部必须接触桌面/手心，不要悬空" |
| 出现字幕 | prompt 里加"全片字幕透明度为 0，不要标签或标注" |
