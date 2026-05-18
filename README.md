# product-video-replication · 产品视频复刻 Skill

把一条参考视频 + 一张产品图，1:1 复刻成同款带货视频。**全流程 10 个阶段**：Gemini 解析 → 六宫格生图 → Seedance prompt → 飞书归档 → 集梦生视频 → 飞书回写。

> 📄 **先打开 [`./.agents/skills/product-video-replication/FLOW.html`](./.agents/skills/product-video-replication/FLOW.html) 看可视化流程图**，比读文字快 10 倍。

---

## 这是什么

一个给 Claude Code 用的 Skill（位于 `.agents/skills/` 目录，会被 Claude 自动发现）。当用户给一条参考视频 + 产品图，让 Claude "复刻这条视频" / "做一条和这条一样的"，Claude 自动按 10 阶段流程跑：

1. **视频解析**（Gemini 3.1 Pro）→ 拆出每个镜头的机位、动作、口播
2. **分段路由** → ≤16s 压成 1 段，>16s 拆多段
3. **锚点图**（仅多段）→ 保段间人物 / 场景一致
4. **六宫格故事板**（gpt-image-2-all）→ 给 Seedance 当视觉参考
5. **Seedance prompt** → 1:1 复刻原口播只换品牌词
6. **飞书三表归档** → 在飞书审核
7. **审核闸门** 🛑 → 等用户回"通过"
8. **集梦生视频** → seedance2.0_vip / 720p / 9:16
9. **视频回写飞书** → 交付

---

## 环境依赖（4 个密钥 + 1 个 CLI）

### 1. 拷贝模板

```bash
cp .env.example .env
cp .lark-tables.json.example .lark-tables.json
```

### 2. 在 `.env` 填 API key

| 变量 | 必备 | 用途 | 申请地址 |
|---|---|---|---|
| `YUNWU_API_KEY` | ✅ | 视频解析（Gemini）+ 生图（gpt-image-2-all） | https://yunwu.ai |
| `LARK_APP_ID` | ✅ | 飞书自建应用 ID | 飞书开放平台 |
| `LARK_APP_SECRET` | ✅ | 飞书自建应用密钥 | 飞书开放平台 |
| `KIE_API_KEY` | ⚪ 可选 | Gemini 解析降级（云雾挂了用） | https://kie.ai |

### 3. 装集梦 CLI

本地装好 [Dreamina CLI](https://jimeng.jianying.com) 并完成 `dreamina login`。脚本会直接调它生视频。

### 4. lark-cli

```bash
npm install -g @larksuiteoapi/lark-cli
lark-cli auth login
```

---

## 飞书表怎么建（3 张表）

打开飞书 → 新建多维表格（Base）→ 建 3 张表，schema 参考：

| 表 | 用途 | 字段数 | 一行 = | 主要附件列 |
|---|---|---|---|---|
| **原视频拆解** | Stage 1 产物归档 | ~9 | 一个 visual_shot | 无（纯文本） |
| **生图提示词** | Stage 4 + Stage 3 产物 | ~12 | 一张要生的图 | 参考图1-5、生成图 |
| **Seedance 复刻包** | Stage 5 产物 + Stage 9 视频 | ~14 | 一段视频 | 参考图1-5、视频 |

详细字段列表 + Lark API 调用细则见 `.agents/skills/product-video-replication/references/lark-archive-workflow.md`。

建好表后，**把 base_token、3 个 table_id、所有 field_id 填进 `.lark-tables.json`**（拷贝自 `.lark-tables.json.example`）。最快的方法：

```bash
# 查 base 下所有表的 ID
lark-cli base +table-list --base-token <your-base-token> --as user

# 查表的所有字段 ID
lark-cli base +field-list --base-token <your-base-token> --table-id <table-id> --as user
```

---

## 首次跑通（10 分钟）

让 Claude Code 在本仓库里跑：

```
帮我复刻这条视频：
- 参考视频：path/to/your-video.mp4
- 产品图：path/to/your-product.png
- 任务名：demo-001
```

Claude 会自动调本 skill，按 10 阶段走。**Stage 7 审核闸门**会停下等你在飞书检查后回复"通过"，再继续生视频。

---

## 怎么深入定制

| 想改什么 | 看哪份文档 |
|---|---|
| 整个 skill 怎么工作 | `.agents/skills/product-video-replication/SKILL.md`（入口）|
| 流程可视化 | `.agents/skills/product-video-replication/FLOW.html` |
| Seedance prompt 写法（5 条铁律 + 模板） | `references/seedance-prompt-guide.md` ⭐ |
| 六宫格生图写法（含自检对账） | `references/storyboard-grid-guide.md` ⭐ |
| 多段锚点图 L0–L3 分级 | `references/consistency-anchors.md` |
| Stage 2 分段规则 | `references/segmentation-rules.md` |
| Stage 6 飞书归档详解 | `references/lark-archive-workflow.md` |
| Stage 8 集梦 CLI 详细参数 | `references/dreamina-cli-workflow.md` |
| 各阶段闸门 / 失败处理 | `references/workflow-gates.md` |

---

## 目录结构概览

```
.
├── README.md                              ← 本文件
├── .env.example                           ← API key 模板
├── .lark-tables.json.example              ← 飞书表配置模板
└── .agents/skills/product-video-replication/
    ├── SKILL.md                           ← Skill 主入口（Claude 第一份读）
    ├── FLOW.md / FLOW.html                ← 流程图
    ├── scripts/                           ← 10 个主脚本 + 内部模块
    ├── references/                        ← 规则与方法论（写 prompt 前必看）
    ├── prompts/hot-video-replication/     ← prompt 模板
    └── integrations/                      ← 底层 API 封装（yunwu / kie）
```

详细每个文件干啥见 FLOW.html 末尾"📁 Skill 目录结构（讲解版）"。

---

## 常踩的 5 个坑

1. **生图默认生成亚洲面孔**：复刻欧美 / 拉丁人物时必须在 grid prompt 显式写种族 + 发色
2. **Seedance 文案别整段重写**：只换品牌名 / 产品名 / 规格 / 关键功效词
3. **集梦 fail 通常是瞬时**：原参数重试 1-2 次大多能过
4. **飞书附件必须 `--replace` 重推**：重生 grid 不重推 = 用户看到旧图
5. **seedance2.0_vip 不支持 480p**：只支持 720p / 1080p

---

## License / 来源

本 skill 基于 Anthropic Claude Skills 框架开发，所有 API key 必须自备。底层依赖：
- 云雾 AI（Gemini 视频解析 + gpt-image-2-all 生图）
- 飞书开放平台（多维表格归档）
- 集梦 Dreamina CLI（seedance2.0_vip 视频生成）

使用前请阅读各平台服务条款。
