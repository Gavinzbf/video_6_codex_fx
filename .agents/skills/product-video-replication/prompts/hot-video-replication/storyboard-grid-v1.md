# 复刻版六宫格故事板提示词模板

本模板把"原视频某一段（来自 breakdown.json 的 visual_shots / seedance_segments）" 复刻为一张六宫格故事板。**生图模型只能看到你写下的 prompt + 参考图，看不到原视频、看不到 breakdown.json、看不到其他段。** 因此 prompt 正文只写**当前这张图要画什么**，不写"复刻来源 / 时间区间 / 第 N 段 / 主题 / 段间衔接"等元信息——这些是给人看的流程说明，对模型是噪声。

> ⚠️ **整图比例与单格布局（重要）**：
> - **整图比例：严格 4:5 真 1024×1280 像素**（不是 9:16）
> - **布局：3 列 x 2 行**（横向 3 格、纵向 2 行）
> - 这样**每个单格** ≈ (4/3) : (5/2) ≈ 0.533，最**接近 9:16 (0.5625)** —— 每格更像视频成片帧，给 Seedance 当结构参考更准
> - 相比"9:16 整图 + 2 列 3 行"，单格 0.844 太胖，不像视频帧
>
> **size 字段（gpt-image-2-all 实测）**：
> - 显式 `size: "1024x1536"` 等会**锁死**像素，即使 prompt 写"严格 4:5"也无效
> - `size: auto` + prompt 仅泛写 "4:5 画幅" → 落到最近预设（1024×1024 或 1024×1536）
> - `size: auto` + prompt 第一句**强调"严格 X:Y 真 W×H 像素 / aspect ratio exactly X:Y"** → 能出**真比例**（如 1024×1280）
>
> **推荐写法**：frontmatter 不写 `size`（脚本默认 auto）；prompt body 第一句：
> `生成一张**严格 4:5 真 1024×1280 像素 / aspect ratio exactly 4:5** 的六宫格（3 列 x 2 行）...`

---

## 适用路径

- **单段路径**（≤15s）：整条视频作为一段，本模板用一次，输出 `output/<task-slug>/grids/part1.png`
- **多段路径**（>15s）：每段调用一次，输出 `output/<task-slug>/grids/partN.png`。多段通过**共用同一组场景图 + 人物锚点图**保持段间一致性，模型不知道这是"多段"。

---

## 核心铁律（写之前必读）

### 1. 产品未入场就不挂产品图、不写产品

每段画面里产品是否视觉出场？

- **没出场**（铺垫、痛点、场景建立、人物状态展示）→ `image_input` **不要** 放产品图；正文里不要描述产品
- **出场**（手持、使用、对比、特写、揭晓）→ `image_input` 放产品图作为图片1；正文里写产品的视觉关系（位置、朝向、是否手持等），但**不**展开包装细节（包装由参考图本身锁定）

这条与 `seedance-prompt-guide.md` §3.2 完全对齐。**多挂一张产品图不会"保险"，反而会让模型在不该出现产品的格子里塞个产品**。

### 2. 不写"元信息 / 流程说明"

❌ 不写：
- `【复刻来源】本段对应原视频时间区间：00:00.0–00:10.5`
- `本段主题：The Problem`
- `本段在整条视频中的位置：第 1 段 / 共 3 段`
- `【段间衔接】本段第 01 格要与上一段第 06 格自然衔接`
- `继续同一实拍层` / `承接 Part 1` / `为 Part N 衔接做准备`

✅ 这些信息怎么用：
- 时间 / 主题 / 段位置只用来给段命名、归档飞书、人工 review
- 段间衔接靠**共用场景图 + 共用人物锚点图** 实现，不靠文字描述
- 模型看到时间数字会试图解读为画面元素（凌晨/正午/年份），引入噪声

### 3. 只写正向画面描述

每格只写"画面上要看到什么"：景别、人物动作、神情、关键物件位置；
不要写"不要 X" 大段防御句（参考图 + 极少数关键否定就够了，例如"无字幕 / 无水印"）。

### 4. "意图层级" — 把执行细节留给模型

❌ "手腕旋转 18 度，拇指压在 label 左侧"
✅ "右手稳稳举起产品到画面中心，label 正面朝向镜头"

### 5. 产品形容词不重复（外观靠参考图锁，不靠文本堆）

参考图已锁定产品外观（颜色 / 形状 / Logo / 装饰细节 / 比例）。每格正文里指代产品只用通用名（"太阳镜 / 水壶 / 包 / 面霜瓶"等）。

❌ 不写：
- "图片1中那副黑色猫眼太阳镜"
- "黑色亮面镜框、全黑镜片、镜腿内侧 Eyeplay Logo 的太阳镜"
- "SUPOR 1.7L 黑色塑料电水壶"反复出现

✅ 写：
- "她双手举起太阳镜到鼻子前方"
- "台面上的水壶"
- "她戴着太阳镜，左手轻搭方向盘"

需要约束的是产品的**位置 / 朝向 / 是否手持 / 是否入场 / 与人物的视觉关系**，不是它"长什么样"。后者全部由 `image_input` 中的产品一致性图锁定。这条与 `seedance-prompt-guide.md` "核心原则：极简" 完全对齐。

### 6. 人物 identity 对齐原视频（复刻路径必备）

写 prompt 前，先读 `breakdown.json` 的 `visual_shots[].first_frame_state`，提取人物 identity 关键词：

- **种族 / 国别气质**（欧美 / 东亚 / 东南亚 / 非裔 / 拉丁 等）
- **发色 + 发型**（金发 / 金棕 / 黑色 / 棕色；直发 / 波浪 / 卷发 / 短发）
- **肤色**（白皙 / 中浅 / 中棕 / 深棕）
- **大致年龄段**（20-25 / 25-32 / 30-40 等）
- **体型**（纤细 / 标准 / 丰满）
- **关键服装**（如肉眼可识别）

把这些 identity 关键词在 prompt 顶部的【人物一致性】或【场景一致性】块**统一写一次**，全部 6 格共用，**不在每格重复堆**。例如：

```
【人物一致性】
全部 6 格的女主严格匹配同一人：金发欧美年轻女性，25–32 岁，白皙肤色，
自然波浪金棕长发垂肩，淡妆，穿白色短袖针织上衣。
```

**默认行为**：gpt-image-2-all 拿到中文 prompt 会**默认偏向亚洲面孔**。复刻欧美 / 拉丁 / 非裔等非亚洲人物时，**必须显式写种族 + 发色**，否则会被自动替换成亚洲面孔，破坏复刻保真度。

**信息缺失兜底**：如 `first_frame_state` 没明确给种族 / 发色（例如只写 "a woman"），在跑 grid 生图前向用户确认，不要默认填"亚洲女性"。

### 7. 出图后强制对账（grid ↔ breakdown.json）

grid 生成完**立即**做一道对账，**不通过禁止进 Stage 5（Seedance prompt）**。把生成的 part N.png 6 格与 `breakdown.json` 对应 shot 的字段逐项核对：

| breakdown 字段 | 对应 grid 哪几格 | 核对什么 |
|---|---|---|
| `shot_size` | 该 shot 所占的格 | 景别一致（close-up / medium / full） |
| `camera_motion` / `first_frame_state` 含 "camera angle" / "side profile" / "front-facing" / "overhead" | 该 shot 所占的格 | **机位方位**一致：写 side profile 的格必须是侧脸，不是 3/4；写 front-facing 的格必须正面对镜头 |
| `action` 的关键动词 | 该 shot 所占的格 | 动词代表的关键动作有没有出现（戴上 / 转头 / 拨发 / 看窗外 / 拿起 / 放下） |
| `dialogue_or_subtitle` 含 `Dialogue:` 还是 `Voiceover:` | 全部对应格 | `Dialogue:` 的 shot 嘴部要张开（说话状态），`Voiceover:` 的 shot 嘴部自然闭合 |
| `product_role`（Hero / Worn / Background / not visible）| 该 shot 所占的格 | 产品是否按角色出场（hero 段产品必须显著入镜；worn 段产品作为佩戴物在画面里；not visible 段不能出现） |

落地动作：
- 把上表写成 `output/<slug>/self-check.md`（每 grid 一份），逐格打勾或写"不通过 + 原因 + 改 prompt 的哪一句"
- 任一项不通过 → 修 grid prompt 对应描述（机位写不死的格用"only X-side profile, no 3/4 angle, no front view, we see her [对侧耳]"等显式句式）→ 重生 → 再过一次对账
- 通过后才进 Stage 5

**这一关只对照 breakdown.json 文字，不必抽帧**。文字描述模糊到无法判定时（如 breakdown 只写 "a woman" 没给种族）才回到 §6 处理。

---

## 模板（单段路径，产品出场）

```text
生成一张六宫格 UGC 带货分镜图。

【参考图说明】
图片1 = 产品一致性参考图 —— 锁定产品外观

【版式】
铺满画面，**3 列 x 2 行**（横向 3 格、纵向 2 行）；宫格间极细白色分隔；左上角小编号 01–06；无标题、无文字、无装饰。
真实 UGC 生活感，不要商业大片感。

【六格内容】
01：[景别 + 人物动作 + 关键物件 + 神情]
02：[…]
03：[…]
04：[…]
05：[…]
06：[…]

不要字幕、水印、品牌字、无关人物。
```

---

## 模板（多段路径，本段无产品）

```text
生成一张六宫格 UGC 带货分镜图。

【参考图说明】
图片1 = 场景锚点图 —— 锁定背景与灯光
图片2 = 人物锚点图 —— 锁定人物气质 / 发型 / 服装 / 肤色 / 体型 / 神情状态
（按 L0–L3 分类：L0/L1 用 anchors/person.png；L2 用 anchors/person-<state>.png；L3 用 anchors/<role>.png）

【版式】（同上）

【一致性】
- 背景、灯光、家具严格匹配图片1
- 人物气质、发型、服装、肤色、体型、神情状态严格匹配图片2

【换装/状态补充】（仅 L1、或 L2 想强化当段差异时写；否则全删）
本段服装：<具体描述>
本段体型/神情：<具体描述>

【六格内容】
01–06：每格写[景别 + 人物动作 + 关键物件 + 神情]

不要字幕、水印、产品（本段无产品）。
```

---

## 模板（多段路径，本段产品出场）

```text
生成一张六宫格 UGC 带货分镜图。

【参考图说明】
图片1 = 产品一致性参考图 —— 锁定产品外观
图片2 = 场景锚点图（如本段画面是产品特写、背景已自然处理，可省略）
图片3 = 人物锚点图（如本段是纯产品特写无人物出镜，省略；如有手 / 半身出镜，按 L0–L3 取对应文件）

【版式】（同上）

【一致性】
- 产品严格匹配图片1
- 其他参考图按用上的写

【六格内容】
01–06：每格写[景别 + 关键物件位置 + 人物动作（如有）]

不要字幕、水印、品牌字（除产品自带）。
```

---

## 字段填充指南

- **【visual_shot 描述】不直接写进 prompt**：从 `breakdown.json` 的 `visual_shots` 提取"画面 / 动作 / 景别"等要素，**翻译成你写的画面句**。原始字段名（`first_frame_state` / `action` / `product_role`）是给人看的拆解工具，不是给模型的文本。
- **不足 6 个 shot 时**：把原段的同一动作拆成 6 个时刻（开始 / 进入 / 中段 / 高潮 / 收 / 收尾），不要重复同一格。
- **超过 6 个 shot 时**：合并语义连续的 shot。

---

## 调用示例

### 单段（产品出场）

```bash
python scripts/yunwu_image_generate.py \
  --prompt-file prompts/<task-slug>/grids/part1-prompt.md \
  --image-input <用户产品图.png> \
  --output output/<task-slug>/grids/part1.png
# size 默认 auto；prompt body 写"9:16 画幅"由模型 + 参考图引导，无需 --size
```

### 多段·产品未入场

```bash
# L0 / L1
--image-input output/<task-slug>/anchors/scene.png --image-input output/<task-slug>/anchors/person.png

# L2 before
--image-input output/<task-slug>/anchors/scene.png --image-input output/<task-slug>/anchors/person-before.png

# L2 after
--image-input output/<task-slug>/anchors/scene.png --image-input output/<task-slug>/anchors/person-after.png

# L3
--image-input output/<task-slug>/anchors/scene.png --image-input output/<task-slug>/anchors/<role>.png
```

### 多段·产品出场

```bash
# 产品特写无人物（典型产品揭晓段）
--image-input <用户产品图> --image-input output/<task-slug>/anchors/scene.png

# 产品 + 人物使用 / 手持
--image-input <用户产品图> --image-input output/<task-slug>/anchors/scene.png --image-input output/<task-slug>/anchors/person[-state].png
```

`image_input` 顺序就是 prompt 里 `图片1 / 图片2 / …` 的顺序，**写之前先想好这段画面里哪些参考图真的会用到，不要为了"保险"全挂上**。
