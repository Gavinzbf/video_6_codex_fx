# 参考图 / 关键帧 / 分镜图生成（默认云雾，KIE 降级）

## 默认供应商顺序

图片类任务默认先走云雾生图，使用本 Skill 目录脚本：

```bash
python scripts/yunwu_image_generate.py prompts/<task-slug>/image/<name>.md
```

云雾生图失败、用户明确指定 KIE Market，或确实需要 KIE Market 特定模型能力时，才降级到 `scripts/regen.py` / KIE Market。不要因为缺少 `KIE_API_KEY` 停在生图前；先检查并使用 `YUNWU_API_KEY`。

## 〇、方法论：写 prompt 是下达"视觉生产指令"，不是堆关键词

写图像 prompt 的核心原则——**模型只看图 + 你的 prompt 文本，不看你的流程**。

### 8 个必答问题（写之前自检）

1. **要生成什么类型的图？**（电商主图 / 详情页 / 分镜板 / 三视图 / 关键帧网格 / 局部修改 / ...）
2. **图最终用于什么？**（Seedance image_input / 飞书归档 / 商业海报 / 视频参考帧 / ...）
3. **每张参考图分别承担什么角色？**（产品 / 人物 / 服装 / 构图 / 风格 / 场景）
4. **画面主体是什么？**（人 / 产品 / 文字 / 动作）
5. **主体哪些维度必须保持不变？**（形状 / 颜色 / Logo / 包装文字 / 真实比例 / 脸型 / 姿态）
6. **可以变的是什么？**（背景 / 光影 / 角度 / 场景 / 道具）
7. **画面怎么拍？**（画幅 / 景别 / 角度 / 镜头节奏 / 运镜）
8. **输出规格？**（比例 / 分辨率 / 张数 / 是否有文字 / 是否分格）

### i2i 编辑必用"主图 + 身份源"二分法（最关键）

写"换主体保动作"型的 i2i prompt 时，**不要把两张图都写成平等的 reference**。要明确：

```
Image 1 is the main edit target, NOT a regular reference image.
Image 2 is ONLY the identity reference.

Final image formula: Image 1's structure + Image 2's identity.
```

| ❌ 平等 reference 写法（模型当融合素材）| ✅ 二分法（模型当 face-swap 类编辑）|
|---|---|
| "Use the uploaded images with the following roles: Image 1 is composition reference. Image 2 is identity reference." | "Image 1 is the main edit target. Image 2 is only the identity source." |
| 模型可能融合两图（图2 的棚拍白底渗进图1 / 图1 主体保留 / 比例失调） | 模型理解为"以图1为底，把图1中主体的脸/身体替换为图2，保持图1其他一切" |

加上**显式公式行**（"最终图 = 图1结构 + 图2身份"）和反复"do not redesign / do not change ... only replace"硬约束，效果会显著提升。

这套二分法适用：换人物保动作、换产品保握姿、换服装保 pose、换季节保构图等所有"局部主体替换 + 其他锁死"任务。

### 多参考图角色 + 冲突优先级（多图 i2i 必备）

二分法明确"主图 + 身份源"后，如果还有第 3 张以上参考图（如背景图、风格图），**每张图必须分配明确角色**：

| 角色 | 用途 | 提取规则 |
|---|---|---|
| 产品参考图 | 锁定产品 | 形状 / 颜色 / 材质 / Logo / 包装文字 / 真实比例 严格保留 |
| 人物参考图 | 锁定人物 identity | 脸 / 五官 / 发型 / 年龄感 / 体态 / 气质 严格保留 |
| 服装参考图 | 锁定服装 | 款式 / 颜色 / 面料 / 版型 / 正反面 / 细节 严格保留 |
| 构图参考图 | 锁定布局 | **只**学画面结构 / 主体位置 / 镜头角度 / 排版节奏；**不**复制具体人物 / 品牌 / 文字 / 背景 |
| 风格参考图 | 锁定氛围 | **只**学色调 / 光影 / 质感 / 氛围 |
| 场景参考图 | 锁定环境 | **只**学环境类型 / 空间层次 / 道具关系 |

**冲突优先级（写进 prompt 显式声明）**：

```
当参考图之间冲突时优先级：
产品 / 人物 / 服装 identity > 真实比例 > 必需构图 > 场景逻辑 > 风格氛围 > 装饰元素
```

### 用户产品图强制解析流程（单图 / 多图都必走）

用户提供产品图时，第一步不是写 Seedance prompt，也不是把图片直接挂到视频生成里，而是先锁定产品身份。无论用户给一张还是多张，都必须输出一份产品身份表，覆盖：

- 产品品类
- 颜色
- 形状
- logo
- 材质
- 尺寸比例
- 关键结构
- 配件
- 包装
- 使用方式
- 容易被 AI 误解的细节

如果用户提供多张产品图，默认它们是同一产品的多角度、使用状态、背面、细节或包装补充，**不要把它们当成不同产品处理**。多图的价值是让生图模型理解完整产品，而不是让视频模型在多张原始图之间自己猜。

### 产品一致性参考图（Product Consistency Sheet）

产品一致性参考图是后续关键帧和视频生成的产品锚点。它不是凭空生成新产品，而是用用户提供的产品图做 i2i 整合，把同一产品的正面、侧面、背面、使用方式和细节压成一张可审核、可复用的参考图。

**先判断是否需要生成**：

用户提供的产品图如果本身已经是产品一致性参考图，就直接复用，不要重复生成。可复用标准：

- 同一张图里已经展示主视图、侧面或三分之四视角、关键细节、使用状态或配件关系中的主要信息。
- 产品颜色、形状、材质、结构、logo / 包装文字、真实比例清楚。
- 图中没有无关真人、复杂场景、夸张装饰、错误文字、错误配件或多个互相冲突的产品版本。
- 作为后续关键帧 `image_input` 时，不会把无关人物、背景或风格带偏。

复用时要在 `delivery.md`、飞书备注或对应产物说明里写清楚：`用户原图已满足产品一致性参考图标准，本轮不重复生成产品一致性图。` 如果只是缺少某个局部细节，但主体已足够清楚，优先复用并把缺失点写进关键帧 prompt 约束；不要默认重画整张产品板。

**生成要求**：

- 输入：用户提供的全部产品图；多张图作为同一产品身份源
- 输出：`output/video-replication-storyboard/<task-slug>/refs/product-consistency-sheet.png`
- 默认比例：16:9；如果产品细长、包装复杂或需要竖向上身展示，可改 4:5 / 2:3，并在备注说明原因
- 画面包含：
  1. 产品主视图
  2. 产品侧面或三分之四视角
  3. 使用状态 / 安装状态 / 打开状态
  4. 关键细节特写
  5. 配件 / 包装 / 收纳方式

**产品一致性硬约束**：

- 严格保持产品颜色、形状、材质、结构、logo、配件、真实大小比例和使用方式
- 不要改变产品类型
- 不要新增无关装饰
- 不要改变颜色或结构
- 不要把产品变成其他品类
- 不要出现人物，除非产品需要上身、佩戴或使用示范
- 不要水印
- 不要多余文字

**穿戴类 / 服饰类特殊规则**：

服饰、鞋帽、饰品、宠物用品、可穿戴设备等“必须靠上身/佩戴理解比例和使用方式”的产品，产品一致性参考图可以包含一个无品牌、非原视频人物的上身/佩戴示范 panel。但这个示范主体优先使用假人模特、人体模型、手模道具、支架或局部身体道具，不使用带真实身份感的真人脸。这个示范主体只用于比例和使用状态，不是最终人物 identity；最终人物和场景仍要在复刻关键帧里按原视频逻辑重新生成。

常用约束句：

```text
Use a neutral mannequin / display dummy / faceless fitting model only for scale and wearing demonstration. No realistic human face, no celebrity resemblance, no final character identity.
```

### 融合关键帧（人物进入场景）

在写最终视频 prompt 前，必须先按需要生成融合关键帧图。融合关键帧是“原视频视觉逻辑 + 新人物 + 纯场景 + 必要产品”的合成结果，负责把人物真正放进场景里。

融合关键帧不是每段都必须包含产品。生成每段融合关键帧前必须先判断产品是否在该段视觉入场：

- 产品未入场的铺垫段 / 场景建立段：不要把产品一致性图作为 `image_input`，不要在 prompt 里写产品，避免模型把产品提前画进画面。
- 产品已入场的展示 / 使用 / 对比 / 特写段：才加入产品一致性参考图，并在 prompt 里写产品动作。
- 产品只在口播里被提到但画面不出现：仍按未入场处理，不挂产品图。

**输入组织方式**：

1. 先按 Seedance 分段判断稳定场景分组；每个稳定场景对应一张纯场景锁定图。
2. 每个需要融合关键帧的分段，从该段原视频抽帧目录中选择一张彩色代表帧，用来锁定动作、手部关系、产品位置和镜头角度。
3. 同一稳定场景的第一段融合关键帧使用：新人物锚点图 + 该场景纯场景锁定图 + 该段原视频彩色代表帧。
4. 同一稳定场景的后续分段融合关键帧使用：上一张同场景融合关键帧 + 新人物锚点图 + 该场景纯场景锁定图 + 当前段原视频彩色代表帧。
5. 产品视觉入场的分段加入产品一致性参考图；产品外观由产品一致性图锁定，产品动作和位置由当前段彩色代表帧锁定。

**输出路径**：

```
output/video-replication-storyboard/<task-slug>/keyframes/part1-fused-keyframe.png
output/video-replication-storyboard/<task-slug>/keyframes/part2-fused-keyframe.png
output/video-replication-storyboard/<task-slug>/keyframes/part3-fused-keyframe.png
```

**融合关键帧必须满足**：

1. 新人物已经处在新场景里，不是白底人物图，也不是空场景图
2. 人物与背景的机位、光线、透视和动作关系合理
3. 产品颜色、结构、材质、logo、配件、比例与产品一致性参考图一致
4. 保留新人物、新场景和新产品，不沿用原视频真实人物身份、原地点、水印、平台 UI、原品牌文字
5. 画面构图能服务后续 Seedance：镜头景别、主体位置、动作起点清晰

**融合关键帧 prompt 写法**：

- 先声明参考图角色：人物锚点图用于锁定新人物；纯场景图用于锁定空间；原视频彩色代表帧用于锁定动作、角度、手部关系和产品位置；上一张同场景融合关键帧用于锁定连续性；产品一致性图用于锁定产品。
- 再写画面：谁、穿/用什么、在哪里、做什么动作、什么镜头。
- 最后写输出边界：保留新人物、新场景、新产品；画面干净，无字幕、水印、平台 UI 或多余说明文字。

**禁止**：用户给了多张产品图时，直接把这些原始图挂进 Seedance `image_inputs` 当成最终视频参考。原始产品图应先用于产品一致性参考图；视频阶段的结构锚点优先使用分段黑白线稿构图图和融合关键帧图，产品外观再由产品一致性图锁定。

### 统一分段线稿构图图

生成产品一致性参考图后，所有视频段都统一做“分段抽帧拼图 → 极简黑白线稿构图图”。

**目的**：

- 给后续视频生成一个低干扰的构图和节奏参考。
- 保留每一秒的镜头状态、动作轮廓、人物 / 产品 / 道具相对位置。
- 去掉原视频的人物长相、场景质感、产品颜色、品牌和复杂背景，避免污染新视频风格。

**抽帧拼图规则**：

1. 按 Stage 4 的 Seedance 分段逐段处理。
2. 每个分段只抽取自己的 `start-end` 时间窗。
3. 默认每秒 1 帧，`fps=1`；如 10 秒段约 10 帧。
4. 按时间顺序从左到右、从上到下拼成网格。
5. 不提取原视频所有帧；不按分镜数量手动抽代表帧；抽帧数量由分段时长和 fps 决定。

**线稿重生成规则**：

从彩图网格生成一张极简黑白线稿图，要求：

- 去除颜色和复杂内容，只保留黑白线稿。
- 每个格子仍保持原始网格中的构图、动作和轮廓。
- 人物、产品、场景、手部、道具都简笔化；产品也只保留位置和大轮廓。
- 不保留原视频人物身份、产品外观细节、场景材质、品牌文字、水印或 UI。
- 输出图用于后续 AI 视频参考时，要明确说明“只参考结构，不参考样式”。

**常用线稿 prompt**：

```text
Convert the uploaded frame grid into an ultra-minimal black-and-white line-art storyboard sheet.
Keep the exact same grid layout and reading order.
For each panel, preserve only the composition, main body pose, hand positions, product position, object silhouettes, camera framing, and action rhythm.
Remove all colors, textures, lighting details, facial identity, brand marks, readable text, watermarks, UI, and complex background details.
Use clean thin black contour lines on a white background. The product should also become a simplified black-outline shape, not a detailed product rendering.
This image is only a composition and timing reference, not a style or identity reference.
```

### 机位来源与手部一致性审查

生成任何人物关键帧前，先判断原视频机位类型：

| 机位类型 | 画面特征 | 生图约束 |
|---|---|---|
| 手持自拍 | 视角像手机在主体手中，轻微晃动，脸 / 产品会随手机距离靠近和拉远 | 只允许一只可见手；另一只手在画外拿手机 |
| 他人手持拍摄 | 画面有手持晃动，但主体双手不承担拿手机任务 | 可出现两只手，但动作要自洽 |
| 固定机位 | 画面稳定，主体双手可自由操作 | 可出现两只手 |

如果原视频是手持自拍，而生成图出现两只手、空闲手、双手操作产品，就是逻辑矛盾。必须修改 prompt 后重生，不得把该图作为 Seedance 输入。

自拍视频的晃动是风格，不是错误。若原片是自拍，生视频 prompt 开头应说明“画面跟随动作晃动”或按原片强度描述手持感；收尾不要写“画面无抖动”。质量收尾只写“无模糊、无重影”。只有固定机位 / 三脚架画面才适合写“画面稳定”或“无抖动”。

常用约束句：

```text
This is a handheld selfie frame. One of her hands is holding the phone camera and must stay off-screen. Therefore only one of her hands may be visible in the frame.
No second visible hand, no free gesturing hand, no two-hand product operation.
Handheld selfie style: the frame follows her head, hand, and product movements. No blur, no ghosting.
```

### 复刻 ≠ 复制

用户说"复刻这张图"，写 prompt 时**只复制视觉逻辑（构图 / 镜头 / 光影 / 排版 / 商业表达）**，**不复制具体人物 / 品牌 / Logo / 文字 / 版权元素 / 独特背景**。i2i prompt 必写"Use reference image only for layout and rhythm; do not copy the original subject / brand / text"。

### 严禁用流程内部术语

模型只看图 + prompt 文本。它**不知道你内部分了 Part 1 / Part 2，不知道你叫这个镜头 shot 5，也不知道"原视频 10.8-21.5 秒"是什么意思**。

| ❌ 错（流程内部命名）| ✅ 对（视觉特征描述）|
|---|---|
| "原视频 Part 2 的分镜图" | "A 4×3 grid image with 11 panels filled, last cell empty, each panel showing the same woman in a gym locker room" |
| "继承 shot 3 的镜头语言" | "Follow the camera angle and framing visible in the reference image" |
| "10.8-21.5 秒的姿态序列" | "The pose sequence visible in the 11 panels" |
| "承接前段衣服" | (描述衣服本身的颜色 / 版型 / 细节) |

**判断方法**：你写完 prompt 后，把它给一个**没看过你流程的陌生人 + 上传的参考图**，他能不能按你写的还原意图？能 → 通过；不能 → 改成"图本身可见特征 + 参考图角色 + 显式约束"。

### Prompt body 只写模型指令

所有 `prompts/<task-slug>/*.md` 的正文都会被当作最终生图提示词。正文里只能出现视觉生产要求：主体、参考图角色、构图、动作、场景、光影、文字、输出规格、禁止改动项。

给人看的流程说明必须放到 frontmatter `note`、`delivery.md` 或飞书备注里，不能放进 prompt body。

| ❌ 放进 prompt body 的错误内容 | ✅ 正确写法 |
|---|---|
| "本条不是独立图生图任务，而是把生视频得到的关键结果帧归档..." | "Photorealistic 9:16 final keyframe: the same bald woman with soft everyday makeup..." |
| "方便飞书里查看参考图、结果图和步骤" | 写到 `note` 或飞书备注 |
| "对应 Part 2 / 原视频 00:09.5-00:16.6" | "Use the previous frame as continuity reference; keep the same woman, camera angle, and bedroom vanity environment." |

### 文字精确渲染规则

如果画面要文字：

1. 文字内容用引号包准确字
2. 每段文字单独一行列出
3. 显式说位置（top center / bottom right / 海报式 hero center）
4. 显式说字体风格（sans-serif / 衬线 / 手写体）
5. 显式说大小层级（headline / subhead / small label）
6. **显式禁止"do not add any other text"**
7. 中文 / 英文 / 数字 / 单位逐字写准

### 正向描述 > 负面排除

模型对正向描述权重高于负面。

```
✅ "Empty street, no pedestrians, clean asphalt"
❌ "No people"

✅ "Keep product shape symmetrical, accurate logo placement"
❌ "Don't deform, don't move logo"
```

少量硬约束（"Do not redesign the product / Do not change the garment / Do not add extra logos"）可以加在最后，但不要堆 5+ 条。

### KIE Market 降级选型

仅当云雾生图失败、用户明确指定 KIE Market，或确实需要 KIE Market 特定模型能力时阅读本节。

| 任务 | KIE 降级推荐 | 原因 |
|---|---|---|
| 人物 / 动物 / 角色多视角参考图（t2i 或 i2i）| `nano-banana-2` | 多视角 identity 稳，14 张参考图融合，便宜 |
| 场景图（无主体环境）| `nano-banana-2` | 同上 |
| **多图 i2i 严格构图保真**（关键帧网格替换主体 / 换人保动作 / 换产品保握姿）| **`gpt-image-2-image-to-image`** | 实测对图1结构遵循 + 细节保留（指甲色 / 体态 / 服装款）显著优于 nano-banana-2，前提是 prompt 用"主图+身份源"二分法 + 反复硬约束 |
| 产品参考板（多模块 spec sheet）| `gpt-image-2-text-to-image` / `image-to-image` | OpenAI 对多模块拼版 / 拓扑约束理解强 |
| 自然语言指令 / 多轮迭代 / 局部改图 | `gpt-image-2-image-to-image` | 自然语言理解强 |

**KIE Market 字段名陷阱（关键）**：

KIE Market 各模型的图片输入字段名**不统一**：

| 模型 | 图片输入字段 | 说明 |
|---|---|---|
| `nano-banana-2` | `image_input` | 数组，最多 14 张 URL |
| `gpt-image-2-image-to-image` | **`input_urls`** | 数组，多张 URL |

**踩过的大坑**：之前 `gpt_image_2_image_to_image` helper 误用 `image_input` 字段（按 nano 的命名），KIE 后端不识别 → 图片输入被丢弃 → 模型当成纯 text-to-image 跑 → 输出跟参考图无关，模型自由发挥（蹲姿 / 杠铃健身房 / 韩系发髻脸 / 6 格全丢手 等乱象）。**字段名错时模型不会报错**，会静默忽略图片，所以排查难。

修对字段名（`input_urls`）后，同 prompt 同任务，输出从"灾难"变"接近完美"，GPT Image 2 i2i 反超 nano-banana-2。

**写新模型 helper 时务必查 KIE 官方文档每个模型的字段名**，不要复制其他模型的命名。或者参考已验证的 n8n / postman 配置。

**已知坑**：

- GPT Image 2 i2i + 多图 + 2K resolution → KIE 返回 500 Internal Error。多图任务用 1K。
- GPT Image 2 不支持 `transparent` background。
- GPT Image 2 i2i 现在 helper 默认带 `nsfw_checker: true`（KIE 推荐配置）。



1. **传统素材规划**：用户没提供产品 / 人物 / 场景图时，按原视频分析结果自动生成参考图
2. **融合关键帧生成**（重点镜头精细复刻）：用 GPT Image 2 image-to-image 把人物 + 纯场景 + 原视频关键帧 + 必要产品融合成单张关键帧

底层 API、数据结构、错误处理见 `integrations/kie/market.py` docstring。本文档只讲 skill 中的使用规则。

## KIE 降级选型决策

详见 §〇 末尾的“KIE Market 降级选型”完整对比表。KIE 不是默认生图路径；只有云雾失败或用户指定时才选用。KIE 降级时，人物 / 场景参考图可用 `nano-banana-2`，多模块产品板 / 自然语言局部改图可用 `gpt-image-2`。

## 何时调用

### 1. 用户未提供参考图（自动补图）

**禁止自动生成产品图** —— 原产品被 AI 替换会改变品牌形象 / 包装文字，必须用户提供真实产品图。
人物图 / 场景图缺失时按原视频分析结果调用：

```python
from integrations.kie import KieMarketClient, nano_banana_2_generate

client = KieMarketClient()
task_id = nano_banana_2_generate(
    client,
    prompt=(
        "年轻华人女性，长直黑发，穿白色棉质 T 恤 + 浅蓝色牛仔裤，"
        "气质温柔，自然窗光，半身正面照，纯白背景，写实风格。"
    ),
    aspect_ratio="2:3",   # 半身像
    resolution="1K",       # 参考图够用
)
status = client.wait_for_task(task_id)
client.download_result(
    status.result_urls[0],
    "output/<task-slug>/refs/character.png",
)
```

### 2. 用户已提供产品图（产品一致性 + 分段线稿构图图 + 融合关键帧）

用户提供产品图时，必须先判断用户图是否已经是可用产品一致性参考图。若已是合格产品一致性图，直接登记并复用该图；若缺失或不合格，才生成产品一致性参考图。分段黑白线稿构图图是必走项；涉及可见人物 / 角色 / 稳定场景连续性时，融合关键帧图也是必走项：

```yaml
---
model: gpt-image-2-i2i
aspect_ratio: "16:9"
resolution: "1K"
image_input:
  - output/.../refs/user-product-front.jpg
  - output/.../refs/user-product-back.jpg
  - output/.../refs/user-product-detail.jpg
output: output/.../refs/product-consistency-sheet.png
note: "用户多张产品图整合为同一产品的一致性参考图。"
---

用提供的所有图片作为同一产品的身份参考，生成一张产品一致性参考图。
画面包含：产品主视图、三分之四视角、使用状态、关键细节特写、配件/包装/收纳方式。
严格保持产品颜色、形状、材质、结构、logo、配件、真实大小比例和使用方式。
不要改变产品类型，不要新增无关装饰，不要水印，不要多余文字。
```

然后基于 Seedance 分段生成彩图网格和黑白线稿构图图：

```bash
python scripts/build_keyframe_sheet.py \
  --task-slug <task-slug> \
  --video path/to/original.mp4 \
  --start 00:00 --end 00:10 \
  --name part1-original \
  --fps 1
```

再用 `scripts/yunwu_image_generate.py` 把 `part1-original.jpg` 转为 `part1-lineart.png`。线稿图进 Seedance `image_inputs` 用于构图和节奏；融合关键帧图用于锁定人物在场景里的状态；产品一致性图只在该段产品视觉入场或融合关键帧中产品不够清楚时加入，用于锁定产品外观。

### 3. 融合关键帧

有可见人物 / 角色 / 稳定场景连续性时使用：

```python
from integrations.kie import KieMarketClient, gpt_image_2_image_to_image

client = KieMarketClient()
task_id = gpt_image_2_image_to_image(
    client,
    prompt=(
        "按提供的人物图、纯场景图、原视频关键帧和产品图融合：年轻女性右手持产品对着镜头微笑，"
        "柔和窗光从左前方打来，9:16 竖屏中近景构图，背景虚化。"
    ),
    image_input=[
        "https://.../refs/product.png",
        "https://.../refs/character.png",
        "https://.../refs/scene.png",
    ],
    aspect_ratio="9:16",
    resolution="1K",
)
status = client.wait_for_task(task_id, timeout_seconds=900)
client.download_result(
    status.result_urls[0],
    "output/<task-slug>/keyframes/shot-01.png",
)
```

### 4. 非主流程补充：storyboard 分镜板

主流程按 Stage 6 线稿构图图、Stage 7 人物锚点图和纯场景锁定图、Stage 8 融合关键帧图推进。用户明确点名要“分镜图 / storyboard / 首帧图 / 首尾帧”时，才读取 `references/storyboard-image-prompts.md` 作为独立补充能力。
该补充能力默认走云雾生图（一张大图含多分镜缩略图）。如果云雾失败或用户指定 KIE，并且想要每个分镜单独成图、便于后续单独喂给 Seedance：再分别调 `nano_banana_2_generate` 或
`gpt_image_2_text_to_image` 输出 N 张独立图，命名 `output/<task-slug>/keyframes/shot-N.png`。

## 输出路径约定

`output/video-replication-storyboard/<task-slug>/` 下分目录：

```
refs/
  product.png            用户提供，禁止覆盖
  product-consistency-sheet.png  用用户产品图 i2i 整合，后续关键帧的产品锚点
  character.png          用户提供 or AI 生成
  scene.png              用户提供 or AI 生成
  product-detail.png     可选
  character-pose.png     可选
keyframes/
  shot-01.png
  shot-02.png
  ...
```

## 参考图布局规范（多视角主体锁定）

参考图不是单张 hero shot，而是 **identity-locking sheet**：让模型未来引用一张图就能复刻主体的各个角度，避免后续视频 / 关键帧生成时主体形象漂移。

### 模型 / 比例固定值

- **统一使用 `nano-banana-2`**（不要再用 `gpt-image-2`），多视角一致性更稳，成本也更低
- **比例统一 `16:9`**（横版），单张图横向并排面部特写 + 三视图刚好

### 人物参考图 — 固化模板（4 列横排：面部特写 + 三视图）

人物参考图的固定母提示词见 `references/person-anchor-board-prompt.md`。视频复刻任务中，不要凭空生成人物锚点：用户没有提供新人物图时，必须先从原视频抽帧或截图里选择人物参考图作为 `image_input`。

选择规则：

- 单人视频：使用该人物所在分段的抽帧拼图，或选择人物脸部和穿搭最清楚的一帧。
- 多人视频：先确认需要锁定哪个角色，再选择该角色最清楚、遮挡最少的一帧或几帧。
- 参考目标是整体气质、年龄感、发型、妆容 / 面部风格、穿搭感觉、体型趋势、生活方式氛围和镜头感；不得复制参考图真人的具体五官。

### 非人主体（动物 / 物体 / 第三方角色）参考图 — 三视图

- 横排三视图：正面 / 侧面 / 背面
- 不需要"大特写"列（非人主体脸部细节通常不是 identity 主锚点）
- 比例 16:9（与人物保持一致，便于后续对比 / 拼版）

### 同主体多状态参考图链（identity 必须前后衔接）

**何时触发**：当复刻方案要求**同一主体在多个状态下出现**，每个状态各生成一张独立参考图。典型场景：

- 人物体态对比（前 / 后）
- 同主体不同时间段（生长前期 / 中期 / 末期）
- 同主体不同动作姿态（坐 / 站 / 蹲）
- 同主体不同服装 / 涂装 / 装扮
- 同主体不同情绪 / 表情阶段

**规则**：第一张状态图独立生成（text-to-image，把所有 identity 描述写进 prompt 文本）。第二张及之后的状态图**必须把第一张做 `image_input` 喂进去**，prompt 文本里写"严格参考提供的图，保持脸 / 五官 / 发型 / 气质 / 体型 / 标志性配件 一致 —— 同一个 <主体>"，再说明本张要变化的具体维度（哪些方面不变 / 哪些变）。

**Why**：text-to-image 模型同 prompt 跑两次身份必漂（脸型、毛色、品种细节、五官比例都会变）。如果两张图本来就是为了"对比"叙事服务，身份漂移会**毁掉对比的可信度**——观众看见两个不同的人，自然不信"调控前后"是同一个人；看见两只不同的狗，不信"减重前后"。i2i 链是这种叙事的**前提条件**，不是 nice-to-have。

**何时不触发**：

- 不同主体（多模特穿同款 / 不同型号产品对比）—— 这是**不同主体**，不需要相互锁定，应该用产品图做 image_input
- 单状态主体（产品参考板、单张人物 hero shot）—— 不需要这一步
- 主体在视频里只出现一次的状态（比如只生成 "before"，after 直接由视频生成阶段处理）—— 也不需要

**操作要点**：

1. **生成顺序**：链上的第一张必须先生成完，再启动第二张。`regen.py` 默认并行，分批跑：
   ```bash
   # 第一批：base 状态 + 不依赖 base 的图
   python scripts/regen.py prompts/<slug>/character-state-1.md \
                            prompts/<slug>/scene.md
   # 第二批：依赖 base 的状态图
   python scripts/regen.py prompts/<slug>/character-state-2.md
   ```
2. **frontmatter `image_input` 写本地路径**（指向第一张的 output 落点），`regen.py` 自动上传 KIE 拿 URL
3. **prompt 文本第一句**：`严格参考提供的图，保持 X / Y / Z 一致 —— 同一个 <主体>。` 显式列出哪些维度必须不变（脸 / 五官 / 体型 / 项链 / 毛色 / 斑纹...）
4. **接着写本张要变化的维度**：哪些方面变（服装 / 体态 / 动作 / 表情 / 季节状态）
5. **不要在第二张里重复 identity 描述**（外貌 / 年龄 / 肤色 / 发色等）—— image_input 已经锁了，重复反而稀释指令

**反例**（之前犯过 / 容易犯的）：

- ❌ 把两张状态图都当 text-to-image 跑（不传 image_input）→ 两个版本看起来像两个人，对比叙事破产
- ❌ 第二张也把 identity 描述全写进 prompt 文本 → 模型不知道该信文字还是信图，可能两边都偏移
- ❌ 第一张和第二张并行起跑（image_input 路径还不存在）→ regen.py 上传时 file not found，第二张失败
- ❌ 链长 3+ 的（state1 → state2 → state3）想"为了独立"让 state3 也用 state1 做参考 → state3 应该用 state2 做参考，沿链传递；只有 state2 漂得太严重时才回退到 state1（这种情况下 state2 也要重生）

**链长 = 2 是最常见**（前 / 后两态）。链长 ≥ 3 时每张都用前一张做 image_input，逐链传递身份。

### 分段抽帧线稿构图图（统一必走）

这一节是所有视频复刻任务的统一流程。

**为什么需要这个**：后续视频模型需要知道原片的分镜结构、动作节奏、人物 / 产品 / 道具相对位置，但不应该被原片的人物长相、场景质感、产品颜色和品牌细节干扰。先抽帧拼图，再转成极简黑白线稿，可以把“结构信息”和“样式信息”拆开。

**操作流（4 步）**：

```bash
# 1) 按 Seedance 分段抽帧 + 拼网格
python scripts/build_keyframe_sheet.py \
    --task-slug <slug> \
    --video <original.mp4> \
    --start 00:00 --end 00:10 \
    --name part1-original \
    --fps 1 --thumb-width 360
# 输出 output/video-replication-storyboard/<slug>/frame-sheets/part1-original/part1-original.jpg
```

```yaml
# 2) 写 prompts/<slug>/image/part1-lineart-sheet.md（云雾 gpt-image-2 i2i）
---
model: gpt-image-2-all
size: 1024x1024
image_input:
  - output/.../<slug>/frame-sheets/part1-original/part1-original.jpg
output: output/.../<slug>/frame-sheets/part1-lineart.png
---

Convert the uploaded frame grid into an ultra-minimal black-and-white line-art storyboard sheet.
Keep the exact same grid layout and reading order.
For each panel, preserve only the composition, main body pose, hand positions, product position, object silhouettes, camera framing, and action rhythm.
Remove all colors, textures, lighting details, facial identity, brand marks, readable text, watermarks, UI, and complex background details.
Use clean thin black contour lines on a white background. The product should also become a simplified black-outline shape, not a detailed product rendering.
This image is only a composition and timing reference, not a style or identity reference.
```

```bash
# 3) 跑云雾 i2i
python .agents/skills/video-replication-storyboard/scripts/yunwu_image_generate.py \
  prompts/<slug>/image/part1-lineart-sheet.md
```

```yaml
# 4) 加进 prompts/<slug>/seedance/<row>.md frontmatter
image_inputs:
  - output/.../<slug>/frame-sheets/part1-lineart.png
  - output/.../<slug>/refs/product-consistency-sheet.png      # 产品已入场时才加
lark_refs:
  - output/.../<slug>/frame-sheets/part1-lineart.png
  - output/.../<slug>/refs/product-consistency-sheet.png
```

原始彩色抽帧网格 `part1-original.jpg` 只用于生成线稿和本地/生图阶段追溯，不放进 Seedance 复刻表的 `lark_refs`。生视频记录里的附件应只保留实际用于视频生成的参考图，避免让审核者或模型把原片颜色、人物、场景当成最终样式。

**按段处理，不要全片合一**：每个 Seedance segment 是独立 API 调用，只关心自己时间窗内的构图和节奏。给整片大 sheet 反而引入跨段噪声。20 秒视频切成两个 10 秒段时，应输出 `part1-original.jpg` / `part1-lineart.png` 和 `part2-original.jpg` / `part2-lineart.png` 两组图。

**自检 checklist**：

- [ ] 每个 Seedance 分段都有自己的彩图网格和黑白线稿图
- [ ] 抽帧 fps 与段时长匹配（5s 段 @ 1fps = 5 帧 OK；10s 段 @ 1fps = 10 帧 OK）
- [ ] 拼接顺序：left-to-right, top-to-bottom（ffmpeg `tile` 默认）
- [ ] 线稿图保持原网格布局和阅读顺序，没有重排、增格或删格
- [ ] 线稿图去除了颜色、纹理、品牌、水印、人物身份和复杂背景
- [ ] 产品也被简笔化，只保留轮廓和位置关系
- [ ] Seedance prompt 里明确说明线稿图只锁定构图、动作和节奏，不锁定最终样式

**Why 这条规则成立（抽象）**：

text-to-video 模型缺构图和节奏锚点时，prompt 里写的动作容易被自由发挥成不同机位和不同物理过程。分段线稿图把“我要的镜头顺序和动作轮廓”显式喂给模型，同时又去掉原片风格干扰，确定性更高、迁移污染更少。

### 主产品 + 辅助主体组合规则

当主产品是"**被某个主体佩戴 / 使用 / 安装**"的辅助品时（穿戴类、宠物用品类、家电使用类、安装类等），生成主体参考图时**直接让主体佩戴 / 使用产品一起拍**，并把已有的产品参考板作为 `image_input` 喂给 i2i 模型。

固化中文模板（穿戴类 / 拴挂类示例，可基于此修改）：

```
将<产品>拴/戴在<主体>上，<产品>悬空，仿佛用个隐形人牵着<产品>一样，展示同一只<主体>的三视图（一张图横排放三只完整身体的<主体>：左侧正面、中间侧面、右侧背面），白底，不用出现任何文字。<产品> + 配件严格参考图片，保持产品一致性。
```

要点：

- "悬空 + 仿佛隐形人牵着"是为了让产品的**完整套装**全部进画面（手柄 / 配件 / 连接件不被裁掉），而不是只露一截
- "三视图"必须显式写"横排：左正面、中侧面、右背面"，否则 i2i + 产品板 image_input 时模型可能输出产品拼贴风
- "严格参考图片，保持产品一致性"是图生图时锁定产品 identity 的关键句
- 主体身份信息（品种 / 年龄 / 毛色等）拼在模板前面，**用中文**（与模板同语言）
- 一举两得：锁定主体形象 + 锁定产品形态在主体上的呈现，避免后续生成时相对位置 / 比例 / 连接关系出错

### 通用风格要求

- 真实自然棚拍 / catalog 风格
- 白色或浅灰白纯净背景
- 柔和均匀布光，细节清晰，阴影轻微自然
- 比例 / 服装 / 材质 / 颜色清晰可见
- 多视角必须保持同一主体 / 同一造型 / 同一光线 / 同一背景
- 表情中性自然，姿势简洁，手臂自然下垂
- 画面整洁极简，留白均匀，无标签 / 无文字 overlay

### prompt 语言必须统一（中英文不混写）

- 整段 prompt **要么全中文、要么全英文**，不要混写
- 混写时模型按"主语言"风格定调，少数语言段的关键词权重不够 → 风格容易漂移（典型表现：英文 identity 描述 + 中文"真人写实"模板 → 输出带轻微 illustration / catalog 插画感）
- 用户给的核心模板是哪种语言，前置 identity 描述就用哪种语言；扩展约束也跟随同语言
- 用户给定模板**不要二次翻译**（保留原汁原味），只在前置 identity 段对齐语言

### 多义词必须显式消歧

中文 prompt 里以下词歧义大，第一次出现时必须显式定义"布局 / 数量 / 角度"：

- "三视图" → 显式写"横排：左侧正面、中间侧面、右侧背面"
- "特写" → 显式写"占画幅 X 分之一的 < 头/手/局部 > 特写"
- "细节图" → 显式写"哪一处细节、什么角度"
- "全身像" → 显式写"头到脚完整入画"
- "多角度" → 显式写"几个角度、分别是哪几个方向"

否则模型会按 image_input 的风格或自己的训练偏好自由理解（例：i2i 时喂产品参考板 + 写"展示三视图" → 模型可能输出产品板风格拼贴而不是主体三视图）。

### 不堆负面词（不写"无插画 / 无 CG / 无绘画风"）

- 模型对**正面描述**权重高于**负面排除**，正向词更稳
- 写"真人写实棚拍 / 自然光 / 真实质感"比写"无插画 / 无 CG / 无 illustration"有效
- 例外：参考图 / image_input 已经偏离风格时，可以加 1-2 个针对性 negative（不要堆 5+ 个）

### 小细节在多视图全身画幅下容易丢（已知模型上限）

当主体参考图是"多视图 + 完整身体"布局时，画面中每个视图占的画幅就那么大，**密集分布的小特征**（如反光圆点、刺绣线条、印花纹理、密集铆钉、表带刻度）即使在 prompt 里写得很显眼，模型也常常画成"模糊纹理 / 简化斑点 / 或直接省略"。

这是模型在该画幅下的能力上限，不是 prompt 缺陷。判断方法：
- 同 prompt 跑 2-3 次，小细节都不稳定 → 是模型限制，不是概率
- 此时不要无限循环改 prompt 重生，应该接受当前最佳版作为参考图

**补救方式**（任选）：
- 后续视频 / 关键帧 prompt 里**再次显式**锚定这些小细节（"白色反光圆点对光闪光"），由生成阶段补回视觉
- 额外生成一张"局部特写参考图"（如绳子的 4:3 局部特写），后续 i2i 时作为额外 image_input 单独锁定该细节
- 在产品参考板里把该细节单独占一个 panel（已经做的话就够了）

不要因为追求小细节完美而无限重生主体多视图——边际收益低，时间和 token 浪费。

### 当已有该主体的真实参考图作为 image_input 时

prompt 里显式锁定：

- "严格参考提供的图，保持脸 / 五官 / 发型 / 气质一致"
- "保持服装颜色 / 版型 / 材质 / 细节一致"
- 显式列出哪些维度必须不变

## prompt 写法约束

按图类型分别给：

- **产品图**：白底 + 柔和光 + 多视角 / 纹理细节 + Logo 清晰；禁止人物 / 装饰元素
- **人物图**：纯背景（白 / 灰 / 自然虚化）+ 半身或全身正面 + 自然光 + 表情自然不夸张；禁止持产品
- **场景图**：纯环境 + 空置空间主体 + 真实可见元素（落地镜 / 木质衣架 / 灰色窗帘等）+ 与原视频色调匹配。场景图只锁空间，不放人物、身体局部、手部、模糊人影、产品或产品占位。
- **关键帧**：直接抄分镜表的"具体内容 + 主体 + 动作 + 镜头/运镜 + 场景 + 光影"字段
- **产品参考板（多模块）**：prompt 必须显式写出全局比例与拓扑约束——硬件配件相对主体比例符合物理逻辑、有连接关系的端点按真实拓扑呈现不被错误闭合、画幅与产品主要延展方向匹配、每个模块给主体足够呼吸空间

## 强制自检循环（不能偷懒）

**生图本身有概率性**：同一个 prompt 跑两次结果会不同。所以每张图都要走"生 → 自检 → 决策 → 行动"完整循环，不是"生 → 报告 → 等用户判断"。

### 第一步：生完立刻 Read，逐项自检

每次生成完图，**必须先用 Read 工具看一眼自己生成的图，按 prompt 里写过的每一条要求逐项核对**：

1. **结构正确**：prompt 里指定的部件都在；几何形状没搞混（圆柱 / 胶囊 / 球形等不能混淆）
2. **配件关系正确**：连接 / 安装 / 穿戴位置按 prompt / 参考图描述的真实拓扑
3. **色彩 / 材质正确**：金属是黑还是银、布料颜色、Logo 位置都对得上参考
4. **模块齐全**：参考板 / 多视图要求的 N 个模块 / N 个角度全部出现
5. **没有 prompt 禁止的元素**：水印、文字 overlay、UI、不该出现的人/动物等
6. **比例真实**：硬件 / 配件 / 连接件相对主体的尺寸符合物理逻辑——能承载实际功能的配件不能被画成微型装饰
7. **拓扑关系正确**：有端点 / 连接 / 走向关系的产品（线状、链状、带状、管线状、可开合状），端点按真实连接方式呈现，不被错误闭合 / 合并 / 短路
8. **画幅匹配产品形态**：按产品主要延展方向选画幅；多模块 / 多视图板里某个模块需要长延展或复杂拓扑时，整板要给该模块留够空间
9. **风格匹配 prompt**：写"真人写实"就不能输出 illustration 感；写"棚拍"就不能输出生活摆拍感

**自检不能凭印象**。要把 prompt 里每一条具体要求当 checklist 一项一项看，不能"整体看着还行"就放过。如果 prompt 里写了"黑泡棉波纹厚手柄"，自检时就要在图里**找到那个厚手柄**，找不到就是 ❌。

### 第二步：根据自检结果做决策（三选一）

| 决策 | 何时用 | 理由 |
|---|---|---|
| **直接通过** | 9 项全 ✅ | 合格，交付 |
| **不改 prompt 再生一次（概率性重生）** | 失败项的指令在 prompt 里**写得清晰**但模型这次没画对；其他几次跑同 prompt 大概率能过 | 模型概率性失误，不是 prompt 缺陷 |
| **改 prompt 后重生** | 失败项的根因是 prompt **缺锚点 / 有歧义 / 多义词 / 语言混写 / 没显式列出关键部件名** | prompt 缺陷，不改重跑也是同样问题 |

**判断"概率性 vs prompt 缺陷"的方法**：把 prompt 当成给一个陌生工人的指令读一遍，问自己——

- **prompt 里写没写清楚这一项？**
  - 写清楚了但模型没画对 → 概率性，重跑（最多 1-2 次）
  - 没写 / 写得模糊 / 多义 / 语言混写 → 改 prompt
- **i2i 时不要假设"image_input 提供了的细节模型会自动学到"**——hardware 部件这类高复杂度元素必须在 prompt 文本里**显式列出部件名清单**作为语义锚点（不是"必须保持..."强调，是给名词锚点）

### 第三步：行动

- 决策 = 通过 → 写到交付清单，告知用户
- 决策 = 概率性重生 → 同 prompt 再跑 1 次。再失败 = 升级为"改 prompt 重生"
- 决策 = 改 prompt → 找到具体缺陷词 / 缺锚点，针对性改，再跑、再自检

每次 fail 的版本另存为 `*-v1.png`、`*-v2.png`，方便复盘。当前主名 `*.png` 始终指向当前最佳版。

**不要把"自检发现的问题"留给用户**。用户反馈应该用于"调整方向 / 增删模块 / 加新功能"，不应该用于"指出明显的形状 / 配件 / 风格错误"——那些是自检该截下来的。

### 反例（我犯过的错）

- ❌ "结构和服装细节都对得上"但忽略"风格略带轻微 illustration 感" → 应该决策"改 prompt 重生"（语言不统一）
- ❌ "全部合格"但没逐项对照硬件部件清单 → 应该决策"改 prompt 重生"（i2i 缺硬件锚点）

这两次都是**自检走过场没走严格**，并且**只 report 不决策**。规则修正：自检必须严格、决策必须落地、不通过就立刻 act。

## 关键约束

- **生成 URL 24 小时过期** → `download_result` 立刻保存到本地
- **不要覆盖用户已提供的图** → 调用前 `Path.exists()` 判断
- **失败重试**：`status.failed` 时拿 `status.fail_msg` 看原因，常见为 prompt 违规 / 配额不足 / `aspect_ratio="auto"` + `resolution="2K/4K"` 冲突
- **GPT Image 2 限制**：`aspect_ratio="auto"`（或省略）只能 1K；要 2K/4K 必须显式传比例（如 `9:16`），且 `1:1` 不能 4K
- **资源量级估算**（参考价，按 KIE 实际计费为准）：
  - `nano-banana-2` 1K：~$0.04 / 张
  - `gpt-image-2-*` 1K：~$0.10+ / 张
  - 2K / 4K 价格翻倍
- 关键镜头才用 `gpt-image-2`，普通参考图统一用 `nano-banana-2` 控成本

## 工具化优先（不写一次性脚本）

每次重生 hack 一个 `_regen_*.py` 是**工程纪律问题**。已经有两层工具，重生 / 批量都用工具，不允许新写一次性脚本：

### 两层工具

| 层 | 工具 | 何时用 |
|---|---|---|
| L1 | `scripts/kie_market_generate.py` | 命令行单跑、临时实验 |
| L2 | `scripts/regen.py` + `prompts/<task-slug>/*.md` | 项目交付、批量并行、可复盘 |

### Prompt 文件格式（L2 用，单文件 = prompt + 参数）

```markdown
---
model: nano-banana-2 | gpt-image-2-t2i | gpt-image-2-i2i
aspect_ratio: "16:9"
resolution: "1K"
output_format: png             # 仅 nano-banana-2
image_input:                   # 可省；URL 或仓库相对路径（本地路径自动上传）
  - refs/product-board.png
output: refs/golden-retriever.png   # 必填，仓库相对路径
alias: refs/golden-retriever-nano-banana-2.png   # 可省，结果同时复制到这里
archive_existing: true         # 默认 true，重生前归档现有 output 到 _archive/<basename>-<ts>.png
---

[prompt body 文本，保留原始换行]
```

### 用法

```bash
# 单图重生（改 prompts/dog.md → 重跑）
python scripts/regen.py prompts/<task-slug>/dog.md

# 批量并行（改一个 prompt 改一组）
python scripts/regen.py prompts/<task-slug>/character.md prompts/<task-slug>/dog.md

# 整目录所有
python scripts/regen.py prompts/<task-slug>/

# 只校验 frontmatter 不真跑
python scripts/regen.py prompts/<task-slug>/ --dry-run
```

### Runner 自带能力（不需要每次写脚本实现）

- 自动归档现有 output 到 `_archive/<basename>-<ts>.<ext>`（保留迭代历史）
- 本地 `image_input` 自动上传 KIE 拿 URL
- 多任务并行（`--max-workers`，默认 4）
- 失败不中断其他任务（partial success）
- 写统一 manifest 到 `output/_regen_manifests/regen-<ts>.json`

### 写一次性脚本的 3 个例外（非常少见）

只在以下场景才允许写正式脚本（无 `_` 前缀，规范命名，放 `scripts/`，作为可重用工具）：

1. **批量飞书同步** —— 已有 `push_replication_to_lark.py` / `push_genprompts_to_lark.py` 这种
2. **复杂工作流编排** —— 比如"先跑 A，等 A 出图后用 A 当 image_input 跑 B"，这种依赖链 YAML 不好表达
3. **多模型对比** —— 同 prompt 跑 N 个模型对比效果（虽然这个用 N 个不同 model 的 prompt 文件 + 并行 regen 也能做）

**绝对不允许**：临时 hack 写 `_regen_*.py` / `_update_*.py` 这种一次性文件。改 prompt 就改 prompt 文件，改参数就改 frontmatter。

## CLI 一行调用（L1 单图实验用）

```bash
# 命令行单跑（prompt 文本）
python scripts/kie_market_generate.py nano-banana-2 "<prompt>" \
    --aspect-ratio 2:3 --resolution 1K \
    --output output/<task-slug>/refs/character.png

# prompt 从文件读 + 本地图作为 image_input（自动上传）
python scripts/kie_market_generate.py gpt-image-2-i2i \
    --prompt-file prompts/<task-slug>/keyframe-shot-01.md \
    --image-input refs/product-board.png \
    --image-input refs/character.png \
    --aspect-ratio 9:16 --resolution 1K \
    --output output/<task-slug>/keyframes/shot-01.png
```

## 复刻完成后的清理流程

交付前必须做：

1. **删过程脚本**：所有 `_*.py` 临时脚本要么提取成正式工具，要么删掉
2. **清理失败版本图**：`refs/_archive/` 本地保留供复盘，但**不进 git**（gitignore）
3. **保留主名图 + manifest**：`refs/<name>.png` 和 `*-manifest.json` 进 git
4. **更新 .gitignore**：用户原素材、临时输出、`_archive/` 全部排除

清理后仓库只剩"可复用工具 + 可复盘文档 + 当前最佳交付物"，不带过程包袱。
