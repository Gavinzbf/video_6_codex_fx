# 工作流流程图

```mermaid
flowchart TD
    A[Stage 0: 输入校验<br/>mp4 + 产品图 + .env + .lark-tables.json] --> B[Stage 1: Gemini 视频解析<br/>run_video_breakdown.py]
    B --> C{breakdown.json<br/>OK?}
    C -- 失败 --> Z1[终止 + 报错]
    C -- 成功 --> D[人工检查 breakdown.md]
    D --> E[Stage 2: 分段路由<br/>segment_router.py]
    E --> F{routing}
    F -- single_segment<br/>≤15s --> H[Stage 4: 生 grids/part1.png<br/>仅用用户产品图作参考]
    F -- multi_segment<br/>>15s --> G1[Stage 3a: 抽空场景帧<br/>生 anchors/scene.png]
    G1 --> G2[Stage 3b: 抽人物帧<br/>生 anchors/person.png]
    G2 --> H2[Stage 4: 每段都生 grids/partN.png<br/>参考图=产品图+scene+person]
    H --> I[Stage 5: 写 seedance/part1.md]
    H2 --> I2[Stage 5: 每段写 seedance/partN.md]
    I --> J[Stage 6: 飞书三表归档<br/>push_breakdown / push_genprompts / push_replication]
    I2 --> J
    J --> K[Stage 7: 审核闸门 🛑<br/>等用户回复 通过]
    K -- 通过 --> L[Stage 8: 集梦 CLI 生视频<br/>dreamina_generate.py<br/>逐段 dry-run + 正式提交]
    K -- 否决/未确认 --> Z2[暂停，等待修正或确认]
    L --> M[Stage 9: 视频回写飞书<br/>lark_upload_video.py]
    M --> N[交付 mp4 路径 + 飞书表链接]

    style K fill:#ffe6cc,stroke:#d79b00
    style F fill:#dae8fc,stroke:#6c8ebf
    style G1 fill:#d5e8d4,stroke:#82b366
    style G2 fill:#d5e8d4,stroke:#82b366
```

## 节点说明

- **菱形**：决策节点
- **橙色（Stage 7）**：硬性暂停闸门
- **蓝色（Stage 2）**：分段路由分叉
- **绿色（Stage 3）**：仅多段路径执行

## 单段路径 vs 多段路径对比

| 阶段 | 单段（≤15s） | 多段（>15s） |
|---|---|---|
| Stage 3 锚点图 | **跳过** | 必做（scene + person） |
| Stage 4 宫格数量 | 1 张 | 每段 1 张 |
| Stage 4 参考图数 | 1（产品图） | 3（产品图 + scene + person） |
| Stage 5 prompt 数 | 1 | 每段 1 个 |
| 飞书复刻包表行数 | 1 | 每段 1 行 |
| Stage 8 生视频次数 | 1 | 每段 1 次（串行） |

## 中间产物清单

```
output/<task-slug>/
├── breakdown.json                  # Stage 1 主产物
├── breakdown.md                    # Stage 1 人看预览
├── breakdown_run_manifest.json     # Stage 1 引擎记录
├── <engine>_raw_response.json      # Stage 1 原始响应
├── video-analysis/
│   └── <engine>/                   # Stage 1 中间文件
├── segmentation.json               # Stage 2 主产物
├── segmentation.md                 # Stage 2 人看预览
├── anchors/                        # Stage 3（仅多段）
│   ├── scene-ref-raw.png           # 抽帧
│   ├── scene.png                   # 场景锚点图
│   ├── person-ref-raw.png          # 抽帧
│   └── person.png                  # 人物锚点图
├── grids/                          # Stage 4
│   ├── part1.png
│   ├── part2.png
│   └── ...
└── seedance/                       # Stage 8
    ├── part1.mp4
    ├── part2.mp4
    ├── part1-response.json
    └── ...

prompts/<task-slug>/
├── grids/
│   ├── part1-prompt.md
│   └── ...
├── anchors/
│   ├── scene-prompt.md
│   └── person-prompt.md
└── seedance/
    ├── part1.md
    ├── part2.md
    └── ...
```
